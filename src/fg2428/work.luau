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
        say(extra and "EXTRA: skarvinkel, sidosving, frontblad vrid/lutning, GSS-vingar" or "NORMAL: lyft, tvarfall, ring, frontblad lyft, GSS bombering")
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
local HEIGHT_STEP = 0.01
local GRADE_FLAT = 0.01                     -- mindre nick an sa raknas som plan vag tills framhjulens spar ar langt nog
local EDGE_AHEAD = 3.95                      -- m: eggen framfor nollpunkten
local WHEEL, TRACK = 6, 21                  -- framaxeln 6 m framfor nollpunkten, 21 matpunkter med 0,5 m emellan
local AWAY = 0.35                           -- m: sa langt far marken lamna referensen
local auto                                  -- "height", "load" eller av
local level = { age = 0, last = 0 }
local path = {}

-- position() ger maskinens nollpunkt sa som den foljer med kroppen. For bladet ligger den 4 m bakom eggen, men for
-- markgivarna ligger den i eggens ander (se SENSE i spec.py). Mitt emellan dem ar mitten av eggen.
local function place()
    local edge = (machine.body("sense_l"):position().y + machine.body("sense_r"):position().y) / 2
    local front = machine.body("front")
    local p, f = front:position(), front:forward()
    local n = math.sqrt(f.x * f.x + f.z * f.z)
    return edge, p.x, p.y, p.z, f.x / n, f.z / n, f.y / n
end
-- Medellutning over de senaste cirka 8 m, sa att en grop vid start inte blir referens.
local function travel()
    local ok, e, x, y, z, hx, hz, g
    if pcall then ok, e, x, y, z, hx, hz, g = pcall(place) end
    if not ok or not (finite(e) and finite(x) and finite(y) and finite(z) and finite(hx) and finite(hz) and finite(g)) then
        path.edge, path.x = nil, nil
        return
    end
    path.step = path.x and (x - path.x) * hx + (z - path.z) * hz or 0
    if math.abs(path.step) > 2 then path.x, path.step = nil, 0 end   -- flyttad maskin
    path.fresh = not path.x                      -- ny eller flyttad maskin
    if path.fresh then path.grade = g end
    path.grade = path.grade + (g - path.grade) * math.min(1, math.abs(path.step) / 8)
    path.edge, path.x, path.y, path.z, path.pitch = e, x, y, z, g
    path.hx, path.hz = hx, hz
end

-- Vagens lutning ur framhjulens spar de senaste 4 till 10 m. Nicket duger inte: nar bladet skar 3 cm gar bakhjulen i
-- sparet och framhjulen pa orord yta, sa plan vag sag ut att stiga 0,5 % och bladet lyftes (foraren, beta 13).
local track = { s = 0 }
local function fitTrack()
    local n, s, y, ss, sy = #track, 0, 0, 0, 0
    if n < 9 then return nil end
    for _, p in ipairs(track) do s, y = s + p.s / n, y + p.y / n end
    track.mid = s
    for _, p in ipairs(track) do ss, sy = ss + (p.s - s) ^ 2, sy + (p.s - s) * (p.y - y) end
    return sy / ss
