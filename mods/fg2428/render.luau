-- Bara utseende: spridarens stodhjul och forardisplayen.
local spin = 0
local SEGMENTS = {
    [0] = "abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcfgd",
}
local DIGITS = { "ma", "mb", "da", "db", "wa", "wb", "na", "nb" }
local WORDS = {
    "face", "hoff", "hauto", "hpins", "soff", "sauto", "sframe", "spins", "hup", "hdown", "hok", "smove", "sok",
    "float", "extra", "gman", "gup", "gdown", "m_minus", "m_plus", "d_minus", "d_plus", "w_left", "w_right", "n_left", "n_right",
}
local parts = {}
for _, w in ipairs(WORDS) do parts[#parts + 1] = w end
for _, d in ipairs(DIGITS) do
    for k in string.gmatch("abcdefg", ".") do parts[#parts + 1] = d .. "_" .. k end
end
local on = {}
local wait = 0

-- Ett varde galler forst nar givaren star still, annars syns mellanlagen.
local seen = {}
local function read(name)
    local v = machine.joint("show_" .. name)
    if type(v) ~= "number" or v ~= v then return nil end
    local s = seen[name]
    if not s then
        s = { raw = v, value = v }
        seen[name] = s
    end
    if math.abs(v - s.raw) < 0.6 then s.value = v end
    s.raw = v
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
    if v ~= 0 then on[name .. (v > 0 and "_right" or "_left")] = true end
end

local function draw()
    on = {}
    local ok, running = pcall(function() return machine.running() end)
    if ok and running == false then return end
    local mode, moved, dev = read("mode"), read("moved"), read("dev")
    local want, now, gss = read("want"), read("now"), read("gss")
    if not (gss and mode and moved and dev and want and now) then return end
    on.face = true
    local code = math.max(0, round(mode / 2))
    local h, s = code % 3, math.floor(code / 3) % 4
    dev, want, now = round(dev / 0.8), round(want), round(now)
    on.float = math.floor(code / 12) % 2 == 1
    on.extra = math.floor(code / 24) % 2 == 1
    on[h == 0 and "hoff" or h == 1 and "hauto" or "hpins"] = true
    on[s == 0 and "soff" or s == 1 and "sauto" or s == 2 and "sframe" or "spins"] = true
    local g = round(gss / 4)
    on[g == 0 and "gman" or g == 1 and "gup" or "gdown"] = true
    if h == 1 then signed("m", "ma", "mb", round(moved / 2)) end
    if h > 0 then
        signed("d", "da", "db", dev)
        on[dev > 4 and "hdown" or dev < -4 and "hup" or "hok"] = true
    end
    slope("n", "na", "nb", now)
    if s == 1 or s == 2 then
        slope("w", "wa", "wb", want)
        on[math.abs(want - now) > 2 and "smove" or "sok"] = true
    end
end

function render(dt)
    if dt <= 0 then return end
    local h, v = machine.joint("rear_lift"), machine.forward_speed()
    if type(h) == "number" and h <= 3.5 and type(v) == "number" and v == v then
        spin = (spin + math.deg(v * dt / 0.198)) % 360
    end
    machine.part("roller_r"):turn(spin)
    machine.part("roller_l"):turn(spin)
    for name in pairs(seen) do read(name) end
    wait = wait - dt
    if wait <= 0 then
        wait = 0.15
        draw()
    end
    for _, name in ipairs(parts) do machine.part("hud_" .. name):turn(on[name] and 0 or 180) end
end
