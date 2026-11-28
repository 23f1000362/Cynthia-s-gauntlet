"""Matchup-aware policy for Cynthia's Gauntlet (pure Python, no imports).

Based on the organizers' example best_policy.py (type chart / stat tables / damage formula),
extended with species-agnostic duel simulation: every move and every switch is scored by
simulating the head-to-head race (speed, priority, PP, accuracy) against the opponent's
known moves, so it works with any team.
"""

_TC = {
    "normal": (set(), {"rock", "steel"}, {"ghost"}),
    "fire": ({"grass", "ice", "bug", "steel"}, {"fire", "water", "rock", "dragon"}, set()),
    "water": ({"fire", "ground", "rock"}, {"water", "grass", "dragon"}, set()),
    "grass": ({"water", "ground", "rock"}, {"fire", "grass", "poison", "flying", "bug", "dragon", "steel"}, set()),
    "electric": ({"water", "flying"}, {"electric", "grass", "dragon"}, {"ground"}),
    "ice": ({"grass", "ground", "flying", "dragon"}, {"fire", "water", "ice", "steel"}, set()),
    "fighting": ({"normal", "ice", "rock", "dark", "steel"}, {"poison", "flying", "psychic", "bug"}, {"ghost"}),
    "poison": ({"grass"}, {"poison", "ground", "rock", "ghost"}, {"steel"}),
    "ground": ({"fire", "electric", "poison", "rock", "steel"}, {"grass", "bug"}, {"flying"}),
    "flying": ({"grass", "fighting", "bug"}, {"electric", "rock", "steel"}, set()),
    "psychic": ({"fighting", "poison"}, {"psychic", "steel"}, {"dark"}),
    "bug": ({"grass", "psychic", "dark"}, {"fire", "fighting", "poison", "flying", "ghost", "steel"}, set()),
    "rock": ({"fire", "ice", "flying", "bug"}, {"fighting", "ground", "steel"}, set()),
    "ghost": ({"psychic", "ghost"}, {"dark", "steel"}, {"normal"}),
    "dragon": ({"dragon"}, {"steel"}, set()),
    "dark": ({"psychic", "ghost"}, {"fighting", "dark", "steel"}, set()),
    "steel": ({"ice", "rock"}, {"fire", "water", "electric", "steel"}, set()),
}

_OPP = {
    "spiritomb": (125, 112, 128, 112, 128, 55),
    "roserade": (135, 90, 75, 145, 125, 110),
    "gastrodon": (186, 103, 88, 112, 102, 59),
    "lucario": (145, 130, 90, 135, 90, 110),
    "milotic": (170, 80, 99, 120, 145, 101),
    "garchomp": (183, 150, 115, 100, 105, 122),
    "giratina-altered": (225, 120, 140, 120, 140, 110),
}
# (type, category, power, accuracy, priority)
_OPPM = {
    "spiritomb": [("dark", "special", 80, 100, 0), ("ghost", "special", 80, 100, 0)],
    "roserade": [("poison", "special", 90, 100, 0), ("grass", "special", 80, 100, 0)],
    "gastrodon": [("ground", "physical", 100, 100, 0), ("water", "special", 95, 100, 0)],
    "lucario": [("fighting", "special", 90, 100, 0), ("steel", "special", 80, 100, 0), ("normal", "physical", 80, 100, 2)],
    "milotic": [("water", "special", 120, 80, 0), ("ice", "special", 95, 100, 0)],
    "garchomp": [("ground", "physical", 100, 100, 0), ("dragon", "physical", 80, 100, 0), ("rock", "physical", 100, 80, 0)],
    "giratina-altered": [("ghost", "physical", 120, 100, 0), ("fighting", "special", 90, 100, 0),
                         ("ground", "special", 90, 100, 0), ("dragon", "physical", 80, 100, 0)],
}
_SM = {0: 1.0, 1: 1.5, 2: 2.0, 3: 2.5, 4: 3.0, 5: 3.5, 6: 4.0,
       -1: 0.6667, -2: 0.5, -3: 0.4, -4: 0.3333, -5: 0.2857, -6: 0.25}


def _eff(t, defs):
    m = 1.0
    sup, res, imm = _TC.get(t, (set(), set(), set()))
    for d in defs:
        if d in imm:
            return 0.0
        if d in sup:
            m *= 2.0
        elif d in res:
            m *= 0.5
    return m


def _dmg(power, mtype, cat, a_stats, a_types, d_stats, d_types, a_stg=0, d_stg=0, burn=False):
    if power <= 0:
        return 0.0
    e = _eff(mtype, d_types)
    if e <= 0:
        return 0.0
    a = a_stats[0] * _SM.get(a_stg, 1.0)
    d = max(1.0, d_stats[1] * _SM.get(d_stg, 1.0))
    b = (22.0 * power * a / d) / 50.0 + 2.0
    if burn and cat == "physical":
        b *= 0.5
    if mtype in a_types:
        b *= 1.5
    return b * e * 0.925


