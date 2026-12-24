-- Hytten: spakarna och pedalerna foljer forarens hander.
local left, right = machine.part("cab_stick_l"), machine.part("cab_stick_r")
local pedalL, pedalR = machine.part("cab_pedal_l"), machine.part("cab_pedal_r")
local LEVER, PEDAL = 16, 13
local NAMES = { "swing", "arm_ctrl", "boom_ctrl", "bucket_ctrl" }
local JOINTS = { "slew", "arm", "boom", "curl" }
local at = { 0, 0, 0, 0, 0, 0 }

function cab(dt, fresh)
    local k = fresh and 1 or 1 - math.exp(-dt / 0.08)
    local want = { 0, 0, 0, 0, 0, 0 }
    local hands = machine.hands()
    if hands then
        for i, n in ipairs(NAMES) do want[i] = hands:lever(n) end
        want[5], want[6] = hands:travel()
    else
        for i, n in ipairs(JOINTS) do want[i] = machine.joint_ask(n) end
    end
    for i = 1, 6 do at[i] = at[i] + (math.clamp(want[i] or 0, -1, 1) - at[i]) * k end
    left:turn(at[2] * LEVER, at[1] * LEVER)
    right:turn(-at[3] * LEVER, at[4] * LEVER)
    pedalL:turn(at[5] * PEDAL)
    pedalR:turn(at[6] * PEDAL)
end

-- Djupdisplayen. Slackta tecken vrids 180 grader kring en punkt langt fran skarmen och hamnar utom synhall.
local SEGMENTS = { [0] = "abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgedc", "abc", "abcdefg", "abcfgd" }
local lamps = { "face", "t_1", "t_2", "t_3", "s_0", "s_1", "s_2", "s_3", "s_4", "d_minus", "r_minus" }
for i = 1, 10 do lamps[#lamps + 1] = "bar_" .. i end
for _, d in ipairs({ "d1", "d2", "d3", "g1", "g2", "g3", "r1", "r2", "r3" }) do
    for k in string.gmatch("abcdefg", ".") do lamps[#lamps + 1] = d .. "_" .. k end
end
local on, code, wait = {}, { raw = 0, still = 0 }, 0

local function show(name) local v = machine.joint("show_" .. name); return type(v) == "number" and v == v and v or nil end
local function round(v) return math.floor(v + 0.5) end
local function number(name, v)
    local n = math.min(999, math.abs(v))
    local d = { math.floor(n / 100), math.floor(n / 10) % 10, n % 10 }
    for i = 1, 3 do
        if i == 3 or n >= 10 ^ (3 - i) then
            for k in string.gmatch(SEGMENTS[d[i]], ".") do on[name .. i .. "_" .. k] = true end
        end
    end
    if v < 0 then on[name .. "_minus"] = true end
end

local function draw()
    on = {}
    local ok, running = pcall(function() return machine.running() end)
    local depth, goal = show("depth"), show("goal")
    if ok and running == false or not (depth and goal and code.value) then return end
    local c = math.max(0, round(code.value / 6))
    local state = math.floor(c / 3)
    depth, goal = round(depth * 5), 5 * round(goal)
    on.face, on["t_" .. (c % 3 + 1)], on["s_" .. state] = true, true, true
    number("g", goal)
    if state == 0 then
        for _, n in ipairs({ "d1", "d2", "d3", "r1", "r2", "r3" }) do on[n .. "_g"] = true end
        return
    end
    number("d", depth)
    number("r", goal - depth)
    for i = 1, math.max(0, math.min(10, math.floor(10 * depth / goal + 0.05))) do on["bar_" .. i] = true end
end

local levers = cab
function cab(dt, fresh)
    levers(dt, fresh)
    if fresh then code, wait = { raw = 0, still = 0 }, 0 end
    if not dt or dt <= 0 then return end
    local v = show("code")          -- laget galler forst nar givaren star still, annars syns mellanlagen
    if v then
        if math.abs(v - code.raw) > 0.3 then code.raw, code.still = v, 0 else code.still = code.still + dt end
        if code.still >= 0.08 then code.value = v end
    end
    wait = wait - dt
    if wait <= 0 then
        wait = 0.1
        draw()
    end
    for _, n in ipairs(lamps) do machine.part("hud_" .. n):turn(on[n] and 0 or 180) end
end
