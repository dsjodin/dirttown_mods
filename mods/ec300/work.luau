-- Volvo EC300: djupmatning med nollning, och ett djupstopp som bromsar alla rorelser som for skaret nedat.
-- Matten (@..@) kommer fran spec.py och redskapens modeller via gen_toml.py.
local BOOM, ARM, CURL, TILT, ROTOR, BAR = { 0.000, 2.060, 0.160 }, { 0.000, 5.530, 5.304 }, { 0.000, 2.490, 5.248 }, { 0.000, 1.783, 5.500 }, { 0.000, 1.610, 5.500 }, { 0.000, 1.470, 5.752 }      -- lederna i ritat lage
local TOOLS = {                                          -- lagsta punkterna fran fastets stift: x, y, z
    { { 0.367, 0.114, -0.060 }, { -0.367, 0.114, -0.060 }, { -0.360, 0.043, -0.518 }, { 0.360, 0.043, -0.518 }, { -0.367, 0.067, 0.085 }, { 0.367, 0.067, 0.085 }, { -0.750, -0.053, -0.253 }, { 0.750, -0.053, -0.253 }, { -0.750, -0.126, -0.510 }, { 0.360, 0.036, -0.530 }, { 0.750, -0.126, -0.510 }, { -0.750, -0.092, -0.078 }, { -0.360, 0.036, -0.530 }, { 0.750, -0.092, -0.078 }, { -0.367, -0.056, -0.626 }, { 0.367, -0.056, -0.626 }, { 0.367, 0.062, 0.089 }, { -0.367, 0.062, 0.089 }, { -0.750, -0.280, -0.628 }, { 0.750, -0.280, -0.628 }, { 0.705, -1.225, 0.712 }, { -0.705, -1.225, 0.712 }, { -0.771, -0.306, 0.063 }, { -0.752, -0.129, -0.508 }, { -0.750, -0.478, -0.724 }, { 0.750, -0.478, -0.724 }, { 0.752, -0.129, -0.508 }, { 0.709, -1.224, 0.708 }, { -0.774, -0.307, 0.060 }, { 0.774, -0.307, 0.060 }, { -0.709, -1.224, 0.708 }, { 0.570, -0.673, -0.803 }, { 0.750, -0.676, -0.785 }, { -0.750, -0.676, -0.785 }, { -0.570, -0.673, -0.803 }, { -0.774, -1.058, 0.444 }, { -0.750, -0.881, -0.795 }, { 0.750, -0.881, -0.795 }, { 0.774, -1.058, 0.444 }, { -0.709, -1.229, 0.707 }, { 0.752, -1.061, -0.753 }, { -0.570, -0.882, -0.813 }, { -0.752, -1.175, -0.659 }, { 0.709, -1.229, 0.707 }, { -0.752, -1.061, -0.753 }, { -0.774, -1.146, 0.377 }, { 0.774, -1.146, 0.377 }, { 0.752, -1.175, -0.659 }, { -0.705, -1.229, 0.711 }, { -0.570, -1.070, -0.772 }, { 0.705, -1.229, 0.711 }, { 0.752, -1.228, -0.520 }, { 0.570, -1.070, -0.772 }, { -0.752, -1.228, -0.520 }, { 0.750, -1.234, 0.171 }, { -0.750, -1.234, 0.171 }, { -0.705, -1.233, 0.707 }, { 0.570, -1.192, -0.671 }, { 0.705, -1.233, 0.707 }, { 0.747, -1.237, 0.170 }, { -0.570, -1.192, -0.671 }, { -0.750, -1.238, -0.295 }, { 0.750, -1.238, -0.295 }, { -0.725, -1.250, 0.144 }, { 0.725, -1.243, 0.350 }, { 0.570, -1.249, -0.523 }, { -0.570, -1.249, -0.523 } },
    { { 0.367, 0.085, -0.458 }, { -0.367, 0.085, 0.046 }, { 0.367, 0.085, -0.550 }, { 0.367, 0.085, 0.046 }, { -0.367, 0.085, -0.550 }, { 0.930, -0.087, -0.352 }, { -0.930, -0.087, -0.352 }, { 1.094, -0.165, -0.178 }, { -1.100, -0.200, 0.113 }, { -1.094, -0.165, -0.366 }, { 1.100, -0.220, -0.632 }, { 1.100, -0.200, 0.113 }, { -1.100, -0.197, 0.098 }, { 0.367, 0.082, 0.052 }, { -1.100, -0.220, -0.632 }, { 1.094, -0.165, -0.366 }, { 0.367, 0.082, -0.556 }, { -0.367, 0.082, 0.052 }, { -0.367, 0.082, -0.556 }, { 1.100, -0.197, 0.098 }, { -1.094, -0.165, -0.178 }, { 1.100, -0.208, 0.125 }, { -1.099, -0.338, -0.810 }, { 1.100, -0.340, -0.812 }, { -1.100, -0.208, 0.125 }, { 1.100, -0.171, -0.366 }, { -1.100, -0.171, -0.366 }, { 1.100, -0.220, 0.133 }, { -0.840, -0.334, -0.827 }, { -1.100, -0.220, 0.133 }, { -1.102, -0.342, -0.810 }, { 0.367, 0.023, 0.088 }, { 1.100, -0.171, -0.178 }, { -1.099, -0.537, -0.891 }, { -1.100, -0.171, -0.178 }, { -1.110, -1.098, 0.478 }, { 1.100, -0.540, -0.892 }, { 1.110, -1.098, 0.478 }, { 0.840, -0.538, -0.908 }, { -1.122, -0.284, 0.114 }, { 1.122, -0.284, 0.114 }, { -0.840, -0.538, -0.908 }, { -1.102, -0.540, -0.889 }, { 1.122, -0.284, 0.032 }, { -1.122, -1.104, 0.358 }, { -1.110, -1.120, 0.478 }, { 1.112, -1.120, 0.476 }, { 1.102, -0.978, -0.720 }, { -1.102, -0.978, -0.720 }, { 1.100, -0.760, -0.862 }, { -1.102, -0.759, -0.859 }, { -1.099, -0.543, -0.892 }, { 1.122, -1.104, 0.358 }, { 1.102, -1.097, -0.471 }, { 0.840, -0.766, -0.877 }, { -1.102, -1.097, -0.471 }, { -0.840, -0.766, -0.877 }, { 0.840, -0.992, -0.733 }, { -0.840, -0.992, -0.733 }, { -1.110, -1.122, 0.190 }, { 1.110, -1.122, 0.190 }, { -0.840, -1.114, -0.479 }, { 0.840, -1.114, -0.479 } },
    { { 0.367, 0.085, -0.458 }, { -0.367, 0.085, 0.046 }, { 0.367, 0.085, -0.550 }, { 0.367, 0.085, 0.046 }, { -0.367, 0.085, -0.550 }, { -1.508, -0.510, 0.134 }, { 0.367, 0.082, 0.052 }, { 1.508, -0.510, -0.638 }, { 0.367, 0.082, -0.556 }, { -1.508, -0.510, -0.638 }, { -0.367, 0.082, 0.052 }, { -0.367, 0.082, -0.556 }, { 1.508, -0.510, 0.134 }, { 1.512, -0.514, 0.134 }, { -1.512, -0.514, -0.638 }, { 1.512, -0.514, -0.638 }, { -1.512, -0.514, 0.134 }, { -1.508, -0.514, -0.642 }, { 1.508, -0.514, -0.642 }, { 1.508, -0.514, 0.138 }, { -1.508, -0.514, 0.138 }, { -0.367, 0.023, -0.592 }, { -0.367, 0.023, 0.088 }, { 0.367, 0.023, 0.088 }, { 0.367, 0.023, -0.592 }, { -1.497, -0.693, -0.691 }, { 0.367, 0.016, 0.090 }, { 1.497, -0.693, -0.691 }, { 1.497, -0.693, 0.187 }, { -1.497, -0.693, 0.187 }, { -1.408, -0.725, -0.706 }, { 1.500, -0.693, 0.184 }, { 1.500, -0.693, -0.688 }, { -1.408, -0.725, 0.202 }, { 1.408, -0.725, 0.202 }, { -1.500, -0.693, -0.688 }, { -1.500, -0.693, 0.184 }, { 1.408, -0.725, -0.706 }, { 1.512, -0.836, 0.173 }, { -1.512, -0.836, 0.173 }, { 1.497, -0.877, -0.697 }, { 1.497, -0.877, 0.193 }, { -1.512, -0.836, -0.677 }, { 1.512, -0.836, -0.677 }, { -1.497, -0.877, 0.193 }, { -1.497, -0.877, -0.697 }, { 1.500, -0.879, 0.190 }, { -1.417, -0.740, 0.202 }, { -1.500, -0.879, 0.190 }, { -1.500, -0.879, -0.694 }, { 1.500, -0.879, -0.694 }, { 1.500, -0.896, -0.677 }, { -1.500, -0.896, 0.173 }, { 1.500, -0.896, 0.173 }, { -1.500, -0.896, -0.677 }, { -1.497, -0.882, 0.191 }, { 1.497, -0.882, -0.695 }, { 1.497, -0.882, 0.191 }, { -1.497, -0.882, -0.695 }, { 1.497, -0.898, 0.175 }, { 1.497, -0.898, -0.679 }, { -1.497, -0.898, 0.175 }, { -1.497, -0.898, -0.679 } },
}
local NAMES = { "GRAVSKOPA", "PLANERINGSSKOPA", "AVJAMNINGSBALK" }
local STEP, DEEPEST = 5, 400                             -- cm
local EARLY, SOFT, CREEP = 0.01, 0.60, 0.0               -- m fore malet, s bromstid, m/s vid malet
local LEAD = 0.35                                        -- s: sa langt fram raknas skarets verkliga fart, for cylindrarna slapar i spelet
-- reglage, leder, fart i grader/s vid fullt utslag (samma som i ec300.toml), mjukhet vid start och stopp
local MOVES = {
    { "boom_ctrl", { "boom" }, 14, 4.0, 6.0 },
    { "arm_ctrl", { "arm" }, 27, 5.5, 7.5 },
    { "bucket_ctrl", { "curl" }, 50, 9.0, 12.0 },
    { "tilt_ctrl", { "tilt" }, 26, 6.0, 9.0 },
    { "rotor_ctrl", { "rotor", "rotor_b", "rotor_c" }, 60, 6.0, 9.0 },
}
local SWING = { "swing", { "slew", "slew_b", "slew_c" }, 36, 2.6, 4.0 }

