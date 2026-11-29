import io

import pandas as pd
import requests

API = "https://es.wikipedia.org/w/api.php"
PAGE = "Anexo:Resultados_de_las_elecciones_presidenciales_de_Ecuador_de_2025_por_nivel_seccional"


def main():
    r = requests.get(
        API,
        params={"action": "parse", "page": PAGE, "prop": "text", "format": "json", "formatversion": "2"},
        headers={"User-Agent": "ec-opinion-dashboard/1.0 (research project)"},
        timeout=60,
    )
    r.raise_for_status()
    html = r.json()["parse"]["text"]
    tables = pd.read_html(io.StringIO(html))
    print("Tables found:", len(tables))
    shown = 0
    for i, df in enumerate(tables):
        df.columns = [" ".join(str(c) for c in col) if isinstance(col, tuple) else str(col) for col in df.columns]
        cols = list(df.columns)
        tcol = [c for c in cols if "Tiller" in c]
        if not tcol:
            continue
        ncol = [c for c in cols if "Noboa" in c][:1]
        gcol = [c for c in cols if "Luisa" in c][:1]
        keep = [cols[0]] + ncol + gcol + tcol
        print("\n=== Table", i, "shape", df.shape, "===")
        print(df[keep].head(40).to_string(index=False))
        shown += 1
    if not shown:
        print("No table with a Tillería column was found. First table headers:")
        for i, df in enumerate(tables[:8]):
            print(i, list(df.columns)[:6])


if __name__ == "__main__":
    main()
