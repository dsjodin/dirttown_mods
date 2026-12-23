-- FG 2428: manuell hydraulik, flytlage, hojd-, tryck- och tvarfallsautomatik pa mittbladet,
-- och en spridare som foljer mittbladet.
-- Extralaget (tangent 0) later samma reglage kora fler cylindrar.
--                 vanligt lage     extralage
local shared = {
    { "blade_height", { "mid_raise" }, { "mid_tilt" } },
    { "slope", { "bank_drive" }, { "mid_swing" } },
    { "blade_angle", { "mid_swivel" }, { "front_swivel" } },
    { "front_height", { "front_raise" }, { "front_bank" } },
    { "crown", { "fold_r", "fold_l" }, { "wing_r", "wing_l" } },
}
local extra = false
local blocked = {}

local function finite(n)
    return type(n) == "number" and n == n and math.abs(n) < math.huge
end

local function lever(name)
    local v = machine.lever(name)
    if not finite(v) or math.abs(v) < 0.035 then return 0 end
    return math.max(-1, math.min(1, v))
end

-- Spelet kastar meddelanden som kommer inom 1 s fran forra. De som ryms sparas i ko,
-- och ett nytt av samma slag ersatter det gamla.
local SAY_GAP = 1.1
local queue = { wait = 0 }
local function talk(dt)
    queue.wait = math.max(0, queue.wait - dt)
    if queue.wait > 0 or #queue == 0 then return end
    local text = table.remove(queue, 1)
    queue.wait = SAY_GAP
    if machine.toast then machine.toast(text) end
end
local function say(text)
    local kind = text:match("^BETYG %a+") or text:match("^%a+")
    for i, old in ipairs(queue) do
        if (old:match("^BETYG %a+") or old:match("^%a+")) == kind then
            queue[i] = text
            return
        end
    end
    if #queue < 6 then queue[#queue + 1] = text end
    talk(0)
end

-- Ett reglage som halls nar laget byts gor inget forran det har slappts.
local function layer()
    local now = machine.lever("extra") > 0.5
    if now ~= extra then
        extra = now
        for _, row in ipairs(shared) do blocked[row[1]] = true end
        say(extra and "EXTRA: skarvinkel, sidosving, frontblad, vingar, J tryck, L/9 3D" or "NORMAL: lyft, tvarfall, ring, frontblad lyft, GSS bombering")
    end
end

local busy = {}
local function drive(rams, u)
    for _, id in ipairs(rams) do
        if not busy[id] then machine.ram(id):ask(u, 1) end
    end
end

-- Flytlage slapps sa fort foraren ror lyftreglaget.
local function floating(toggle, u)
    if machine.lever(toggle) <= 0.5 then return false end
    if math.abs(u) > 0.08 then
        machine.release(toggle)
        return false
    end
    return true
end

-- Hojdautomatik. Felet ar i meter, plus = bladet ar for lagt. Referensen ar egen (J)
-- eller spelets markpinnar.
-- 12 per meter ger lugn reglering: hela felet tas ut pa drygt en halv sekund.
-- Maskinens gungning mats som felets andring minus bladets egen rorelse, och
-- korrigeras innan den har blivit ett hojdfel.
local GAIN, BAND = 12, 0.004
local ARM = 2.05                            -- m fran dragbalkens kula till eggen
local FULL = math.rad(4.4) * ARM            -- m/s vid fullt utslag (rate_deg i mid_raise)
local holding = false
-- scale: hur mycket matvardet andras per radian i leden. jump: storre sprang per tick ar en ny referens.
local function tracker(joint, scale, jump)
    return { joint = joint, scale = scale, jump = jump, rate = 0 }
end
local function forget(t)
    t.e, t.rate = nil, 0
end
local function swayRate(t, e, dt)
    local a = machine.joint(t.joint)
    if not finite(a) then
        forget(t)
        return 0
    end
    if t.e and math.abs(e - t.e) < t.jump then
        local raw = (e - t.e + math.rad(a - t.a) * t.scale) / dt
        t.rate = t.rate + (raw - t.rate) * math.min(1, dt / 0.12)
    else
        t.rate = 0                          -- start eller ny referens: inget hopp
    end
    t.e, t.a = e, a
    return t.rate
end
-- Ventillage: felet ganger gain plus kompensation for maskinens gungning.
local function valve(t, e, gain, band, full, dt)
    local lead = 0.8 * swayRate(t, e, dt) / full
    if math.abs(lead) < 0.03 then lead = 0 end
    return math.max(-1, math.min(1, (math.abs(e) < band and 0 or gain * e) + lead))
end
local lift = tracker("height", ARM, 0.02)
-- Egen referens (tangent J): hojden och vagens lutning framat nar man slar pa,
-- alltsa en tankt linje som laser eller GPS ger. Foljer korstrackan, aven i kurva.
local GRADE_STEP, HEIGHT_STEP = 0.005, 0.01
local AWAY = 0.35                           -- m: sa langt far marken lamna referensen
local auto                                  -- "height", "load", "road" (3D) eller av
local level = { age = 0, last = 0 }
local path = {}
local road = { points = {}, age = 0, last = 0, moved = 0, tilt = 0 }

local function place()
    local edge, front = machine.body("moldboard"):position(), machine.body("front")
    local p, f = front:position(), front:forward()
    local n = math.sqrt(f.x * f.x + f.z * f.z)
    return edge.y, p.x, p.y, p.z, f.x / n, f.z / n, f.y / n, edge.x, edge.z
end
-- Medellutning over de senaste cirka 8 m, sa att en grop vid start inte blir referens.
local function travel()
    local ok, e, x, y, z, hx, hz, g, bx, bz
    if pcall then ok, e, x, y, z, hx, hz, g, bx, bz = pcall(place) end
    if not ok or not (finite(e) and finite(x) and finite(y) and finite(z) and finite(hx) and finite(hz) and finite(g)) then
        path.edge, path.x = nil, nil
        return
    end
    path.step = path.x and (x - path.x) * hx + (z - path.z) * hz or 0
    if math.abs(path.step) > 2 then path.x, path.step = nil, 0 end   -- flyttad maskin
    if not path.x then path.grade = g end
    path.grade = path.grade + (g - path.grade) * math.min(1, math.abs(path.step) / 8)
    path.edge, path.x, path.y, path.z = e, x, y, z
    path.hx, path.hz, path.bx, path.bz = hx, hz, bx, bz
end

local function levelOff(text)
    if level.y then say(text) end
    level.y = nil
    auto = nil
end
-- Ett steg per tryck, upprepas nar reglaget halls kvar.
local function tap(t, u, dt)
    local dir = u > 0.3 and 1 or u < -0.3 and -1 or 0
    t.age = dir == t.last and t.age + dt or 0
    local hit = dir ~= 0 and (dir ~= t.last or t.age > 0.3)
    if hit then t.age = 0 end
    t.last = dir
    return hit and dir or 0
end
-- Upp/Ner flyttar referensen 1 cm per tryck.
local function levelStep(u, dt)
    local dir = tap(level, u, dt)
    if dir == 0 then return end
    level.y, level.moved = level.y + dir * HEIGHT_STEP, level.moved + dir
    say(string.format("HOJDAUTO %+d CM", level.moved))