local st = { tool = 1, goal = 100, stop = false, zero = nil, held = 0, near = false }

local function finite(n) return type(n) == "number" and n == n and math.abs(n) < math.huge end
local function clamp(n, a, b) return math.max(a, math.min(b, n)) end
local test = { rows = {} }                               -- sjalvtestet, langre ner. test.lev ersatter forarens spakar medan det gar
local function hand(name)                                -- forarens egen spak
    local v = machine.lever(name)
    if not finite(v) or math.abs(v) < 0.035 then return 0 end
    return clamp(v, -1, 1)
end
local function lever(name)
    if test.lev then return test.lev[name] or 0 end
    return hand(name)
end

-- Mjuk start och mjukt stopp: farten foljer spaken utan ryck. De tva sista talen ovan ar hur snabbt (1/s) vid start och stopp.
-- Utan det lyfter armens egen tyngd larverna fran marken varje gang en rorelse borjar eller slutar.
local flow = {}
local function soften(move, target, dt, calm)
    local f = flow[move[1]]
    if not f then
        f = { u = 0, v = 0 }
        flow[move[1]] = f
    end
    local w = target * f.u >= 0 and math.abs(target) < math.abs(f.u) and move[5] or move[4]
    w = w * (calm or 1)
    local left = math.min(dt, 0.1)
    while left > 1e-6 do
        local h = math.min(left, 0.01)
        f.v = f.v + (w * w * (target - f.u) - 2 * w * f.v) * h
        f.u = f.u + f.v * h
        left = left - h
    end
    if target == 0 and math.abs(f.u) < 0.004 and math.abs(f.v) < 0.03 then f.u, f.v = 0, 0 end
    return clamp(f.u, -1, 1)
end

-- Spelet kastar meddelanden som kommer inom 1 s fran forra. Det senaste vantar pa sin tur.
local note = { wait = 0 }
local function talk(dt)
    note.wait = math.max(0, note.wait - dt)
    if not note.text and note.wait == 0 and test.rows[1] then note.text = table.remove(test.rows, 1) end
    if note.text and note.wait == 0 then
        if machine.toast then machine.toast(note.text) end
        note.text, note.wait = nil, 1.1
    end
end

-- Kedjan utifran och in. sign: ledens axel ar minus x, plus x, plus z och minus y.
local CHAIN = {
    { "rotor", ROTOR, "y", -1 }, { "tilt", TILT, "z", 1 }, { "curl", CURL, "x", 1 }, { "arm", ARM, "x", -1 }, { "boom", BOOM, "x", -1 },
}
local ORDER = { boom_ctrl = 5, arm_ctrl = 4, bucket_ctrl = 3, tilt_ctrl = 2, rotor_ctrl = 1 }

