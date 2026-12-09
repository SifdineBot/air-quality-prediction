#!/usr/bin/env python3
"""Diagnostic en lecture seule : queues, pics isolés, valeurs figées, PM2.5 > PM10."""
import sys
from diagnose_gaps import load, EXPECTED, TARGETS


def pct(v, q):
    return v[min(len(v) - 1, int(q * len(v)))]


def main(paths):
    recs = []
    for p in paths:
        recs += load(p)
    recs.sort(key=lambda r: r["ts"])
    print(f"Lignes : {len(recs)}")

    print("\n=== 1. Distribution et plus fortes valeurs ===")
    p99 = {}
    for k in EXPECTED:
        v = sorted(r[k] for r in recs if r[k] is not None)
        p99[k] = pct(v, .99)
        print(f"[{k}] n={len(v)} min={v[0]} p1={pct(v,.01)} p50={pct(v,.5)} "
              f"p99={p99[k]} p99.9={pct(v,.999)} max={v[-1]}")
        top = sorted(((r[k], str(r["ts"])) for r in recs if r[k] is not None), reverse=True)[:3]
        print(f"   3 plus fortes : {top}")

    print("\n=== 2. Pics isolés (> 5 x moyenne des 2 voisins ET > p99) ===")
    for k in TARGETS:
        hits = []
        for i in range(1, len(recs) - 1):
            a, v, b = recs[i - 1][k], recs[i][k], recs[i + 1][k]
            if None in (a, v, b):
                continue
            if v > 5 * max((a + b) / 2, 0.1) and v > p99[k]:
                hits.append((str(recs[i]["ts"]), v, a, b))
        print(f"[{k}] pics isolés : {len(hits)} | exemples (ts, valeur, avant, après) : {hits[:3]}")

    print("\n=== 3. Valeurs figées (>= 6 heures identiques consécutives) ===")
    for k in TARGETS:
        vals = [r[k] for r in recs]
        nruns, best, i = 0, (0, None, None), 0
        while i < len(vals):
            j = i
            while vals[i] is not None and j + 1 < len(vals) and vals[j + 1] == vals[i]:
                j += 1
            L = j - i + 1
            if vals[i] is not None and L >= 6:
                nruns += 1
                if L > best[0]:
                    best = (L, vals[i], str(recs[i]["ts"]))
            i = j + 1
        print(f"[{k}] séquences figées : {nruns} | la plus longue (durée, valeur, début) : {best}")

    print("\n=== 4. PM2.5 > PM10 : ampleur de l'écart (pm25 - pm10) ===")
    d = [(r["pm25"] - r["pm10"], str(r["ts"])) for r in recs
         if r["pm25"] is not None and r["pm10"] is not None and r["pm25"] > r["pm10"]]
    print(f"Cas : {len(d)}")
    for t in (0, 1, 2, 5, 10):
        print(f"  écart > {t:>2} µg/m3 : {sum(x > t for x, _ in d)}")
    print("  3 plus gros écarts :", sorted(d, reverse=True)[:3])


if __name__ == "__main__":
    main(sys.argv[1:])
