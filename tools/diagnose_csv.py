#!/usr/bin/env python3
"""Diagnostic en lecture seule des CSV UK-AIR (aucune modification des données)."""
import csv, re, sys
from collections import Counter
from datetime import datetime, timedelta

META_LINES = 4  # nombre de lignes de métadonnées annoncé avant l'en-tête


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s.strip(), fmt), fmt
        except ValueError:
            pass
    return None, None


def to_float(s):
    try:
        return float(s)
    except ValueError:
        return None


def main(path):
    print("=" * 78)
    print(f"FICHIER : {path}")
    print("=" * 78)
    year = int(re.search(r"(\d{4})", path).group(1))

    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.reader(f))
    print(f"Lignes CSV lues (méta + en-tête + données) : {len(rows)}")

    print("\n--- Métadonnées + en-tête + 2 premières lignes (brut) ---")
    for i, r in enumerate(rows[: META_LINES + 3]):
        print(f"[{i}] ({len(r)} colonnes) {r}")

    header = rows[META_LINES]
    print("\n--- En-tête avec positions ---")
    for i, h in enumerate(header):
        print(f"  col {i:2d} : {h!r}")

    # Détection des triplets (valeur, status, unit) via les noms de colonnes
    groups = []
    for i in range(2, len(header) - 2):
        if "status" in header[i + 1].lower() and "unit" in header[i + 2].lower():
            groups.append((header[i].strip(), i))
    print("\n--- Polluants détectés (nom, position de la colonne valeur) ---")
    for name, i in groups:
        print(f"  {name!r} -> valeur col {i}, status col {i+1}, unit col {i+2}")
    if not groups:
        print("AUCUN triplet détecté : l'en-tête ne correspond pas à l'hypothèse. Arrêt.")
        return

    data = rows[META_LINES + 1:]
    valid, invalid = [], []
    for n, r in enumerate(data, start=META_LINES + 2):  # n = numéro de ligne dans le fichier
        d, fmt = parse_date(r[0]) if len(r) >= 2 else (None, None)
        if d is not None and re.fullmatch(r"\d{2}:\d{2}", r[1].strip()):
            valid.append((n, r, d, r[1].strip()))
        else:
            invalid.append((n, r))

    print(f"\n--- Lignes de données ---")
    print(f"Valides (date + heure reconnues) : {len(valid)}")
    print(f"Non valides                      : {len(invalid)}")
    for n, r in invalid[:10]:
        print(f"  ligne {n}: {r[:4]}")
    fmts = Counter(parse_date(v[1][0])[1] for v in valid)
    print(f"Formats de date rencontrés       : {dict(fmts)}")

    # Heures et 24:00
    times = Counter(v[3] for v in valid)
    n24 = times.get("24:00", 0)
    print(f"\nOccurrences de '24:00' : {n24}   | de '00:00' : {times.get('00:00', 0)}")
    print(f"Valeurs d'heure distinctes : {len(times)} (min={min(times)}, max={max(times)})")
    ex24 = [(v[0], v[1][0], v[1][1]) for v in valid if v[3] == "24:00"][:3]
    print(f"Exemples 24:00 : {ex24}")

    # Doublons sur (date, heure) brutes
    keys = Counter((v[1][0].strip(), v[3]) for v in valid)
    dups = {k: c for k, c in keys.items() if c > 1}
    print(f"\nDoublons sur (date, heure) brutes : {len(dups)}")
    for k, c in list(dups.items())[:10]:
        lignes = [v[0] for v in valid if (v[1][0].strip(), v[3]) == k]
        print(f"  {k} x{c} (lignes fichier {lignes})")

    # Conversion hour-ending : 24:00 -> minuit du jour suivant
    def ts_end(d, t):
        h, m = map(int, t.split(":"))
        if h == 24:
            return d + timedelta(days=1, minutes=m)
        return d + timedelta(hours=h, minutes=m)

    ends = [ts_end(v[2], v[3]) for v in valid]
    cnt = Counter(ends)
    dup_ts = {k: c for k, c in cnt.items() if c > 1}
    print(f"\nDoublons après conversion (timestamp hour-ending) : {len(dup_ts)}")
    for k, c in list(dup_ts.items())[:10]:
        print(f"  {k} x{c}")
    print(f"Ordre chronologique croissant : {ends == sorted(ends)}")
    print(f"Premier timestamp hour-ending : {min(ends)}")
    print(f"Dernier timestamp hour-ending : {max(ends)}")

    expected_end = {datetime(year, 1, 1, 1) + timedelta(hours=k)
                    for k in range((datetime(year + 1, 1, 1) - datetime(year, 1, 1)).days * 24)}
    got = set(ends)
    extra = sorted(got - expected_end)
    missing = sorted(expected_end - got)
    print(f"Heures attendues pour {year} : {len(expected_end)}")
    print(f"Timestamps en trop  (hors plage attendue) : {len(extra)} -> {extra[:10]}")
    print(f"Timestamps manquants (attendus, absents)  : {len(missing)} -> {missing[:10]}")

    # Analyse par polluant
    print("\n--- Analyse par polluant ---")
    for name, i in groups:
        vals, units, status, combos = [], Counter(), Counter(), Counter()
        non_num = Counter()
        for _, r, _, _ in valid:
            if len(r) <= i + 2:
                non_num["<ligne trop courte>"] += 1
                continue
            raw, st, un = r[i].strip(), r[i + 1].strip(), r[i + 2].strip()
            units[un] += 1
            status[st] += 1
            x = to_float(raw)
            if x is None:
                non_num[raw] += 1
            else:
                vals.append(x)
            combos[("valeur" if x is not None else "vide/non num.", st)] += 1
        tot = len(valid)
        print(f"\n[{name}] (col {i})")
        print(f"  unités            : {dict(units)}")
        print(f"  status            : {dict(status)}")
        print(f"  non numériques    : {dict(non_num)}  ({sum(non_num.values())/tot:.2%})")
        if vals:
            print(f"  numériques        : {len(vals)}  min={min(vals)}  max={max(vals)}  "
                  f"moyenne={sum(vals)/len(vals):.4f}  négatives={sum(v < 0 for v in vals)}")
        print(f"  (valeur?, status) : {dict(combos)}")

    print("\n--- 5 dernières lignes brutes ---")
    for r in rows[-5:]:
        print(r[:6])


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