local function angles()
    local q = {}
    for i, link in ipairs(CHAIN) do
        local v
        if link[1] == "rotor" then
            local a, b, c = machine.joint("rotor"), machine.joint("rotor_b"), machine.joint("rotor_c")
            if finite(a) and finite(b) and finite(c) then v = a + b + c end
        else
            v = machine.joint(link[1])
        end
        if not finite(v) then return nil end
        q[i] = v * link[4]
    end
    return q
end

-- Ledernas verkliga fart i grader/s, utjamnad.
local pace = {}
local function clock(q, dt)
    for k, v in ipairs(q) do
        local old = pace[k]
        if old then old.v, old.at = old.v + ((v - old.at) / dt - old.v) * math.min(1, dt / 0.05), v else pace[k] = { at = v, v = 0 } end
    end
end

-- Spelet stoppar skriptet efter 10000 avbrott per steg: varje loopvarv, anrop och retur raknas. Darfor ar raknandet harifran till
-- och med brake utskrivet, utan sma funktioner och inre loopar over skopans punkter. tests/test_ec300.py, test_budget, vaktar det.
-- Lodlinjen foljs inat genom kedjan i stallet for att varje punkt foljs utat: a, b, c ar hur mycket hojden andras per meter i x, y, z,
-- och d ar resten. Raden for led k sager detsamma om hojdandringen per grad i den leden.
local TURN = { { 1, 1, 1, 1, 1 }, { 1, 1, 1, 1, 1 } }   -- cos och sin for varje led i det har steget
local function trace(q, lx, ly, lz, plain)            -- plain: bara hojden, inte raderna for lederna
    local cs, sn, rows = TURN[1], TURN[2], {}
    for i = 1, 5 do
        local r = math.rad(q[i])
        cs[i], sn[i] = math.cos(r), math.sin(r)
    end
    -- lodlinjen (a, b, c) sedd fran varje led, inifran och ut
    local a, b, c, d = lx, ly, lz, 0
    for i = 5, 1, -1 do
        local link, co, si = CHAIN[i], cs[i], sn[i]
        local o, axis, g = link[2], link[3], math.rad(link[4])
        local ox, oy, oz = o[1], o[2], o[3]
        -- hojden efter vridningen = a x' + b y' + c z' + d. Derivatan per grad: samma vrids 90 grader till
        local na, nb, nc, ta, tb, tc
        if axis == "x" then
            na, nb, nc = a, b * co + c * si, c * co - b * si
            ta, tb, tc = 0, nc * g, -nb * g
        elseif axis == "y" then
            na, nb, nc = a * co - c * si, b, a * si + c * co
            ta, tb, tc = -nc * g, 0, na * g
        else
            na, nb, nc = a * co + b * si, b * co - a * si, c
            ta, tb, tc = nb * g, -na * g, 0
        end
        d = d + (a - na) * ox + (b - nb) * oy + (c - nc) * oz
        -- raderna for lederna narmare maskinen ska ocksa ga genom den har vridningen
        for k = plain and i or 5, i + 1, -1 do
            local w = rows[k]
            local wa, wb, wc = w[1], w[2], w[3]
            local xa, xb, xc
            if axis == "x" then
                xa, xb, xc = wa, wb * co + wc * si, wc * co - wb * si
            elseif axis == "y" then
                xa, xb, xc = wa * co - wc * si, wb, wa * si + wc * co
            else
                xa, xb, xc = wa * co + wb * si, wb * co - wa * si, wc
            end
            w[4] = w[4] + (wa - xa) * ox + (wb - xb) * oy + (wc - xc) * oz
            w[1], w[2], w[3] = xa, xb, xc
        end
        rows[i] = { ta, tb, tc, -(ta * ox + tb * oy + tc * oz) }
        a, b, c = na, nb, nc
    end
    return { a, b, c, d }, rows
end

-- Skarets lagsta punkt i varlden, och for varje punkt hojden foljd av hojdandringen per grad for varje led.
local function survey(dt)
    local q = angles()
    if not q then return nil end
    clock(q, dt)
    local ok, height, up, forward = pcall(function()
        local house = machine.body("house")
        return machine.body("rot_c"):position().y, house:up(), house:forward()
    end)
    if not ok or not finite(height) then return nil end
    -- varldens lodlinje i overbyggnadens axlar: vanster = upp x framat
    local h, r = trace(q, up.z * forward.x - up.x * forward.z, up.y, forward.y)
    local r1, r2, r3, r4, r5 = r[1], r[2], r[3], r[4], r[5]
    local a, b, c = h[1], h[2], h[3]
    local a1, b1, c1, a2, b2, c2, a3, b3, c3 = r1[1], r1[2], r1[3], r2[1], r2[2], r2[3], r3[1], r3[2], r3[3]
    local a4, b4, c4, a5, b5, c5 = r4[1], r4[2], r4[3], r5[1], r5[2], r5[3]
    local bx, by, bz = BAR[1], BAR[2], BAR[3]
    local o1, o2, o3 = a1 * bx + b1 * by + c1 * bz + r1[4], a2 * bx + b2 * by + c2 * bz + r2[4], a3 * bx + b3 * by + c3 * bz + r3[4]
    local o4, o5 = a4 * bx + b4 * by + c4 * bz + r4[4], a5 * bx + b5 * by + c5 * bz + r5[4]
    -- position() ar maskinens nollpunkt sa som den foljer med kroppen, inte kroppens egen punkt. Darfor laggs vagen till
    -- fastet till. Hojden tas fran rotorn, for fastet glappar en halv grad och det blir 5 cm pa den langa vagen. Glappet laggs pa skaret.
    local slack = machine.joint("grip")
    slack = finite(slack) and math.rad(slack) or 0
    height = height + a * bx + b * by + c * bz
    local low, points = math.huge, {}
    for i, e in ipairs(TOOLS[st.tool]) do
        local x, y, z = e[1], e[2] + e[3] * slack, e[3] - e[2] * slack
        local v = height + a * x + b * y + c * z
        points[i] = {
            v, o1 + a1 * x + b1 * y + c1 * z, o2 + a2 * x + b2 * y + c2 * z, o3 + a3 * x + b3 * y + c3 * z,
            o4 + a4 * x + b4 * y + c4 * z, o5 + a5 * x + b5 * y + c5 * z,
        }
        if v < low then low = v end
    end
    if not finite(low) then return nil end
    -- fastets avstand fran svangkransens mitt: samma vag, men med x och z i stallet for lodlinjen
    local hx, hz = trace(q, 1, 0, 0, true), trace(q, 0, 0, 1, true)
    local rx, rz = hx[1] * bx + hx[2] * by + hx[3] * bz + hx[4], hz[1] * bx + hz[2] * by + hz[3] * bz + hz[4]
    return low, points, math.sqrt(rx * rx + rz * rz)