def _stats_tuple(st, phys):
    # returns (attack_stat_for_cat, defense_stat_for_cat)
    if phys:
        return (st.get("atk", 100), st.get("def", 100))
    return (st.get("spa", 100), st.get("spd", 100))


def _opp_info(opp):
    sp = str(opp.get("species", "")).lower()
    types = opp.get("types", []) or []
    if sp in _OPP:
        hp, atk, df, spa, spd, spe = _OPP[sp]
        moves = _OPPM[sp]
    else:
        hp, atk, df, spa, spd, spe = 150, 105, 100, 105, 100, 100
        moves = [(t, "physical" if atk >= spa else "special", 90, 100, 0) for t in types] or [("normal", "physical", 80, 100, 0)]
    return sp, types, {"hp": hp, "atk": atk, "def": df, "spa": spa, "spd": spd, "spe": spe}, moves


def _my_moves(mon):
    out = []
    for m in mon.get("moves", []) or []:
        if (m.get("pp") or 0) <= 0:
            continue
        out.append(m)
    return out


def _my_dmg(mon, m, opp_types, opp_stats, opp_stg, own_burn):
    power = m.get("power") or 0
    if power <= 0:
        return 0.0
    cat = m.get("category", "physical")
    st = mon.get("stats", {})
    stg = mon.get("stat_stages", {}) or {}
    phys = cat == "physical"
    a_stage = stg.get("attack" if phys else "sp_atk", 0)
    d_stage = (opp_stg or {}).get("defense" if phys else "sp_def", 0)
    a = st.get("atk" if phys else "spa", 100)
    d = opp_stats["def" if phys else "spd"]
    e = _eff(m.get("type", "normal"), opp_types)
    if e <= 0:
        return 0.0
    b = (22.0 * power * a * _SM.get(a_stage, 1.0) / max(1.0, d * _SM.get(d_stage, 1.0))) / 50.0 + 2.0
    if own_burn and phys:
        b *= 0.5
    if m.get("type") in mon.get("types", []):
        b *= 1.5
    hits = 1.0
    if (m.get("max_hits") or 1) > 1:
        hits = 3.0 if (m.get("max_hits") or 1) >= 5 else 2.0
    return b * e * 0.925 * hits


def _opp_dmg_on(mon, opp_stats, opp_types, opp_moves, opp_stg, mon_stg):
    """Best expected damage opponent can do to mon (and its priority)."""
    st = mon.get("stats", {})
    best = 0.0
    best_prio_dmg = 0.0
    for (t, cat, p, acc, pr) in opp_moves:
        phys = cat == "physical"
        a_stat = opp_stats["atk" if phys else "spa"]
        d_stat = st.get("def" if phys else "spd", 100)
        a_stage = (opp_stg or {}).get("attack" if phys else "sp_atk", 0)
        d_stage = (mon_stg or {}).get("defense" if phys else "sp_def", 0)
        e = _eff(t, mon.get("types", []))
        if e <= 0:
            continue
        b = (22.0 * p * a_stat * _SM.get(a_stage, 1.0) / max(1.0, d_stat * _SM.get(d_stage, 1.0))) / 50.0 + 2.0
        if t in opp_types:
            b *= 1.5
        d = b * e * 0.925 * (acc / 100.0)
        if d > best:
            best = d
        if pr > 0 and d > best_prio_dmg:
            best_prio_dmg = d
    return best, best_prio_dmg


def _duel(mon, my_hp, opp, opp_hp_abs, ctx, my_first_override=None):
    """Simulate expected race. Returns (my_hp_left_fraction_of_max if win else -(opp_hp_left_fraction))."""
    sp, otypes, ostats, omoves, ostg = ctx
    mon_stg = mon.get("stat_stages", {}) or {}
    mvs = _my_moves(mon)
    if not mvs:
        return -1.0, 0
    burn = mon.get("status") == "burn" or mon.get("status") == "brn"
    best_my = 0.0
    best_prio = 0.0
    for m in mvs:
        d = _my_dmg(mon, m, otypes, ostats, ostg, burn) * ((m.get("accuracy") or 100) / 100.0)
        if d > best_my:
            best_my = d
        if (m.get("priority") or 0) > 0 and d > best_prio:
            best_prio = d
    opp_best, opp_prio = _opp_dmg_on(mon, ostats, otypes, omoves, ostg, mon_stg)
    if best_my <= 0:
        return -1.0, 0
    my_spe = mon.get("stats", {}).get("spe", 100) * _SM.get(mon_stg.get("speed", 0), 1.0)
    opp_spe = ostats["spe"] * _SM.get((ostg or {}).get("speed", 0), 1.0)
    me_first = my_spe > opp_spe
    if my_first_override is not None:
        me_first = my_first_override
    hp = float(my_hp)
    ohp = float(opp_hp_abs)
    turns = 0
    while hp > 0 and ohp > 0 and turns < 12:
        turns += 1
        # priority moves
        if best_prio >= ohp and best_prio > 0:
            ohp = 0
            break
        if opp_prio >= hp and opp_prio > 0 and best_prio < ohp:
            hp = 0
            break
        if me_first:
            ohp -= best_my
            if ohp <= 0:
                break
            hp -= opp_best
        else:
            hp -= opp_best
            if hp <= 0:
                break
            ohp -= best_my
    mx = float(mon.get("stats", {}).get("hp", 100))
    if ohp <= 0 and hp > 0:
        return hp / mx, turns
    if ohp <= 0 and hp <= 0:
        return 0.01, turns
    return -(max(ohp, 0.0) / float(ostats["hp"])), turns


