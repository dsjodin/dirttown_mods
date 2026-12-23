-- Delas av work.luau och render.luau (laggs in av gen_toml.py).
-- Lutning i en punkt av de tva intilliggande, utan att kurvan skjuter over nagon punkt.
local function knee(a, b)
    if a * b <= 0 then return 0 end
    local lim = 3 * math.min(math.abs(a), math.abs(b))
    return math.max(-lim, math.min(lim, (a + b) / 2))
end
local function buildLine(P)
    local n, L = #P, {}
    local len, dir, grade, t, g = {}, {}, {}, {}, {}
    for i = 1, n - 1 do
        local dx, dz = P[i + 1].x - P[i].x, P[i + 1].z - P[i].z
        len[i] = math.sqrt(dx * dx + dz * dz)
        dir[i] = { dx / len[i], dz / len[i] }
        grade[i] = (P[i + 1].y - P[i].y) / len[i]
    end
    for i = 1, n do
        local a, b = dir[i - 1] or dir[i], dir[i] or dir[i - 1]
        -- Kort strackas riktning vager tyngst, som i en cirkelbage genom punkterna.
        local wa, wb = len[i] or 1, len[i - 1] or 1
        local x, z = a[1] * wa + b[1] * wb, a[2] * wa + b[2] * wb
        local m = math.sqrt(x * x + z * z)
        if m < 0.1 * (wa + wb) then x, z, m = b[1], b[2], 1 end
        t[i] = { x / m, z / m }
        g[i] = i == 1 and grade[1] or i == n and grade[n - 1] or knee(grade[i - 1], grade[i])
        -- Markerad fran hyveln: fallet galler korriktningen. Planerad: fran punkt 1 och framat.
        P[i].along = (P[i].hx and P[i].hx * t[i][1] + P[i].hz * t[i][2] < 0 and -1 or 1) * P[i].fall
    end
    for i = 1, n - 1 do
        local a, b, d = P[i], P[i + 1], len[i]
        local parts = math.max(1, math.min(120, math.ceil(d)))
        for k = i == 1 and 0 or 1, parts do
            local s = k / parts
            local h1, h2 = (1 + 2 * s) * (1 - s) ^ 2, s * (1 - s) ^ 2
            local h3, h4 = s * s * (3 - 2 * s), s * s * (s - 1)
            L[#L + 1] = {
                x = h1 * a.x + h2 * d * t[i][1] + h3 * b.x + h4 * d * t[i + 1][1],
                z = h1 * a.z + h2 * d * t[i][2] + h3 * b.z + h4 * d * t[i + 1][2],
                y = h1 * a.y + h2 * d * g[i] + h3 * b.y + h4 * d * g[i + 1],
                fall = a.along + (b.along - a.along) * s,
                wide = a.wide and b.wide and a.wide + (b.wide - a.wide) * s, speed = a.speed,
            }
        end
    end
    return L
end
-- En planerad stracka som text: x,z,markhojd,hojd cm,fall promille,bredd dm,fart km/h
local function decodeRoute(text)
    local P = {}
    for row in string.gmatch(type(text) == "string" and text or "", "[^;]+") do
        local v = {}
        for w in string.gmatch(row, "[^,]+") do v[#v + 1] = tonumber(w) end
        if #v == 7 then
            P[#P + 1] = { x = v[1], z = v[2], ground = v[3], lift = v[4], fall = v[5] / 1000, wide = v[6] / 10, speed = v[7], y = v[3] + v[4] / 100 }
        end
    end
    return P
end