end

-- Minskar bara de rorelser som for en punkt for fort mot golvet. Uppat ar alltid fritt.
-- Ett lyft raknas bara om leden verkligen ror sig, inte ar pa vag in i sitt andlage, och aldrig for mer an LIFT m/s:
-- tar lyftet slut hinner den sankande cylindern annars en bit till innan den star.
local LIFT = 0.6
local ENDS = { false, { -45.0, 45.0 }, { -70.2, 104.8 }, { -26.0, 104.0 }, { -84.0, 23.0 } }
local function lifting(k)            -- ledens fart uppat eller nedat, noll om den snart ar i andlaget
    local v, a, ends = pace[k].v * CHAIN[k][4], pace[k].at * CHAIN[k][4], ENDS[k]
    if ends and (a + v * 0.6 > ends[2] or a + v * 0.6 < ends[1]) then return 0 end
    return v
end
local function speed(point)         -- punktens verkliga fart uppat, m/s
    local v = 0
    for k = 1, #CHAIN do v = v + pace[k].v * CHAIN[k][4] * point[1 + k] end
    return v
end
local function brake(want, points, floor)
    local asked = {}
    for i = 1, #MOVES do asked[i] = want[i] end
    -- rorelse 1 till 5 ar bom, sticka, skopa, tilt och rotor, och de ligger pa plats 6 till 2 i punkten (ORDER)
    local v1, v2, v3 = pace[5].v * CHAIN[5][4], pace[4].v * CHAIN[4][4], pace[3].v * CHAIN[3][4]
    local v4, v5 = pace[2].v * CHAIN[2][4], pace[1].v * CHAIN[1][4]
    local l1, l2, l3, l4, l5 = lifting(5), lifting(4), lifting(3), lifting(2), lifting(1)
    for _ = 1, 4 do
        local share, tight = { 1, 1, 1, 1, 1 }, false
        local w1, w2, w3 = want[1] * MOVES[1][3], want[2] * MOVES[2][3], want[3] * MOVES[3][3]
        local w4, w5 = want[4] * MOVES[4][3], want[5] * MOVES[5][3]
        for _, point in ipairs(points) do
            local p1, p2, p3, p4, p5 = point[6], point[5], point[4], point[3], point[2]
            local fall = v1 * p1 + v2 * p2 + v3 * p3 + v4 * p4 + v5 * p5
            local allowed = (point[1] + (fall < 0 and fall or 0) * LEAD - floor - EARLY) / SOFT
            if allowed < CREEP then allowed = CREEP end
            local down, up = 0, 0
            local d1, d2, d3, d4, d5 = w1 * p1, w2 * p2, w3 * p3, w4 * p4, w5 * p5
            local u1, u2, u3, u4, u5 = l1 * p1, l2 * p2, l3 * p3, l4 * p4, l5 * p5
            if d1 < 0 then down = down - d1 elseif u1 > 0 then up = up + (u1 < d1 and u1 or d1) end
            if d2 < 0 then down = down - d2 elseif u2 > 0 then up = up + (u2 < d2 and u2 or d2) end
            if d3 < 0 then down = down - d3 elseif u3 > 0 then up = up + (u3 < d3 and u3 or d3) end
            if d4 < 0 then down = down - d4 elseif u4 > 0 then up = up + (u4 < d4 and u4 or d4) end
            if d5 < 0 then down = down - d5 elseif u5 > 0 then up = up + (u5 < d5 and u5 or d5) end
            if up > LIFT then up = LIFT end
            if down > allowed + up + 1e-4 then
                tight = true
                local s = (allowed + up) / down
                if d1 < 0 and s < share[1] then share[1] = s end
                if d2 < 0 and s < share[2] then share[2] = s end
                if d3 < 0 and s < share[3] then share[3] = s end
                if d4 < 0 and s < share[4] then share[4] = s end
                if d5 < 0 and s < share[5] then share[5] = s end
            end
        end
        for i = 1, #MOVES do want[i] = want[i] * share[i] end
        if not tight then break end
    end
    for i = 1, #MOVES do
        if asked[i] ~= 0 and want[i] / asked[i] < 0.6 then return true end
    end
    return false
end

-- For djupt anda (slap, eller maskinen sjonk): bommen lyfter mjukt tillbaka till malet medan foraren ror nagot reglage.
-- Star skopan langt under malet var stoppet av nar det gravdes, och da lamnas den i fred.
local rescue = false
local function restore(points, floor)
    local worst
    for _, point in ipairs(points) do
        if not worst or point[1] < worst[1] then worst = point end
    end
    local deep, slope = floor - worst[1], worst[1 + ORDER.boom_ctrl]
    if deep > 0.015 then rescue = true elseif deep < 0.004 then rescue = false end
    if not rescue or deep > 0.25 or slope < 0.02 then return 0 end
    return clamp((deep - math.max(0, speed(worst)) * LEAD) / 0.7, 0, 0.25) / (MOVES[1][3] * slope)
end

-- Displayen far sina varden som vinklar pa sma dolda leder, for skripten delar inga variabler.
local function send(name, target)
    local value = machine.joint("show_" .. name)
    if not finite(value) then return end
    local e = clamp(target, -99, 99) - value
    machine.ram("send_" .. name):ask(math.abs(e) < 0.03 and 0 or clamp(e / 4, -1, 1), 1)
end

local function goal(by)
    st.goal = clamp(st.goal + by, STEP, DEEPEST)
    note.text = "MALDJUP " .. st.goal .. " CM"
end

local function buttons(low, dt)
    if machine.pressed("depth_tool") then
        -- nollan ar en hojd i varlden, sa den galler aven nar redskapet byts
        st.tool = st.tool % #TOOLS + 1
        note.text = "REDSKAP: " .. NAMES[st.tool]
    end
    if machine.pressed("depth_zero") then
        if low then
            st.zero = low
            note.text = "NOLLAT. MALDJUP " .. st.goal .. " CM"
        else
            note.text = "KAN INTE NOLLA: spelet lamnar inget lage"
        end
    end
    if machine.pressed("depth_stop") then
        if not st.zero then
            note.text = "NOLLA FORST: stall skaret mot marken och tryck 0"
        else
            st.stop = not st.stop
            note.text = st.stop and "DJUPSTOPP PA: " .. st.goal .. " CM" or "DJUPSTOPP AV"
        end
    end
    local v = lever("depth_goal")
    if v == 0 then
        st.held = 0
    else
        if st.held == 0 then goal(v > 0 and STEP or -STEP) end
        st.held = st.held + dt
        if st.held > 0.55 then
            st.held = 0.43
            goal(v > 0 and STEP or -STEP)
        end
    end
