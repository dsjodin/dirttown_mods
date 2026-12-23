-- Bara utseende: vippan, lanken och skopcylindern foljer skopans vinkel. Matten kommer fran spec.py (tests/test_ec300.py kontrollerar).
local LZ, LY = 0.04200, 0.46300            -- vippans led pa stickan, (z, y) fran skopans led
local DZ, DY = 0.80800, 2.73400            -- skopcylinderns faste
local BZ, BY = 0.49251, -0.10702            -- lankens faste pa redskapsfastet vid 0 grader
local LK, KB = 0.663, 0.649
local rocker, link = machine.part("rocker"), machine.part("link")
local barrel, rod = machine.part("curl_barrel"), machine.part("curl_rod")

local function aim(fz, fy, tz, ty) return math.deg(math.atan2(fy - ty, tz - fz)) end

function render(dt)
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
