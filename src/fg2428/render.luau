-- Spridarens stodhjul, och surfplattan. Displayen finns i cab.luau.
--@include road.luau
--@include plan.luau
local spin = 0
function render(dt)
    plan()
    if dt <= 0 then return end
    local h, v = machine.joint("rear_lift"), machine.forward_speed()
    if type(h) == "number" and h <= 3.5 and type(v) == "number" and v == v then
        spin = (spin + math.deg(v * dt / 0.198)) % 360
    end
    machine.part("roller_r"):turn(spin)
    machine.part("roller_l"):turn(spin)
end
