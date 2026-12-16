"""Download the open datasets used by this project into ./data (raw files are git-ignored).

Sources
-------
- World Bank WDI population (SP.POP.TOTL) and GDP, current US$ (NY.GDP.MKTP.CD),
  via the Open Knowledge Foundation `datasets` mirrors on GitHub.
- Global Carbon Project territorial CO2 emissions, via Our World in Data (owid/co2-data).
- Natural Earth 1:50m Admin-0 country boundaries.
"""
from pathlib import Path
import urllib.request

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCES = {
    "wb_population.csv": "https://raw.githubusercontent.com/datasets/population/main/data/population.csv",
    "wb_gdp.csv": "https://raw.githubusercontent.com/datasets/gdp/main/data/gdp.csv",
    "owid-energy-data.csv": "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv",
    "owid-co2-data.csv": "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv",
    "ne_50m_admin_0_countries.geojson": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson",
}


def main() -> None:
    DATA.mkdir(exist_ok=True)
    for name, url in SOURCES.items():
        target = DATA / name
        if target.exists():
            print(f"[skip] {name}")
            continue
        print(f"[get ] {name}")
        urllib.request.urlretrieve(url, target)


if __name__ == "__main__":
    main()
