-- Bara det som syns och hors: spridarens stodhjul, motorns last, bladets skrap, tryckluften och backvarnaren. Displayen finns i cab.luau.
local motor, scrape, back, air = machine.voice("six"), machine.voice("scrape"), machine.voice("reverse"), machine.voice("air")
local spin, effort, rub, nextPing = 0, 0, 0, 0
local rolled = false
local function ok(x) return type(x) == "number" and x == x and x or 0 end

local function sound(dt, v)
    -- cut_force raknar alla blad: skrapet hors oavsett vilket av dem som skar
    local on, cut = machine.running(), ok(machine.cut_force())
    local want = cut > 300 and math.clamp((cut / 15000) ^ 0.5, 0.15, 1) * math.clamp(math.abs(v) / 1.5, 0, 1) or 0
    rub = rub + (want - rub) * (1 - math.exp(-dt / (want > rub and 0.08 or 0.25)))
    scrape:play(math.clamp(rub, 0, 1))
    -- bromsarna slapper ut luft nar hyveln har rullat och stannar
    if machine.stream_held() then
        rolled = false
    elseif math.abs(v) > 0.8 then
        rolled = on
    elseif rolled and math.abs(v) < 0.05 then
        rolled = false
        air:hit(0.8)
    end
    local work = math.max(ok(machine.drive_load()), ok(machine.pump_load()) * 0.7) + math.min(0.35, cut / 60000)
    work = on and math.clamp(work, 0, 1) or 0
    effort = effort + (work - effort) * (1 - math.exp(-dt / (work > effort and 0.12 or 0.6)))
    motor:load(math.clamp(effort, 0, 1))
    if machine.is_copy() or machine.stream_held() or not on or v > -0.1 then
        nextPing = 0
    else
        if nextPing <= 0 then
            back:hit(1)
            nextPing = nextPing + 1
        end
        nextPing = nextPing - dt
    end
end

function render(dt)
    if dt <= 0 then return end
    local h, v = machine.joint("rear_lift"), ok(machine.forward_speed())
    sound(dt, v)
    if type(h) == "number" and h <= 3.5 then
        spin = (spin + math.deg(v * dt / 0.198)) % 360
    end
    machine.part("roller_r"):turn(spin)
    machine.part("roller_l"):turn(spin)
end
