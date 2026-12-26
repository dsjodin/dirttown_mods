-- Bara det som syns och hors: spridarens stodhjul, motorns last och bladets skrap. Displayen finns i cab.luau.
local motor, scrape = machine.voice("six"), machine.voice("scrape")
local beeper, back = machine.voice("reverse"), false
local spin, effort, rub = 0, 0, 0
local function ok(x) return type(x) == "number" and x == x and x or 0 end

local function sound(dt, v)
    -- cut_force raknar alla blad: skrapet hors oavsett vilket av dem som skar
    local on, cut = machine.running(), ok(machine.cut_force())
    back = on and v < (back and -0.05 or -0.2)          -- backvarnaren slar av nar hyveln har stannat
    beeper:play(back and 1 or 0)
    local want = cut > 300 and math.clamp((cut / 15000) ^ 0.5, 0.15, 1) * math.clamp(math.abs(v) / 1.5, 0, 1) or 0
    rub = rub + (want - rub) * (1 - math.exp(-dt / (want > rub and 0.08 or 0.25)))
    scrape:play(math.clamp(rub, 0, 1))
    local work = math.max(ok(machine.drive_load()), ok(machine.pump_load()) * 0.7) + math.min(0.35, cut / 60000)
    work = on and math.clamp(work, 0, 1) or 0
    effort = effort + (work - effort) * (1 - math.exp(-dt / (work > effort and 0.12 or 0.6)))
    motor:load(math.clamp(effort, 0, 1))
end

-- Hjulen gar dar strangen inte ligger: bakom bladet i den ande som gar forst, framfor bladet i den andra.
-- Armen och vantskruven laggs om uppat, over bladet, och gaffeln vrids lika mycket tillbaka sa att hjulet hanger rakt ner.
-- Bara det som syns andras. Stodet i fysiken sitter kvar bakom bladet, for maskinens 32 rorelser ar slut.
local legs, lead = {}, nil
local function wheels(dt, turn)
    if turn > 4 then lead = "r" elseif turn < -4 then lead = "l" elseif not lead then lead = "r" end
    for _, s in ipairs({ "r", "l" }) do
        local want, now = s == lead and 0 or 180, legs[s]
        local new = now and now + math.clamp(want - now, -90 * dt, 90 * dt) or want
        if new ~= now then
            legs[s] = new
            machine.part("leg_" .. s):turn(new)
            machine.part("screw_" .. s):turn(new)
            machine.part("fork_" .. s):turn(-new)
        end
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
    if type(h) == "number" then wheels(dt, ok(machine.joint("rear_turn"))) end
end