end

-- Home staller tilt och rotor rakt: ingen tilt, oppningen mot hytten. Rotorn tar narmaste vagen, -180 och 180 ar samma lage.
local square = { on = false, time = 0, still = 0 }
local SPINS = { "rotor", "rotor_b", "rotor_c" }
local function straighten(dt)
    if machine.pressed("tool_square") then
        square.on, square.time, square.still = not square.on, 0, 0
        note.text = square.on and "RATAR UPP SKOPA OCH ROTOR" or "RAK SKOPA AVBRUTEN"
    end
    if not square.on then return nil end
    if lever("tilt_ctrl") ~= 0 or lever("rotor_ctrl") ~= 0 then
        square.on = false
        note.text = "RAK SKOPA AVBRUTEN"
        return nil
    end
    local tilt, sum = machine.joint("tilt"), 0
    for _, n in ipairs(SPINS) do sum = sum + (finite(machine.joint(n)) and machine.joint(n) or 0 / 0) end
    if not finite(tilt) or not finite(sum) then
        square.on = false
        return nil
    end
    local off = (sum < 0 and -180 or 180) - sum
    square.time = square.time + dt
    square.still = math.abs(tilt) < 0.7 and math.abs(off) < 1.5 and square.still + dt or 0
    if square.still > 0.4 or square.time > 15 then
        note.text = square.still > 0.4 and "SKOPA OCH ROTOR AR RAKA" or "RAK SKOPA: kom inte hela vagen"
        square.on = false
        return nil
    end
    local even = {}         -- de tre rotorlederna delar lika pa vridningen
    for i, n in ipairs(SPINS) do even[i] = clamp((sum / 3 - machine.joint(n)) / 20, -0.3, 0.3) end
    return clamp(-tilt / (26 * 1.1), -1, 1), clamp(off / (60 * 1.1), -1, 1), even
end

-- Plan botten (7): foraren drar stickan, bommen haller skaret pa samma hojd i varlden och skopan behaller sin vinkel.
-- Bomspaken styr alltid for hand. Nar skaret ar tillbaka vid nivan tar automatiken over igen.
local flat = { on = false }
local ARM_MOST, GRIP = 0.62, 0.20          -- hogsta fart pa stickan sa att bommen hinner med, m fran nivan dar den tar tag
local function flatOff(text)
    if flat.on then note.text = text end
    flat.on, flat.level, flat.pitch, flat.live = false, nil, nil, false
end
local function flatKey(low)
    if not machine.pressed("flat_floor") then return end
    if flat.on then return flatOff("PLAN BOTTEN AV") end
    if not low then
        note.text = "PLAN BOTTEN: laget saknas"
        return
    end
    st.zero = st.zero or low
    local goal = st.zero - st.goal / 100
    flat.on, flat.pitch = true, nil
    flat.level = st.stop and math.abs(low - goal) < 0.12 and goal or low
    note.text = "PLAN BOTTEN PA: " .. math.floor((st.zero - flat.level) * 100 + 0.5) .. " CM. Dra stickan"
end
local function level(want, points, dt)
    flat.live = false
    if not flat.on then return end
    local arm = want[2]
    local low = points[1]
    for _, p in ipairs(points) do
        if p[1] < low[1] then low = p end
    end
    local off = flat.level - low[1]
    if lever("boom_ctrl") ~= 0 or math.abs(arm) < 0.01 or math.abs(off) > GRIP then
        flat.pitch, flat.sum = nil, 0
        return
    end
    local boom, stick, curl = low[1 + ORDER.boom_ctrl], low[1 + ORDER.arm_ctrl], low[1 + ORDER.bucket_ctrl]
    if boom < 0.03 then return end                              -- skaret ar for nara bommens fot for att den ska kunna lyfta det
    flat.live = true
    -- skopans vinkel mot overbyggnaden = skopa - sticka - bom
    local pitch = machine.joint("curl") - machine.joint("arm") - machine.joint("boom")
    local free = lever("bucket_ctrl") ~= 0 or math.abs(want[3]) > 0.02 and not flat.pitch
    if free then flat.pitch = nil elseif not flat.pitch then flat.pitch = pitch end
    local ends, angle = ENDS[ORDER.bucket_ctrl], machine.joint("curl")
    local held = flat.pitch                                     -- i skopans andlage gar vinkeln inte att halla langre
    if ends and (angle < ends[1] + 1.5 or angle > ends[2] - 1.5) then held = nil end
    local fix = clamp((off - speed(low) * LEAD) / 0.6 + (flat.sum or 0), -0.15, 0.25)     -- m/s tillbaka till nivan
    flat.sum = clamp((flat.sum or 0) + off * dt * 0.9, -0.12, 0.12)              -- tar bort den drift som slapet ger
    local turn = held and clamp((flat.pitch - pitch) / 0.8, -8, 8) or 0
    local other = 0
    for i = 4, 5 do other = other + want[i] * MOVES[i][3] * low[1 + ORDER[MOVES[i][1]]] end
    -- farter i grader/s: a sticka, b bom, c skopa. Med hallen vinkel ar c = a + b + turn, och skarets hojd ska andras med fix.
    local function solve(a)
        local b, c
        if held then
            b = (fix - other - a * stick - (a + turn) * curl) / (boom + curl)
            c = a + b + turn
        else
            c = want[3] * MOVES[3][3]
            b = (fix - other - a * stick - c * curl) / boom
        end
        return b, c
    end
    if held and boom + curl < 0.03 then held = nil end
    local a = clamp(arm, -ARM_MOST, ARM_MOST) * MOVES[2][3]
    local b, c = solve(a)
    for i = 1, 8 do                                              -- hinner inte bommen eller skopan med gar stickan langsammare
        if math.abs(b) <= 0.9 * MOVES[1][3] and math.abs(c) <= 0.9 * MOVES[3][3] then break end
        a = i == 8 and 0 or a * 0.7
        b, c = solve(a)
    end
    want[1], want[2], want[3] = clamp(b / MOVES[1][3], -1, 1), a / MOVES[2][3], clamp(c / MOVES[3][3], -1, 1)
end

