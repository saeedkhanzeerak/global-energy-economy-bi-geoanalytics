"""Geospatial correlation analysis of energy-economy indicators (cross-section, 2023).

1. Non-spatial association: Spearman correlation matrix.
2. Global spatial autocorrelation: Moran's I (999 permutations) per indicator.
3. Local clusters: LISA (Anselin 1995) hot/cold spots for renewables share.
4. Bivariate Moran's I: does a country's wealth relate to its neighbours' renewables?
5. Model diagnostics: OLS log(CO2 pc) ~ log(GDP pc) + renewables share, then Moran's I
   on residuals to test whether a spatial model is warranted.

Weights: k-nearest neighbours (k=6) on equal-area centroids, row-standardised.
KNN is used rather than contiguity so island states keep neighbours.
"""
from pathlib import Path

import esda
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from libpysal.weights import KNN

ROOT = Path(__file__).resolve().parents[1]
MODEL, FIG, TAB = (ROOT / "powerbi" / "model", ROOT / "outputs" / "figures",
                   ROOT / "outputs" / "tables")
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
YEAR, K, PERMS, SEED = 2023, 6, 999, 42
EQUAL_EARTH = "EPSG:8857"
VARS = {"log_gdp_pc": "log GDP per capita", "renewables_share_pct": "Renewables % of electricity",
        "log_co2_pc": "log CO₂ per capita", "log_energy_pc": "log energy per capita",
        "grid_gco2_per_kwh": "Grid carbon intensity"}
plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})


def load() -> gpd.GeoDataFrame:
    f = pd.read_csv(MODEL / "fact_country_year.csv").query("year == @YEAR")
    f["log_gdp_pc"] = np.log10(f.gdp_per_capita)
    f["log_co2_pc"] = np.log10(f.co2_t_per_capita)
    f["log_energy_pc"] = np.log10(f.energy_kwh_per_capita)
    g = gpd.read_file(MODEL / "dim_country_boundaries.geojson").merge(
        pd.read_csv(MODEL / "dim_country.csv"), on="iso3").merge(f, on="iso3")
    g = g.replace([np.inf, -np.inf], np.nan).dropna(subset=list(VARS)).to_crs(EQUAL_EARTH).reset_index(drop=True)
    print(f"Countries with complete {YEAR} data: {len(g)}")
    return g


