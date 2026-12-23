-- FG 2428: manuell hydraulik. Inga automatiker annu, bara flytlage.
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

local function say(text)
    if machine.toast then machine.toast(text) end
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

function step(dt)
    if not finite(dt) or dt <= 0 then return end
    if not machine.running() or not machine.occupied() then
        for _, a in pairs(homing) do a.live = false end
        busy.mid_swivel = false
        for _, row in ipairs(shared) do
            drive(row[2], 0)
            drive(row[3], 0)
        end
        return
    end
    layer()
    if machine.pressed("frame_centre") then start("bend") end
    if machine.pressed("blade_home") then
        start("mid_swivel")
        homing.mid_slide.live = not homing.mid_swivel.live
        start("mid_slide")
    end
    home("bend", dt)
    home("mid_slide", dt)
    busy.mid_swivel = home("mid_swivel", dt)
    for _, row in ipairs(shared) do
        local u = lever(row[1])
        if blocked[row[1]] then
            if u == 0 then blocked[row[1]] = nil end
            u = 0
        end
        local on, off = extra and row[3] or row[2], extra and row[2] or row[3]
        drive(off, 0)
        drive(on, u)
        if row[1] == "blade_height" and floating("blade_float", extra and 0 or u) then
            machine.ram("mid_raise"):float()
        end
    end
    if floating("gss_float", lever("gss_height")) then machine.ram("gss_raise"):float() end
end
