# Builds data.json for the public page (index.html): the Mishmar schedule, the three house tables, each Mishmar game's result
# and every game of the three houses with the official score the league has published.
# Usage: python3 -I make_public.py DB_DIR OUT_JSON
#   DB_DIR holds official/, coord/ and score/ exported from the league page's database as <doc_id>.json.
# Never writes a player's name, phone, email or medical date: only teams, scores and who won each match.
import json, os, re, sys, datetime
GID = re.compile(r"^h[1-3]-[\w-]{1,24}$"); DMY = re.compile(r"^\d\d\.\d\d\.\d{4}$"); UID = re.compile(r"^u_[A-Za-z0-9_-]{10,40}$")
def docs(d):
    p = os.path.join(sys.argv[1], d)
    return {f[:-5]: json.load(open(os.path.join(p, f), encoding="utf-8")) for f in os.listdir(p) if f.endswith(".json")} if os.path.isdir(p) else {}
isint = lambda v: isinstance(v, int) and not isinstance(v, bool)
def set_ok(x): return isinstance(x, dict) and isint(x.get("h")) and isint(x.get("a")) and 0 <= x["h"] <= 7 and 0 <= x["a"] <= 7 and x["h"] != x["a"] and max(x["h"], x["a"]) >= 6
def tb_ok(x):
    if not (isinstance(x, dict) and isint(x.get("h")) and isint(x.get("a")) and 0 <= x["h"] <= 40 and 0 <= x["a"] <= 40): return False
    hi, d = max(x["h"], x["a"]), abs(x["h"] - x["a"]); return hi >= 10 and d >= 2 and (hi == 10 or d == 2)
def match(m, i):
    m = m if isinstance(m, dict) else {}
    s = [{"h": x["h"], "a": x["a"]} for x in (m.get("s") or [])[:2] if set_ok(x)] if i < 2 and isinstance(m.get("s"), list) else []
    return {"s": s, "tb": {"h": m["tb"]["h"], "a": m["tb"]["a"]} if tb_ok(m.get("tb")) else None}
def winner(m, i):
    if i == 2: return ("H" if m["tb"]["h"] > m["tb"]["a"] else "A") if m["tb"] else None
    if len(m["s"]) != 2: return None
    h = sum(1 for x in m["s"] if x["h"] > x["a"])
    if h == 2: return "H"
    if h == 0: return "A"
    return ("H" if m["tb"]["h"] > m["tb"]["a"] else "A") if m["tb"] else None
official, coordd, score = docs("official"), docs("coord"), docs("score")
coord = {k: v.get("uid") for k, v in coordd.items() if re.fullmatch(r"m[1-6]", k) and isinstance(v.get("uid"), str)}
ours = lambda t: isinstance(t, str) and t.startswith("משמר")
marks = {k: v for k, v in ((official.get("marks") or {}).get("games") or {}).items() if isinstance(v, dict) and v.get("st") in ("cancelled", "postponed")}
games, pending, tables, house = [], [], {}, {}
for h in (1, 2, 3):
    d = official.get("h%d" % h) or {}
    tables[str(h)] = [{k: r.get(k) for k in ("pos", "team", "played", "w", "l", "pts")} for r in d.get("table") or [] if isinstance(r, dict)]
    house[str(h)] = [{"round": g.get("round"), "home": g.get("home"), "away": g.get("away"), "date": g.get("date") if DMY.match(g.get("date") or "") else None,
                      "score": g["score"] if isinstance(g.get("score"), list) and len(g["score"]) == 2 and all(isint(n) and 0 <= n <= 3 for n in g["score"]) else None,
                      "tech": g.get("tech") is True} for g in d.get("games") or [] if isinstance(g, dict) and g.get("away")]
    for g in d.get("games") or []:
        if not isinstance(g, dict) or not GID.match(str(g.get("id"))) or not (ours(g.get("home")) or ours(g.get("away"))): continue
        x = {k: g.get(k) for k in ("id", "house", "round", "home", "away", "date", "time", "court")}
        if not g.get("away"): continue
        if not DMY.match(g.get("date") or ""): pending.append(x); continue
        sc = g.get("score")
        if isinstance(sc, list) and len(sc) == 2 and all(isint(n) and 0 <= n <= 3 for n in sc): x["official"] = {"home": sc[0], "away": sc[1], "tech": g.get("tech") is True}
        mk = marks.get(x["id"])
        if mk and mk.get("date") == x["date"] and "official" not in x: x["mark"] = mk["st"]; x["markNote"] = str(mk.get("note") or "")[:80]
        games.append(x)
for g in games:
    us = [coord.get("m" + t[-1]) for t in (g["home"], g["away"]) if ours(t)]
    cands = []
    for u in dict.fromkeys(u for u in us if u and UID.match(u)):
        r = ((score.get(u) or {}).get("games") or {}).get(g["id"])
        if not isinstance(r, dict): continue
        tech = r.get("tech") if r.get("tech") in ("H", "A") else None
        ms = [] if tech else [match((r.get("m") or [None] * 3)[j] if isinstance(r.get("m"), list) and j < len(r["m"]) else None, j) for j in range(3)]
        cands.append((str(r.get("at") or ""), tech, ms))
    if cands:
        at, tech, ms = sorted(cands, reverse=True)[0]
        for i, m in enumerate(ms): m["w"] = winner(m, i)
        h = 0 if tech == "H" else 3 if tech == "A" else sum(1 for m in ms if m["w"] == "H")
        a = 0 if tech == "A" else 3 if tech == "H" else sum(1 for m in ms if m["w"] == "A")
        if tech or any(m["w"] for m in ms): g["result"] = {"home": h, "away": a, "tech": tech, "m": [] if tech else ms}
out = {"generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "fetchedAt": (official.get("meta") or {}).get("fetchedAt"),
       "games": games, "pending": pending, "tables": tables, "house": house}
old = json.load(open(sys.argv[2], encoding="utf-8")) if os.path.exists(sys.argv[2]) else None
if old and {k: v for k, v in old.items() if k != "generatedAt"} == {k: v for k, v in out.items() if k != "generatedAt"}: print("public data: no change")
else:
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); print("public data: changed")