def choose_move(state: dict) -> dict:
    try:
        legal = state.get("legal_actions", []) or []
        if not legal:
            return {"action": "struggle"}
        mv = [a for a in legal if a.get("action") == "move"]
        sw = [a for a in legal if a.get("action") == "switch"]
        if not mv and not any(a.get("action") == "struggle" for a in legal):
            if not sw:
                return legal[0]
        if not mv:
            if any(a.get("action") == "struggle" for a in legal):
                return {"action": "struggle"}

        opp = state.get("opponent_active", {}) or {}
        sp, otypes, ostats, omoves = _opp_info(opp)
        ostg = opp.get("stat_stages", {}) or {}
        ohp_abs = max(1.0, ostats["hp"] * (opp.get("hp_percent", 100.0) / 100.0))
        ctx = (sp, otypes, ostats, omoves, ostg)
        bench = {b.get("index"): b for b in (state.get("bench", []) or [])}

        def switch_value(a):
            mon = bench.get(a.get("index"))
            if not mon or mon.get("fainted"):
                return -1e9
            hp = mon.get("current_hp") or 0
            if hp <= 0:
                return -1e9
            v, t = _duel(mon, hp, opp, ohp_abs, ctx)
            return v

        # Forced switch (replacement after faint)
        if not mv:
            best = max(sw, key=switch_value)
            return best

        active = state.get("active_pokemon", {}) or {}
        moves = active.get("moves", []) or []
        a_stg = active.get("stat_stages", {}) or {}
        burn = active.get("status") in ("burn", "brn")
        a_hp = active.get("current_hp") or active.get("stats", {}).get("hp", 100)

        # choose best move by expected damage; prefer KO / priority KO
        best_a = mv[0]
        best_s = -1e18
        a_spe = active.get("stats", {}).get("spe", 100) * _SM.get(a_stg.get("speed", 0), 1.0)
        if active.get("status") in ("paralysis", "par"):
            a_spe *= 0.25
        o_spe = ostats["spe"] * _SM.get(ostg.get("speed", 0), 1.0)
        faster = a_spe > o_spe
        can_ko = False
        for a in mv:
            i = a.get("index", 0)
            if i >= len(moves):
                continue
            m = moves[i]
            acc = (m.get("accuracy") or 100) / 100.0
            d = _my_dmg(active, m, otypes, ostats, ostg, burn)
            dmin = d * (0.85 / 0.925)
            exp = d * acc
            s = exp
            pr = m.get("priority") or 0
            if dmin >= ohp_abs and acc >= 0.99:
                s += 1e6
                if pr > 0 or faster:
                    s += 1e5
                can_ko = True
            elif d >= ohp_abs:
                s += 5e5 * acc
                can_ko = True
            if (m.get("power") or 0) <= 0:
                s = -1.0
            if s > best_s:
                best_s = s
                best_a = a

        if can_ko and (faster or True):
            # still take a guaranteed KO unless we're about to be KO'd first by non-faster foe (then KO is moot)
            pass

        # switching decision
        if sw and not can_ko:
            cur_v, cur_t = _duel(active, a_hp, opp, ohp_abs, ctx)
            if cur_v < 0.0 or (cur_v < 0.25 and True):
                opp_best, _ = _opp_dmg_on(active, ostats, otypes, omoves, ostg, a_stg)
                scored = []
                for a in sw:
                    mon = bench.get(a.get("index"))
                    if not mon or mon.get("fainted"):
                        continue
                    hp = mon.get("current_hp") or 0
                    if hp <= 0:
                        continue
                    # candidate takes one free hit when entering
                    ob, _ = _opp_dmg_on(mon, ostats, otypes, omoves, ostg, mon.get("stat_stages", {}) or {})
                    hp2 = hp - ob
                    if hp2 <= 0:
                        continue
                    v, _t = _duel(mon, hp2, opp, ohp_abs, ctx)
                    scored.append((v, a))
                if scored:
                    v, a = max(scored, key=lambda x: x[0])
                    if v > 0.15 and v > cur_v + 0.35:
                        return a
        return best_a
    except Exception:
        legal = state.get("legal_actions", []) or []
        mv = [a for a in legal if a.get("action") == "move"]
        if mv:
            return mv[0]
        return legal[0] if legal else {"action": "struggle"}
