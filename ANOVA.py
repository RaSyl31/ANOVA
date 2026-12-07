import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference

# 1. Chargement et préparation des données
df = pd.read_excel("Anova_data.xlsx", sheet_name="Export")
df["Date"] = pd.to_datetime(df["Jour"], errors="coerce")
daily = df[df["Date"].notna() & df["nom agence"].notna() & df["Article"].notna()].copy()

daily["Agence"] = daily["nom agence"].astype(str).str.strip()
daily["SKU"] = daily["Article"].astype(str).str.strip()
daily["Mois"] = daily["Date"].dt.to_period("M").astype(str)
daily["Realise"] = pd.to_numeric(daily["Vtes A hecto"], errors="coerce").fillna(0.0)
daily["Prevision"] = pd.to_numeric(daily["PV sem"], errors="coerce").fillna(0.0)
# Écart = Réalisé - Prévision (positif = dépassement de prévision)
daily["Ecart"] = daily["Realise"] - daily["Prevision"]

def extract_famille(sku: str) -> str:
    parts = sku.split("-", 1)
    name = parts[1] if len(parts) > 1 else parts[0]
    for tok in [
        " 65 cl", " 33 cl", " 50 cl", " 20L", " 100 cl", " 30 cl",
        " 150 cl", " 200 cl", " 35cl", " 35 cl", " 100cl", " 30cl",
        " 150cl", " 50cl", " 33cl", " 65cl"
    ]:
        if tok in name:
            name = name.split(tok)[0]
            break
    return name.strip()

def extract_format(sku: str) -> str:
    u = sku.upper()
    for fmt in ("CAN", "PET", "VER", "FUT"):
        if f" {fmt}" in u or u.endswith(fmt):
            return fmt
    return "Autre"

daily["Famille"] = daily["SKU"].apply(extract_famille)
daily["Format"] = daily["SKU"].apply(extract_format)

# 2. ANOVA à 1 facteur
grand_mean = daily["Ecart"].mean()
ss_tot = ((daily["Ecart"] - grand_mean) ** 2).sum()

def one_way_anova(df_in: pd.DataFrame, col: str) -> dict:
    groups = [g["Ecart"].values for _, g in df_in.groupby(col) if len(g) > 1]
    f_val, p_val = stats.f_oneway(*groups)
    ss_bet = sum(len(g) * ((g["Ecart"].mean() - grand_mean) ** 2) for _, g in df_in.groupby(col))
    ss_wit = ss_tot - ss_bet
    df_bet = df_in[col].nunique() - 1
    df_wit = len(df_in) - df_in[col].nunique()
    ms_bet = ss_bet / df_bet
    ms_wit = ss_wit / df_wit
    return {
        "Facteur": col,
        "Modalites": df_in[col].nunique(),
        "SC_Inter": ss_bet,
        "ddl_Inter": df_bet,
        "CM_Inter": ms_bet,
        "SC_Intra": ss_wit,
        "ddl_Intra": df_wit,
        "CM_Intra": ms_wit,
        "F": f_val,
        "p_value": p_val,
        "Eta_carre": ss_bet / ss_tot,
    }

anova_1w = pd.DataFrame([
    one_way_anova(daily, "Agence"),
    one_way_anova(daily, "SKU"),
    one_way_anova(daily, "Mois"),
    one_way_anova(daily, "Famille"),
    one_way_anova(daily, "Format"),
])

# 3. ANOVA à 2 facteurs (Type II)
def two_way_anova(formula: str) -> pd.DataFrame:
    model = smf.ols(formula, data=daily).fit()
    tbl = anova_lm(model, typ=2).reset_index().rename(columns={"index": "Source"})
    tbl["Eta_carre"] = tbl["sum_sq"] / ss_tot
    tbl["Part_Variance_%"] = tbl["Eta_carre"] * 100
    return tbl

anova_ag_sku = two_way_anova("Ecart ~ C(Agence) + C(SKU) + C(Agence):C(SKU)")
anova_ag_mois = two_way_anova("Ecart ~ C(Agence) + C(Mois) + C(Agence):C(Mois)")
anova_sku_mois = two_way_anova("Ecart ~ C(SKU) + C(Mois) + C(SKU):C(Mois)")

# 4. Statistiques descriptives par dimension
def summarize_by(col: str) -> pd.DataFrame:
    out = (
        daily.groupby(col, as_index=False)
        .agg(
            n_obs=("Ecart", "count"),
            Realise_HL=("Realise", "sum"),
            Prevision_HL=("Prevision", "sum"),
            Ecart_HL=("Ecart", "sum"),
            Ecart_moyen=("Ecart", "mean"),
            Ecart_type=("Ecart", lambda s: s.std(ddof=1)),
            Variance=("Ecart", lambda s: s.var(ddof=1)),
        )
    )
    out["Ecart_pct"] = np.where(
        out["Prevision_HL"] != 0,
        out["Ecart_HL"] / out["Prevision_HL"] * 100,
        np.nan,
    )
    return out.sort_values("Mois" if col == "Mois" else "Realise_HL", ascending=(col == "Mois"))

# 5. Export multi-onglets
with pd.ExcelWriter("Outil_Multi_ANOVA_SOP.xlsx", engine="openpyxl") as writer:
    anova_1w.to_excel(writer, sheet_name="ANOVA_1_Facteur", index=False)
    anova_ag_sku.to_excel(writer, sheet_name="ANOVA_Agence_SKU", index=False)
    anova_ag_mois.to_excel(writer, sheet_name="ANOVA_Agence_Mois", index=False)
    anova_sku_mois.to_excel(writer, sheet_name="ANOVA_SKU_Mois", index=False)
    summarize_by("Agence").to_excel(writer, sheet_name="Par_Agence", index=False)
    summarize_by("SKU").to_excel(writer, sheet_name="Par_SKU", index=False)
    summarize_by("Mois").to_excel(writer, sheet_name="Par_Mois", index=False)
    summarize_by("Famille").to_excel(writer, sheet_name="Par_Famille", index=False)
    summarize_by("Format").to_excel(writer, sheet_name="Par_Format", index=False)

print("Export terminé : Outil_Multi_ANOVA_SOP.xlsx")
