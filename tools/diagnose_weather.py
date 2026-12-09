#!/usr/bin/env python3
"""Diagnostic en lecture seule des JSON Open-Meteo."""
import json, re, sys
from collections import Counter
from datetime import datetime, timedelta


def describe(o, name="root", depth=0, maxdepth=2):
    pad = "  " * depth
    if isinstance(o, dict):
        print(f"{pad}{name}: dict ({len(o)} clés)")
        if depth < maxdepth:
            for k, v in o.items():
                describe(v, k, depth + 1, maxdepth)
    elif isinstance(o, list):
        print(f"{pad}{name}: list ({len(o)} éléments) début={o[:3]}")
    else:
        print(f"{pad}{name}: {type(o).__name__} = {o!r}")


def main(path):
    print("=" * 78)
    print("FICHIER :", path)
    print("=" * 78)
    year = int(re.search(r"(\d{4})", path).group(1))
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    print("\n--- Structure ---")
    describe(data)

    hourly = data.get("hourly") if isinstance(data, dict) else None
    if not isinstance(hourly, dict) or "time" not in hourly:
        print("\nPas de bloc 'hourly' avec 'time' : structure différente. Arrêt.")
        return

    times = hourly["time"]
    print(f"\n--- Timestamps ({len(times)}) ---")
    print("Premier :", times[0], "| Dernier :", times[-1])
    print("Exemples de format :", times[:2])
    parsed = [datetime.fromisoformat(t) for t in times]
    print("Fuseau explicite dans les chaînes ?", any(("Z" in t or "+" in t[10:]) for t in times))
    exp = (datetime(year + 1, 1, 1) - datetime(year, 1, 1)).days * 24
    print(f"Heures attendues pour {year} : {exp}  | trouvées : {len(parsed)}")
    print("Doublons :", len(parsed) - len(set(parsed)))
    print("Croissant :", parsed == sorted(parsed))
    diffs = Counter(b - a for a, b in zip(parsed, parsed[1:]))
    print("Écarts entre timestamps consécutifs :", dict(diffs))
    expected = {datetime(year, 1, 1) + timedelta(hours=k) for k in range(exp)}
    got = set(parsed)
    print("En trop :", sorted(got - expected)[:5], "| Manquants :", sorted(expected - got)[:5])

    print("\n--- Variables ---")
    units = data.get("hourly_units", {})
    for k, v in hourly.items():
        if k == "time":
            continue
        nums = [x for x in v if isinstance(x, (int, float))]
        nulls = sum(x is None for x in v)
        other = [x for x in v if x is not None and not isinstance(x, (int, float))]
        print(f"\n[{k}] unité={units.get(k)!r} longueur={len(v)}")
        print(f"  null : {nulls} ({nulls/len(v):.2%}) | non numériques : {other[:3]}")
        if nums:
            print(f"  min={min(nums)} max={max(nums)} moyenne={sum(nums)/len(nums):.4f}")

    print("\n--- Valeurs hors 'hourly' (méta) ---")
    for k, v in data.items():
        if k not in ("hourly", "hourly_units"):
            print(f"  {k} = {v!r}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