end
-- Ger hojdfelet mot den egna referensen, eller nil nar automatiken ar av.
local function levelError(dt)
    if auto ~= "height" then
        if level.y then say("HOJDAUTO AV") end
        level.y = nil
        return nil
    end
    if not path.edge then
        level.y = level.y or 0
        levelOff("HOJDAUTO AV: ingen signal")
        return nil
    end
    if not level.y then
        if machine.lever("blade_float") > 0.5 then machine.release("blade_float") end
        level.y, level.moved, level.last, level.age = path.edge, 0, 0, 0
        level.grade = math.floor(path.grade / GRADE_STEP + 0.5) * GRADE_STEP
        level.gap = path.edge - path.y
        blocked.blade_height = lever("blade_height") ~= 0 or nil
        say(string.format("HOJDAUTO PA  LUTNING FRAMAT %+.1f %%", level.grade * 100))
    elseif machine.lever("blade_float") > 0.5 then
        levelOff("HOJDAUTO AV: flytlage")
        return nil
    end
    level.y = level.y + path.step * level.grade
    if not extra and not blocked.blade_height then levelStep(lever("blade_height"), dt) end
    if math.abs(level.y - level.moved * HEIGHT_STEP - path.y - level.gap) > AWAY then
        levelOff("HOJDAUTO AV: marken lamnar referensen, tryck J igen")
        return nil
    end
    return level.y - path.edge
end

-- Konstanttryck (0 och J). Spelet ger skarkraften i newton: tyngre an malet lyfter
-- bladet, lattare sanker det. Forhallandet mellan kraft och djup varierar med marken,
-- darfor regleras pa felet i procent av malet och med lag fart i cylindern.
-- I spelet kommer kraften i stotar (topparna ar ungefar dubbla medelvardet) och ligger
-- pa 3-5 kN nar hela eggen skar. Hogre forstarkning ger bara mer pumpande.
local LOAD_GAIN, LOAD_BAND = 0.18, 0.15
local LOAD_DROP = -0.25                                 -- sankning nar bladet tappat marken
local LOAD_MIN, LOAD_MAX = 1, 99                        -- kN, under 1 slapar bara ett horn
local LOAD_DEEP = -0.12                                 -- m under hjulens plan: ga inte djupare
local LOAD_HOLLOW = -0.20                               -- samma, nar hojden over marken ar kand
local LOAD_DIG = 0.06                                   -- m djupare i marken an nar malet lastes
local cross = { age = 0, last = 0 }
local load = { age = 0, last = 0 }
local bladeLow
local function neat(f) return f < 9.95 and math.floor(f * 10 + 0.5) / 10 or math.floor(f + 0.5) end
local function kn(f) return string.format(f < 9.95 and "%.1f KN" or "%d KN", f) end
local function loadOff(text)
    say(text)
    load.target, load.force, load.wait, load.time, load.above = nil, nil, nil, nil, nil
    auto = nil
end
local function readLoad(v, dt)
    -- Stillastaende blad ger inget anvandbart varde.
    if v < 0.1 then return true end
    local ok, f
    if pcall then ok, f = pcall(function() return machine.cut_force() end) end
    if not ok or not finite(f) then return false end
    f = math.abs(f) / 1000
    load.raw = f
    load.force = load.force and load.force + (f - load.force) * math.min(1, dt / 0.1) or f
    load.shown = load.shown and load.shown + (f - load.shown) * math.min(1, dt / 0.6) or f
    return true
end
-- Bladets hojd over marken. Bara skillnaden mot nar malet lastes anvands.
local function overGround()
    if not pcall then return nil end
    local ok, h = pcall(function() return machine.body("moldboard"):height() end)
    if ok and finite(h) and math.abs(h) < 2 then return h end
    return nil
end
-- Sant nar bladet inte far sankas mer.
local function tooDeep()
    local low = bladeLow()
    if not low then return true end
    local h = load.ground and load.above
    if not h then return low < LOAD_DEEP end
    return h < load.ground - LOAD_DIG or low < LOAD_HOLLOW
end
-- J valjer hojdautomatik, J i extralaget konstanttryck. De delar cylindrar, sa bara en ar pa.
-- Trycket haller aven tvarfallet: hanger bladet pa ett horn blir kraften nastan noll.
local function chooseCross()
    if machine.pressed("slope_auto") and not road.key and auto ~= "road" then cross.on, cross.mine = not cross.on, nil end
    if auto == "load" and not load.paired then
        load.paired = true
        if not cross.on then cross.on, cross.mine = true, true end
    elseif auto ~= "load" then
        load.paired = nil
        if cross.mine and auto ~= "road" then cross.on, cross.mine = nil, nil end
    end
end
local function chooseLift()
    if not machine.pressed("height_auto") then return end
    if extra then
        auto = auto ~= "load" and "load" or nil
        machine.release("extra")                        -- sa att Upp/Ner genast justerar malet
    else
        auto = not auto and "height" or nil
    end
end
-- Hojden over marken hoppar flera cm i grovt grus, darfor utjamnad.
local function readGround(dt)
    local h = overGround()
    load.above = h and (load.above and load.above + (h - load.above) * math.min(1, dt / 0.5) or h)
end
-- Sant sa lange konstanttrycket styr lyften.
local function loadHold(dt)
    local v = machine.forward_speed()
    if not finite(v) then v = 0 end
    if auto ~= "load" then
        if load.target then say("TRYCK AV") elseif load.wait then say("TRYCK AV: LASTES ALDRIG") end
        load.target, load.wait, load.time, load.above = nil, nil, nil, nil
        if v >= 0.1 then
            readLoad(v, dt)                             -- sa att malet kan lasas direkt
        else
            load.force, load.shown = nil, nil
        end
        return false
    end
    if not readLoad(v, dt) then
        loadOff("TRYCK AV: ingen signal")
        return false
    end
    if not load.wait and not load.target then
        load.wait = true
        if machine.lever("blade_float") > 0.5 then machine.release("blade_float") end
        load.last, load.age = 0, 0
        blocked.blade_height = lever("blade_height") ~= 0 or nil
        say("KONSTANTTRYCK: kor framat med bladet i marken")
    elseif machine.lever("blade_float") > 0.5 then
        loadOff("TRYCK AV: flytlage")
        return false
    end
    readGround(dt)
    -- Malet ar alltid en uppmatt kraft. Tills bladet skar kors lyften for hand.
    local by = not extra and not blocked.blade_height and lever("blade_height") or 0
    if load.wait then
        -- Medelkraften over 2,5 s: kraften kommer och gar aven nar bladet skar.
        if v < 0.15 or by ~= 0 or not load.time then load.time, load.sum = 0, 0 end
        load.time, load.sum = load.time + dt, load.sum + (load.raw or 0) * dt
        local mean = load.sum / load.time
        if load.time >= 2.5 and mean < LOAD_MIN then load.time, load.sum = 0, 0 end
        if load.time < 2.5 then
            load.moving, load.deep = false, false
            machine.ram("mid_raise"):ask(by, 1)
            return true
        end
        load.wait, load.time = nil, nil
        load.target = neat(math.min(LOAD_MAX, mean))
        load.last = 0
        load.ground = load.above
        say("KONSTANTTRYCK " .. kn(load.target))
    end
    -- Kort tryck andrar malet. Halls lyften inne tar foraren over bladet.
    load.held = by ~= 0 and (load.held or 0) + dt or 0
    if load.held > 0.5 then
        load.held = 0
        loadOff("TRYCK AV: handkorning")
        machine.ram("mid_raise"):ask(by, 1)
        return true
    end
    -- Ner = hardare mot marken, som nar man kor bladet for hand.
    local dir = tap(load, by, dt)
    if dir ~= 0 then
        local size = load.target >= 20 and 2 or load.target >= 10 and 1 or load.target >= 5 and 0.5 or 0.2
        load.target = neat(math.max(LOAD_MIN, math.min(LOAD_MAX, load.target - dir * size)))
        say("KONSTANTTRYCK " .. kn(load.target))
    end
    load.moving = v >= 0.15
    local u = 0
    if load.moving and load.force then
        local e = load.force / load.target - 1
        if math.abs(e) > LOAD_BAND then u = load.shown < 0.3 * load.target and LOAD_DROP or math.min(0.35, LOAD_GAIN * e) end
        -- Lost grus ger ingen kraft: hall da djupet fran nar malet lastes i stallet for att grava.
        load.loose = load.shown < 0.3 * load.target and load.ground ~= nil and load.above ~= nil
        if load.loose then
            local off = load.ground - load.above
            u = math.abs(off) < 0.01 and 0 or math.max(LOAD_DROP, math.min(0.2, 4 * off))
        end
        load.deep = u < 0 and tooDeep()
        if load.deep then u = 0 end
    else
        load.deep, load.loose = false, false
    end
    machine.ram("mid_raise"):ask(u, 1)
    return true
