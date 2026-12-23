-- Surfplattan: planera en stracka till fots och skicka den till hyveln. Kraver Mod Loader med
-- "extended luau" och tillagget fg2428_plan (tangenterna). Utan dem hander ingenting har.
-- Allt sparas i store, som delas av spelets skript och ligger kvar mellan starterna. Darfor kan
-- surfplattan koras bade fran step och render: den som ar igang tar hand om den.
local plan
do
    local ID = "fg2428_plan"
    local FIELDS = {
        { "lift", "HOJD", 1, -150, 150 }, { "fall", "FALL", 0.005, -0.08, 0.08 },
        { "wide", "BREDD", 0.5, 3, 16 }, { "speed", "FART", 1, 1, 20 }, { "route", "STRACKA", 1, 1, 9 },
    }
    local me = tostring({})
    local clock = os and os.clock
    local cache, info, hold = {}, {}, {}
    local note, noteUntil

    local function get(k, d)
        local v = store.get(ID, k)
        if v == nil then return d end
        return v
    end
    local function key(name) return loader.key_pressed(ID, name) end
    local function now() return clock and clock() or 0 end
    local function whole(v) return math.floor(v + 0.5) end
    local function tell(text) note, noteUntil = text, now() + 4 end
    local function points(r)
        local text = get("r" .. r, "")
        if cache.text ~= text or cache.route ~= r then
            cache.text, cache.route, cache.P, cache.at = text, r, decodeRoute(text), now()
            info = {}
        end
        return cache.P
    end
    local function encode(P)
        local out = {}
        for i, p in ipairs(P) do
            out[i] = string.format("%.2f,%.2f,%.3f,%d,%d,%d,%d", p.x, p.z, p.ground, whole(p.lift), whole(p.fall * 1000), whole(p.wide * 10), whole(p.speed))
        end
        return table.concat(out, ";")
    end
    local function save(r, P) store.set(ID, "r" .. r, #P > 0 and encode(P) or nil) end
    -- Markens hojd, medel over en halvmeter sa att en enda sten inte styr.
    local function groundAt(x, z)
        local sum = 0
        for _, d in ipairs({ { 0, 0 }, { 0.4, 0 }, { -0.4, 0 }, { 0, 0.4 }, { 0, -0.4 } }) do
            local h = terrain and terrain.height(x + d[1], z + d[2])
            if type(h) ~= "number" or h ~= h then return nil end
            sum = sum + h
        end
        return sum / 5
    end
    -- Storsta skarning och fyllning, och ungefarlig volym, over hela bredden.
    local function measure(P)
        local L = buildLine(P)
        local skip = math.max(1, math.ceil(#L / 300))
        local cut, fill, off, on, len = 0, 0, 0, 0, 0
        for i = 1, #L - 1 do
            local a, b = L[i], L[i + 1]
            local dx, dz = b.x - a.x, b.z - a.z
            local d = math.sqrt(dx * dx + dz * dz)
            len = len + d
            if (i - 1) % skip == 0 and d > 1e-6 then
                for k = -2, 2 do
                    local side = k * a.wide / 5
                    local h = terrain and terrain.height(a.x + side * dz / d, a.z - side * dx / d)
                    if type(h) == "number" and h == h then
                        local e = h - a.y - a.fall * side
                        cut, fill = math.max(cut, e), math.max(fill, -e)
                        local area = d * skip * a.wide / 5
                        if e > 0 then off = off + e * area else on = on - e * area end
                    end
                end
            end
        end
        return { len = len, cut = cut, fill = fill, off = off, on = on }
    end
    local function side(f)
        return math.abs(f) < 0.0005 and "PLANT" or string.format("%.1f %% FALLER AT %s", 100 * math.abs(f), f > 0 and "HOGER" or "VANSTER")
    end
    local function value(p, name)
        if name == "lift" then return string.format("%+d CM MOT MARKEN", whole(p.lift)) end
        if name == "fall" then return side(p.fall) end
        if name == "wide" then return string.format("%.1f M", p.wide) end
        return string.format("%d KM/H", whole(p.speed))
    end
    local function mark(r, P, sel)
        local at = loader.player_pos()
        local h = at and groundAt(at.x, at.z)
        if not h then return tell("Ingen mark att mata har") end
        local old = P[sel]
        if old and (at.x - old.x) ^ 2 + (at.z - old.z) ^ 2 < 2.25 then
            old.x, old.z, old.ground = at.x, at.z, h
            tell(string.format("Punkt %d mattes in pa nytt", sel))
        elseif #P >= 80 then
            return tell("Hogst 80 punkter per stracka")
        else
            sel = sel + 1
            table.insert(P, sel, { x = at.x, z = at.z, ground = h, lift = old and old.lift or 0, fall = old and old.fall or 0, wide = old and old.wide or 7, speed = old and old.speed or 5 })
            tell(string.format("Punkt %d satt", sel))
        end
        save(r, P)
        store.set(ID, "sel", sel)
    end
    local function change(r, P, sel, f, dir)
        if f[1] == "route" then
            r = (r - 1 + dir) % 9 + 1
            store.set(ID, "route", r)
            store.set(ID, "sel", #points(r))
            return
        end
        local p = P[sel]
        if not p then return end
        p[f[1]] = math.max(f[4], math.min(f[5], whole(p[f[1]] / f[3] + dir) * f[3]))
        save(r, P)
    end
    -- Ett steg per tryck, sedan upprepning nar tangenten halls.
    local function steps(name, t)
        if key(name) then
            hold[name] = t + 0.45
            return true
        end
        if not clock or not loader.key_held(ID, name) then hold[name] = nil end
        if hold[name] and t >= hold[name] then
            hold[name] = t + 0.08
            return true
        end
        return false
    end
    local function draw(r, P, sel, field, t)
        local function line(n, text) loader.show("fg2428_plan_" .. n, text, 0.6) end
        if #P >= 2 and not info.len and (not clock or t - (cache.at or 0) > 0.4) then info = measure(P) end
        line(1, string.format("SURFPLATTA  STRACKA %d  %d PUNKTER%s", r, #P, info.len and string.format("  %d M", whole(info.len)) or ""))
        local p, q = P[sel], P[sel + 1]
        if p then
            local text = string.format("PUNKT %d", sel)
            if q then
                local d = math.sqrt((q.x - p.x) ^ 2 + (q.z - p.z) ^ 2)
                text = string.format("%s  %d M TILL NASTA, LUTNING %+.1f %%", text, whole(d), 100 * (q.ground + q.lift / 100 - p.ground - p.lift / 100) / math.max(d, 0.1))
            end
            line(2, text)
        else
            line(2, "Ga till vagens borjan och satt forsta punkten (Num 5)")
        end
        for i, f in ipairs(FIELDS) do
            local text = f[1] == "route" and tostring(r) or p and value(p, f[1]) or "-"
            line(2 + i, (i == field and "> " or "   ") .. f[2] .. "  " .. text)
        end
        line(8, info.len and string.format("SKAR HOGST %d CM (%.0f M3), FYLL HOGST %d CM (%.0f M3)", whole(100 * info.cut), info.off, whole(100 * info.fill), info.on) or "")
        line(9, "Num 5 punkt, 4/6 valj, 7/9 falt, 8/2 andra, / till alla, komma ta bort, * till hyveln")
        line(10, note and t < noteUntil and note or "")
        if not loader.marker then return end
        local first = math.max(1, math.min(sel - 15, #P - 30))
        for i = first, math.min(#P, first + 30) do
            local a = P[i]
            loader.marker("fg2428_plan_" .. i, a.x, a.ground + a.lift / 100, a.z, string.format("%s%d  %+d cm", i == sel and "* " or "", i, whole(a.lift)), 0.6)
        end
    end

    plan = function()
        if not (loader and store and loader.key_pressed and loader.show and loader.player_pos) then return end
        if key("surfplatta") then store.set(ID, "open", not get("open", false)) end
        if not get("open", false) then return end
        local t = now()
        if clock then
            local who, when = get("who"), get("when", 0)
            if who ~= me and t >= when and t - when < 0.4 then return end      -- ett annat skript skoter den
            if who ~= me or t - when > 0.15 or t < when then
                store.set(ID, "who", me)
                store.set(ID, "when", t)
            end
        end
        local r, field = get("route", 1), get("field", 1)
        local P = points(r)
        local sel = math.max(math.min(1, #P), math.min(#P, get("sel", #P)))
        local f = FIELDS[field] or FIELDS[1]
        if key("markera") then mark(r, P, sel) end
        if key("forra") then store.set(ID, "sel", math.max(1, sel - 1)) end
        if key("nasta") then store.set(ID, "sel", math.min(#P, sel + 1)) end
        if key("falt fram") then store.set(ID, "field", field % #FIELDS + 1) end
        if key("falt bak") then store.set(ID, "field", (field - 2) % #FIELDS + 1) end
        if steps("upp", t) then change(r, P, sel, f, 1) end
        if steps("ner", t) then change(r, P, sel, f, -1) end
        if key("till alla") and P[sel] and f[1] ~= "route" then
            for _, p in ipairs(P) do p[f[1]] = P[sel][f[1]] end
            save(r, P)
            tell(f[2] .. " lika i alla punkter")
        end
        if key("ta bort") and P[sel] then
            table.remove(P, sel)
            save(r, P)
            store.set(ID, "sel", math.max(0, sel - 1))
            tell(string.format("Punkt %d borttagen", sel))
        end
        if key("ladda") then
            if #P < 2 then
                tell("Minst 2 punkter kravs")
            else
                store.set(ID, "road", encode(P))
                store.set(ID, "roadname", r)
                store.set(ID, "sent", get("sent", 0) + 1)
                tell(string.format("Stracka %d skickad. Satt dig i hyveln och tryck 0 och 9", r))
            end
        end
        r, field = get("route", 1), get("field", 1)
        P = points(r)
        draw(r, P, math.max(math.min(1, #P), math.min(#P, get("sel", #P))), field, t)
    end
end
