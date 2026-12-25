-- Bara det som syns och hors. Vippan, lanken och skopcylindern foljer skopans vinkel. Matten kommer fran spec.py (tests/test_ec300.py kontrollerar).
local LZ, LY = 0.04200, 0.46300            -- vippans led pa stickan, (z, y) fran skopans led
local DZ, DY = 0.80800, 2.73400            -- skopcylinderns faste
local BZ, BY = 0.49251, -0.10702            -- lankens faste pa redskapsfastet vid 0 grader
local LK, KB = 0.663, 0.649
local rocker, link = machine.part("rocker"), machine.part("link")
local barrel, rod = machine.part("curl_barrel"), machine.part("curl_rod")

-- Ljud: motorns last, smallar i skopan och rototilten
local motor, bucket = machine.voice("d8"), machine.voice("bucket")          -- spelet tillater bara en [[klonk]] per maskin
local whirr, swing = machine.voice("rototilt"), machine.voice("swing")
local house, glide = nil, 0                                   -- overdelens vinkel och svangljudets styrka
local JOINTS = { "boom", "arm", "curl", "slew" }
local FLOW = { 1.0, 0.95, 0.85, 0.9 }
local RATE = { 14, 27, 50 }                                   -- ledernas ungefarliga toppfart, grader/s
local WEIGHT = 300000                                         -- N
local seen, speed = {}, { {}, {}, {} }
local effort = 0
local TURNS = { { "rotor", 20, 1.0 }, { "tilt", 26, 0.85 } }    -- led, toppfart i grader/s, hur mycket den hors
local was, way, hum = {}, { 0, 0 }, 0
local function ok(x) return type(x) == "number" and x == x and x or 0 end

local function sound(dt)
    local held = machine.stream_held()
    for i = 1, 3 do
        local at, v = ok(machine.joint(JOINTS[i])), speed[i]
        if held or not seen[i] then
            v[1], v[2], v[3], v[4] = 0, 0, 0, 0
        else
            v[4], v[3], v[2], v[1] = v[3], v[2], v[1], (at - seen[i]) / dt
        end
        seen[i] = not held and at or nil
        local jerk = math.abs(v[1] - v[4]) / RATE[i]          -- hur tvart leden startar eller stannar
        if jerk > 0.75 then
            local hard = math.clamp((jerk - 0.75) / 0.7, 0, 1)
            if i == 3 then bucket:wiggle(hard) else bucket:hit(hard) end
        end
    end
    -- rototilten: hydraulven efter farten och ett tydligt slag nar den vander eller stannar
    local spin = 0
    for i, t in ipairs(TURNS) do
        local at = ok(machine.joint(t[1]))
        local s = (held or not was[i]) and 0 or (at - was[i]) / dt / t[2]
        was[i] = not held and at or nil
        spin = math.max(spin, math.min(1, math.abs(s)) ^ 0.6 * t[3])          -- hors tydligt aven vid sakta rorelse
        local to = s > 0.3 and 1 or s < -0.3 and -1 or math.abs(s) < 0.05 and 0 or way[i]
        if to ~= way[i] then
            if way[i] ~= 0 and not held then bucket:hit(to == 0 and 0.25 or 0.55) end
            way[i] = to
        end
    end
    hum = hum + ((spin > 0.08 and spin or 0) - hum) * (1 - math.exp(-dt / 0.08))
    whirr:play(math.clamp(hum, 0, 1))
    -- svangen: venet foljer farten, svagt i borjan och fullt vid 12 grader/s per led
    local at = ok(machine.joint("slew"))
    local pace = (held or not house) and 0 or math.min(1, math.abs((at - house + 180) % 360 - 180) / dt / 12)
    house = not held and at or nil
    glide = glide + ((pace > 0.06 and pace or 0) - glide) * (1 - math.exp(-dt / 0.12))
    swing:play(math.clamp(glide, 0, 1))
    local v = ok(machine.forward_speed())
    for _, e in machine.impacts() do
        if e.kind == "landing" and e.speed >= 0.4 and math.abs(v) < 0.5 then bucket:land(math.clamp((e.speed - 0.4) / 1.6, 0, 1)) end
    end
    local most, sum, press = 0, 0, 0
    for i, n in ipairs(JOINTS) do
        local f = math.abs(ok(machine.joint_ask(n))) * FLOW[i]
        most, sum, press = math.max(most, f), sum + f, math.max(press, ok(machine.joint_load(n)))
    end
    local work = (math.min(1, most + (sum - most) * 0.4) ) ^ 1.5 * 0.35 + press * 0.35 + ok(machine.cut_force()) / WEIGHT * 1.8          -- en latt rorelse ska horas lite, gravning mycket
    local want = machine.running() and math.clamp(math.max(ok(machine.drive_load()), work), 0, 1) or 0
    effort = effort + (want - effort) * (1 - math.exp(-dt / (want > effort and 0.25 or 0.5)))
    motor:load(math.clamp(effort, 0, 1))
end

local function aim(fz, fy, tz, ty) return math.deg(math.atan2(fy - ty, tz - fz)) end

function render(dt)
    if dt > 0 then sound(dt) end
    local a = machine.joint("curl")
    if type(a) ~= "number" or a ~= a then return end
    local r = math.rad(-a)
    local bz, by = BZ * math.cos(r) - BY * math.sin(r), BZ * math.sin(r) + BY * math.cos(r)
    local dz, dy = bz - LZ, by - LY
    local d = math.sqrt(dz * dz + dy * dy)
    if d < 0.01 then return end
    local along = (LK * LK - KB * KB + d * d) / (2 * d)
    local h = math.sqrt(math.max(0, LK * LK - along * along))
    local kz, ky = LZ + (along * dz - h * dy) / d, LY + (along * dy + h * dz) / d
    local first = aim(LZ, LY, kz, ky)
    rocker:turn(first)
    link:turn(aim(kz, ky, bz, by) - first)
    barrel:turn(aim(DZ, DY, kz, ky))
    rod:turn(aim(kz, ky, DZ, DY) - first)
end