end
local function trackFront()
    local last = track[#track]
    if not path.edge or path.fresh or last and track.s + path.step < last.s - 1 then      -- ingen signal, flyttad eller backning
        track = { s = 0 }
        return
    end
    track.s = track.s + path.step
    if last and track.s - last.s < 0.5 then return end
    track[#track + 1] = { s = track.s, y = path.y + path.pitch * WHEEL }
    if #track > TRACK then table.remove(track, 1) end
    -- Medellutningen galler sparets mitt, som ligger upp till 3 m bakom eggen. I beta 20 grovde bladet darfor 9 cm uppfor
    -- backen och hangde i luften efter kronet (foraren, banan gupp). Hojden far med det vagen har andrat sig dar emellan.
    local old = track.fit
    track.fit = fitTrack()
    if old then track.lead = (track.lead or 0) + (track.fit - old) * math.max(0, track.s - WHEEL + EDGE_AHEAD - track.mid) end
end
local function roadGrade()
    return track.fit or math.abs(path.grade) < GRADE_FLAT and 0 or path.grade
end
local function levelOff(text)
    if level.y then say(text) end
    level.y, level.deep = nil, nil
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
local LOAD_HOLLOW = -0.20                               -- m under hjulens plan: ga aldrig djupare
local bladeLow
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
        level.grade, track.lead = roadGrade(), 0
        level.gap = path.edge - path.y
        blocked.blade_height = lever("blade_height") ~= 0 or nil
        say(string.format("HOJDAUTO PA  LUTNING FRAMAT %+.1f %%", math.abs(level.grade) < 0.0005 and 0 or level.grade * 100))
    elseif machine.lever("blade_float") > 0.5 then
        levelOff("HOJDAUTO AV: flytlage")
        return nil
    end
    -- Linjen foljer vagen framfor bladet hela tiden. Till och med beta 16 lastes lutningen vid trycket, och ett fel pa
    -- 0,5 % lyfte bladet 12 cm pa 24 m (foraren). Medelvardet over 10 m jamnar fortfarande ut gropar och vagor.
    level.grade = roadGrade()
    level.y = level.y + path.step * level.grade + (track.lead or 0)
    track.lead = 0
    if not extra and not blocked.blade_height then levelStep(lever("blade_height"), dt) end
    if math.abs(level.y - level.moved * HEIGHT_STEP - path.y - level.gap) > AWAY then
        levelOff("HOJDAUTO AV: marken lamnar referensen, tryck J igen")
        return nil
    end
    -- Vander marken uppat fortsatter linjen ner i den, och AWAY marks forst nar boggin kommer dit 4 m senare.
    -- Bladet gar darfor aldrig djupare an LOAD_HOLLOW, och efter en halv sekund dar slapper automatiken.
    local e, low = level.y - path.edge, bladeLow()
    if low and low < LOAD_HOLLOW and e < 0 then
        level.deep = (level.deep or 0) + dt
        if level.deep > 0.5 then
            levelOff("HOJDAUTO AV: linjen gar for djupt, hoj bladet")
            return nil
        end
        return 0
    end
    level.deep = nil
    return e
end

-- Konstanttryck (0 och J). Spelet ger skarkraften i newton: tyngre an malet lyfter
-- bladet, lattare sanker det. Forhallandet mellan kraft och djup varierar med marken,
-- darfor regleras pa felet i procent av malet och med lag fart i cylindern.
-- I spelet kommer kraften i stotar (topparna ar ungefar dubbla medelvardet) och ligger
-- pa 3-5 kN nar hela eggen skar. Hogre forstarkning ger bara mer pumpande.
local LOAD_GAIN, LOAD_BAND = 0.18, 0.15
local LOAD_DROP = -0.25                                 -- sankning nar bladet tappat marken
local LOAD_MIN, LOAD_MAX = 1, 99                        -- kN, under 1 slapar bara ett horn
local LOAD_DIG = 0.04                                   -- m djupare an nar malet lastes
local LOAD_BITE = 0.02                                  -- m skardjup nar referensen flyttas till ny mark
local EDGE = 0.025                                      -- bladets kollisionsyta ar 5 cm tjock kring eggens linje och tar i sa mycket tidigare
local cross = { age = 0, last = 0 }
local load = { age = 0, last = 0 }
local endGround, gssAuto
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
-- Luften under bladet: den ande som ligger narmast marken. Givarna sitter i eggens andar och ser ytan bladet nyss har
-- skurit, sa de duger till att veta om bladet hanger i luften men inte som djupreferens. Da kryper bladet nerat.
local function airGap()
    local a, b = endGround("left"), endGround("right")
    if not (a or b) then return nil end
    return math.min(a or b, b or a) - EDGE, a ~= nil and b ~= nil
end
-- Djupet raknas darfor fran hjulens plan. Har bladet hangt fritt en halv meter flyttas referensen till marken under det
-- (svackor). Det sager inget om ifall marken ar hyvlad forut. Darfor far bladet skara LOAD_BITE dar bara en gang, och
-- sedan forst nar kraften har kommit tillbaka. Annars laggs det bara mot ytan. Bada givarna maste svara.
local function readGround(v, dt)
    local low, air, both = bladeLow(), airGap()
    load.above = low and (load.above and load.above + (low - load.above) * math.min(1, dt / 0.25) or low)
    load.blind = not both and v >= 0.15 and (load.blind or 0) + dt or 0
    if load.blind > 1 and not load.told then
        load.told = true
        say("GIVARFEL: djupet raknas bara fran hjulen")
    end
    load.air = both == true and air > 0.03
    load.free = load.air and (load.free or 0) + math.abs(v) * dt or 0
    if low and load.ground and load.free > 0.5 then
        load.ground, load.moved = low - air - (load.proved and LOAD_BITE or 0), true
    elseif load.moved and not load.air then
        load.moved, load.proved = false, false
    end
end
-- Sant nar bladet inte far sankas mer.
local function tooDeep()
    local low = bladeLow()
    if not low or low < LOAD_HOLLOW then return true end
    return load.ground ~= nil and low < load.ground - LOAD_DIG
end
-- Vilka andra redskap ar nere? cut_force ser ut att rakna in alla skarande redskap pa maskinen.
-- Olika granser ner och upp, sa att ett gupp inte raknas som att redskapet lyfts.
local low_ = {}
local function toolsNow()
    local front, rear = machine.joint("front_lift"), machine.joint("rear_lift")
    low_.front = finite(front) and front < (low_.front and 6 or 3)
    local _, down = gssAuto()                            -- sjunker bakhjulen star spridaren i stor vinkel fast den ar nere
    low_.rear = down or finite(rear) and rear < (low_.rear and 8 or 5.5)
    return (low_.front and "+FRONT" or "") .. (low_.rear and "+GSS" or "")
end
-- Ger sant nar uppsattningen just har andrats, efter en halv sekund i nytt lage.
local function toolsChanged(dt)
    local now = toolsNow()
    if load.tools == nil or now == load.tools then
        load.tools, load.settle = now, 0
        return false
    end
    load.settle = load.settle + dt
    if load.settle < 0.5 then return false end
    load.tools, load.settle = now, 0
    return true
end
-- J valjer hojdautomatik, J i extralaget konstanttryck. De delar cylindrar, sa bara en ar pa.
-- Trycket haller aven tvarfallet: hanger bladet pa ett horn blir kraften nastan noll.
local function chooseCross()
    if machine.pressed("slope_auto") and not extra then cross.on, cross.mine = not cross.on, nil end
    -- Aven hojdautomatiken: annars skar bladet djupare pa ena sidan, hjulen foljde efter och felet vaxte (foraren, beta 11).
    if auto and not load.paired then
        load.paired = true
        if not cross.on then cross.on, cross.mine = true, true end
    elseif not auto then
        load.paired = nil
        if cross.mine then cross.on, cross.mine = nil, nil end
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
-- Matrad for skarkraften (prov med ett redskap nere at gangen). Visas bara med spridaren i HAND och all annan automatik av.
local probe = { time = 0, sum = 0, top = 0 }
local function probeForce(v, dt)
    if gssAuto() or auto or cross.on or v < 0.15 then
        probe.time, probe.sum, probe.top = 0, 0, 0
        return
    end
    local low, air = bladeLow(), airGap()
    local set = (low and (air or low) < 0.02 and "+MITT" or "") .. toolsNow()
    if set ~= probe.set then probe.set, probe.time, probe.sum, probe.top = set, 0, 0, 0 end
    probe.time, probe.sum, probe.top = probe.time + dt, probe.sum + (load.raw or 0) * dt, math.max(probe.top, load.raw or 0)
    if probe.time >= 5 then
        say(string.format("KRAFT %s: %.2f TOPP %.2f KN", set == "" and "INGET NERE" or string.sub(set, 2), probe.sum / probe.time, probe.top))
        probe.time, probe.sum, probe.top = 0, 0, 0
    end
end
-- Sant sa lange konstanttrycket styr lyften.
local function loadHold(dt)
    local v = machine.forward_speed()
    if not finite(v) then v = 0 end
    if auto ~= "load" then
        load.preset = nil
        if load.target then say("TRYCK AV") elseif load.wait then say("TRYCK AV: LASTES ALDRIG") end
        load.target, load.wait, load.time, load.above, load.ground, load.renew, load.tools, load.keep = nil, nil, nil, nil, nil, nil, nil, nil
        load.blind, load.told = nil, nil
        if v >= 0.1 then
            readLoad(v, dt)                             -- sa att malet kan lasas direkt
            probeForce(v, dt)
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
    readGround(v, dt)
    if toolsChanged(dt) and load.target then load.renew, load.sum = 0, 0 end
    -- Malet ar alltid en uppmatt kraft. Tills bladet skar kors lyften for hand.
    local by = not extra and not blocked.blade_height and lever("blade_height") or 0
    if load.wait then
        -- Medelkraften over 2,5 s: kraften kommer och gar aven nar bladet skar.
        if v < 0.15 or by ~= 0 or not load.time then load.time, load.sum = 0, 0 end
        load.time, load.sum = load.time + dt, load.sum + (load.raw or 0) * dt
        if load.preset and v >= 0.15 then               -- dragautomatiken: samma mal som forra draget
            load.time, load.sum, load.preset, load.keep = 3, 3 * load.preset, nil, load.saved
        end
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
        load.ground, load.proved, load.moved = load.above, true, false
        if load.keep and load.keep ~= load.tools then load.renew, load.sum = 0, 0 else load.keep = nil end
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
        load.renew, load.keep = nil, nil
        local size = load.target >= 20 and 2 or load.target >= 10 and 1 or load.target >= 5 and 0.5 or 0.2
        load.target = neat(math.max(LOAD_MIN, math.min(LOAD_MAX, load.target - dir * size)))
        say("KONSTANTTRYCK " .. kn(load.target))
    end
    load.moving = v >= 0.15
    local u = 0
    -- Haller djupet: anvands i lost grus, och medan malet mats om for att spridaren eller frontbladet gatt ner eller upp.
    local function keepDepth()
        if not (load.ground and load.above) then return 0 end
        local off = load.ground - load.above
        return math.abs(off) < 0.006 and 0 or math.max(LOAD_DROP, math.min(0.2, 8 * off))
    end
    if load.renew and load.moving and load.force then
        u = keepDepth()
        load.renew, load.sum = load.renew + dt, load.sum + (load.raw or 0) * dt
        load.loose, load.deep = false, u < 0 and tooDeep()
        if load.deep then u = 0 end
        if load.keep then                               -- dragautomatiken: samma redskap nere som nar malet sparades?
            if load.keep == load.tools or load.renew > 8 then load.renew, load.keep = nil, nil end
        elseif load.renew >= 2.5 then
            local mean = load.sum / load.renew
            load.renew = nil
            if mean >= LOAD_MIN then
                load.target = neat(math.min(LOAD_MAX, mean))
                say("NYTT MAL MED MITT" .. load.tools .. ": " .. kn(load.target))
            end
        end
    elseif load.moving and load.force then
        local e = load.force / load.target - 1
        if math.abs(e) > LOAD_BAND then u = load.shown < 0.3 * load.target and LOAD_DROP or math.min(0.35, LOAD_GAIN * e) end
        -- Lost grus ger ingen kraft: hall da djupet fran nar malet lastes i stallet for att grava.
        load.loose = load.shown < 0.3 * load.target and load.ground ~= nil and load.above ~= nil
        if load.loose then u = keepDepth() end
        -- Den snabba signalen: den utjamnade drojer sig kvar fran fore kanten.
        if not load.air and load.force >= 0.3 * load.target then load.proved = true end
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
    local own = levelError(dt)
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
-- Vagratt blad (0 och sedan L): tvarfallsautomatiken med malet noll, hur maskinen an lutar.
local tookL = false                                      -- extralaget hinner slappas innan spridaren laser samma tangent
local function levelKey()
    tookL = extra and machine.pressed("gss_auto")
    if not tookL then return end
    machine.release("extra")
    if cross.on and cross.target == 0 then
        cross.on, cross.mine = nil, nil
        return
    end
    cross.on, cross.mine, cross.target = true, nil, 0
    cross.frame, cross.last, cross.age = select(2, slopeNow()), 0, 0
    blocked.slope = lever("slope") ~= 0 or nil
    say("VAGRATT BLAD PA")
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
        cross.target = math.max(-CROSS_MAX, math.min(CROSS_MAX, cross.target + dir * CROSS_STEP))
        say(crossText())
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
    ratio = 0.85, turn = 26, slide = 0.33, over = 0.66, up = 30, gap = 7.7, reach = 0.98, most = 0.08,
}
local gss = { auto = true, gap = 0.02, road = 0, left = 0, trimX = 0, trimA = 0, trimS = 0, side = -1, first = 1, last = 0, log = {} }
gssAuto = function() return gss.auto, gss.auto and gss.down end
local function clamp(v, lim) return math.max(-lim, math.min(lim, v)) end
local function gssClear()
    gss.first, gss.last, gss.left, gss.log = 1, 0, 0, {}
    gss.down, gss.gx, gss.ly, gss.ry, gss.right = false, nil, nil, nil, nil
end
local function toward(id, rate, actual, target, band, ease)     -- ease: sekunder att ratta ett litet fel
    local e = target - actual
    machine.ram(id):ask(math.abs(e) <= band and 0 or clamp(e / (rate * (ease or 0.16)), 1), 1)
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
local function bladeEnds()                                -- vanster och hoger ande over marken dar hjulen star
    local j = {}
    for _, n in ipairs({ "swing", "crossfall", "height", "turntable", "traverse" }) do
        j[n] = machine.joint(n)
        if not finite(j[n]) then return nil end
    end
    local _, a = bladeEnd(j, 1)
    local _, b = bladeEnd(j, -1)
    return a, b
end
bladeLow = function()
    local a, b = bladeEnds()
    return a and math.min(a, b)
end
local function gssTarget(ref, j)
    local turn = clamp(-ref.angle * G.ratio + gss.trimA, G.turn)
    local b, a = math.rad(j.frame_pin), math.rad(turn + j.frame_pin)
    local wing = ref.side > 0 and j.wing_left or j.wing_right
    local bent = math.rad(30 + wing)                     -- leden -30 = rak, 0 = 30 grader framat, 38 = infalld
    local half, ahead = 1.3725 + 0.61 * math.cos(bent), 0.61 * math.sin(bent)
    local base = math.sin(b) * (G.swivel - G.pin) + math.sin(a) * (G.edge - G.swivel)
    local w = math.min(1, math.abs(ref.angle) / 10)      -- rakt blad: mitt over mitt
    local outer = (ref.x + ref.side * G.over - base - math.sin(a) * ahead) / math.cos(a) - ref.side * half
    local mid = (ref.middle - base) / math.cos(a)
    return turn, clamp(outer * w + mid * (1 - w) + ref.side * gss.trimX, G.slide)
end
-- Ytan som mittbladet lamnade: eggens tva andar i varlden sparas langs korstrackan. Spridaren styrs mot den och inte
-- mot hjulens plan. I beta 6 sjonk bakhjulen i los jord, hyveln lutade bakat och spridaren gravde ner sig (foraren).
local function edgeEnds()
    local a, b = machine.body("sense_l"):position(), machine.body("sense_r"):position()
    local e = { lx = a.x, ly = a.y, lz = a.z, rx = b.x, ry = b.y, rz = b.z }
    for _, v in pairs(e) do
        if not finite(v) then return nil end
    end
    -- En ande i luften lamnar marken under sig, inte eggens linje. Med lutande blad raknade spridaren annars med
    -- 20 cm for hog yta pa strangens sida och gick over den (foraren, beta 9). Jamnas ut over cirka 30 cm vag.
    for key, name in pairs({ ly = "left", ry = "right" }) do
        local air = math.max(0, endGround(name) or 0)
        gss[key] = gss[key] and gss[key] + 0.3 * (air - gss[key]) or air
        e[key] = e[key] - gss[key]
    end
    e.x, e.y, e.z = (a.x + b.x) / 2, (e.ly + e.ry) / 2, (a.z + b.z) / 2
    return e
end
local function scarp(name, x)                             -- punkt pa spridarens skar, i varlden
    local body = machine.body(name)
    local p, u, f = body:position(), body:up(), body:forward()
    return p.x + (u.y * f.z - u.z * f.y) * x + f.x * G.edge, p.y + (u.z * f.x - u.x * f.z) * x + f.y * G.edge, p.z + (u.x * f.y - u.y * f.x) * x + f.z * G.edge
end
-- Hur hogt spridaren gar over ytan, eller nil nar laget inte gar att lasa. Spridaren kan inte luta i sidled,
-- sa star maskinen snett gar ena anden hogre. Andarnas hojd visas nar foraren andrar hojden.
local function overCut()
    local k = gss.log[gss.first].cut
    if not k then return nil end
    -- Ytans lutning: tvars ur eggens andar, langs ur ett lage langre fram.
    for i = math.min(gss.first + 20, gss.last), gss.first + 8, -1 do
        local far = gss.log[i].cut
        if far then
            local ux, uy, uz, wx, wy, wz = k.rx - k.lx, k.ry - k.ly, k.rz - k.lz, far.x - k.x, far.y - k.y, far.z - k.z
            local det = ux * wz - uz * wx
            if math.abs(det) > 0.5 then gss.gx, gss.gz = (uy * wz - wy * uz) / det, (ux * wy - wx * uy) / det end
            break
        end
    end
    if not gss.gx then return nil end
    -- Lyften haller skarets mitt och gssFold var sin ande, sa att skaret blir rakt fast hyveln lutar. En ande raknas i
    -- lyften forst nar halvan inte kan vikas upp mer. I beta 24 gick mitten 4 cm hogt och det mesta gruset rann under.
    local low, ends = nil, {}
    for i, at in ipairs({ { "gss_r", -1.37 }, { "gss_r", 0 }, { "gss_l", 1.37 } }) do
        local x, y, z = scarp(at[1], at[2])
        local e = y - k.y - gss.gx * (x - k.x) - gss.gz * (z - k.z)
        if not finite(e) then return nil end
        ends[i] = e
        if i ~= 2 and not gss.crowned then e = e + 1.37 * math.sin(math.rad(5.8 + machine.joint(i == 1 and "right_fold" or "left_fold"))) end
        low = low and math.min(low, e) or e
    end
    gss.right, gss.port = ends[1], ends[3]
    return low
end
local function gssOff(text)
    gss.auto = false
    gssClear()
    say(text)
end
local JOINTS = { "swing", "crossfall", "height", "turntable", "traverse", "frame_pin", "wing_left", "wing_right", "rear_lift", "rear_turn", "rear_slide" }
-- Mittbladet stalls i sidled sa att strangen gar utanfor bakhjulen (utsida 1,28 m). Strangens innerkant hamnar cirka
-- 37 cm innanfor bladets bakre ande (matt i en debug dump), darfor ska den anden ga 1,74 m fran mitten. Med 1,70 (beta 17) tog hjulet i kanten, med 1,80 (beta 19) kom strangen utanfor spridaren. I beta 9 till 15
-- skots bladet 25 cm at andra hallet, hjulet gick pa strangen och maskinen rollade. Y/P flyttar bladet direkt, och
-- skillnaden mot automatiken sparas i trimS (utat fran strangen), sa att den speglas nar bladet vinklas om.
local SHIFT_IN, SHIFT_OUT, CLEAR = 0.25, 0.20, 1.74
local passing = function() return false end
local function bladeShift(j, angle)
    local c = math.cos(math.rad(angle))
    local tail = gss.side * (bladeEnd(j, gss.side) - c * j.traverse)
    local own = math.max(-SHIFT_OUT, math.min(SHIFT_IN, (tail - CLEAR) / c)) * math.min(1, math.abs(angle) / 10)
    if math.abs(lever("sideshift")) > 0.08 then
        gss.trimS = -gss.side * j.traverse - own
    elseif not homing.mid_slide.live and not passing() then
        toward("mid_slide", 0.235, j.traverse, clamp(-gss.side * (own + gss.trimS), 0.55), 0.004)
    end
end
-- Star maskinen snett gick den yttre anden 6 cm over ytan med malet 3, och strangen blev liggande dar som en as
-- (foraren, beta 12). Halvan pa strangens sida viks darfor ner med bomberingsleden tills aven den gar pa ratt hojd.
-- Har foraren bomberat for hand ror automatiken inte lederna forran de ar tillbaka pa noll.
-- Vingen pa strangens sida star framat och samlar in gruset. Den andra stalls rak, annars blir den en ficka som haller
-- kvar det som ska ut (foraren, beta 22). Kor foraren vingarna sjalv ror automatiken dem inte forran L slas av och pa.
function gss.wings(ref)
    if extra and lever("crown") ~= 0 then gss.winged = true end
    if gss.winged or not (ref and gss.down) then return end
    local open = -30 * math.min(1, math.abs(ref.angle) / 10)      -- rakt blad: bada samlar in
    for id, name in pairs({ wing_r = "wing_right", wing_l = "wing_left" }) do
        local now = machine.joint(name)
        if finite(now) then toward(id, 12, now, (id == "wing_l") == (ref.side > 0) and 0 or open, 0.3) end
    end
end
local function gssFold()
    gss.wings(gss.log[gss.first])
    local r, l = machine.joint("right_fold"), machine.joint("left_fold")
    if not (finite(r) and finite(l)) then return end
    if gss.crowned == nil then gss.crowned = r > 0.5 and l > 0.5 end       -- lederna hanger nagot av sin egen vikt
    if not extra and lever("crown") ~= 0 then
        gss.crowned = true
        return
    end
    if gss.crowned then
        gss.crowned = r > 0.5 or l > 0.5
        return
    end
    local ref, right, left = gss.log[gss.first], 0, 0
    if ref and gss.down and gss.right then
        -- Bara lutningen rattas har: den ena halvan upp lika mycket som den andra ner. I beta 25 och 26 sokte var ande sin
        -- hojd, och nar lyften inte orkade trycka ner mitten veks bada ner till stopp: mitten hamnade 16 cm upp (VIK 6.7/6.8).
        left = clamp((l - r) / 2 + math.deg((gss.port - gss.right) / 2.74), 5.8)
        right = -left
    end
    toward("fold_r", 3, r, right, 0.15, 0.5)
    toward("fold_l", 3, l, left, 0.15, 0.5)
end
local function rearFollow(dt)
    if machine.pressed("gss_auto") and not tookL then
        if gss.auto then
            gssOff("GSS HAND")
        else
            gss.auto, gss.trimA, gss.trimX, gss.trimS, gss.crowned, gss.winged = true, 0, 0, 0, false, false
            if machine.lever("gss_float") > 0.5 then machine.release("gss_float") end
            say("GSS AUTO: foljer mittbladet")
        end
    end
    if not gss.auto then return false end
    -- Star hyveln still vilar aven spridaren med sin egen vikt. Last bar den upp hoger sida, bakhjulen dar hade 13 och 2 kN
    -- och hyveln gungade utan slut (dump, beta 30). Med bade spridare och mittblad i flytlage stod den still.
    if gss.down and math.abs(machine.forward_speed() or 0) < 0.05 and lever("gss_height") == 0 and machine.lever("gss_float") <= 0.5 then
        gss.rest = (gss.rest or 0) + dt
        for _, id in ipairs({ "gss_raise", "gss_swing", "gss_travel", "fold_r", "fold_l" }) do machine.ram(id):ask(0, 1) end
        if gss.rest > 0.5 then machine.ram("gss_raise"):float() end
        return true
    end
    gss.rest = 0
    gssFold()
    -- Nere halls spridaren pa en fast hojd over ytan mittbladet lamnat, och lyftreglaget finjusterar den. I flytlage
    -- tryckte den bara med sin egen vikt, cirka 4 kN, och hoppade over gruset (foraren, beta 5).
    local nudge = lever("gss_height")
    -- Galler aven innan den gatt ner: i beta 25 slog ett tryck i forvag tyst av automatiken (foraren).
    if math.abs(nudge) > 0.08 and gss.gap + nudge * 0.02 * dt <= G.most then
        local before = math.floor(gss.gap * 100 + 0.5)
        gss.gap = math.max(-0.01, gss.gap + nudge * 0.02 * dt)
        local now = math.floor(gss.gap * 100 + 0.5)
        if now ~= before then say(string.format("GSS HOJD %d CM", now) .. (gss.right and string.format(" (V %.0f H %.0f VIK %.1f)", 100 * gss.port, 100 * gss.right, math.max(machine.joint("right_fold") or 0, machine.joint("left_fold") or 0)) or "")) end
        nudge = 0
    end
    if math.abs(nudge) > 0.08 or machine.lever("gss_float") > 0.5 then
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
    -- trimX raknas utat, mot strangen, sa att den foljer med nar bladet vinklas om. Star skenan i sitt andlage
    -- vaxer den inte, annars maste foraren kora tillbaka lika lange innan nagot hander.
    local ref, shift = gss.log[gss.first], lever("gss_shift")
    if shift * j.rear_slide < 0 or math.abs(j.rear_slide) < G.slide - 0.01 then
        gss.trimX = clamp(gss.trimX + shift * (ref and ref.side or gss.side) * 0.08 * dt, 2 * G.slide)
    end
    gss.trimA = clamp(gss.trimA + lever("gss_angle") * 4 * dt, 10)
    if v < -0.15 then gssClear() end

    local xl, yl, angle = bladeEnd(j, 1)
    local xr, yr = bladeEnd(j, -1)
    if angle > 2 then gss.side = 1 elseif angle < -2 then gss.side = -1 end
    bladeShift(j, angle)
    local low, held = math.min(yl, yr), busy.mid_raise or holding or machine.lever("blade_float") > 0.5
    -- Givarna i eggens andar ser marken dar. Hojden over hjulens plan duger bara som reserv,
    -- eftersom hjulen kan sjunka i lost grus. Oprovat i spelet.
    local air = airGap()
    if air then
        if air < 0.03 then gss.cut = true elseif air > 0.10 then gss.cut = false end
    elseif low < (held and 0.12 or 0.07) then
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
            local ok, cut = pcall(edgeEnds)
            if ok then gss.log[gss.last].cut = cut end
        end
    else
        gss.left = gss.left - ds
    end
    if gss.left <= 0 or gss.last < gss.first then
        if gss.last >= gss.first then gssClear() end
        toward("gss_raise", 10, j.rear_lift, G.up, 0.12)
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
    gss.want = turn
    toward("gss_swing", 8, j.rear_turn, turn, 0.12)
    toward("gss_travel", 0.17, j.rear_slide, slide, 0.003)
    -- Fram till dar mittbladet borjade skara vantar spridaren 10 cm over hjulens plan.
    local goal = math.deg(0.10 / G.reach)
    if at >= gss.log[gss.first].road - 0.2 then
        local ok, over = pcall(overCut)
        goal = math.deg(gss.gap / G.reach)
        if ok and over then goal = math.max(-5, math.min(G.up, j.rear_lift - math.deg((over - gss.gap) / G.reach))) end
        if j.rear_lift <= goal + 1 then gss.down = true end
    end
    toward("gss_raise", 10, j.rear_lift, goal, 0.05)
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
-- Eggens hojd over marken under varje ande. Givarnas matpunkt ligger i eggen, se SENSE i spec.py.
-- Saknas vardet galler marken vid hjulen.
local gap = {}
local SENSOR = { left = "sense_l", right = "sense_r" }
endGround = function(name)
    if not pcall then return nil end
    local ok, h = pcall(function() return machine.body(SENSOR[name]):height() end)
    return ok and finite(h) and math.abs(h) < 3 and h or nil
end
-- Matrad till dirttown.log varannan sekund under korning med spridaren nere, for felsokning. false stanger av.
local MEASURE = true
local measure = { wait = 0 }
local function measureLog(dt)
    measure.wait = measure.wait - dt
    if not MEASURE or measure.wait > 0 or not (gss.down and gss.right and path.edge) then return end
    if math.abs(machine.forward_speed()) < 0.3 then return end
    measure.wait = 2
    local ok, text = pcall(function()
        local up = machine.body("front"):up()
        local function cm(n) return finite(n) and 100 * n or 999 end
        return string.format("MATT V%.1f H%.1f VIK%.1f/%.1f BL%.0f/%.0f VAG%.1f NICK%.1f ROLL%.1f VINK%.0f/%.0f VING%.0f/%.0f",
            cm(gss.port), cm(gss.right), machine.joint("left_fold"), machine.joint("right_fold"),
            cm(endGround("left")), cm(endGround("right")), 100 * roadGrade(), 100 * path.pitch,
            100 * (up.x * path.hz - up.z * path.hx), machine.joint("rear_turn"), gss.want or 99, machine.joint("wing_left"), machine.joint("wing_right"))
    end)
    if not ok then text = "MATT FEL" end
    if print then print(text) end
end
local function display(live, dt)
    local h, s = 0, 0
    if live and level.error then h = level.pins and 2 or 1 end
    local p = live and (load.wait and 2 or load.target and ((not load.moving or load.renew) and 2 or load.deep and 3 or load.loose and 4 or 1)) or 0        -- 2: vantar, 3: djupgrans, 4: haller djup
    if live and cross.target then
        s = cross.frame and 2 or 1
    elseif live and h == 2 and machine.grade("survey"):locked() then
        s = 3
    end
    local float = live and machine.lever("blade_float") > 0.5 and 1 or 0
    send("mode", 2 * (h + 3 * s + 12 * float + 24 * (live and extra and 1 or 0)))
    send("gss", (gss.auto and (gss.down and 8 or 4) or 0) + 12 * p)
    send("aim", h == 1 and 2 * level.moved or scale(p > 0 and load.target or 0))    -- hojd och tryck ar aldrig pa samtidigt
    send("bite", scale(live and load.shown or 0))
    send("dev", h > 0 and 0.8 * round(-1000 * level.error) or 0)
    send("want", (s == 1 or s == 2) and round(1000 * cross.target) or 0)
    local a, b = bladeEnds()                                -- bladvyn, i cm
    for name, e in pairs({ left = a or false, right = b or false }) do
        local h = endGround(name) or e
        if h then
            gap[name] = gap[name] and gap[name] + (h - gap[name]) * math.min(1, dt / 0.15) or h
            send(name, round(100 * (gap[name] - EDGE)))
        end
    end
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
    rate("load", t, load.shown, t and not load.loose and not load.renew and load.shown and load.shown - t or nil, t and 0.4 * t, dt)
    local own = auto == "height" and level.y and level.error
    rate("height", own and level.moved or nil, 0, own and 1000 * own, 15, dt)
    local c = cross.on and cross.target or nil
    rate("cross", c, 0, c and cross.now and 100 * (cross.now - c), 0.5, dt)
    report("load", "TRYCK", function(r) return string.format("MEDEL %.1f MAL %.1f", r.mean, r.key) end)
    report("height", "HOJD", function(r) return string.format("FEL %d MM", round(r.wrong)) end)
    report("cross", "FALL", function(r) return string.format("FEL %.1f", r.wrong) end)
end
-- Automatisk ramstyrning (0 och 9). Midjan bojs sa att boggin gar i framhjulens spar. Mitten av
-- svangen ligger lika langt fran bada axlarna nar sin(hjulvinkel) = (F^2 - B^2) / (2 F R).
local bend = { steer = 0 }
local BEND_F, BEND_B = 4.0, 2.5             -- m fran midjeleden till framaxel och boggi
local BEND_MAX = 25                         -- grader av 30
local BEND_SLOW, BEND_FAST = 4, 8           -- m/s: full verkan under, ingen over
local function bendOff(text)
    if not bend.on then return end
    bend.on = nil
    machine.ram("bend"):ask(0, 1)
    say(text)
end
local function bendKey()
    if not (extra and machine.pressed("slope_auto")) then return end
    machine.release("extra")
    if bend.on then return bendOff("RAMAUTO AV") end
    bend.on, bend.steer, bend.hold = true, 0, lever("frame_bend") ~= 0
    homing.bend.live = false
    say("RAMAUTO PA: bakvagnen foljer framhjulen")
end
-- Hjulens vinkel mot framramen i grader, plus ar vanster.
local function wheelAngle()
    local w, f = machine.body("guide_carrier"):forward(), machine.body("front"):forward()
    local n = math.sqrt((f.x * f.x + f.z * f.z) * (w.x * w.x + w.z * w.z))
    return math.deg(math.asin(clamp((f.z * w.x - f.x * w.z) / n, 1)))
end
local function bendFor(steer)
    local s = math.abs(math.sin(math.rad(steer)))
    if s < 0.001 then return 0 end
    local r = (BEND_F * BEND_F - BEND_B * BEND_B) / (2 * BEND_F * s)
    local p = math.sqrt(r * r + BEND_B * BEND_B)     -- midjeledens avstand till svangens mitt
    local c = (BEND_F * BEND_F + BEND_B * BEND_B) / (2 * BEND_F * p)
    local a = c < 1 and 180 - math.deg(math.acos(c) + math.acos(BEND_B / p)) or BEND_MAX
    return math.min(BEND_MAX, a) * (steer > 0 and 1 or -1)
end
local function bendRun(dt)
    if not bend.on then return end
    local u = lever("frame_bend")
    if u == 0 then bend.hold = nil end
    if u ~= 0 and not bend.hold then
        bend.on = nil                       -- reglaget kor redan cylindern
        return say("RAMAUTO AV: handkorning")
    end
    local ok, steer = pcall(wheelAngle)
    local now, v = machine.joint("frame_pin"), machine.forward_speed()
    if not (ok and finite(steer) and finite(now) and finite(v)) then return bendOff("RAMAUTO AV: ingen signal") end
    bend.steer = bend.steer + (steer - bend.steer) * math.min(1, dt / 0.25)
    local target = bendFor(bend.steer) * clamp(math.max(0, (BEND_FAST - math.abs(v)) / (BEND_FAST - BEND_SLOW)), 1)
    -- Star hyveln stilla ror sig midjan inte, da skulle hjulen skrapa i sidled.
    toward("bend", 8.5, now, math.abs(v) > 0.2 and -target or now, 0.4)
end

-- Rak gang nar hojd- eller tryckautomatiken ar pa. Spridarens yttre vinge bromsar snett, och beta 18 drog 2 grader at
-- hoger pa 21 m med raka hjul (foraren styrde inte, dumpen). Midjan bojs hogst 3 grader for att halla riktningen fran
-- nar automatiken slogs pa. Styr foraren slapper den, och tar den nya riktningen nar hjulen star rakt igen.
local straight = { sum = 0, wait = 0, most = 3, gain = 1, creep = 0.06 }
function straight.run(dt)
    local s, pin, v = straight, machine.joint("frame_pin"), machine.forward_speed()
    if not finite(pin) or not finite(v) then return end
    if lever("frame_bend") ~= 0 or bend.on or homing.bend.live then
        if s.mine then machine.ram("bend"):ask(0, 1) end
        s.mine, s.head, s.sum = nil, nil, 0              -- foraren eller en annan automatik har midjan
        return
    end
    if not auto then                                      -- slapp: rata ut det vi sjalva bojt
        s.head, s.sum = nil, 0
        if s.mine then
            local done = math.abs(pin) < 0.1 or math.abs(pin) > s.most + 1
            if done or math.abs(v) < 0.2 then machine.ram("bend"):ask(0, 1) else toward("bend", 8.5, pin, 0, 0.05) end
            if done then s.mine = nil end
        end
        return
    end
    local ok, wheel = pcall(wheelAngle)
    if not ok or not finite(wheel) or v < 0.2 or math.abs(pin) > s.most + 1
        or lever("front_steer") ~= 0 or math.abs(wheel) > 3 then          -- sidokraften vrider hjulen upp till 1 grad
        if s.mine then machine.ram("bend"):ask(0, 1) end
        s.head, s.wait = nil, 0.5
        return
    end
    s.wait = s.wait - dt
    if s.wait > 0 then return end
    local f = machine.body("front"):forward()
    local n = math.sqrt(f.x * f.x + f.z * f.z)
    if not finite(n) or n < 0.1 then return end
    s.head = s.head or { x = f.x / n, z = f.z / n }
    s.off = math.deg(math.asin(clamp((f.x * s.head.z - f.z * s.head.x) / n, 1)))      -- plus: for langt at vanster
    s.sum = clamp(s.sum + s.off * s.creep * v * dt, s.most)
    s.mine = true
    toward("bend", 8.5, pin, clamp(s.off * s.gain + s.sum, s.most), 0.05)
end

-- Dragautomatik (End). Vid dragets slut sparas skardjup, bladvinkel, sidolage, tvarfall och vilken
-- automatik som var pa, och bladet lyfts. Nasta tryck stallar allt som forra draget. Har hyveln
-- vant speglas vinkel och fall, sa att materialet flyttas at samma hall pa vagen. Pa en bomberad
-- vag (0 och End) ar det i stallet samma vinkel och fall i bada riktningarna.
local pass = { crown = false }
passing = function() return pass.phase ~= nil end
local PASS_LIFT = 0.35                      -- m under lagsta anden nar bladet ar uppe
local PASS_TURN = 0.20                      -- m: sa hogt innan ringen vrids
local function passStop(text)
    if pass.phase then say(text) end
    pass.phase, pass.time = nil, nil
end
-- Speglat nar maskinen star at andra hallet an i det sparade draget.
local function passSide()
    if path.hx and pass.hx then
        local d = path.hx * pass.hx + path.hz * pass.hz
        pass.turned = math.deg(math.acos(clamp(d, 1)))
        if pass.turned > 95 then pass.back = true elseif pass.turned < 85 then pass.back = false end
    end
    return pass.back and not pass.crown and -1 or 1
end
-- Sager vad som hander med ringen, sa att det syns varfor den vrids eller star kvar.
local function passTell(side)
    local to = string.format("%.0f GRADER", side * pass.angle)
    if pass.hand then return "DRAG: ringen stalld for hand, sanker bladet" end
    if side < 0 then return "DRAG: VANT, ringen till " .. to end
    if pass.crown then return "DRAG: BOMBERAD VAG, ringen till " .. to end
    return string.format("DRAG: SAMMA HALL (vant %.0f), ringen till %s", pass.turned or 0, to)
end
local function passEnd()
    local a, x, s = machine.joint("turntable"), machine.joint("traverse"), machine.joint("swing")
    local now = slopeNow()
    if not (path.edge and now and finite(a) and finite(x) and finite(s)) then return say("DRAG: ingen signal") end
    pass.saved, pass.hx, pass.hz, pass.back = true, path.hx, path.hz, false
    pass.gap, pass.angle, pass.slide, pass.swing = path.edge - path.y, a, x, s
    pass.fall = cross.on and cross.target or math.floor(now / CROSS_STEP + 0.5) * CROSS_STEP
    pass.fall = math.max(-CROSS_MAX, math.min(CROSS_MAX, pass.fall))
    pass.mode, pass.target = auto, load.target
    load.saved = load.tools
    auto, cross.on, cross.mine = nil, nil, nil
    pass.phase, pass.time, pass.hand, pass.top, pass.still, pass.told = "up", 0, false, nil, 0, false
    say(string.format("DRAG KLART: ringen %.0f grader, fall %.1f %%", a, 100 * math.abs(pass.fall)))
end
local function passKey()
    if not machine.pressed("blade_home") then return end
    if extra then
        machine.release("extra")
        pass.crown = not pass.crown
        return say(pass.crown and "DRAG: bomberad vag, samma vinkel at bada hallen" or "DRAG: ensidigt fall, vinkeln speglas nar du vant")
    end
    local low = bladeLow()
    if not low then return say("DRAG: ingen signal") end
    if machine.lever("blade_float") > 0.5 then machine.release("blade_float") end
    blocked.blade_height = lever("blade_height") ~= 0 or nil
    if pass.phase == "down" or pass.phase == "ready" then
        pass.phase, pass.time = "up", 0                 -- angrade sig: upp igen, behall det sparade
        auto, cross.on, cross.mine = nil, nil, nil
        say("DRAG AVBRUTET: bladet lyfts")
    elseif low < 0.12 and pass.phase ~= "up" then
        passEnd()
    elseif not pass.saved then
        say("DRAG: kor forsta draget for hand, End avslutar det")
    else
        local side = passSide()
        auto = nil
        cross.on, cross.mine = true, nil
        cross.target, cross.frame, cross.last, cross.age = side * pass.fall, select(2, slopeNow()), 0, 0
        blocked.slope = lever("slope") ~= 0 or nil
        pass.phase, pass.time, pass.top, pass.still = "ready", 0, nil, 0
        say(passTell(side))
    end
end
-- Satts fore reglagen, sa att de inte kor samma cylindrar.
local function passBusy()
    local on = pass.phase ~= nil
    if on and not extra and not blocked.blade_height and lever("blade_height") ~= 0 then
        passStop("DRAG: handkorning")
        on = false
    end
    if on and not extra and (math.abs(lever("blade_angle")) > 0.3 or math.abs(lever("sideshift")) > 0.3) then pass.hand = true end
    if on and not pass.hand then
        homing.mid_swivel.live, homing.mid_slide.live = false, false
        busy.mid_swivel = true
    end
    if on then busy.mid_raise, busy.mid_swing = true, not pass.hand end
    pass.level = on and pass.phase == "up" and lever("slope") == 0
    if pass.level then busy.bank_drive = true end
    if not on then busy.mid_swing = false end
end
local function passRun(dt)
    if not pass.phase then return end
    pass.time = pass.time + dt
    local low = bladeLow()
    local a, x, s = machine.joint("turntable"), machine.joint("traverse"), machine.joint("swing")
    if not (low and path.edge and finite(a) and finite(x) and finite(s)) then return passStop("DRAG AV: ingen signal") end
    local side = passSide()
    local there = pass.hand or math.abs(side * pass.angle - a) < 1.5 and math.abs(side * pass.slide - x) < 0.02 and math.abs(side * pass.swing - s) < 0.5
    -- Ringen vrids bara nar bladet ar fritt fran marken: tillrackligt hogt, eller sa hogt det gar.
    if not pass.top or low > pass.top + 0.005 then
        pass.top, pass.still = low, 0
    else
        pass.still = pass.still + dt
    end
    if side < 0 and pass.phase == "up" and not pass.told and not pass.hand then
        pass.told = true
        say(passTell(side))
    end
    if not pass.hand then
        local free = low > PASS_TURN or low > 0.04 and pass.still > 1
        toward("mid_swivel", 10, a, free and side * pass.angle or a, 0.3)
        toward("mid_slide", 0.235, x, free and side * pass.slide or x, 0.004)
        toward("mid_swing", 3.5, s, free and side * pass.swing or s, 0.12)
    end
    if pass.phase == "up" or pass.phase == "ready" and not there then
        machine.ram("mid_raise"):ask(low < PASS_LIFT - 0.01 and pass.still < 2 and clamp((PASS_LIFT - low) * 12, 1) or 0, 1)
        if pass.phase == "ready" and pass.time > 14 then passStop(string.format("DRAG AV: ringen star kvar pa %.0f grader", a)) end
        return
    end
    if pass.phase == "ready" then pass.phase, pass.time = "down", 0 end
    local e = path.y + pass.gap - path.edge
    machine.ram("mid_raise"):ask(clamp(e * 10, 1), 1)
    if math.abs(e) > 0.012 and pass.time < 8 then return end
    pass.phase, pass.time = nil, nil
    auto = pass.mode
    if auto == "load" then load.preset = pass.target end
    say("DRAG IGANG" .. (auto == "height" and ": hojdauto" or auto == "load" and ": konstanttryck" or ""))
end

-- Vridet och upplyft blad hanger snett, eftersom dragbalken lyfts kring en led langt fram: 28 grader och startlaget ger
-- 11 % (foraren, beta 9). Har halls bladets fall mot maskinen: noll, eller det foraren sist stallde med tvarfallet.
local keep = { wait = 0, rest = 0 }
-- Star hyveln still med bladet i marken far bladet vila med sin egen vikt. Hojdautomatiken tryckte annars med 50 till 60 kN,
-- hyveln rullade pa dacken och gav nya fel att ratta: 1,7 Hz utan att dampas. Med flytlage dog det ut pa 2,5 s (dump, beta 29).
function keep.stand(dt)
    local v = machine.forward_speed()
    local quiet = finite(v) and math.abs(v) < 0.05 and not pass.phase and machine.lever("blade_float") <= 0.5
        and lever("blade_height") == 0 and lever("slope") == 0
    keep.rest = quiet and keep.rest + dt or 0
    if keep.rest < 0.5 then return end
    local air = airGap()
    if not air or air > 0.06 then return end               -- givarna visar ofta 2 till 3 cm fast bladet skar
    if auto then machine.ram("mid_raise"):float() else machine.ram("mid_raise"):ask(0, 1) end
    machine.ram("bank_drive"):ask(0, 1)
    forget(lift)
    forget(tilt)
end
local function bladeKeep(dt)
    local now = jointSlope()
    if not finite(now) then return end
    local hold = machine.grade("survey")
    local other = cross.on or hold ~= nil and hold:engaged() and hold:locked() or machine.lever("blade_float") > 0.5
        or not extra and not blocked.slope and math.abs(lever("slope")) > 0.08
    keep.wait = other and 0.25 or keep.wait - dt         -- cylindern rullar ut innan laget sparas
    if other or keep.wait > 0 then
        keep.want = now
        return
    end
    if pass.level then keep.want = 0 end
    if not keep.want then                                -- sparad maskin med bladet i marken: ror inte fallet
        local low = bladeLow()
        keep.want = low and low > 0.1 and 0 or now
    end
    toward("bank_drive", 3.3, math.deg(now), math.deg(keep.want), 0.1)
end

function step(dt)
    if not finite(dt) or dt <= 0 then return end
    talk(dt)
    if not machine.running() or not machine.occupied() then
        for _, a in pairs(homing) do a.live = false end
        busy.mid_swivel = false
        holding = false
        busy.bank_drive, busy.mid_raise = false, false
        auto = nil
        load.target, load.force, load.shown, load.wait, load.time = nil, nil, nil, nil, nil
        level.y, level.error, path.x = nil, nil, nil
        cross.on, cross.mine, cross.target, load.paired = nil, nil, nil, nil
        pass.phase, load.preset, busy.mid_swing = nil, nil, false
        if bend.on or straight.mine then machine.ram("bend"):ask(0, 1) end
        straight.mine, straight.head, straight.sum = nil, nil, 0
        gssClear()
        for _, id in ipairs({ "gss_raise", "gss_swing", "gss_travel" }) do machine.ram(id):ask(0, 1) end
        forget(lift)
        forget(tilt)
        for _, row in ipairs(shared) do
            drive(row[2], 0)
            drive(row[3], 0)
        end
        display(false, dt)
        judge(dt)
        return
    end
    chooseLift()
    chooseCross()
    levelKey()
    travel()
    trackFront()
    passKey()
    bendKey()
    local ring = extra and machine.pressed("frame_centre")
    if ring then machine.release("extra") end
    if machine.pressed("frame_centre") and not ring then
        bendOff("RAMAUTO AV: midjan centreras")
        start("bend")
    end
    layer()
    if ring then
        passStop("DRAG AV: ringen centreras")
        start("mid_swivel")
        homing.mid_slide.live = not homing.mid_swivel.live
        start("mid_slide")
        gss.trimS = 0
    end
    home("bend", dt)
    bendRun(dt)
    straight.run(dt)
    home("mid_slide", dt)
    busy.mid_swivel = home("mid_swivel", dt)
    busy.bank_drive = cross.on == true
    busy.mid_raise = auto ~= nil
    passBusy()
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
    passRun(dt)
    bladeKeep(dt)
    keep.stand(dt)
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
    measureLog(dt)
    display(true, dt)
    judge(dt)
end
