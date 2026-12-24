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
local function lever(name)
    local v = machine.lever(name)
    if not finite(v) or math.abs(v) < 0.035 then return 0 end
    return clamp(v, -1, 1)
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
    if note.text and note.wait == 0 then
        if machine.toast then machine.toast(note.text) end
        note.text, note.wait = nil, 1.1
    end
end

-- Vridning kring en axel genom o: i sidovyn (x), kring skopans langdaxel (z) eller lodrat (y).
local function about(p, o, axis, deg)
    local a = math.rad(deg)
    local c, s = math.cos(a), math.sin(a)
    local x, y, z = p[1] - o[1], p[2] - o[2], p[3] - o[3]
    if axis == "x" then
        y, z = y * c - z * s, y * s + z * c
    elseif axis == "y" then
        x, z = x * c + z * s, z * c - x * s
    else
        x, y = x * c - y * s, x * s + y * c
    end
    return { x + o[1], y + o[2], z + o[3] }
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

-- Punktens plats i overbyggnadens axlar, och hur den ror sig nar varje led vrids en grad.
local function follow(p, q)
    local slopes = {}
    for i, link in ipairs(CHAIN) do
        p = about(p, link[2], link[3], q[i])
        for k = 1, i - 1 do slopes[k] = about(slopes[k], { 0, 0, 0 }, link[3], q[i]) end
        local r = math.rad(link[4])
        local x, y, z = p[1] - link[2][1], p[2] - link[2][2], p[3] - link[2][3]
        slopes[i] = link[3] == "x" and { 0, -z * r, y * r } or link[3] == "y" and { z * r, 0, -x * r } or { -y * r, x * r, 0 }
    end
    return p, slopes
end

-- Skarets lagsta punkt i varlden, och for varje punkt hojden foljd av hojdandringen per grad for varje led.
local function survey(dt)
    local q = angles()
    if not q then return nil end
    clock(q, dt)
    local ok, height, up, forward = pcall(function()
        local house = machine.body("house")
        return machine.body("head"):position().y, house:up(), house:forward()
    end)
    if not ok or not finite(height) then return nil end
    -- varldens lodlinje i overbyggnadens axlar: vanster = upp x framat
    local lx, ly, lz = up.z * forward.x - up.x * forward.z, up.y, forward.y
    local function rise(v) return v[1] * lx + v[2] * ly + v[3] * lz end
    -- Allt ar linjart i punktens plats: rakna for stiftet och en meter at varje hall, resten ar multiplikation.
    local function probe(dx, dy, dz)
        local p, slopes = follow({ BAR[1] + dx, BAR[2] + dy, BAR[3] + dz }, q)
        local out = { rise(p) }
        for k, s in ipairs(slopes) do out[k + 1] = rise(s) end
        return out
    end
    local o, x, y, z = probe(0, 0, 0), probe(1, 0, 0), probe(0, 1, 0), probe(0, 0, 1)
    local low, points = math.huge, {}
    for i, e in ipairs(TOOLS[st.tool]) do
        local v = {}
        for k = 1, #o do v[k] = o[k] + e[1] * (x[k] - o[k]) + e[2] * (y[k] - o[k]) + e[3] * (z[k] - o[k]) end
        v[1] = v[1] + height - o[1]
        points[i] = v
        low = math.min(low, v[1])
    end
    if not finite(low) then return nil end
    local hook = follow(BAR, q)
    return low, points, math.sqrt(hook[1] * hook[1] + hook[3] * hook[3])
end

-- Minskar bara de rorelser som for en punkt for fort mot golvet. Uppat ar alltid fritt.
-- Ett lyft raknas bara om leden verkligen ror sig, inte ar pa vag in i sitt andlage, och aldrig for mer an LIFT m/s:
-- tar lyftet slut hinner den sankande cylindern annars en bit till innan den star.
local LIFT = 0.6
local ENDS = { false, { -45.0, 45.0 }, { -70.2, 104.8 }, { -26.0, 104.0 }, { -84.0, 23.0 } }
local function lifting(k, slope, most)
    local v, a, ends = pace[k].v * CHAIN[k][4], pace[k].at * CHAIN[k][4], ENDS[k]
    if ends and (a + v * 0.6 > ends[2] or a + v * 0.6 < ends[1]) then return 0 end
    return clamp(v * slope, 0, most)
end
local function speed(point)         -- punktens verkliga fart uppat, m/s
    local v = 0
    for k = 1, #CHAIN do v = v + pace[k].v * CHAIN[k][4] * point[1 + k] end
    return v
end
local function brake(want, points, floor)
    local asked = {}
    for i = 1, #MOVES do asked[i] = want[i] end
    for _ = 1, 4 do
        local share, tight = { 1, 1, 1, 1, 1 }, false
        for _, point in ipairs(points) do
            local allowed = math.max(CREEP, (point[1] + math.min(0, speed(point)) * LEAD - floor - EARLY) / SOFT)
            local down, up, part = 0, 0, {}
            for i, move in ipairs(MOVES) do
                local k = ORDER[move[1]]
                part[i] = want[i] * move[3] * point[1 + k]
                if part[i] < 0 then
                    down = down - part[i]
                else
                    up = up + lifting(k, point[1 + k], part[i])
                end
            end
            up = math.min(up, LIFT)
            if down > allowed + up + 1e-4 then
                tight = true
                local s = (allowed + up) / down
                for i = 1, #MOVES do
                    if part[i] < 0 then share[i] = math.min(share[i], s) end
                end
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

function step(dt)
    if not dt or dt <= 0 then return end
    local low, points, reach = survey(dt)
    buttons(low, dt)
    flatKey(low)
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
    if flat.on and low then brake(want, points, flat.level - 0.04) end          -- under nivan slapps skopan aldrig, inte ens i armens andlage
    if st.stop and st.zero then
        if low then
            local floor, moving = st.zero - st.goal / 100, square.on
            for _, move in ipairs(MOVES) do moving = moving or lever(move[1]) ~= 0 end
            st.near = brake(want, points, floor)
            local lift = moving and restore(points, floor) or 0
            if lift > 0 and lift > want[1] then want[1], st.near = lift, true end
        else
            st.stop = false
            note.text = "DJUPSTOPP AV: laget saknas"
        end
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
