# Global Energy–Economy BI & Geo-Analytics

**A business-intelligence layer and spatial-statistics analysis built on open data.** The project combines **World Bank WDI**, **Energy Institute / Ember** electricity data (via Our World in Data), **Global Carbon Project** CO₂ and **Natural Earth** boundaries for 214 countries over 2000–2024. It delivers:

1. **A Power BI–ready star schema**: one fact table and two dimensions, plus 20 DAX measures for KPIs, time intelligence, decoupling and ranking.
2. **An interactive Power BI–style dashboard** (Plotly.js, GitHub Pages) with year, region and income slicers, KPI cards, a choropleth map, a top-15 ranking, trend lines and a bubble scatter.
3. **Geospatial correlation analysis**: global Moran's I, LISA hot and cold spots, bivariate Moran's I, and an OLS model with a check for spatial autocorrelation in its residuals.

### ▶ Live dashboard: https://saeedkhanzeerak.github.io/global-energy-economy-bi-geoanalytics/

![LISA](outputs/figures/01_lisa_renewables.png)

## Key insights (2023, n = 187 countries)

| Indicator | Global Moran's I | z | p |
|---|---:|---:|---:|
| log GDP per capita | 0.618 | 16.4 | 0.001 |
| log energy per capita | 0.615 | 16.8 | 0.001 |
| log CO₂ per capita | 0.585 | 15.4 | 0.001 |
| Renewables % of electricity | 0.284 | 7.6 | 0.001 |
| Grid carbon intensity (gCO₂/kWh) | 0.280 | 7.3 | 0.001 |

- **Geography matters.** All five indicators are significantly clustered in space. Wealth, energy use and emissions are about twice as clustered as renewable share.
- **Renewable hot spots** (High-High, 25 countries) are in East and Southern Africa, Central America, the Southern Cone of South America and the Nordics. These are mostly hydro-rich regions, not the richest ones. **Cold spots** (Low-Low, 27 countries) are the Gulf states, the Sahel, the Caribbean islands and maritime Southeast Asia.
- **Wealth does not predict renewables.** Spearman ρ between GDP per capita and renewable share is −0.10. The bivariate Moran's I between a country's GDP and its neighbours' renewable share is −0.08 (p = 0.11, not significant). Renewables follow resource endowment and policy, not income.
- **Wealth does predict emissions.** OLS `log CO₂pc ~ log GDPpc + renewables %` gives R² = 0.77. Each 10-fold rise in GDP per capita goes with about 6.4× more CO₂ per person (slope 0.80 in log10 terms). The **residuals are spatially autocorrelated** (Moran's I = 0.34, p = 0.001), so the next step is a spatial-lag or spatial-error model (for example `spreg.ML_Lag`).
- **Pakistan** (33% renewables, mostly hydro) is a **Low-High outlier**: its share is well below that of most of its nearest neighbours: Afghanistan, Tajikistan, Kyrgyzstan and Nepal, which get 86–100% of their electricity from renewables, mostly hydro. That points to an investment gap in solar and wind relative to the region's resource base.

| Correlation matrix | Wealth vs emissions |
|---|---|
| ![](outputs/figures/02_spearman_matrix.png) | ![](outputs/figures/03_gdp_co2_regression.png) |

## Data model

```
dim_country (214)                fact_country_year (5,350 rows)          dim_year (25)
iso3 PK, country, continent,  1─<  iso3 FK, year FK, population,   >─1   year PK, decade,
wb_region, income_group,           gdp_usd, co2_mt, primary_energy_twh,  period (pre/post Paris)
income_rank, lat, lon              elec_generation_twh, renewables_twh,
                                   solar/wind/hydro/fossil_twh, grid_gco2_per_kwh
```

Ratios such as renewable share and CO₂ per capita are **recomputed from summed base values** in both DAX and the dashboard. They are never averaged, so regional roll-ups stay correct. QA asserts that the grain is unique and that no fact row lacks a matching country. See [`powerbi/`](powerbi/) for the DAX and setup steps.

## Methods
- **Spatial weights.** k-nearest neighbours (k = 6) on representative points in the Equal Earth projection, row-standardised. KNN is used instead of contiguity so that island states keep neighbours.
- **Inference.** 999 conditional permutations with a fixed seed. LISA clusters are mapped at p < 0.05, with no FDR correction; treat borderline clusters as exploratory.
- **Indicators.** GDP is in current US$ (WDI `NY.GDP.MKTP.CD`). Renewables = hydro, solar, wind, bioenergy and other renewables, as a share of total electricity generation.

## Reproduce
```bash
pip install -r requirements.txt
python src/download_data.py        # open data into ./data
python src/build_model.py          # star schema -> powerbi/model/
python src/spatial_correlation.py  # Moran's I, LISA, OLS -> outputs/
python src/build_dashboard.py      # interactive dashboard -> docs/index.html
```

## Tech stack
Python (pandas, GeoPandas, PySAL `libpysal`/`esda`) · Power BI (star schema, DAX) · Plotly.js · GitHub Pages

---
**Author:** Muhammad Saeed Akhtar, GIS & Remote Sensing Specialist · [GeoVarix Solutions LLC](https://saeedkhanzeerak.github.io) · [GitHub](https://github.com/saeedkhanzeerak)