-- Sjalvtest (T): samma rorelser varje gang, sa att tva versioner gar att jamfora i loggen. Avbryts sa fort foraren ror nagot.
-- GUNG ar hur mycket overbyggnaden lutar fram och tillbaka fran det att skriptet slutat ge fart, KVAR detsamma under den sista
-- sekunden, SKOPA hur mycket redskapsfastet ror sig i hojdled och STILL nar lutningen stannat inom REST grader fran slutlaget.
-- Djupstoppet provas i luften, 1,2 m under dar skopan ar da.
local HANDS = { "swing", "arm_ctrl", "boom_ctrl", "bucket_ctrl", "tilt_ctrl", "rotor_ctrl", "track_l", "track_r", "depth_goal" }
local KEYS = { "self_test", "dig_test", "depth_zero", "depth_stop", "depth_tool", "flat_floor", "tool_square", "lock" }
local WATCH, REST, DROP = 4, 0.05, 1.2                   -- s, grader, m
local PLAN = {
    { pose = { boom = 8 }, least = true },               -- forst upp, sa att skopan gar fritt nar resten rattas
    { pose = { boom = 8, arm = 0, curl = 0, tilt = 0 } },
    { pose = { boom = 3, arm = 0, curl = 0, tilt = 0 } },
    { name = "VILA", time = 2 },
    { name = "BOM", lever = "boom_ctrl", push = 1, time = 1.0 },
    { name = "STICKA", lever = "arm_ctrl", push = 1, time = 0.8 },
    { name = "SVANG", lever = "swing", push = 1, time = 1.2 },
    { name = "SVANG TILLBAKA", lever = "swing", push = -1, time = 1.2 },
    { name = "DJUP", lever = "boom_ctrl", push = -1, time = 10, depth = true },
}
-- Gravprov (6): sex tag i marken med djupstoppet pa, mal GOAL cm under planet som larverna star pa. Bommen sanks lugnt tills
-- skaret tar mark, sedan skar skopan sig ner medan stickan dras in. Trycks den rakt ner lyfter bottenplaten maskinen i stallet.
-- Skopan toms 70 grader at sidan. Efter sista taget ligger skaret kvar mot botten, sa att en F8-dump kan jamforas med raden NOLLA.
local TAKES, TOUCH, HEAVY, LIFTED = 6, 0.5, 1.5, 2.5     -- grader: skaret tar mark, skar inte djupare, ta ett tunnare tag
local CUT, SINK = 0.35, 0.14                             -- m: djupaste skar per tag, m/s ner under draget
local MOVE, NEXT = 4, 0.03                               -- har fyra tag inte natt malet flyttas det till NEXT m under botten
local GOAL, TIP, LEAN = 50, 5, 8                         -- cm, storsta lutning vid start och storsta andring under provet i grader
local DIG = {
    { pose = { boom = 8 }, least = true },
    { square = true },
    { pose = { boom = 4, arm = 40, curl = 8, slew = 0 } },
}
for i = 1, TAKES do
    DIG[#DIG + 1] = { dig = i, push = { boom_ctrl = -0.3 }, time = 14, still = true, first = true }
    DIG[#DIG + 1] = { dig = i, push = { arm_ctrl = -0.55 }, time = 14, reach = 5.3, drag = true, last = i == TAKES }
    if i < TAKES then
        DIG[#DIG + 1] = { dig = i, push = { bucket_ctrl = 1, boom_ctrl = 0.25 }, time = 2.2, last = true }
        DIG[#DIG + 1] = { pose = { boom = 8, curl = 70 }, near = 4 }
        DIG[#DIG + 1] = { pose = { boom = 8, arm = 25, slew = 70 }, near = 4 }
        DIG[#DIG + 1] = { pose = { boom = 8, arm = 25, curl = -62, slew = 70 }, near = 4, hold = 1.2 }
        DIG[#DIG + 1] = { pose = { boom = 8, arm = 40, curl = 8, slew = 0 }, near = 2 }
        DIG[#DIG + 1] = { pose = { boom = 4, arm = 40, curl = 8, slew = 0 } }
    end
end
DIG[#DIG + 1] = { rest = 3 }
local AXES = { { "boom", "boom_ctrl", 14 }, { "arm", "arm_ctrl", 27 }, { "curl", "bucket_ctrl", 50 }, { "tilt", "tilt_ctrl", 26 } }

local function testRow(text) test.rows[#test.rows + 1] = text end
local function testEnd(text)
    if test.old then st.zero, st.goal, st.stop = test.old[1], test.old[2], test.old[3] end
    test.lev, test.old, test.log, test.freed, test.mark = nil, nil, nil, nil, nil
    square.on, flat.on = false, false
    if text then note.text = text end
end
local function testNext()
    test.at, test.time, test.calm, test.log = test.at + 1, 0, 0, nil
    test.lev = {}
end
local function idle()                                    -- skriptet ger ingen fart langre
    for _, f in pairs(flow) do
        if f.u ~= 0 or f.v ~= 0 then return false end
    end
    return true
end
local function side(cm) return string.format("%.1f CM %s MALET", math.abs(cm), cm < 0 and "UNDER" or "OVER") end
-- Yttervardena samlas under matningen, sa att sammanstallningen inte blir ett enda tungt steg.
local function watch(x, z, y, t)
    local log = test.log
    log[#log + 1] = { x, z, t }
    for i = t >= WATCH - 1 and 2 or 1, 1, -1 do          -- 1 ar hela matningen, 2 den sista sekunden
        local b = test.box[i]
        if not b then
            test.box[i] = { x, x, z, z, y, y, x, z, 1 }
        else
            if x < b[1] then b[1] = x elseif x > b[2] then b[2] = x end
            if z < b[3] then b[3] = z elseif z > b[4] then b[4] = z end
            if y < b[5] then b[5] = y elseif y > b[6] then b[6] = y end
            b[7], b[8], b[9] = b[7] + x, b[8] + z, b[9] + 1
        end
    end
end
local function report(part)
    local all, tail = test.box[1], test.box[2]
    local mx, mz, still = tail[7] / tail[9], tail[8] / tail[9], 0
    for _, r in ipairs(test.log) do
        local x, z = r[1] - mx, r[2] - mz
        if x * x + z * z > REST * REST then still = r[3] end
    end
    testRow(string.format("TEST %s: GUNG %.2f GRADER, KVAR %.2f", part.name, math.sqrt((all[2] - all[1]) ^ 2 + (all[4] - all[3]) ^ 2), math.sqrt((tail[2] - tail[1]) ^ 2 + (tail[4] - tail[3]) ^ 2)))
    testRow(string.format("TEST %s: SKOPA %.1f CM, ", part.name, (all[6] - all[5]) * 100) .. (still > WATCH - 0.5 and "EJ STILL" or string.format("STILL %.1f S", still)))
    if part.depth then
        testRow("TEST DJUP: LAGST " .. side((test.low - test.floor) * 100))
        testRow("TEST DJUP: SLUT " .. side((test.now - test.floor) * 100))
    end
end

-- Svangkransens tre leder ihop, i grader.
local function slewed()
    local a, b, c = machine.joint("slew"), machine.joint("slew_b"), machine.joint("slew_c")
    return finite(a) and finite(b) and finite(c) and a + b + c or nil
end
-- Ett tag i marken: spakarna halls tills skaret star stilla, armen ar inne eller tiden ar slut. Rorelsen slapps sedan mjukt.
local function digging(part, low, reach, up, dt)
    if part.first and test.time <= dt then
        test.low, test.high, test.lean = low, nil, 0
        test.flat = { x = up.x, y = up.y, z = up.z }     -- larverna satter sig under provet, sa varje tag mats fran sitt eget lage
    end
    test.low = math.min(test.low, low)
    local u = test.flat
    local lean = math.deg(math.acos(clamp(u.x * up.x + u.y * up.y + u.z * up.z, -1, 1)))
    test.lean = math.max(test.lean, lean)
    if part.drag then
        if test.time <= dt then                          -- samma val av niva som tangenten 7 gor
            flat.on, flat.pitch, flat.sum, flat.level = true, nil, 0, math.abs(low - test.floor) < 0.12 and test.floor or low
            test.cut = math.max(test.floor, low - CUT)
        end
        -- nara malet far maskinen inte vila pa skopan: ger jorden efter satter sig maskinen, och skaret foljer med ner
        local calm = low < test.floor + 0.15 and 0.3 or 1
        if lean > LIFTED * calm then
            flat.level = flat.level + 0.12 * dt
        elseif lean < HEAVY * calm and not test.freed then      -- nivan springer aldrig ifran skaret, for da slapper plan botten
            flat.level = math.min(flat.level, math.max(test.cut, low - 0.08, flat.level - SINK * dt))
        end
        -- botten ar det som ligger kvar nar skopan har skurit klart
        if test.low <= test.cut + 0.03 then test.high = math.max(test.high or low, low) end
    end
    if part.first and not test.freed and lean > TOUCH then
        test.freed, test.lev = true, {}                  -- skaret har tagit mark
    elseif not test.freed then
        for n, v in pairs(part.push) do test.lev[n] = v end
        if not test.mark or math.abs(low - test.mark) > 0.004 then test.mark, test.calm = low, 0 else test.calm = test.calm + dt end
        if test.time >= part.time or part.reach and reach <= part.reach or part.still and test.time > 1.5 and test.calm > 0.6 then
            test.freed, test.lev = true, {}
        end
    elseif idle() then
        test.freed, test.mark, flat.on = nil, nil, false
        if part.last then
            local name = "GRAV " .. part.dig
            testRow(name .. ": LAGST " .. side((test.low - test.floor) * 100))
            testRow(test.high and name .. ": BOTTEN UPP TILL " .. side((test.high - test.floor) * 100) or name .. ": INGEN JAMN BOTTEN AN")
            testRow(string.format("%s: MASKINEN LUTADE %.1f GRADER", name, test.lean))
            -- nar tagen inte malet flyttas det till strax under botten, sa att de sista tagen verkligen provar stoppet
            local above = test.low - NEXT - test.floor
            if part.dig == MOVE and above > 0 then
                st.zero, test.floor = st.zero + above, test.floor + above
                testRow(string.format("GRAV: NADDE INTE MALET, DET HOJS %.0f CM", above * 100))
            end
        end
        testNext()
    end
end

local function selfTest(low, reach, dt)
    local start, dig, touched = machine.pressed("self_test"), machine.pressed("dig_test"), false
    start = start or dig
    if not test.lev and not start then return end
    for _, n in ipairs(HANDS) do                         -- samma grans som i hand, utskriven for att halla nere antalet anrop
        local v = machine.lever(n)
        if v and (v >= 0.035 or v <= -0.035) then touched = true end
    end
    if not test.lev then
        if touched or not idle() then
            note.text = "TEST: SLAPP REGLAGEN FORST"
        elseif not low then
            note.text = "TEST: laget saknas"
        elseif dig and st.tool ~= 1 then
            note.text = "GRAVPROV: VALJ GRAVSKOPA MED 8"
        else
            test.plan = dig and DIG or PLAN
            test.old, test.at, test.rows = { st.zero, st.goal, st.stop }, 0, {}
            st.stop, flat.on, square.on = false, false, false
            testNext()
            note.text = (dig and "GRAVPROV STARTAR: " or "TEST STARTAR: ") .. NAMES[st.tool] .. ". ROR INGET"
            if dig then
                -- planet genom larvernas undersida, dar skopan ska ta mark. position() ar maskinens nollpunkt, som ligger just dar.
                local ok, at, up, forward = pcall(function()
                    local house = machine.body("house")
                    return house:position(), house:up(), house:forward()
                end)
                local turned = slewed()
                if not ok or not turned or not finite(at.y) then return testEnd("TEST AVBRUTET: laget saknas") end
                local tip = math.deg(math.acos(clamp(up.y, -1, 1)))
                if tip > TIP then return testEnd(string.format("GRAVPROV: STALL PLANARE, LUTAR %.1f GRADER", tip)) end
                test.up, test.slew = { x = up.x, y = up.y, z = up.z }, turned
                st.zero, st.goal, st.stop = at.y + 7.5 * forward.y, GOAL, true
                test.floor = st.zero - GOAL / 100
            end
        end
        return true
    end
    touched = touched or start
    for i = 3, #KEYS do touched = machine.pressed(KEYS[i]) or touched end
    if touched then
        testEnd("TEST AVBRUTET")
        return true
    end
    local ok, there = pcall(function() return machine.running() and machine.occupied() end)
    if ok and not there then return testEnd("TEST AVBRUTET: MOTORN AV ELLER TOM STOL") end
    local good, up = pcall(function() return machine.body("house"):up() end)
    if not low or not good then return testEnd("TEST AVBRUTET: laget saknas") end

    local part = test.plan[test.at]
    test.time = test.time + dt
    if test.plan == DIG then
        local u = test.up
        if u.x * up.x + u.y * up.y + u.z * up.z < math.cos(math.rad(LEAN)) then return testEnd("TEST AVBRUTET: MASKINEN LYFTER") end
    end
    if part.square then
        if test.time <= dt then square.on, square.time, square.still = true, 0, 0 elseif not square.on then testNext() end
        return
    end
    if part.dig then return digging(part, low, reach, up, dt) end
    if part.rest then
        if test.time >= part.rest then
            testRow("GRAV SLUT: " .. side((low - test.floor) * 100))
            testRow(string.format("GRAV NOLLA: HOJD %.3f M, MAL %d CM", st.zero, GOAL))
            testRow("GRAVPROV KLART. TRYCK F8")
            testEnd()
        end
        return
    end
    if part.pose then
        local set = true
        for _, a in ipairs(AXES) do
            local goal, v = part.pose[a[1]], machine.joint(a[1])
            local e = goal and goal - v or 0
            if part.least then e = math.max(0, e) end
            test.lev[a[2]] = clamp(e / (a[3] * 1.8), -0.6, 0.6)
            set = set and math.abs(e) < (part.near or 1)
        end
        if part.pose.slew then
            local turned = slewed()
            local e = turned and test.slew + part.pose.slew - turned or 0
            test.lev.swing = clamp(e / 75, -0.7, 0.7)
            set = set and math.abs(e) < 2 * (part.near or 1)
        end
        test.calm = set and test.calm + dt or 0
        if test.calm > (part.hold or 0.5) then
            testNext()
            if test.plan == PLAN and not PLAN[test.at].pose then testRow("TEST: STARTLAGET NATT") end
        elseif test.time > 20 then
            testEnd("TEST AVBRUTET: KOM INTE TILL STARTLAGET")
        end
        return
    end
    if part.depth and not test.log and test.time <= dt then
        st.zero, st.goal, st.stop = low - DROP + 1, 100, true
        test.floor, test.low = low - DROP, low
    end
    if part.depth then test.low, test.now = math.min(test.low, low), low end
    if test.log then
        local t = test.time - test.from
        watch(math.deg(up.x), math.deg(up.z), low, t)
        if t >= WATCH then
            report(part)
            if PLAN[test.at + 1] then
                testNext()
            else
                testRow("TEST KLART")
                testEnd()
            end
        end
        return
    end
    -- rorelsen: spaken halls sin tid, vid djupstoppet tills skaret har stannat. Sedan borjar matningen nar skriptet har bromsat klart
    if not test.freed then
        if part.lever then test.lev[part.lever] = part.push end
        if part.depth then
            if not test.mark or math.abs(low - test.mark) > 0.002 then test.mark, test.calm = low, 0 else test.calm = test.calm + dt end
        end
        if test.time >= part.time or part.depth and test.time > 2 and test.calm > 0.7 then test.freed, test.lev = true, {} end
    elseif idle() then
        test.freed, test.mark, test.log, test.box, test.from = nil, nil, {}, {}, test.time
    end
end

-- Larvernas fart for ljudet. Bara nar foraren kor och en stund efter, annars later larverna nar maskinen svanger och graver.
local belt = { left = 0, right = 0, hold = 0 }
local function belts(dt)
    local push = lever("track_l") ~= 0 or lever("track_r") ~= 0
    belt.hold = push and 1.2 or math.max(0, belt.hold - dt)
    local l, r = 0, 0
    if belt.hold > 0 then
        local body = machine.body("chassis")
        local p, f = body:position(), body:forward()
        if belt.p then
            local v = ((p.x - belt.p.x) * f.x + (p.y - belt.p.y) * f.y + (p.z - belt.p.z) * f.z) / dt
            local turn = ((f.x - belt.f.x) * f.z - (f.z - belt.f.z) * f.x) / dt * 1.295          -- vanster ar (f.z, -f.x)
            l, r = v - turn, v + turn
            if not finite(l) or not finite(r) then l, r = 0, 0 end
            if not push and math.max(math.abs(l), math.abs(r)) < 0.08 then l, r = 0, 0 end
        end
        belt.p, belt.f = p, f
    else
        belt.p, belt.f = nil, nil
    end
    local k = 1 - math.exp(-dt / 0.06)
    belt.left, belt.right = belt.left + (clamp(l, -2, 2) - belt.left) * k, belt.right + (clamp(r, -2, 2) - belt.right) * k
    if belt.hold == 0 then belt.left, belt.right = 0, 0 end
    machine.value("belt_l"):set(belt.left)
    machine.value("belt_r"):set(belt.right)
end

function step(dt)
    if not dt or dt <= 0 then return end
    pcall(belts, dt)          -- ljudet far aldrig stoppa styrningen
    local low, points, reach = survey(dt)
    if not selfTest(low, reach, dt) and not test.lev then
        buttons(low, dt)
        flatKey(low)
    end
    local want = {}
    local tilt, spin, even = straighten(dt)
    for i, move in ipairs(MOVES) do
        local ask = tilt and (move[1] == "tilt_ctrl" and tilt or move[1] == "rotor_ctrl" and spin) or lever(move[1])
        want[i] = soften(move, ask, dt)
    end
    -- sidokraften vaxer med rackvidden: langre ut svanger den lugnare och bromsar mjukare
    local out = clamp((5.7 / (reach or 7)) ^ 2, 0.45, 1)
    local turn = soften(SWING, lever("swing") * clamp(5.8 / (reach or 7), 0.6, 1), dt, out)
    st.near = false
    if flat.on and not low then flatOff("PLAN BOTTEN AV: laget saknas") end
    if low then level(want, points, dt) end
    -- Under plan bottens niva slapps skopan aldrig mer an 4 cm, inte ens i armens andlage.
    local least = flat.on and low and flat.level - 0.04 or nil
    if st.stop and st.zero then
        if low then
            local floor, moving = st.zero - st.goal / 100, square.on
            for _, move in ipairs(MOVES) do moving = moving or lever(move[1]) ~= 0 end
            -- Haller plan botten redan nivan vid eller over malet far den skota sig sjalv. Stoppet skulle annars bromsa stickan
            -- innan bommen hunnit borja lyfta, och da kommer ingen av dem igang.
            local held = flat.live and flat.level >= floor - 0.001
            local braked = brake(want, points, held and least or math.max(floor, least or floor))
            st.near = held or braked
            local lift = moving and not held and restore(points, floor) or 0
            if lift > 0 and lift > want[1] then want[1], st.near = lift, true end
        else
            st.stop = false
            note.text = "DJUPSTOPP AV: laget saknas"
        end
    elseif least then
        brake(want, points, least)
    end
    for i, move in ipairs(MOVES) do
        local f = flow[move[1]]
        if math.abs(want[i] - f.u) > 0.02 then f.u, f.v = want[i], 0 end      -- stoppet bromsade: fortsatt darifran
        for k, joint in ipairs(move[2]) do
            machine.ram(joint .. "_ram"):ask(even and move[1] == "rotor_ctrl" and clamp(want[i] + even[k], -1, 1) or want[i], 1)
        end
    end
    for _, joint in ipairs(SWING[2]) do machine.ram(joint .. "_ram"):ask(turn, 1) end
    local depth = st.zero and low and (st.zero - low) * 100 or 0
    local state = not (st.zero and low) and 0 or flat.on and 4 or not st.stop and 1 or (st.near or depth >= st.goal - 4) and 3 or 2
    send("depth", depth * 0.2)
    send("goal", st.goal * 0.2)
    send("code", (st.tool - 1 + 3 * state) * 6)
    talk(dt)
end
