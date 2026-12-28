#!/usr/bin/env python3
"""Refresh data.json from ScratchOdds (which rebuilds daily from the Michigan Lottery report).

Usage: python scripts/update.py            # fetch, validate, write data.json
       python scripts/update.py --selftest # check the parser on built-in samples

Python 3.8+, standard library only. If any validation check fails, data.json is left
untouched and the script exits with status 1.
"""
import json, re, sys, time, html, datetime, urllib.request
from pathlib import Path

BASE = "https://scratchodds.com"
INDEX = BASE + "/michigan"
OUT = Path(__file__).resolve().parent.parent / "data.json"
UA = "Mozilla/5.0 (compatible; scratchoff-tracker/1.0; daily refresh)"

def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

def to_text(page):
    page = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page)
    page = re.sub(r"(?s)<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(page))

def ints(s):
    return int(s.replace(",", ""))

TIER = re.compile(r"\$([\d,]+)\+?\s*(?:at 1 in [\d,.]+\s*)?\(\s*([\d,]+)\s+of\s+([\d,]+)\s+left\s*\)")

def parse_game(page, num, prev):
    """Return a game dict, or None if the page does not look like a game page."""
    text = to_text(page)
    tiers = {}
    for m in TIER.finditer(text):
        p, r, s = ints(m.group(1)), ints(m.group(2)), ints(m.group(3))
        tiers.setdefault(p, [p, r, s])
    tiers = sorted(tiers.values(), key=lambda t: -t[0])
    name = None
    m = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", page)
    if m:
        name = to_text(m.group(1)).strip()
    if not name and prev:
        name = prev["name"]
    price = None
    for pat in (r"(?i)ticket price\D{0,15}\$\s*(\d+)", r"(?i)\bprice\D{0,15}\$\s*(\d+)", r"(?i)\$\s*(\d+)\s+(?:instant|scratch)"):
        m = re.search(pat, text)
        if m:
            price = int(m.group(1)); break
    if price is None and prev:
        price = prev["price"]
    m1 = re.search(r"(?i)all tickets\D{0,20}([\d,]{4,})", text)
    m2 = re.search(r"(?i)\bremaining\D{0,20}([\d,]{4,})", text)
    total = ints(m1.group(1)) if m1 else (prev or {}).get("total")
    left = ints(m2.group(1)) if m2 else None
    if not (name and price and total and tiers):
        return None
    if left is None:
        return None
    return {"n": num, "name": name, "price": price, "total": total, "left": left, "tiers": tiers}

def validate(games, prev_games):
    errs = []
    prev = {g["n"]: g for g in prev_games}
    if prev_games and not (0.85 * len(prev_games) <= len(games) + 0 <= 1.15 * len(prev_games) + 5):
        errs.append(f"game count {len(games)} vs previous {len(prev_games)}")
    for g in games:
        if g["left"] > g["total"]:
            errs.append(f'{g["n"]}: tickets left > printed')
        for p, r, s in g["tiers"]:
            if r > s or r < 0:
                errs.append(f'{g["n"]}: ${p} has {r} of {s}')
        old = prev.get(g["n"])
        if old:
            oldt = {t[0]: t for t in old["tiers"]}
            for p, r, s in g["tiers"]:
                if p in oldt and r > oldt[p][1]:
                    errs.append(f'{g["n"]}: ${p} count went up ({oldt[p][1]} -> {r})')
    return errs

def main():
    prev = json.loads(OUT.read_text()) if OUT.exists() else {"games": [], "dead": []}
    prev_by = {g["n"]: g for g in prev["games"]}
    prev_dead = {d[1]: d for d in prev.get("dead", [])}
    idx = get(INDEX)
    slugs = sorted(set(re.findall(r'/michigan/games/([a-z0-9][a-z0-9\-]*-(\d{4}))', idx)), key=lambda x: x[1])
    if not slugs:
        print("no game links found on the index page", file=sys.stderr); return 1
    games, dead, failed = [], [], []
    for slug, num in slugs:
        try:
            page = get(f"{BASE}/michigan/games/{slug}")
        except Exception as e:
            failed.append((num, str(e))); continue
        g = parse_game(page, num, prev_by.get(num))
        if g is None:
            if num in prev_dead:
                dead.append(prev_dead[num])
            else:
                failed.append((num, "could not parse"))
            continue
        if g["tiers"][0][1] == 0:
            dead.append([g["name"], num, g["price"]])
        else:
            games.append(g)
        time.sleep(0.5)
    for n, why in failed:
        print(f"WARN {n}: {why}", file=sys.stderr)
    # a game that failed to load keeps yesterday's numbers rather than disappearing
    seen = {g["n"] for g in games} | {d[1] for d in dead}
    for n, _ in failed:
        if n in prev_by and n not in seen:
            games.append(prev_by[n])
    games.sort(key=lambda g: (-g["price"], g["name"]))
    errs = validate(games, prev["games"])
    if errs:
        print("VALIDATION FAILED, data.json not changed:", file=sys.stderr)
        for e in errs[:30]: print(" -", e, file=sys.stderr)
        return 1
    out = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "games": games, "dead": dead}
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    tmp.replace(OUT)
    print(f"wrote {len(games)} games, {len(dead)} dead, {len(failed)} failed")
    return 0

SAMPLE = """<html><body><h1>Pocket Change</h1><p>Ticket Price $1</p>
<p>All Tickets 16,806,676</p><p>Remaining 5,469,774</p>
<p>What are the odds of each prize? $500 at 1 in 4,000 (15 of 51 left); $10+ at 1 in 61.1 (78,847 of 279,746 left); $1 (547,753 of 1,667,927 left)</p></body></html>"""

def selftest():
    g = parse_game(SAMPLE, "0741", None)
    assert g and g["name"] == "Pocket Change" and g["price"] == 1, g
    assert g["total"] == 16806676 and g["left"] == 5469774, g
    assert g["tiers"] == [[500, 15, 51], [10, 78847, 279746], [1, 547753, 1667927]], g["tiers"]
    assert parse_game("<html>nothing here</html>", "0001", None) is None
    old = [{"n": "0741", "name": "x", "price": 1, "total": 10, "left": 5, "tiers": [[500, 15, 51]]}]
    bad = [{"n": "0741", "name": "x", "price": 1, "total": 10, "left": 5, "tiers": [[500, 16, 51]]}]
    assert validate(bad, old), "count increase should fail"
    assert not validate(old, old)
    print("selftest ok")
    return 0

if __name__ == "__main__":
    sys.exit(selftest() if "--selftest" in sys.argv else main())