end

local function gradeHold(manual, dt)
    local pressing = loadHold(dt)
    local own = levelError(dt) or road.error
    if auto == "road" and not own then              -- utanfor linjen kors lyften for hand
        machine.ram("mid_raise"):ask(not extra and not blocked.blade_height and lever("blade_height") or 0, 1)
    end
    local hold = machine.grade("survey")
    local on = hold ~= nil and hold:engaged()
    local why = nil
    if on and pressing then
        why = "MARKPINNAR AV: konstanttryck"
    elseif on and own then
        why = "MARKPINNAR AV: egen hojdreferens"
    elseif on and manual then
        why = "MARKPINNAR AV: handkorning"
    elseif on and machine.lever("blade_float") > 0.5 then
        why = "MARKPINNAR AV: flytlage"
    end
    local e = on and hold:error() or nil
    if on and not why and not finite(e) then why = "MARKPINNAR AV: ingen referens" end
    if why then
        hold:let_go()
        say(why)
        on, holding = false, false
    end
    if on ~= holding then
        holding = on
        say(on and "FOLJER MARKPINNAR" or "MARKPINNAR AV")
    end
    e = own or (on and e) or nil
    level.error, level.pins = e, on
    if pressing or not e then
        forget(lift)
        return
    end
    machine.ram("mid_raise"):ask(valve(lift, e, GAIN, BAND, FULL, dt), 1)
end

-- Tvarfallsautomatik (tangent 9): haller vagens lutning i sidled, inte bladets.
-- Med snedstallt blad och uppforsbacke ar det inte samma sak: ytan spanns upp av
-- eggen och fardriktningen, och lutningen tas vinkelratt mot fardriktningen.
-- Plus = vanster sida hogst.
local CROSS_FULL = math.rad(3.3)            -- rate_deg i bank_drive
local CROSS_STEP, CROSS_MAX = 0.005, 0.08
local tilt = tracker("crossfall", 1, 0.004)

local function across(left, fwd)
    local n = math.sqrt(fwd.x * fwd.x + fwd.z * fwd.z)
    local hx, hz = fwd.x / n, fwd.z / n
    local side = left.x * hz - left.z * hx
    return (left.y - (left.x * hx + left.z * hz) * fwd.y / n) / side
end
local function bodySlope()
    local blade = machine.body("moldboard")
    local u, f = blade:up(), blade:forward()
    local left = { x = u.y * f.z - u.z * f.y, y = u.z * f.x - u.x * f.z, z = u.x * f.y - u.y * f.x }
    return across(left, machine.body("front"):forward())
end
-- Reserv om spelet inte ger kropparnas lage: tvarfall mot ramen, ur ledvinklarna.
local function jointSlope()
    local a, b = machine.joint("turntable"), machine.joint("crossfall")
    local c, h = machine.joint("swing"), machine.joint("height")
    if not (finite(a) and finite(b) and finite(c) and finite(h)) then return nil end
    a, b, c, h = math.rad(a), math.rad(b), math.rad(-c), math.rad(h)
    local x, y, z = math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), -math.sin(a)
    x, z = math.cos(c) * x + math.sin(c) * z, math.cos(c) * z - math.sin(c) * x
    y, z = math.cos(h) * y - math.sin(h) * z, math.sin(h) * y + math.cos(h) * z
    return across({ x = x, y = y, z = z }, { x = 0, y = 0, z = 1 })
end
local function slopeNow()
    if pcall then
        local ok, v = pcall(bodySlope)
        if ok and finite(v) and math.abs(v) < 0.5 then return v, false end
    end
    local v = jointSlope()
    if finite(v) and math.abs(v) < 0.5 then return v, true end
    return nil
end
local function crossText()
    local p = math.abs(cross.target) * 100
    local where = p < 0.01 and "PLANT" or cross.target > 0 and "FALLER AT HOGER" or "FALLER AT VANSTER"
    return string.format("TVARFALLSAUTO %.1f %% %s%s", p, where, cross.frame and " (MOT RAMEN)" or "")
end
local function crossOff(text)
    if cross.target then
        cross.target = nil
        say(text)
    end
    forget(tilt)
end
-- Vanster/Hoger andrar det onskade tvarfallet i steg i stallet for att kora cylindern.
local function crossStep(u, dt)
    local dir = u > 0.3 and 1 or u < -0.3 and -1 or 0
    cross.age = dir == cross.last and cross.age + dt or 0
    if dir ~= 0 and (dir ~= cross.last or cross.age > 0.4) then
        cross.age = 0
        if cross.road then
            road.tilt = math.max(-0.03, math.min(0.03, road.tilt + dir * CROSS_STEP))
            say(string.format("3D FALL %+.1f %%", 100 * road.tilt))
        else
            cross.target = math.max(-CROSS_MAX, math.min(CROSS_MAX, cross.target + dir * CROSS_STEP))
            say(crossText())
        end
    end
    cross.last = dir
end
local function crossHold(dt)
    local now, frame = slopeNow()
    cross.now = now
    if cross.on then
        if not now then
            crossOff("TVARFALLSAUTO AV: ingen signal")
            cross.on, cross.mine = nil, nil
            return
        end
        if road.fall then
            if not cross.road then cross.last, cross.age = 0, 0 end
            cross.road, cross.frame = true, frame
            cross.target = math.max(-CROSS_MAX, math.min(CROSS_MAX, road.fall + road.tilt))
        elseif cross.road then
            cross.road, cross.target = nil, nil         -- 3D slapper: las tvarfallet som det ar
        end
        if not cross.target then
            cross.target = math.max(-CROSS_MAX, math.min(CROSS_MAX, math.floor(now / CROSS_STEP + 0.5) * CROSS_STEP))
            cross.frame, cross.last, cross.age = frame, 0, 0
            blocked.slope = lever("slope") ~= 0 or nil
            say(crossText())
        elseif frame ~= cross.frame then
            cross.frame = frame
            say(crossText())
        end
        if not extra and not blocked.slope then crossStep(lever("slope"), dt) end
        machine.ram("bank_drive"):ask(valve(tilt, cross.target - now, 50, 0.0015, CROSS_FULL, dt), 1)
        return
    end
    cross.road = nil
    crossOff("TVARFALLSAUTO AV")
    -- Spelets egen lasning (H): folj aven referensens tvarfall.
    local hold = machine.grade("survey")
    if hold == nil or not hold:engaged() or not hold:locked() then return end
    if not extra and not blocked.slope and math.abs(lever("slope")) > 0.08 then
        hold:let_go()
        return
    end
    local c = hold:cross_error()
    if not finite(c) then return end
    machine.ram("bank_drive"):ask(math.abs(c) < 0.002 and 0 or math.max(-1, math.min(1, -36 * c)), 1)
