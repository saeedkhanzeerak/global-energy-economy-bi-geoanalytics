"""Build docs/index.html: a self-contained, Power BI-style interactive dashboard
(Plotly.js) served by GitHub Pages. Data is embedded as compact JSON."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL, TAB, DOCS = ROOT / "powerbi" / "model", ROOT / "outputs" / "tables", ROOT / "docs"
DOCS.mkdir(exist_ok=True)

f = pd.read_csv(MODEL / "fact_country_year.csv")
d = pd.read_csv(MODEL / "dim_country.csv")
lisa = pd.read_csv(TAB / "lisa_renewables_clusters.csv")[["iso3", "lisa"]]
moran = pd.read_csv(TAB / "global_morans_i.csv")
df = f.merge(d[["iso3", "country", "wb_region", "income_group"]], on="iso3")
cols = ["population", "gdp_usd", "co2_mt", "elec_generation_twh", "renewables_twh",
        "primary_energy_twh"]
rows = [[iso, int(yr)] + [None if pd.isna(v) else round(float(v), 4) for v in vals]
        for iso, yr, *vals in df[["iso3", "year"] + cols].itertuples(index=False)]
payload = {
    "cols": ["iso3", "year"] + cols,
    "rows": rows,
    "countries": {r.iso3: [r.country, r.wb_region, r.income_group] for r in d.itertuples()},
    "lisa": dict(zip(lisa.iso3, lisa.lisa)),
    "moran": moran.to_dict("records"),
}
html = (ROOT / "src" / "dashboard_template.html").read_text(encoding="utf-8")
(DOCS / "index.html").write_text(html.replace("__DATA__", json.dumps(payload, separators=(",", ":"))),
                                 encoding="utf-8")
print(f"docs/index.html written: {(DOCS / 'index.html').stat().st_size / 1e6:.2f} MB")
