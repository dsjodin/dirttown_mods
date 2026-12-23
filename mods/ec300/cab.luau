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