end

-- 3D-maskinstyrning. Foraren markerar punkter langs vagen (0 och L): bladets lage, hojd och
-- tvarfall. Mellan punkterna laggs en mjuk linje. Hyveln haller linjens hojd och tvarfall
-- (0 och 9), at bada hallen, och raknar med fallet i sidled sa att drag bredvid varandra passar.
local ROAD_SIDE = 8                         -- m i sidled fran linjen
local ROAD_NEAR, ROAD_LOST = 0.35, 0.50     -- m i hojd: sa nara for att borja, sa langt for att slappa
local ROAD_MAX = 80                         -- punkter
local function markRoad()
    local n = #road.points
    local now = slopeNow()
    if road.on then return say("3D: stang av (0 och 9) innan du markerar") end
    if road.loaded then return say("3D: rensa den hamtade strackan forst (0 och Home)") end
    if not path.edge or not finite(path.bx) or not finite(path.bz) or not now then return say("3D: ingen signal") end
    local p = {
        x = path.bx, z = path.bz, hx = path.hx, hz = path.hz,
        y = auto == "height" and level.y or path.edge,
        fall = math.max(-CROSS_MAX, math.min(CROSS_MAX, cross.on and cross.target or now)),
    }
    local a = road.points[n]
    local d = a and math.sqrt((p.x - a.x) ^ 2 + (p.z - a.z) ^ 2) or 0
    if a and d < 2 then
        road.points[n] = p                  -- samma stalle: rattar den senaste punkten
    elseif n >= ROAD_MAX then
        return say(string.format("3D: hogst %d punkter", ROAD_MAX))
    else
        n = n + 1
        road.points[n] = p
    end
    road.line = nil
    say(string.format("3D PUNKT %d  FALL %.1f %%  %d M", n, 100 * math.abs(p.fall), math.floor(d + 0.5)))
end
-- Delas av work.luau och render.luau (laggs in av gen_toml.py).
-- Lutning i en punkt av de tva intilliggande, utan att kurvan skjuter over nagon punkt.
local function knee(a, b)
    if a * b <= 0 then return 0 end
    local lim = 3 * math.min(math.abs(a), math.abs(b))
    return math.max(-lim, math.min(lim, (a + b) / 2))
end
local function buildLine(P)
    local n, L = #P, {}
    local len, dir, grade, t, g = {}, {}, {}, {}, {}
    for i = 1, n - 1 do
        local dx, dz = P[i + 1].x - P[i].x, P[i + 1].z - P[i].z
        len[i] = math.sqrt(dx * dx + dz * dz)
        dir[i] = { dx / len[i], dz / len[i] }
        grade[i] = (P[i + 1].y - P[i].y) / len[i]
    end
    for i = 1, n do
        local a, b = dir[i - 1] or dir[i], dir[i] or dir[i - 1]
        -- Kort strackas riktning vager tyngst, som i en cirkelbage genom punkterna.
        local wa, wb = len[i] or 1, len[i - 1] or 1
        local x, z = a[1] * wa + b[1] * wb, a[2] * wa + b[2] * wb
        local m = math.sqrt(x * x + z * z)
        if m < 0.1 * (wa + wb) then x, z, m = b[1], b[2], 1 end
        t[i] = { x / m, z / m }
        g[i] = i == 1 and grade[1] or i == n and grade[n - 1] or knee(grade[i - 1], grade[i])
        -- Markerad fran hyveln: fallet galler korriktningen. Planerad: fran punkt 1 och framat.
        P[i].along = (P[i].hx and P[i].hx * t[i][1] + P[i].hz * t[i][2] < 0 and -1 or 1) * P[i].fall
    end
    for i = 1, n - 1 do
        local a, b, d = P[i], P[i + 1], len[i]
        local parts = math.max(1, math.min(120, math.ceil(d)))
        for k = i == 1 and 0 or 1, parts do
            local s = k / parts
            local h1, h2 = (1 + 2 * s) * (1 - s) ^ 2, s * (1 - s) ^ 2
            local h3, h4 = s * s * (3 - 2 * s), s * s * (s - 1)
            L[#L + 1] = {
                x = h1 * a.x + h2 * d * t[i][1] + h3 * b.x + h4 * d * t[i + 1][1],
                z = h1 * a.z + h2 * d * t[i][2] + h3 * b.z + h4 * d * t[i + 1][2],
                y = h1 * a.y + h2 * d * g[i] + h3 * b.y + h4 * d * g[i + 1],
                fall = a.along + (b.along - a.along) * s,
                wide = a.wide and b.wide and a.wide + (b.wide - a.wide) * s, speed = a.speed,
            }
        end
    end
    return L
