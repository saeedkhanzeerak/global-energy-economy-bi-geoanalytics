"""ETL -> Power BI-ready star schema.

Joins World Bank WDI (population, GDP current US$), Our World in Data energy
(Energy Institute / Ember) and Global Carbon Project CO2 with Natural Earth country
attributes (World Bank region, income group).

Writes powerbi/model/:
  dim_country.csv   one row per country (iso3, name, region, income group, centroid)
  dim_year.csv      year, decade, period flag
  fact_country_year.csv  grain = country x year, additive base measures + ratios
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, MODEL = ROOT / "data", ROOT / "powerbi" / "model"
MODEL.mkdir(parents=True, exist_ok=True)
Y0, Y1 = 2000, 2024


def dim_country() -> gpd.GeoDataFrame:
    w = gpd.read_file(DATA / "ne_50m_admin_0_countries.geojson")
    w["iso3"] = w["ISO_A3"].where(w["ISO_A3"] != "-99", w["ADM0_A3"])
    w = w[w.iso3.str.len() == 3].drop_duplicates("iso3")
    cen = w.to_crs("ESRI:54034").geometry.representative_point().to_crs(4326)  # equal-area safe
    d = gpd.GeoDataFrame({
        "iso3": w.iso3, "country": w["NAME"], "continent": w["CONTINENT"],
        "wb_region": w["REGION_WB"], "income_group": w["INCOME_GRP"].str[3:],
        "income_rank": w["INCOME_GRP"].str[0].astype(int),
        "lat": cen.y.round(4), "lon": cen.x.round(4)}, geometry=w.geometry, crs=4326)
    return d.reset_index(drop=True)


def fact(countries: pd.Series) -> pd.DataFrame:
    pop = pd.read_csv(DATA / "wb_population.csv").rename(
        columns={"Country Code": "iso3", "Year": "year", "Value": "population"})
    gdp = pd.read_csv(DATA / "wb_gdp.csv").rename(
        columns={"Country Code": "iso3", "Year": "year", "Value": "gdp_usd"})
    en = pd.read_csv(DATA / "owid-energy-data.csv", usecols=[
        "iso_code", "year", "primary_energy_consumption", "electricity_generation",
        "electricity_demand", "renewables_electricity", "solar_electricity",
        "wind_electricity", "hydro_electricity", "fossil_electricity",
        "carbon_intensity_elec"]).rename(columns={"iso_code": "iso3"})
    co2 = pd.read_csv(DATA / "owid-co2-data.csv", usecols=["iso_code", "year", "co2"]).rename(
        columns={"iso_code": "iso3", "co2": "co2_mt"})
    f = (pop[["iso3", "year", "population"]]
         .merge(gdp[["iso3", "year", "gdp_usd"]], on=["iso3", "year"], how="left")
         .merge(en, on=["iso3", "year"], how="left")
         .merge(co2, on=["iso3", "year"], how="left"))
    f = f[f.iso3.isin(countries) & f.year.between(Y0, Y1)].copy()
    f = f.rename(columns={"primary_energy_consumption": "primary_energy_twh",
                          "electricity_generation": "elec_generation_twh",
                          "electricity_demand": "elec_demand_twh",
                          "renewables_electricity": "renewables_twh",
                          "solar_electricity": "solar_twh", "wind_electricity": "wind_twh",
                          "hydro_electricity": "hydro_twh", "fossil_electricity": "fossil_twh",
                          "carbon_intensity_elec": "grid_gco2_per_kwh"})
    # Ratios kept for convenience; Power BI measures recompute them from additive columns
    f["gdp_per_capita"] = f.gdp_usd / f.population
    f["co2_t_per_capita"] = f.co2_mt * 1e6 / f.population
    f["energy_kwh_per_capita"] = f.primary_energy_twh * 1e9 / f.population
    f["renewables_share_pct"] = 100 * f.renewables_twh / f.elec_generation_twh
    f["kg_co2_per_usd"] = f.co2_mt * 1e9 / f.gdp_usd
    f = f.replace([np.inf, -np.inf], np.nan)
    return f.sort_values(["iso3", "year"]).reset_index(drop=True)


def main() -> None:
    dc = dim_country()
    fc = fact(dc.iso3)
    dc = dc[dc.iso3.isin(fc.iso3)]
    dy = pd.DataFrame({"year": range(Y0, Y1 + 1)})
    dy["decade"] = (dy.year // 10 * 10).astype(str) + "s"
    dy["period"] = np.where(dy.year >= 2015, "Post-Paris (2015+)", "Pre-Paris")
    dc.drop(columns="geometry").to_csv(MODEL / "dim_country.csv", index=False)
    dc[["iso3", "geometry"]].to_file(MODEL / "dim_country_boundaries.geojson", driver="GeoJSON")
    dy.to_csv(MODEL / "dim_year.csv", index=False)
    fc.round(4).to_csv(MODEL / "fact_country_year.csv", index=False)
    # QA
    assert fc[["iso3", "year"]].duplicated().sum() == 0, "grain violated"
    assert set(fc.iso3) <= set(dc.iso3), "orphan fact keys"
    cov = fc.groupby("year")[["gdp_usd", "renewables_twh", "co2_mt"]].count()
    print(f"dim_country: {len(dc)} | fact rows: {len(fc)} | years {Y0}-{Y1}")
    print("Coverage (countries with data) by year, last 3:\n", cov.tail(3).to_string())


if __name__ == "__main__":
    main()
