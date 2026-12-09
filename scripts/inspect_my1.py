import csv
import sys
from pathlib import Path

pollutants = {
    "CO": "Carbon monoxide",
    "PM10": "PM<sub>10</sub> particulate matter (Hourly measured)",
    "NO2": "Nitrogen dioxide",
    "O3": "Ozone",
    "PM25": "PM<sub>2.5</sub> particulate matter (Hourly measured)",
    "SO2": "Sulphur dioxide",
}


def find_header_index(lines):
    for i, line in enumerate(lines):
        if "Carbon monoxide" in line:
            return i
    return None


def analyze_file(path):
    print(f"\n{'=' * 25} {path.name} {'=' * 25}")

    if not path.exists():
        print(f"Fichier introuvable : {path}")
        return

    with path.open(encoding="utf-8-sig", newline="") as f:
        lines = f.readlines()

    if not lines:
        print("Fichier vide.")
        return

    header_idx = find_header_index(lines)
    if header_idx is None:
        print("Impossible de trouver la ligne d'en-tete.")
        for i, line in enumerate(lines[:10]):
            print(f"   {i + 1:>3}: {line.rstrip()}")
        return

    print(f"En-tete detecte a la ligne {header_idx + 1}")

    reader = csv.reader(lines[header_idx:])
    try:
        header = next(reader)
    except StopIteration:
        print("En-tete illisible.")
        return

    rows = [row for row in reader if any(cell.strip() for cell in row)]
    print(f"Lignes de donnees : {len(rows)}")

    if not rows:
        print("Aucune ligne de donnees.")
        print("   En-tete :", header[:10], "...")
        return

    print("\nPositions des colonnes de polluants :")
    for name, column in pollutants.items():
        print(f"\n{name}:")
        try:
            index = header.index(column)
        except ValueError:
            print(f"  Colonne non trouvee : {column!r}")
            candidates = [h for h in header if name.lower() in h.lower()]
            if candidates:
                print(f"  Candidats proches : {candidates}")
            continue

        print(f"  Index d'en-tete : {index}")
        print(f"  Nom : {header[index]!r}")
        print(f"  Premiere valeur : {rows[0][index]!r}")
        sample = [r[index] for r in rows[:5] if len(r) > index]
        print(f"  5 premieres valeurs : {sample}")


def main():
    for year in (2024, 2025):
        analyze_file(Path(f"data/raw/MY1_{year}.csv"))


if __name__ == "__main__":
    main()
