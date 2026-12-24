-- Forardisplayerna: mittblad, maskin, tryck och spridare. Hyttens inre delar (inside i fg2428.toml) nas bara av det har skriptet.
-- Slackta tecken vrids 180 grader kring en punkt langt fran skarmen och hamnar under golvet eller i motorhuven.
local SEGMENTS = {
    [0] = "abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcfgd",
}
local DIGITS = { "ma", "mb", "da", "db", "wa", "wb", "na", "nb", "ta", "tb", "fa", "fb", "aa", "ab", "xa", "xb", "ka", "kb", "la", "lb", "ra", "rb", "va", "vb" }
local WORDS = {
    "face", "face2", "face3", "poff", "pauto", "pwait", "pmax", "pdepth", "t_dot", "f_dot", "hoff", "hauto", "hpins", "soff", "sauto", "sframe", "spins",
    "float", "extra", "gman", "gup", "gdown", "m_minus", "m_plus", "d_minus", "d_plus", "w_left", "w_right", "n_left", "n_right", "w_dot", "n_dot", "a_left", "a_right", "x_left", "x_right",
    "view", "bite", "rest", "touch_l", "touch_r", "l_minus", "l_plus", "r_minus", "r_plus", "v_left", "v_right",
}
local parts = {}
for _, w in ipairs(WORDS) do parts[#parts + 1] = w end
for i = 1, 12 do parts[#parts + 1] = "bar_" .. i end
for _, d in ipairs(DIGITS) do
    for k in string.gmatch("abcdefg", ".") do parts[#parts + 1] = d .. "_" .. k end
end
local on = {}
local wait = 0

-- Ett varde galler forst nar givaren star still, annars syns mellanlagen.
local seen = {}
local function read(name, dt)
    local v = machine.joint("show_" .. name)
    if type(v) ~= "number" or v ~= v then return nil end
    local s = seen[name]
    if not s then
        s = { raw = v, still = 0 }                      -- inget varde forran givaren har stannat
        seen[name] = s
    end
    if math.abs(v - s.raw) > 0.3 then
        s.raw, s.still = v, 0
    else
        s.still = s.still + (dt or 0)
        if s.still >= 0.08 then s.value = v end
    end
    return s.value
end
local function round(v) return math.floor(v + 0.5) end
local function digit(name, n)
    for k in string.gmatch(SEGMENTS[n], ".") do on[name .. "_" .. k] = true end
end
local function pair(tens, units, v, blank)
    local n = math.min(99, math.abs(v))
    if n >= 10 or not blank then digit(tens, math.floor(n / 10)) end
    digit(units, n % 10)
end
local function signed(name, a, b, v)
    pair(a, b, v, true)
    if v ~= 0 then on[name .. "_minus"] = true end
    if v > 0 then on[name .. "_plus"] = true end
end
-- Plus = vanster sida hogst, alltsa faller det at hoger.
local function slope(name, a, b, v)
    pair(a, b, v, false)
    on[name .. "_dot"] = true
    if v ~= 0 then on[name .. (v > 0 and "_right" or "_left")] = true end
end

-- Plus = at vanster.
local function sideways(name, a, b, v)
    if type(v) ~= "number" or v ~= v then return end
    v = round(v)
    pair(a, b, v, true)
    if v ~= 0 then on[name .. (v > 0 and "_left" or "_right")] = true end
end

-- Samma skala som scale() i work.luau.
local function force(name, a, b, v)
    local n = math.max(0, round(v + 95))
    pair(a, b, n < 100 and n or n - 90, false)
    if n < 100 then on[name .. "_dot"] = true end
    return n < 100 and n / 10 or n - 90
end

-- Verkligt tvarfall raknas har ur bladets riktning, samma formel som i work.luau. En givare for det skulle ta en ledplats till.
local function finite(v) return type(v) == "number" and v == v and math.abs(v) < 1e6 end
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
    for _, f in ipairs({ bodySlope, jointSlope }) do
        local ok, v = pcall(f)
        if ok and finite(v) and math.abs(v) < 0.5 then return v end
    end
    return 0
end

local function draw()
    on = {}
    local ok, running = pcall(function() return machine.running() end)
    if ok and running == false then return end
    local mode, dev = read("mode"), read("dev")
    local want, gss = read("want"), read("gss")
    local aim, bite = read("aim"), read("bite")
    if not (gss and mode and dev and want and aim and bite) then return end
    -- mittbladet
    on.face = true
    local code = math.max(0, round(mode / 2))
    local h, s = code % 3, math.floor(code / 3) % 4
    dev, want = round(dev / 0.8), round(want)
    local now = round(1000 * slopeNow())
    on.float = math.floor(code / 12) % 2 == 1
    on.extra = math.floor(code / 24) % 2 == 1
    on[h == 0 and "hoff" or h == 1 and "hauto" or "hpins"] = true
    on[s == 0 and "soff" or s == 1 and "sauto" or s == 2 and "sframe" or "spins"] = true
    if h == 1 then signed("m", "ma", "mb", round(aim / 2)) end
    if h > 0 then signed("d", "da", "db", dev) end
    slope("n", "na", "nb", now)
    if s == 1 or s == 2 then slope("w", "wa", "wb", want) end
    -- tryck och spridare
    on.face2 = true
    local both = math.max(0, round(gss / 4))
    local g, p = both % 3, math.floor(both / 3)
    on[p == 0 and "poff" or p == 1 and "pauto" or p == 2 and "pwait" or p == 3 and "pmax" or "pdepth"] = true
    on[g == 0 and "gman" or g == 1 and "gup" or "gdown"] = true
    local target = p > 0 and round(aim) > -95 and force("t", "ta", "tb", aim) or nil
    local load = force("f", "fa", "fb", bite)
    -- Stapeln: atta rutor ar malet, de gula ar overlast.
    for i = 1, target and math.min(12, round(8 * load / target)) or 0 do on["bar_" .. i] = true end
    on.face3 = true
    local v = machine.forward_speed()
    if type(v) == "number" and v == v then pair("ka", "kb", round(math.abs(v) * 3.6), true) end
    -- bladvyn: andarnas hojd, ringens vinkel och om eggen skar
    on.view = true
    local left, right = read("left"), read("right")
    if left then signed("l", "la", "lb", round(left)) end
    if right then signed("r", "ra", "rb", round(right)) end
    sideways("v", "va", "vb", machine.joint("turntable"))
    on.touch_l, on.touch_r = left ~= nil and round(left) <= 1, right ~= nil and round(right) <= 1
    on.bite = load >= 0.5
    on.rest = not on.bite and (on.touch_l or on.touch_r)
    sideways("a", "aa", "ab", machine.joint("rear_turn"))
    sideways("x", "xa", "xb", 100 * machine.joint("rear_slide"))
end

-- Bilden av bladet: hojd och lutning tre ganger forstorade, sa att fem cm syns. view_lift svanger kring en punkt
-- langt ut at hoger och ger hojden, view_tilt tar bort den vridningen igen och lagger pa bladets egen.
local blade = {}
local ARM, WIDE, ZOOM = 0.45, 3.66, 3
local SCALE = 0.189 / WIDE                               -- m pa skarmen per m blad
local function near(name, target, k)
    if type(target) ~= "number" or target ~= target then return blade[name] or 0 end
    blade[name] = blade[name] and blade[name] + (target - blade[name]) * k or target
    return blade[name]
end
local function picture(dt, fresh)
    local k = fresh and 1 or 1 - math.exp(-dt / 0.1)
    local a, b = near("l", machine.joint("show_left"), k) / 100, near("r", machine.joint("show_right"), k) / 100
    local tilt = math.deg(math.atan(ZOOM * (a - b) / WIDE))
    tilt = math.max(-24, math.min(24, tilt))
    local up = math.max(-0.016, math.min(0.040, ZOOM * SCALE * (a + b) / 2))
    local swing = math.deg(math.asin(up / ARM))
    machine.part("view_lift"):turn(-swing)
    machine.part("view_tilt"):turn(swing - tilt)
    machine.part("view_top"):turn(near("v", machine.joint("turntable"), k))
end

-- Ratten foljer framhjulens verkliga vinkel, spakarna och pedalerna forarens reglage. Automatiken ror alltsa inte spakarna.
local WHEEL, STICK, PEDAL = 9, 15, 14            -- rattvarv per hjulvinkel, spakens och pedalens utslag i grader
local at = { 0, 0, 0, 0, 0, 0, 0 }
local function wheelAngle()
    local frame, axle = machine.body("front"), machine.body("guide_carrier")
    local a, b = frame:forward(), axle:forward()
    return math.deg(math.atan2(a.z * b.x - a.x * b.z, a.x * b.x + a.z * b.z))         -- plus = vanster
end
local function controls(dt, fresh)
    local hands = machine.hands()
    local function pull(name)
        if not hands then return 0 end
        local ok, v = pcall(function() return hands:lever(name) end)
        if v == true then v = 1 end
        return ok and type(v) == "number" and v == v and math.max(-1, math.min(1, v)) or 0
    end
    local go = pull("pedal")
    local want = { -pull("gss_height"), pull("blade_angle"), -pull("blade_height"), pull("slope"), math.abs(go), pull("service_brake") }
    local ok, steer = pcall(wheelAngle)
    want[7] = ok and steer == steer and steer or 35 * pull("front_steer")
    local k = fresh and 1 or 1 - math.exp(-dt / 0.08)
    for i = 1, 7 do at[i] = at[i] + (want[i] - at[i]) * k end
    machine.part("lever_l"):turn(at[1] * STICK, at[2] * STICK)
    machine.part("lever_r"):turn(at[3] * STICK, at[4] * STICK)
    machine.part("pedal_go"):turn(at[5] * PEDAL)
    machine.part("pedal_brake"):turn(at[6] * PEDAL)
    machine.part("cabwheel"):turn(at[7] * WHEEL)
end

-- Spelet stoppar skriptet om det gor for mycket i en bildruta (2000 avbrott). Delarna behaller sin vridning, sa bara
-- tecken som andrats vrids. Ett femtiotal gas igenom per bildruta, och fyra av dem skickas om for sakerhets skull.
local SWEEP = 50
local sent, handle, cursor = {}, {}, 0
local function sweep()
    for i = 1, SWEEP do
        cursor = cursor % #parts + 1
        local name = parts[cursor]
        local want = on[name] and 0 or 180
        if sent[name] ~= want or i <= 4 then
            local part = handle[name] or machine.part("hud_" .. name)
            handle[name], sent[name] = part, want
            part:turn(want)
        end
    end
end

function cab(dt, fresh)
    controls(dt or 0, fresh)
    picture(dt or 0, fresh)
    if fresh then seen, sent, wait = {}, {}, 0 end
    if not dt or dt <= 0 then return end
    for name in pairs(seen) do read(name, dt) end
    wait = wait - dt
    if wait <= 0 then
        wait = 0.15
        draw()
    end
    sweep()
end