end
-- En planerad stracka som text: x,z,markhojd,hojd cm,fall promille,bredd dm,fart km/h
local function decodeRoute(text)
    local P = {}
    for row in string.gmatch(type(text) == "string" and text or "", "[^;]+") do
        local v = {}
        for w in string.gmatch(row, "[^,]+") do v[#v + 1] = tonumber(w) end
        if #v == 7 then
            P[#P + 1] = { x = v[1], z = v[2], ground = v[3], lift = v[4], fall = v[5] / 1000, wide = v[6] / 10, speed = v[7], y = v[3] + v[4] / 100 }
        end
    end
    return P
end
-- Hojd och tvarfall i bladets lage, eller nil och varfor.
local function onRoad()
    local L, x, z = road.line, path.bx, path.bz
    local best, at = math.huge, nil
    local from, to = 1, #L
    if road.at then from, to = math.max(1, road.at - 12), math.min(#L, road.at + 12) end
    for i = from, to do
        local d = (L[i].x - x) ^ 2 + (L[i].z - z) ^ 2
        if d < best then best, at = d, i end
    end
    local hit, near
    for i = math.max(1, at - 1), math.min(#L - 1, at) do
        local a, b = L[i], L[i + 1]
        local dx, dz = b.x - a.x, b.z - a.z
        local m = math.sqrt(dx * dx + dz * dz)
        if m > 1e-6 then
            dx, dz = dx / m, dz / m
            local s = ((x - a.x) * dx + (z - a.z) * dz) / m
            local out = (s < 0 and i == 1 and -s or s > 1 and i == #L - 1 and s - 1 or 0) * m
            s = math.max(0, math.min(1, s))
            local ex, ez = x - a.x - s * m * dx, z - a.z - s * m * dz
            local d = ex * ex + ez * ez
            if not near or d < near then
                near = d
                local side = (x - a.x) * dz - (z - a.z) * dx            -- plus = till vanster om linjen
                hit = { a = a, b = b, s = s, out = out, side = side, along = path.hx * dx + path.hz * dz }
            end
        end
    end
    if not hit or hit.out > 0.5 then return nil, "utanfor linjens ande" end
    road.speed = hit.a.speed
    if math.abs(hit.side) > (hit.a.wide and hit.a.wide / 2 + 0.5 or ROAD_SIDE) then return nil, "for langt i sidled" end
    if math.abs(hit.along) < 0.5 then return nil, "kor langs linjen" end
    local fall = hit.a.fall + (hit.b.fall - hit.a.fall) * hit.s
    local y = hit.a.y + (hit.b.y - hit.a.y) * hit.s + fall * hit.side
    return y, hit.along < 0 and -fall or fall, at
end
local function roadOff(text)
    say(text)
    if auto == "road" then auto = nil end
    road.on, road.error, road.fall, road.at, road.why = nil, nil, nil, nil, nil
    if cross.mine then cross.on, cross.mine = nil, nil end
end
local function chooseRoad()
    if not extra then return end
    local mark, go, wipe = machine.pressed("gss_auto"), machine.pressed("slope_auto"), machine.pressed("frame_centre")
    if not (mark or go or wipe) then return end
    machine.release("extra")
    if mark then
        markRoad()
    elseif wipe then
        if road.on then roadOff("3D AV") end
        road.points, road.line, road.loaded = {}, nil, nil
        say("3D: linjen rensad")
    elseif auto == "road" then
        auto = nil
    elseif #road.points < 2 then
        say("3D: markera minst 2 punkter (0 och L)")
    else
        auto = "road"
    end
end
-- Hamtar strackan som skickats fran surfplattan (plan.luau, kraver Mod Loader).
local function fetchRoad(dt)
    road.look = (road.look or 0) - dt
    if road.look > 0 or not store then return end
    road.look = 0.5
    local n = store.get("fg2428_plan", "sent")
    if n == nil or n == road.sent then return end
    if road.on then
        if road.told ~= n then say("3D: ny stracka hamtas nar 3D ar av") end
        road.told = n
        return
    end
    road.sent = n
    local P = decodeRoute(store.get("fg2428_plan", "road"))
    if #P < 2 then return end
    road.points, road.line, road.loaded = P, nil, true
    say(string.format("3D: STRACKA %d HAMTAD, %d PUNKTER", store.get("fg2428_plan", "roadname") or 1, #P))
end
local function followRoad(dt)
    if auto ~= "road" then
        if road.on then roadOff("3D AV") end
        return
    end
    if not road.on then
        if machine.lever("blade_float") > 0.5 then machine.release("blade_float") end
        road.on, road.moved, road.tilt, road.held, road.last, road.age = true, 0, 0, 0, 0, 0
        road.line = road.line or buildLine(road.points)
        blocked.blade_height = lever("blade_height") ~= 0 or nil
        say(string.format("3D PA  %d PUNKTER", #road.points))
    elseif machine.lever("blade_float") > 0.5 then
        return roadOff("3D AV: flytlage")
    end
    if not path.edge or not finite(path.bx) or not finite(path.bz) then return roadOff("3D AV: ingen signal") end
    local by = not extra and not blocked.blade_height and lever("blade_height") or 0
    local y, fall, at = onRoad()
    local why = y == nil and fall or nil
    if y then
        y = y + road.moved * HEIGHT_STEP
        local e = y - path.edge
        if math.abs(e) > (road.error and ROAD_LOST or ROAD_NEAR) then
            why = string.format("%s bladet %d CM", e > 0 and "hoj" or "sank", math.floor(100 * math.abs(e) + 0.5))
        end
        road.at = at
        road.error = not why and e or nil
    else
        road.error, road.at = nil, nil
    end
    if why then
        -- Vantar: bladet kors for hand och 3D tar vid nar det ar pa linjen.
        local kind = why:match("^%a+")
        if kind ~= road.why then say("3D VANTAR: " .. why) end
        road.why, road.fall, road.held = kind, nil, 0
        if cross.mine then cross.on, cross.mine = nil, nil end
        return
    end
    if road.why then
        say("3D FOLJER LINJEN")
        if by ~= 0 then blocked.blade_height, by = true, 0 end      -- slapp reglaget forst
    end
    road.why = nil
    road.held = by ~= 0 and road.held + dt or 0
    if road.held > 0.5 then return roadOff("3D AV: handkorning") end
    local dir = tap(road, by, dt)
    if dir ~= 0 then
        road.moved = road.moved + dir
        say(string.format("3D HOJD %+d CM", road.moved))
    end
    road.fall = fall
    -- Planerad fart: pamin nar den overskrids tydligt.
    local v = machine.forward_speed()
    road.fast = road.speed and finite(v) and v * 3.6 > road.speed + 1 and (road.fast or 0) + dt or math.min(0, (road.fast or 0) + dt)
    if road.fast > 1 then
        road.fast = -10
        say(string.format("3D FART: planerat %d KM/H", road.speed))
    end
    if not cross.on then cross.on, cross.mine = true, true end
end

-- Home och End: kor en led till noll. Nytt tryck eller handpaverkan avbryter.
local homing = {
    bend = { band = 0.003, by = { "frame_bend" } },
    mid_swivel = { band = 0.003, by = { "blade_angle" } },
    mid_slide = { band = 0.0002, by = { "sideshift" } },
}
local function start(id)
    local a = homing[id]
    a.live, a.age, a.last = not a.live, 0, nil
end
local function home(id, dt)
    local a = homing[id]
    if not a.live then return false end
    local ram = machine.ram(id)
    local x, rate = ram:stroke(), ram:rate()
    a.age = a.age + dt
    local manual = lever(a.by[1]) ~= 0 and not (id == "mid_swivel" and extra)
    if manual or not finite(x) or not finite(rate) or rate <= 0 or a.age > 8
        or math.abs(x) <= a.band or (a.last and x * a.last < 0) then
        a.live = false
        if not manual then ram:ask(0, 1) end
        return false
    end
    a.last = x
    ram:ask(math.max(-1, math.min(1, -x / (rate * math.max(dt, 0.10)))), 1)
    return true
end

-- Spridarautomatik (pa fran start, tangent L). Nar mittbladet skar och maskinen rullar
-- framat gar spridaren ner i flytlage, vinklas at motsatt hall och laggs over strangen
-- som mittbladet lamnat. Den foljer det blad som passerade samma stalle, inte det
-- nuvarande, och lyfts forst nar den kommit fram till dar mittbladet slutade.
local G = {
    ring = 3.85, lip = 0.10, half = 1.829, pin = 2.5, swivel = -2.52, edge = -3.72,
    ratio = 0.59, turn = 26, slide = 0.33, over = 0.18, up = 18, gap = 7.7,
}
local gss = { auto = true, road = 0, left = 0, trimX = 0, trimA = 0, side = -1, first = 1, last = 0, log = {} }
local function clamp(v, lim) return math.max(-lim, math.min(lim, v)) end
local function gssClear()
    gss.first, gss.last, gss.left, gss.log = 1, 0, 0, {}
    gss.down = false
end
local function toward(id, rate, actual, target, band)
    local e = target - actual
    machine.ram(id):ask(math.abs(e) <= band and 0 or clamp(e / (rate * 0.16), 1), 1)
end
-- Mittbladets ena ande: lage i sidled och hojd over hjulens plan.
local function bladeEnd(j, sign)
    local s, b, h = math.rad(j.swing), math.rad(j.crossfall), math.rad(j.height)
    local a = math.rad(j.turntable) - s
    local u = j.traverse + sign * G.half
    local x = math.cos(a) * u + math.sin(a) * G.lip + math.sin(s) * (6 - G.ring)
    local z = G.ring - 6 - math.sin(a) * u + math.cos(a) * G.lip
    local y = 0.93 + math.sin(b) * x - math.cos(b) * 0.93 - 0.95
    return x, 0.95 + math.cos(h) * y - math.sin(h) * z, math.deg(a)
end
bladeLow = function()
    local j = {}
    for _, n in ipairs({ "swing", "crossfall", "height", "turntable", "traverse" }) do
        j[n] = machine.joint(n)
        if not finite(j[n]) then return nil end
    end
    local _, a = bladeEnd(j, 1)
    local _, b = bladeEnd(j, -1)
    return math.min(a, b)
end
local function gssTarget(ref, j)
    local turn = clamp(-ref.angle * G.ratio + gss.trimA, G.turn)
    local b, a = math.rad(j.frame_pin), math.rad(turn + j.frame_pin)
    local wing = ref.side > 0 and j.wing_left or j.wing_right
    local half = 1.3725 + 0.61 * math.cos(math.rad(68 - wing))
    local base = math.sin(b) * (G.swivel - G.pin) + math.sin(a) * (G.edge - G.swivel)
    local w = math.min(1, math.abs(ref.angle) / 10)      -- rakt blad: mitt over mitt
    local outer = (ref.x + ref.side * G.over - base) / math.cos(a) - ref.side * half
    local mid = (ref.middle - base) / math.cos(a)
    return turn, clamp(outer * w + mid * (1 - w) + gss.trimX, G.slide)
end
local function gssOff(text)
    gss.auto = false
    gssClear()
    say(text)
end
local JOINTS = { "swing", "crossfall", "height", "turntable", "traverse", "frame_pin", "wing_left", "wing_right", "rear_lift", "rear_turn", "rear_slide" }
local function rearFollow(dt)
    if machine.pressed("gss_auto") and not road.key then
        if gss.auto then
            gssOff("GSS HAND")
        else
            gss.auto, gss.trimA, gss.trimX = true, 0, 0
            if machine.lever("gss_float") > 0.5 then machine.release("gss_float") end
            say("GSS AUTO: foljer mittbladet")
        end
    end
    if not gss.auto then return false end
    if math.abs(lever("gss_height")) > 0.08 or machine.lever("gss_float") > 0.5 then
        gssOff("GSS HAND, tryck L for auto")
        return false
    end
    local v, j = machine.forward_speed(), {}
    for _, n in ipairs(JOINTS) do
        j[n] = machine.joint(n)
        if not finite(j[n]) then
            gssOff("GSS HAND: ingen signal")
            return false
        end
    end
    if not finite(v) then return false end
    -- Reglagen finjusterar i auto i stallet for att kora cylindern direkt.
    gss.trimX = clamp(gss.trimX + lever("gss_shift") * 0.08 * dt, G.slide)
    gss.trimA = clamp(gss.trimA + lever("gss_angle") * 4 * dt, 10)
    if v < -0.15 then gssClear() end

    local xl, yl, angle = bladeEnd(j, 1)
    local xr, yr = bladeEnd(j, -1)
    if angle > 2 then gss.side = 1 elseif angle < -2 then gss.side = -1 end
    local low, held = math.min(yl, yr), busy.mid_raise or holding or machine.lever("blade_float") > 0.5
    if low < (held and 0.12 or 0.07) then
        gss.cut = true
    elseif low > (held and 0.22 or 0.14) then
        gss.cut = false
    end
    local ds = v > 0.05 and v * dt or 0
    gss.road = gss.road + ds
    if gss.cut and ds > 0 then
        gss.left = G.gap
        local prev = gss.log[gss.last]
        if not prev or gss.road - prev.road >= 0.1 then
            gss.last = gss.last + 1
            gss.log[gss.last] = { road = gss.road, angle = angle, side = gss.side, x = gss.side > 0 and xl or xr, middle = (xl + xr) / 2 }
        end
    else
        gss.left = gss.left - ds
    end
    if gss.left <= 0 or gss.last < gss.first then
        if gss.last >= gss.first then gssClear() end
        toward("gss_raise", 6.6, j.rear_lift, G.up, 0.12)
        machine.ram("gss_swing"):ask(0, 1)
        machine.ram("gss_travel"):ask(0, 1)
        return true
    end
    -- Lite forvarning, sa att cylindrarna hinner fram i tid.
    local at = gss.road + math.min(0.5, v * 0.25) - G.gap
    while gss.first < gss.last and gss.log[gss.first + 1].road <= at do
        gss.log[gss.first] = nil
        gss.first = gss.first + 1
    end
    local turn, slide = gssTarget(gss.log[gss.first], j)
    toward("gss_swing", 8, j.rear_turn, turn, 0.12)
    toward("gss_travel", 0.17, j.rear_slide, slide, 0.003)
    if j.rear_lift <= 2 then gss.down = true end
    if gss.down then
        machine.ram("gss_raise"):float()
    else
        toward("gss_raise", 6.6, j.rear_lift, 0, 0.1)
    end
    return true
end

-- Forardisplayen. Skripten delar inga variabler, sa vardena skickas som vinklar
-- pa sma dolda leder som render.luau laser av. Avrundas har, en gang.
local function send(name, target)
    local value = machine.joint("show_" .. name)
    if not finite(value) then return end
    local e = math.max(-99, math.min(99, target)) - value
    machine.ram("send_" .. name):ask(math.abs(e) < 0.05 and 0 or math.max(-1, math.min(1, e / 4)), 1)
end
local function round(v) return math.floor(v + 0.5) end
-- Kraft som en grad per steg: 0,0-9,9 kN i tiondelar, sedan 10-99 i hela.
local function scale(f)
    f = neat(math.min(99, f))
    return (f < 10 and round(f * 10) or 90 + f) - 95
end
local function display(live)
    local h, s = 0, 0
    if live and auto == "road" then
        h = road.error and 3 or 4                       -- 3: 3D, 4: 3D vantar pa linjen
    elseif live and level.error then
        h = level.pins and 2 or 1
    end
    local p = live and (load.wait and 2 or load.target and (not load.moving and 2 or load.deep and 3 or load.loose and 4 or 1)) or 0        -- 2: vantar, 3: djupgrans, 4: haller djup
    if live and cross.target then
        s = cross.frame and 2 or 1
    elseif live and h == 2 and machine.grade("survey"):locked() then
        s = 3
    end
    local float = live and machine.lever("blade_float") > 0.5 and 1 or 0
    send("mode", 1.2 * (h + 5 * s + 20 * float + 40 * (live and extra and 1 or 0)))
    send("gss", (gss.auto and (gss.down and 8 or 4) or 0) + 12 * p)
    send("aim", scale(p > 0 and load.target or 0))
    send("bite", scale(live and load.shown or 0))
    send("moved", h == 1 and 2 * level.moved or h == 3 and 2 * road.moved or 0)
    send("dev", h > 0 and h < 4 and level.error and 0.8 * round(-1000 * level.error) or 0)
    send("want", (s == 1 or s == 2) and round(1000 * cross.target) or 0)
    send("now", cross.now and round(1000 * cross.now) or 0)
end

-- Betyg var femtonde meter och nar en automatik stangs av: hur stor del av tiden lag
-- vardet nara malet? De forsta tva sekunderna efter start eller nytt mal raknas inte.
local scores = { load = {}, height = {}, cross = {} }
local SCORE_EVERY, SCORE_LENGTH = 15, 5                 -- m mellan raderna, m som kravs for ett betyg
local function clean(s, key, age)
    s.key, s.age, s.time, s.good, s.sum, s.wrong, s.length, s.run = key, age, 0, 0, 0, 0, 0, 0
end
local function settle(s, last)
    if s.length >= SCORE_LENGTH then
        s.result = { share = 100 * s.good / s.time, mean = s.sum / s.time, wrong = s.wrong / s.time, key = s.key }
    elseif not last or not s.told then
        s.result = { short = true, last = last, length = s.run }
    end
    s.told = not last
end
local function rate(name, key, value, err, tol, dt)
    local s = scores[name]
    if key ~= s.key then
        if key == nil then settle(s, true) end
        clean(s, key, 0)
    end
    local v = machine.forward_speed()
    if key == nil or not finite(v) or v < 0.15 then return end
    s.age = s.age + dt
    if s.age < 2 then return end
    s.run = s.run + v * dt
    if finite(value) and finite(err) then
        s.time, s.length = s.time + dt, s.length + v * dt
        s.sum, s.wrong = s.sum + value * dt, s.wrong + math.abs(err) * dt
        if math.abs(err) <= tol then s.good = s.good + dt end
    end
    if s.run >= SCORE_EVERY then
        settle(s, false)
        clean(s, key, 2)
    end
end
local function report(name, label, text)
    local r = scores[name].result
    if not r then return end
    scores[name].result = nil
    if r.short then
        say(r.last and string.format("BETYG %s: FOR KORT, %d M", label, round(r.length))
            or name == "load" and "BETYG TRYCK: LOST GRUS, HALLER DJUP" or "BETYG " .. label .. ": INGEN SIGNAL")
        return
    end
    local grade = r.share >= 75 and "BRA" or r.share >= 50 and "GODKANT" or "OJAMNT"
    say(string.format("BETYG %s: %s %d %%  %s", label, grade, round(r.share), text(r)))
end
local function judge(dt)
    local t = load.target
    rate("load", t, load.shown, t and not load.loose and load.shown and load.shown - t or nil, t and 0.4 * t, dt)
    local own = auto == "height" and level.y and level.error
    local key = own and level.moved
    if auto == "road" and road.error then own, key = road.error, "3D" .. road.moved end
    rate("height", own and key or nil, 0, own and 1000 * own, 15, dt)
    local c = cross.on and cross.target or nil
    rate("cross", c and cross.road and "3D" .. road.tilt or c, 0, c and cross.now and 100 * (cross.now - c), 0.5, dt)
    report("load", "TRYCK", function(r) return string.format("MEDEL %.1f MAL %.1f", r.mean, r.key) end)
    report("height", "HOJD", function(r) return string.format("FEL %d MM", round(r.wrong)) end)
    report("cross", "FALL", function(r) return string.format("FEL %.1f", r.wrong) end)
end
-- Surfplattan: planera en stracka till fots och skicka den till hyveln. Kraver Mod Loader med
-- "extended luau" och tillagget fg2428_plan (tangenterna). Utan dem hander ingenting har.
-- Allt sparas i store, som delas av spelets skript och ligger kvar mellan starterna. Darfor kan
-- surfplattan koras bade fran step och render: den som ar igang tar hand om den.
local plan
do
    local ID = "fg2428_plan"
    local FIELDS = {
        { "lift", "HOJD", 1, -150, 150 }, { "fall", "FALL", 0.005, -0.08, 0.08 },
        { "wide", "BREDD", 0.5, 3, 16 }, { "speed", "FART", 1, 1, 20 }, { "route", "STRACKA", 1, 1, 9 },
    }
    local me = tostring({})
    local clock = os and os.clock
    local cache, info, hold = {}, {}, {}
    local note, noteUntil

    local function get(k, d)
        local v = store.get(ID, k)
        if v == nil then return d end
        return v
    end
    local function key(name) return loader.key_pressed(ID, name) end
    local function now() return clock and clock() or 0 end
    local function whole(v) return math.floor(v + 0.5) end
    local function tell(text) note, noteUntil = text, now() + 4 end
    local function points(r)
        local text = get("r" .. r, "")
        if cache.text ~= text or cache.route ~= r then
            cache.text, cache.route, cache.P, cache.at = text, r, decodeRoute(text), now()
            info = {}
        end
        return cache.P
    end
    local function encode(P)
        local out = {}
        for i, p in ipairs(P) do
            out[i] = string.format("%.2f,%.2f,%.3f,%d,%d,%d,%d", p.x, p.z, p.ground, whole(p.lift), whole(p.fall * 1000), whole(p.wide * 10), whole(p.speed))
        end
        return table.concat(out, ";")
    end
    local function save(r, P) store.set(ID, "r" .. r, #P > 0 and encode(P) or nil) end
    -- Markens hojd, medel over en halvmeter sa att en enda sten inte styr.
    local function groundAt(x, z)
        local sum = 0
        for _, d in ipairs({ { 0, 0 }, { 0.4, 0 }, { -0.4, 0 }, { 0, 0.4 }, { 0, -0.4 } }) do
            local h = terrain and terrain.height(x + d[1], z + d[2])
            if type(h) ~= "number" or h ~= h then return nil end
            sum = sum + h
        end
        return sum / 5
    end
    -- Storsta skarning och fyllning, och ungefarlig volym, over hela bredden.
    local function measure(P)
        local L = buildLine(P)
        local skip = math.max(1, math.ceil(#L / 300))
        local cut, fill, off, on, len = 0, 0, 0, 0, 0
        for i = 1, #L - 1 do
            local a, b = L[i], L[i + 1]
            local dx, dz = b.x - a.x, b.z - a.z
            local d = math.sqrt(dx * dx + dz * dz)
            len = len + d
            if (i - 1) % skip == 0 and d > 1e-6 then
                for k = -2, 2 do
                    local side = k * a.wide / 5
                    local h = terrain and terrain.height(a.x + side * dz / d, a.z - side * dx / d)
                    if type(h) == "number" and h == h then
                        local e = h - a.y - a.fall * side
                        cut, fill = math.max(cut, e), math.max(fill, -e)
                        local area = d * skip * a.wide / 5
                        if e > 0 then off = off + e * area else on = on - e * area end
                    end
                end
            end
        end
        return { len = len, cut = cut, fill = fill, off = off, on = on }
    end
    local function side(f)
        return math.abs(f) < 0.0005 and "PLANT" or string.format("%.1f %% FALLER AT %s", 100 * math.abs(f), f > 0 and "HOGER" or "VANSTER")
    end
    local function value(p, name)
        if name == "lift" then return string.format("%+d CM MOT MARKEN", whole(p.lift)) end
        if name == "fall" then return side(p.fall) end
        if name == "wide" then return string.format("%.1f M", p.wide) end
        return string.format("%d KM/H", whole(p.speed))
    end
    local function mark(r, P, sel)
        local at = loader.player_pos()
        local h = at and groundAt(at.x, at.z)
        if not h then return tell("Ingen mark att mata har") end
        local old = P[sel]
        if old and (at.x - old.x) ^ 2 + (at.z - old.z) ^ 2 < 2.25 then
            old.x, old.z, old.ground = at.x, at.z, h
            tell(string.format("Punkt %d mattes in pa nytt", sel))
        elseif #P >= 80 then
            return tell("Hogst 80 punkter per stracka")
        else
            sel = sel + 1
            table.insert(P, sel, { x = at.x, z = at.z, ground = h, lift = old and old.lift or 0, fall = old and old.fall or 0, wide = old and old.wide or 7, speed = old and old.speed or 5 })
            tell(string.format("Punkt %d satt", sel))
        end
        save(r, P)
        store.set(ID, "sel", sel)
    end
    local function change(r, P, sel, f, dir)
        if f[1] == "route" then
            r = (r - 1 + dir) % 9 + 1
            store.set(ID, "route", r)
            store.set(ID, "sel", #points(r))
            return
        end
        local p = P[sel]
        if not p then return end
        p[f[1]] = math.max(f[4], math.min(f[5], whole(p[f[1]] / f[3] + dir) * f[3]))
        save(r, P)
    end
    -- Ett steg per tryck, sedan upprepning nar tangenten halls.
    local function steps(name, t)
        if key(name) then
            hold[name] = t + 0.45
            return true
        end
        if not clock or not loader.key_held(ID, name) then hold[name] = nil end
        if hold[name] and t >= hold[name] then
            hold[name] = t + 0.08
            return true
        end
        return false
    end
    local function draw(r, P, sel, field, t)
        local function line(n, text) loader.show("fg2428_plan_" .. n, text, 0.6) end
        if #P >= 2 and not info.len and (not clock or t - (cache.at or 0) > 0.4) then info = measure(P) end
        line(1, string.format("SURFPLATTA  STRACKA %d  %d PUNKTER%s", r, #P, info.len and string.format("  %d M", whole(info.len)) or ""))
        local p, q = P[sel], P[sel + 1]
        if p then
            local text = string.format("PUNKT %d", sel)
            if q then
                local d = math.sqrt((q.x - p.x) ^ 2 + (q.z - p.z) ^ 2)
                text = string.format("%s  %d M TILL NASTA, LUTNING %+.1f %%", text, whole(d), 100 * (q.ground + q.lift / 100 - p.ground - p.lift / 100) / math.max(d, 0.1))
            end
            line(2, text)
        else
            line(2, "Ga till vagens borjan och satt forsta punkten (Num 5)")
        end
        for i, f in ipairs(FIELDS) do
            local text = f[1] == "route" and tostring(r) or p and value(p, f[1]) or "-"
            line(2 + i, (i == field and "> " or "   ") .. f[2] .. "  " .. text)
        end
        line(8, info.len and string.format("SKAR HOGST %d CM (%.0f M3), FYLL HOGST %d CM (%.0f M3)", whole(100 * info.cut), info.off, whole(100 * info.fill), info.on) or "")
        line(9, "Num 5 punkt, 4/6 valj, 7/9 falt, 8/2 andra, / till alla, komma ta bort, * till hyveln")
        line(10, note and t < noteUntil and note or "")
        if not loader.marker then return end
        local first = math.max(1, math.min(sel - 15, #P - 30))
        for i = first, math.min(#P, first + 30) do
            local a = P[i]
            loader.marker("fg2428_plan_" .. i, a.x, a.ground + a.lift / 100, a.z, string.format("%s%d  %+d cm", i == sel and "* " or "", i, whole(a.lift)), 0.6)
        end
    end

    plan = function()
        if not (loader and store and loader.key_pressed and loader.show and loader.player_pos) then return end
        if key("surfplatta") then store.set(ID, "open", not get("open", false)) end
        if not get("open", false) then return end
        local t = now()
        if clock then
            local who, when = get("who"), get("when", 0)
            if who ~= me and t >= when and t - when < 0.4 then return end      -- ett annat skript skoter den
            if who ~= me or t - when > 0.15 or t < when then
                store.set(ID, "who", me)
                store.set(ID, "when", t)
            end
        end
        local r, field = get("route", 1), get("field", 1)
        local P = points(r)
        local sel = math.max(math.min(1, #P), math.min(#P, get("sel", #P)))
        local f = FIELDS[field] or FIELDS[1]
        if key("markera") then mark(r, P, sel) end
        if key("forra") then store.set(ID, "sel", math.max(1, sel - 1)) end
        if key("nasta") then store.set(ID, "sel", math.min(#P, sel + 1)) end
        if key("falt fram") then store.set(ID, "field", field % #FIELDS + 1) end
        if key("falt bak") then store.set(ID, "field", (field - 2) % #FIELDS + 1) end
        if steps("upp", t) then change(r, P, sel, f, 1) end
        if steps("ner", t) then change(r, P, sel, f, -1) end
        if key("till alla") and P[sel] and f[1] ~= "route" then
            for _, p in ipairs(P) do p[f[1]] = P[sel][f[1]] end
            save(r, P)
            tell(f[2] .. " lika i alla punkter")
        end
        if key("ta bort") and P[sel] then
            table.remove(P, sel)
            save(r, P)
            store.set(ID, "sel", math.max(0, sel - 1))
            tell(string.format("Punkt %d borttagen", sel))
        end
        if key("ladda") then
            if #P < 2 then
                tell("Minst 2 punkter kravs")
            else
                store.set(ID, "road", encode(P))
                store.set(ID, "roadname", r)
                store.set(ID, "sent", get("sent", 0) + 1)
                tell(string.format("Stracka %d skickad. Satt dig i hyveln och tryck 0 och 9", r))
            end
        end
        r, field = get("route", 1), get("field", 1)
        P = points(r)
        draw(r, P, math.max(math.min(1, #P), math.min(#P, get("sel", #P))), field, t)
    end
end
function step(dt)
    if not finite(dt) or dt <= 0 then return end
    talk(dt)
    plan()
    if not machine.running() or not machine.occupied() then
        for _, a in pairs(homing) do a.live = false end
        busy.mid_swivel = false
        holding = false
        busy.bank_drive, busy.mid_raise = false, false
        auto = nil
        load.target, load.force, load.shown, load.wait, load.time = nil, nil, nil, nil, nil
        level.y, level.error, path.x = nil, nil, nil
        cross.on, cross.mine, cross.target, load.paired = nil, nil, nil, nil
        road.on, road.error, road.fall, road.at, road.why, cross.road = nil, nil, nil, nil, nil, nil
        gssClear()
        for _, id in ipairs({ "gss_raise", "gss_swing", "gss_travel" }) do machine.ram(id):ask(0, 1) end
        forget(lift)
        forget(tilt)
        for _, row in ipairs(shared) do
            drive(row[2], 0)
            drive(row[3], 0)
        end
        display(false)
        judge(dt)
        return
    end
    travel()
    fetchRoad(dt)
    road.key = extra                                    -- L, 9 och Home hor till 3D i extralaget
    chooseLift()
    chooseRoad()
    chooseCross()
    layer()
    followRoad(dt)
    if machine.pressed("frame_centre") and not road.key then start("bend") end
    if machine.pressed("blade_home") then
        start("mid_swivel")
        homing.mid_slide.live = not homing.mid_swivel.live
        start("mid_slide")
    end
    home("bend", dt)
    home("mid_slide", dt)
    busy.mid_swivel = home("mid_swivel", dt)
    busy.bank_drive = cross.on == true
    busy.mid_raise = auto ~= nil
    for _, row in ipairs(shared) do
        local u = lever(row[1])
        if blocked[row[1]] then
            if u == 0 then blocked[row[1]] = nil end
            u = 0
        end
        local on, off = extra and row[3] or row[2], extra and row[2] or row[3]
        drive(off, 0)
        drive(on, u)
        if row[1] == "blade_height" and floating("blade_float", (extra or busy.mid_raise) and 0 or u) then
            machine.ram("mid_raise"):float()
        end
    end
    crossHold(dt)
    -- I extralaget kor lyftreglaget skarvinkeln, da haller automatiken kvar hojden.
    gradeHold(not extra and not blocked.blade_height and math.abs(lever("blade_height")) > 0.08, dt)
    if not rearFollow(dt) then
        local u = lever("gss_height")
        if floating("gss_float", u) then
            machine.ram("gss_raise"):float()
        else
            machine.ram("gss_raise"):ask(u, 1)
        end
        machine.ram("gss_swing"):ask(lever("gss_angle"), 1)
        machine.ram("gss_travel"):ask(lever("gss_shift"), 1)
    end
    display(true)
    judge(dt)
end