def main() -> None:
    np.random.seed(SEED)  # reproducible permutation inference
    g = load()
    w = KNN.from_dataframe(g.set_geometry(g.representative_point()), k=K)
    w.transform = "r"

    # 1 Spearman
    corr = g[list(VARS)].corr(method="spearman").rename(index=VARS, columns=VARS)
    corr.round(3).to_csv(TAB / "spearman_matrix.csv")

    # 2 Global Moran's I
    rows = []
    for v, lab in VARS.items():
        mi = esda.Moran(g[v], w, permutations=PERMS)
        rows.append({"indicator": lab, "morans_I": round(mi.I, 3), "z_sim": round(mi.z_sim, 2),
                     "p_sim": mi.p_sim})
    moran = pd.DataFrame(rows).sort_values("morans_I", ascending=False)
    moran.to_csv(TAB / "global_morans_i.csv", index=False)

    # 3 LISA on renewables share
    lisa = esda.Moran_Local(g.renewables_share_pct, w, permutations=PERMS)
    labels = {1: "High-High", 2: "Low-High", 3: "Low-Low", 4: "High-Low"}
    g["lisa"] = np.where(lisa.p_sim < 0.05, pd.Series(lisa.q).map(labels), "Not significant")
    g[["iso3", "country", "renewables_share_pct", "lisa"]].sort_values("lisa").to_csv(
        TAB / "lisa_renewables_clusters.csv", index=False)

    # 4 Bivariate Moran: GDP pc vs spatial lag of renewables share
    bv = esda.Moran_BV(g.log_gdp_pc, g.renewables_share_pct, w, permutations=PERMS)

    # 5 OLS + residual Moran
    X = np.column_stack([np.ones(len(g)), g.log_gdp_pc, g.renewables_share_pct])
    y = g.log_co2_pc.values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    r2 = 1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()
    rm = esda.Moran(resid, w, permutations=PERMS)
    pd.DataFrame({"term": ["intercept", "log_gdp_pc", "renewables_share_pct"],
                  "coef": beta.round(4)}).assign(r2=round(r2, 3),
                                                  residual_morans_I=round(rm.I, 3),
                                                  residual_p=rm.p_sim).to_csv(
        TAB / "ols_co2_model.csv", index=False)

    # ---- Figures
    fig, ax = plt.subplots(figsize=(10, 5))
    colors = {"High-High": "#d7191c", "Low-Low": "#2c7bb6", "High-Low": "#fdae61",
              "Low-High": "#abd9e9", "Not significant": "#e6e6e6"}
    for k, c in colors.items():
        sub = g[g.lisa == k]
        if len(sub):
            sub.plot(ax=ax, color=c, edgecolor="white", linewidth=0.2,
                     label=f"{k} ({len(sub)})")
    ax.set_axis_off()
    ax.legend(loc="lower left", frameon=False, fontsize=8, title="LISA, p < 0.05")
    ax.set_title(f"Renewable-electricity clusters (LISA), {YEAR}", loc="left", fontweight="bold")
    ax.text(0, -0.02, f"KNN k={K} weights, {PERMS} permutations. Equal Earth projection. "
            "Data: Energy Institute / Ember via OWID.", transform=ax.transAxes, fontsize=6,
            color="#555555", va="top")
    fig.savefig(FIG / "01_lisa_renewables.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=40, ha="right")
    ax.set_yticks(range(len(corr)), corr.index)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(corr.values[i, j]) > 0.6 else "black")
    fig.colorbar(im, shrink=0.8, label="Spearman ρ")
    ax.set_title(f"Indicator correlation, {YEAR} (n={len(g)})", loc="left", fontweight="bold")
    fig.savefig(FIG / "02_spearman_matrix.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.6))
    inc_col = {1: "#1a9850", 2: "#91cf60", 3: "#fee08b", 4: "#fc8d59", 5: "#d73027"}
    ax.scatter(g.log_gdp_pc, g.log_co2_pc, c=g.income_rank.map(inc_col), s=22,
               edgecolor="white", linewidth=0.4)
    xs = np.linspace(g.log_gdp_pc.min(), g.log_gdp_pc.max(), 50)
    ax.plot(xs, beta[0] + beta[1] * xs + beta[2] * g.renewables_share_pct.mean(), color="#333333",
            lw=1, label=f"OLS fit (R²={r2:.2f})")
    for iso in ["PAK", "IND", "CHN", "USA", "DEU", "BRA", "NGA", "SAU", "NOR", "BGD"]:
        r = g[g.iso3 == iso]
        if len(r):
            ax.annotate(iso, (r.log_gdp_pc.iloc[0], r.log_co2_pc.iloc[0]), fontsize=7,
                        xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("log₁₀ GDP per capita (US$)")
    ax.set_ylabel("log₁₀ CO₂ per capita (t)")
    from matplotlib.lines import Line2D
    names = {1: "High income OECD", 2: "High income non-OECD", 3: "Upper middle",
             4: "Lower middle", 5: "Low income"}
    hs = [Line2D([], [], marker="o", ls="", color=c, label=names[k]) for k, c in inc_col.items()]
    hs.append(Line2D([], [], color="#333333", label=f"OLS fit (R\u00b2={r2:.2f})"))
    ax.legend(handles=hs, frameon=False, fontsize=7, loc="upper left")
    ax.set_title("Wealth explains most of the variation in emissions", loc="left", fontweight="bold")
    fig.savefig(FIG / "03_gdp_co2_regression.png", bbox_inches="tight")
    plt.close(fig)

    print(moran.to_string(index=False))
    print(g.lisa.value_counts().to_string())
    print("High-High:", ", ".join(g[g.lisa == "High-High"].country.tolist()))
    print("Low-Low:", ", ".join(g[g.lisa == "Low-Low"].country.tolist()))
    print(f"Bivariate Moran (GDP pc x lag renewables): I={bv.I:.3f}, p={bv.p_sim:.3f}")
    print(f"OLS: b_gdp={beta[1]:.3f}, b_ren={beta[2]:.4f}, R2={r2:.3f}; "
          f"residual Moran I={rm.I:.3f}, p={rm.p_sim:.3f}")
    print(corr.round(2).to_string())
    pk = g[g.iso3 == "PAK"][["renewables_share_pct", "lisa", "gdp_per_capita", "co2_t_per_capita"]]
    print("Pakistan:", pk.round(2).to_dict("records"))


if __name__ == "__main__":
    main()
