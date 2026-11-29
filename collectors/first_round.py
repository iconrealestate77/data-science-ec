import io
import json
import sys
from datetime import datetime, timezone

import pandas as pd
import requests

API = "https://es.wikipedia.org/w/api.php"
PAGE = "Anexo:Resultados_de_las_elecciones_presidenciales_de_Ecuador_de_2025_por_nivel_seccional"
OUT = "dashboard/first_round.json"


def to_num(value):
    text = str(value).replace("%", "").replace("\xa0", "").strip().replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def tidy(name):
    parts = " ".join(str(name).split()).split(" ")
    n = len(parts)
    if n % 2 == 0 and parts[: n // 2] == parts[n // 2:]:
        return " ".join(parts[: n // 2])
    return " ".join(parts)


def flatten(df):
    df.columns = [" ".join(str(c) for c in col) if isinstance(col, tuple) else str(col) for col in df.columns]
    return df


def table_rows(df):
    first = df.columns[0]
    rows = []
    for _, r in df.iterrows():
        name = str(r[first]).strip()
        if not name or name.lower() == "nan":
            continue
        cands = {}
        for c in df.columns[1:]:
            v = to_num(r[c])
            if v is not None:
                cands[tidy(c)] = v
        rows.append({"name": name, "candidates": cands})
    return rows


def main():
    r = requests.get(
        API,
        params={"action": "parse", "page": PAGE, "prop": "text", "format": "json", "formatversion": "2"},
        headers={"User-Agent": "ec-opinion-dashboard/1.0 (research project)"},
        timeout=60,
    )
    r.raise_for_status()
    tables = pd.read_html(io.StringIO(r.json()["parse"]["text"]))
    provinces = []
    abroad = []
    candidates = []
    for df in tables:
        df = flatten(df)
        head = str(df.columns[0]).strip().lower()
        wide = df.shape[1] >= 10
        if head.startswith("provincias") and wide and not provinces:
            provinces = table_rows(df)
            candidates = [tidy(c) for c in df.columns[1:]]
        elif head.startswith("regiones") and wide and not abroad:
            abroad = table_rows(df)
    if len(provinces) != 24 or len(candidates) < 10:
        print("Unexpected data:", len(provinces), "provinces and", len(candidates), "candidates - nothing was written.")
        sys.exit(1)
    out = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "source": "Wikipedia annex of the 2025 Ecuadorian presidential election results (cites CNE data)",
        "candidates": candidates,
        "provinces": provinces,
        "abroad": abroad,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    key = [c for c in candidates if "Tiller" in c]
    print("Built", OUT, "-", len(provinces), "provinces,", len(abroad), "areas abroad,", len(candidates), "candidates")
    if key:
        vals = [(p["name"], p["candidates"].get(key[0])) for p in provinces if p["candidates"].get(key[0]) is not None]
        vals.sort(key=lambda x: x[1])
        print(key[0], "lowest:", vals[0], "highest:", vals[-1])


if __name__ == "__main__":
    main()
