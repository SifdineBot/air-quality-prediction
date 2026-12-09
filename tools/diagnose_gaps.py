#!/usr/bin/env python3
"""Diagnostic en lecture seule : lacunes, disponibilité conjointe, zéros/négatifs, cohérences."""
import csv, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

META_LINES = 4
EXPECTED = {  # nom court: (position colonne valeur, début attendu du nom d'en-tête)
    "co":   (2,  "Carbon monoxide"),
    "pm10": (5,  "PM<sub>10</sub>"),
    "no":   (8,  "Nitric oxide"),
    "no2":  (11, "Nitrogen dioxide"),
    "nox":  (14, "Nitrogen oxides"),
    "o3":   (17, "Ozone"),
    "pm25": (20, "PM<sub>2.5</sub>"),
    "so2":  (23, "Sulphur dioxide"),
}
TARGETS = ["co", "pm10", "no2", "o3", "pm25", "so2"]
HOUR = timedelta(hours=1)


def load(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.reader(f))
    header = rows[META_LINES]
    for k, (pos, prefix) in EXPECTED.items():
        if not header[pos].startswith(prefix):
            sys.exit(f"{path}: colonne {pos} = {header[pos]!r}, attendu {prefix!r}")
    need = max(p for p, _ in EXPECTED.values()) + 1
    out = []
    for r in rows[META_LINES + 1:]:
        if len(r) < need:
            continue  # ligne parasite
        try:
            d = datetime.strptime(r[0].strip(), "%d-%m-%Y")
            hh, mm = map(int, r[1].strip().split(":"))
        except ValueError:
            continue
        rec = {"ts": d + timedelta(hours=hh, minutes=mm)}  # 24:00 -> minuit du jour suivant
        for k, (pos, _) in EXPECTED.items():
            s = r[pos].strip()
            rec[k] = float(s) if s != "" else None
        out.append(rec)
    return out


def runs(vals):
    """Séquences consécutives de None -> liste de (indice_début, longueur)."""
    res, start = [], None
    for i, v in enumerate(vals):
        if v is None and start is None:
            start = i
        elif v is not None and start is not None:
            res.append((start, i - start))
            start = None
    if start is not None:
        res.append((start, len(vals) - start))
    return res


def main(paths):
    recs = []
    for p in paths:
        recs += load(p)
    if not recs:
        sys.exit("Aucune ligne lue : format de date ou d'en-tête différent. Arrêt.")
    recs.sort(key=lambda r: r["ts"])
    n = len(recs)
    ts = [r["ts"] for r in recs]
    contiguous = all(b - a == HOUR for a, b in zip(ts, ts[1:]))
    print(f"Lignes : {n} | de {ts[0]} à {ts[-1]} (hour-ending) | pas de 1 h partout : {contiguous}")
    if not contiguous:
        sys.exit("Série non contiguë : analyse par indices non fiable. Arrêt.")

    print("\n=== 1. Séquences de valeurs manquantes (heures consécutives) ===")
    for k in EXPECTED:
        rs = runs([r[k] for r in recs])
        miss = sum(l for _, l in rs)
        buckets = Counter()
        for _, l in rs:
            b = "1 h" if l == 1 else "2-3 h" if l <= 3 else "4-24 h" if l <= 24 else ">24 h"
            buckets[b] += l
        longest = sorted(rs, key=lambda x: -x[1])[:5]
        print(f"\n[{k}] manquantes={miss} ({miss/n:.2%}) | séquences={len(rs)}")
        print("  heures manquantes selon la longueur de leur séquence :",
              {b: buckets[b] for b in ("1 h", "2-3 h", "4-24 h", ">24 h")})
        print("  5 plus longues (début hour-ending, durée en h) :",
              [(str(ts[i]), l) for i, l in longest])

    print("\n=== 2. Heures manquantes par mois (mois de début d'heure) ===")
    by_month = defaultdict(list)
    for r in recs:
        t = r["ts"] - HOUR
        by_month[(t.year, t.month)].append(r)
    print("mois     " + " ".join(f"{k:>5}" for k in TARGETS))
    for ym in sorted(by_month):
        sub = by_month[ym]
        print(f"{ym[0]}-{ym[1]:02d}  " + " ".join(f"{sum(r[k] is None for r in sub):>5}" for k in TARGETS))

    print("\n=== 3. Heures (étiquette hour-ending 1..24) les plus touchées par les manques ===")
    for k in TARGETS:
        c = Counter((r["ts"].hour or 24) for r in recs if r[k] is None)
        total = sum(c.values())
        print(f"[{k}] total={total} | top 3 (heure: nb) : {c.most_common(3)}")

    print("\n=== 4. Disponibilité conjointe ===")
    nmiss = Counter(sum(r[k] is None for k in TARGETS) for r in recs)
    print("Nb de polluants cibles manquants par heure :", dict(sorted(nmiss.items())))
    print(f"Heures avec les 6 polluants : {nmiss[0]} ({nmiss[0]/n:.2%})")
    for combo in (["pm25", "pm10", "no2"], ["pm25", "pm10", "no2", "o3"]):
        c = sum(all(r[k] is not None for k in combo) for r in recs)
        print(f"Heures avec {combo} : {c} ({c/n:.2%})")

    print("\n=== 5. Zéros exacts et négatifs ===")
    for k in EXPECTED:
        v = [r[k] for r in recs if r[k] is not None]
        neg = [x for x in v if x < 0]
        print(f"[{k}] zéros exacts={sum(x == 0 for x in v)} | négatifs={len(neg)} "
              f"(min={min(neg) if neg else None}) | négatifs <= -1 : {sum(x <= -1 for x in neg)}")

    print("\n=== 6. Cohérences entre variables ===")
    p = [r for r in recs if r["no2"] is not None and r["nox"] is not None]
    bad = [r for r in p if r["no2"] > r["nox"] + 0.01]
    print(f"NO2 > NOx (+0.01) : {len(bad)} sur {len(p)}")
    p = [r for r in recs if r["pm25"] is not None and r["pm10"] is not None]
    bad = [r for r in p if r["pm25"] > r["pm10"]]
    print(f"PM2.5 > PM10 : {len(bad)} sur {len(p)} (méthodes différentes : BAM vs Ref.eq)")


if __name__ == "__main__":
    main(sys.argv[1:])
