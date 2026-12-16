# Power BI model

Load the three CSVs in `model/` into Power BI Desktop (**Get Data → Text/CSV**), then set up the model:

```
dim_country (1) ──< fact_country_year >── (1) dim_year
   iso3                 iso3, year              year
```

1. **Relationships.** Single direction, many-to-one, from the fact table to each dimension.
2. **Data categories.** Set `dim_country[iso3]` to *Country/Region*, `lat` to *Latitude* and `lon` to *Longitude*, so the Map and Filled Map visuals work without geocoding.
3. **Measures.** Paste the measures from `measures.dax` into a *Measures* table (Modeling → New table → `Measures = {}`).
4. **Shape Map (optional).** Use `dim_country_boundaries.geojson` (converted to TopoJSON with mapshaper) as a custom map keyed on `iso3`.

Suggested report pages:
- **Executive overview.** KPI cards (Renewables Share %, Total CO2, Carbon Intensity, YoY Δ), a filled map, a decoupling scatter, and year/region/income slicers.
- **Decoupling.** `Decoupling Elasticity` by country, with conditional formatting from `Renewables Share Colour`.
- **Data quality.** `Countries Reporting Generation` by year, to show coverage gaps before anyone trusts a trend.

The live web version of this report is in `docs/index.html`, published with GitHub Pages.
