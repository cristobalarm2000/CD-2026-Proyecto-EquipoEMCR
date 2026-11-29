"""
Generador de Presentación Avance 3 en Diseño Minimalista Suizo (Swiss Graphic Design)
Basado en la arquitectura visual de `presentacion_avance1_version2.html` y cumpliendo
íntegramente la rúbrica oficial de `Avance 3.pdf` (100 puntos).

Produce:
1. Figuras rediseñadas con paleta Swiss Graphic Design (#D82C2C, #0033A0, #1A1A1A, #A9B2B1, #F2F2F2)
2. Presentación web interactiva autocontenida:
   - reports/presentacion_avance3_version2.html
   - D:/Taller de Ciencia de Datos - USM IV/docs/presentacion_avance3_version2.html
3. Presentación PowerPoint minimalista en el mismo sistema de diseño suizo:
   - reports/Presentacion_Avance_3_EquipoEMCR.pptx
"""

import base64
import json
import shutil
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_curve
from sklearn.tree import DecisionTreeClassifier, plot_tree

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_DIR / "data" / "processed" / "audiencias_preparadas_modelo.parquet"
FIG_DIR = BASE_DIR / "reports" / "figures_avance3"
SUMMARY_PATH = FIG_DIR / "avance3_metrics_summary.json"
JOBLIB_PATH = FIG_DIR / "avance3_live_models.joblib"

HTML_OUT_REPORTS = BASE_DIR / "reports" / "presentacion_avance3_version2.html"
HTML_OUT_DOCS = Path(r"D:\Taller de Ciencia de Datos - USM IV\docs\presentacion_avance3_version2.html")
PPTX_OUT = BASE_DIR / "reports" / "Presentacion_Avance_3_EquipoEMCR.pptx"

# ===== SWISS GRAPHIC DESIGN TOKENS =====
SWISS_RED = "#D82C2C"
SWISS_BLUE = "#0033A0"
SWISS_BLACK = "#1A1A1A"
SWISS_GREY = "#A9B2B1"
SWISS_DARK_GREY = "#5A6265"
SWISS_LIGHT = "#F2F2F2"
SWISS_WHITE = "#FFFFFF"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
plt.rcParams["axes.edgecolor"] = "#D0D5D4"
plt.rcParams["axes.linewidth"] = 0.8
plt.rcParams["text.color"] = SWISS_BLACK
plt.rcParams["axes.labelcolor"] = SWISS_BLACK
plt.rcParams["xtick.color"] = SWISS_DARK_GREY
plt.rcParams["ytick.color"] = SWISS_DARK_GREY


def style_swiss_ax(ax, grid_axis="y"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#BDBDBD")
    ax.spines["bottom"].set_color("#BDBDBD")
    if grid_axis == "both":
        ax.grid(True, linestyle=":", color="#D8DCDC", alpha=0.8)
    elif grid_axis in ("x", "y"):
        ax.grid(axis=grid_axis, linestyle=":", color="#D8DCDC", alpha=0.8)
    ax.set_axisbelow(True)


def regenerate_swiss_figures(summary: dict):
    print("1. Regenerando figuras con estética Swiss Graphic Design...")
    df = pd.read_parquet(DATA_PATH)
    df["FECHA_PROGRAMACION"] = pd.to_datetime(df["FECHA_PROGRAMACION"])
    df["ANO_PROG"] = df["FECHA_PROGRAMACION"].dt.year
    df["MES_PROG"] = df["FECHA_PROGRAMACION"].dt.month
    df["DIA_SEM_PROG"] = df["FECHA_PROGRAMACION"].dt.dayofweek
    df["VIDEOCONFERENCIA_INT"] = df["VIDEOCONFERENCIA"].astype(int)
    df["TRIBUNAL_CORTO"] = (
        df["TRIBUNAL"]
        .str.title()
        .str.replace("Juzgado De Familia De ", "J.F. ", regex=False)
        .str.replace("Juzgado De Letras Y Garantía De ", "J.L.G. ", regex=False)
        .str.replace("Juzgado De Letras Y Garantia De ", "J.L.G. ", regex=False)
        .str.replace("Juzgado De Letras De ", "J.L. ", regex=False)
        .str.replace("Vina Del Mar", "Viña del Mar", regex=False)
    )
    df["Y_SEVERA"] = (df["PLAZO_AGENDAMIENTO"] > 60).astype(int)

    # --- FIG 01: EDA CAMBIO DE RÉGIMEN Y FACTOR TIPO DE AUDIENCIA ---
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.4), dpi=300, facecolor=SWISS_WHITE)
    yearly = (
        df[df["ANO_PROG"].between(2015, 2025)]
        .groupby("ANO_PROG")
        .agg(tasa_severa=("Y_SEVERA", lambda s: s.mean() * 100), n=("Y_SEVERA", "count"))
        .reset_index()
    )

    ax1 = axes[0]
    style_swiss_ax(ax1, "y")
    colors_yr = [
        SWISS_GREY if y < 2021 else (SWISS_RED if y <= 2023 else SWISS_BLUE)
        for y in yearly["ANO_PROG"]
    ]
    bars = ax1.bar(
        yearly["ANO_PROG"].astype(str),
        yearly["tasa_severa"],
        color=colors_yr,
        width=0.68,
        edgecolor="none",
    )
    ax1.axvline(x=5.5, color=SWISS_RED, linestyle="--", linewidth=1.3, label="Quiebre Post-Pandemia (2021)")
    ax1.axvline(x=8.5, color=SWISS_BLUE, linestyle=":", linewidth=1.5, label="Partición Train (21–23) | Test (24–25)")
    for b, val in zip(bars, yearly["tasa_severa"]):
        ax1.text(
            b.get_x() + b.get_width() / 2,
            val + 0.55,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8.2,
            fontweight="bold",
            color=SWISS_BLACK,
        )
    ax1.set_title("A. Cambio de Régimen: % Audiencias con Demora > 60d", fontsize=11, fontweight="bold", loc="left", pad=10)
    ax1.set_xlabel("Año de Programación (T = FECHA_PROGRAMACION)", fontsize=9)
    ax1.set_ylabel("Prevalencia Demora > 60d (%)", fontsize=9)
    ax1.set_ylim(0, 29)
    ax1.legend(loc="upper left", fontsize=8, frameon=False)

    ax2 = axes[1]
    style_swiss_ax(ax2, "x")
    df_post = df[df["ANO_PROG"].between(2021, 2025)]
    top_aud = df_post["TIPO_AUDIENCIA"].value_counts().head(6).index
    aud_stats = (
        df_post[df_post["TIPO_AUDIENCIA"].isin(top_aud)]
        .groupby("TIPO_AUDIENCIA")
        .agg(tasa=("Y_SEVERA", lambda s: s.mean() * 100), n=("Y_SEVERA", "count"))
        .sort_values("tasa", ascending=True)
    )
    bar_colors_2 = [SWISS_RED if idx == "AUDIENCIA DE JUICIO" else SWISS_BLUE for idx in aud_stats.index]
    bars2 = ax2.barh(aud_stats.index, aud_stats["tasa"], color=bar_colors_2, height=0.62, edgecolor="none")
    for b, (idx_name, row_a) in zip(bars2, aud_stats.iterrows()):
        n_int = int(row_a["n"])
        ax2.text(
            row_a["tasa"] + 0.7,
            b.get_y() + b.get_height() / 2,
            f"{row_a['tasa']:.1f}% (n={n_int:,})".replace(",", "."),
            va="center",
            fontsize=8.3,
            fontweight="bold",
            color=SWISS_BLACK,
        )
    ax2.set_title("B. Factor Principal EDA (η² = 10,9%): % Demora > 60d por Audiencia", fontsize=11, fontweight="bold", loc="left", pad=10)
    ax2.set_xlabel("Prevalencia Congestión Severa > 60d (%) [2021–2025]", fontsize=9)
    ax2.set_xlim(0, 56)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig01_eda_regimen_y_audiencia.png", dpi=300, bbox_inches="tight", facecolor=SWISS_WHITE)
    plt.close(fig)

    # --- FIG 02: VALIDACIÓN CRUZADA 5-FOLD Y SENSIBILIDAD AL RÉGIMEN ---
    cv_res = summary["cv_results"]
    reg_sens = summary["regime_sensitivity"]
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.3), dpi=300, facecolor=SWISS_WHITE)

    ax1 = axes[0]
    style_swiss_ax(ax1, "y")
    m_names = ["Dummy Basal", "Regresión Logística", "Random Forest", "CatBoost", "XGBoost"]
    ap_means = [cv_res[m]["AP_mean"] for m in m_names]
    ap_stds = [cv_res[m]["AP_std"] for m in m_names]
    auc_means = [cv_res[m]["ROC_AUC_mean"] for m in m_names]
    auc_stds = [cv_res[m]["ROC_AUC_std"] for m in m_names]

    x_pos = np.arange(len(m_names))
    w = 0.35
    b1 = ax1.bar(x_pos - w / 2, auc_means, w, yerr=auc_stds, capsize=3, label="ROC-AUC Medio (± s_CV)", color=SWISS_BLUE)
    b2 = ax1.bar(x_pos + w / 2, ap_means, w, yerr=ap_stds, capsize=3, label="Average Precision AP (± s_CV)", color=SWISS_RED)
    for b in b1:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.018, f"{b.get_height():.3f}", ha="center", fontsize=8, fontweight="bold")
    for b in b2:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.018, f"{b.get_height():.3f}", ha="center", fontsize=8, fontweight="bold", color=SWISS_RED)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(["Dummy\nBasal", "Regresión\nLogística", "Random\nForest", "CatBoost", "XGBoost"], fontsize=8.8)
    ax1.set_ylim(0, 1.04)
    ax1.set_ylabel("Puntaje 5-Fold StratifiedKFold", fontsize=9)
    ax1.set_title("A. Estabilidad en Validación Cruzada (Train 2021–2023, n=130.057)", fontsize=11, fontweight="bold", loc="left", pad=10)
    ax1.legend(loc="upper left", fontsize=8.2, frameon=False)

    ax2 = axes[1]
    style_swiss_ax(ax2, "y")
    comp_models = ["Regresión Logística", "Random Forest", "XGBoost"]
    x_c = np.arange(len(comp_models))
    rec_hist = [reg_sens[m]["hist_test_rec_50"] * 100 for m in comp_models]
    rec_rec = [reg_sens[m]["recent_test_rec_50"] * 100 for m in comp_models]
    ap_hist = [reg_sens[m]["hist_test_ap"] * 100 for m in comp_models]
    ap_rec = [reg_sens[m]["recent_test_ap"] * 100 for m in comp_models]

    b_h = ax2.bar(x_c - w / 2, rec_hist, w, label="Train 2015–2023 (Sesgo Pre-Pandemia)", color=SWISS_GREY)
    b_r = ax2.bar(x_c + w / 2, rec_rec, w, label="Train 2021–2023 (Régimen Vigente)", color=SWISS_RED)
    for b, ap_v in zip(b_h, ap_hist):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"Recall: {b.get_height():.1f}%\n(AP: {ap_v:.1f}%)", ha="center", fontsize=7.8, color=SWISS_DARK_GREY)
    for b, ap_v in zip(b_r, ap_rec):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"Recall: {b.get_height():.1f}%\n(AP: {ap_v:.1f}%)", ha="center", fontsize=8.0, fontweight="bold", color=SWISS_BLACK)
    ax2.set_xticks(x_c)
    ax2.set_xticklabels(comp_models, fontsize=9)
    ax2.set_ylim(0, 60)
    ax2.set_ylabel("Recall (%) en Test 2024–2025 (@0.50)", fontsize=9)
    ax2.set_title("B. Efecto de Mezclar Régimen Pre-Pandemia sobre el Test", fontsize=11, fontweight="bold", loc="left", pad=10)
    ax2.legend(loc="upper left", fontsize=8.2, frameon=False)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig02_validacion_cruzada_y_regimen.png", dpi=300, bbox_inches="tight", facecolor=SWISS_WHITE)
    plt.close(fig)

    # Cargamos modelos para curvas ROC / PR y SHAP
    bundle = joblib.load(JOBLIB_PATH)
    cat_cols = bundle["cat_cols"]
    num_cols = bundle["num_cols"]
    feature_cols = cat_cols + num_cols
    mask_test = df["ANO_PROG"].between(2024, 2025)
    X_test = df.loc[mask_test, feature_cols].copy()
    y_test = df.loc[mask_test, "Y_SEVERA"].copy()

    p_xgb = bundle["xgb"].predict_proba(X_test)[:, 1]
    p_rf = bundle["rf"].predict_proba(X_test)[:, 1]
    p_lr = bundle["lr"].predict_proba(X_test)[:, 1]
    p_dummy = np.zeros_like(p_xgb)

    probas = {
        "XGBoost": p_xgb,
        "Random Forest": p_rf,
        "Regresión Logística": p_lr,
        "Dummy Basal": p_dummy,
    }
    te_res = summary["test_results"]

    # --- FIG 03: CURVAS ROC Y PRECISION-RECALL ---
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.5), dpi=300, facecolor=SWISS_WHITE)
    palette = {
        "XGBoost": (SWISS_RED, "-", 2.5),
        "Random Forest": (SWISS_BLUE, "--", 2.1),
        "Regresión Logística": (SWISS_BLACK, "-.", 1.9),
        "Dummy Basal": (SWISS_GREY, ":", 1.5),
    }

    ax_roc = axes[0]
    style_swiss_ax(ax_roc, "both")
    for name in ["XGBoost", "Random Forest", "Regresión Logística", "Dummy Basal"]:
        fpr, tpr, _ = roc_curve(y_test, probas[name])
        auc_v = te_res[name]["test_roc_auc"]
        col, ls, lw = palette[name]
        ax_roc.plot(fpr, tpr, color=col, linestyle=ls, linewidth=lw, label=f"{name} (AUC = {auc_v:.3f})")
    ax_roc.set_title("A. Curva ROC en Test Out-of-Time (2024–2025, n=83.410)", fontsize=11, fontweight="bold", loc="left", pad=10)
    ax_roc.set_xlabel("Tasa de Falsos Positivos (FPR = 1 − Especificidad)", fontsize=9)
    ax_roc.set_ylabel("Tasa de Verdaderos Positivos (TPR = Recall)", fontsize=9)
    ax_roc.legend(loc="lower right", fontsize=8.3, frameon=True, facecolor=SWISS_WHITE, edgecolor="#E0E0E0")

    ax_pr = axes[1]
    style_swiss_ax(ax_pr, "both")
    prev_test = float(y_test.mean())
    for name in ["XGBoost", "Random Forest", "Regresión Logística"]:
        prec_c, rec_c, _ = precision_recall_curve(y_test, probas[name])
        ap_v = te_res[name]["test_ap"]
        col, ls, lw = palette[name]
        ax_pr.plot(rec_c, prec_c, color=col, linestyle=ls, linewidth=lw, label=f"{name} (AP = {ap_v:.3f})")
    ax_pr.axhline(y=prev_test, color=SWISS_GREY, linestyle="--", linewidth=1.5, label=f"Azar / Prevalencia Positiva ({prev_test:.3f})")

    ax_pr.scatter(
        [te_res["XGBoost"]["test_rec_50"]],
        [te_res["XGBoost"]["test_prec_50"]],
        color=SWISS_BLACK, s=65, zorder=6, edgecolor=SWISS_WHITE, linewidth=1.2,
        label=f"Umbral 0.50 (Recall={te_res['XGBoost']['test_rec_50']*100:.1f}%, Prec={te_res['XGBoost']['test_prec_50']*100:.1f}%)"
    )
    ax_pr.scatter(
        [te_res["XGBoost"]["test_rec_35"]],
        [te_res["XGBoost"]["test_prec_35"]],
        color=SWISS_RED, s=90, marker="^", zorder=6, edgecolor=SWISS_BLACK, linewidth=1.0,
        label=f"Umbral 0.35 (Recall={te_res['XGBoost']['test_rec_35']*100:.1f}%, Prec={te_res['XGBoost']['test_prec_35']*100:.1f}%)"
    )
    ax_pr.set_title("B. Curva Precision–Recall (PR) y Calibración de Umbral", fontsize=11, fontweight="bold", loc="left", pad=10)
    ax_pr.set_xlabel("Recall (Sensibilidad: Fracción de Demoras > 60d Detectadas)", fontsize=9)
    ax_pr.set_ylabel("Precision (Pureza de las Alertas)", fontsize=9)
    ax_pr.set_ylim(0, 1.02)
    ax_pr.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor=SWISS_WHITE, edgecolor="#E0E0E0")

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig03_curvas_roc_y_pr_test.png", dpi=300, bbox_inches="tight", facecolor=SWISS_WHITE)
    plt.close(fig)

    # --- FIG 04: MATRICES DE CONFUSIÓN Y BOOTSTRAP ---
    from matplotlib.colors import LinearSegmentedColormap
    cmap_blue = LinearSegmentedColormap.from_list("swiss_blue", ["#F4F6FA", "#B8C8E8", SWISS_BLUE])
    cmap_red = LinearSegmentedColormap.from_list("swiss_red", ["#FAF4F4", "#E8B8B8", SWISS_RED])

    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.1), dpi=300, facecolor=SWISS_WHITE)
    for ax, (title_cm, cm_mat, cmap_cm) in zip(
        axes[:2],
        [
            ("A. Matriz XGBoost (Umbral = 0.50)", np.array(te_res["XGBoost"]["cm_50"]), cmap_blue),
            ("B. Matriz Calibrada (Umbral = 0.35)", np.array(te_res["XGBoost"]["cm_35"]), cmap_red),
        ],
    ):
        sns.heatmap(
            cm_mat, annot=True, fmt=",d", cmap=cmap_cm, cbar=False, ax=ax,
            xticklabels=["Pred: ≤60d", "Pred: >60d"],
            yticklabels=["Real: ≤60d", "Real: >60d"],
            annot_kws={"size": 11, "weight": "bold"},
            linewidths=1.5, linecolor=SWISS_WHITE,
        )
        ax.set_title(title_cm, fontsize=10.5, fontweight="bold", loc="left", pad=8)
        ax.set_xlabel("Predicción", fontsize=9)
        ax.set_ylabel("Valor Real (Test n=83.410)", fontsize=9)

    ax_boot = axes[2]
    style_swiss_ax(ax_boot, "y")
    rng = np.random.default_rng(42)
    y_te_arr = y_test.to_numpy()
    n_test = len(y_te_arr)
    boot_xgb, boot_rf, boot_lr = [], [], []
    for _ in range(500):
        idx = rng.integers(0, n_test, size=n_test)
        y_b = y_te_arr[idx]
        if len(np.unique(y_b)) < 2:
            continue
        boot_xgb.append(average_precision_score(y_b, p_xgb[idx]))
        boot_rf.append(average_precision_score(y_b, p_rf[idx]))
        boot_lr.append(average_precision_score(y_b, p_lr[idx]))

    ax_boot.hist(boot_xgb, bins=25, color=SWISS_RED, alpha=0.82, edgecolor=SWISS_WHITE, label="XGBoost AP")
    ax_boot.hist(boot_rf, bins=25, color=SWISS_BLUE, alpha=0.65, edgecolor=SWISS_WHITE, label="Random Forest AP")
    ax_boot.hist(boot_lr, bins=25, color=SWISS_BLACK, alpha=0.55, edgecolor=SWISS_WHITE, label="Reg. Logística AP")
    ci_x = summary["bootstrap_summary"]["XGBoost_AP_ci95"]
    ax_boot.axvline(ci_x[0], color=SWISS_RED, linestyle="--", linewidth=1.2)
    ax_boot.axvline(ci_x[1], color=SWISS_RED, linestyle="--", linewidth=1.2, label=f"IC 95% XGB: [{ci_x[0]:.3f}, {ci_x[1]:.3f}]")
    ax_boot.set_title("C. Bootstrap AP en Test (B=500)", fontsize=10.5, fontweight="bold", loc="left", pad=8)
    ax_boot.set_xlabel("Average Precision (AP)", fontsize=9)
    ax_boot.set_ylabel("Frecuencia", fontsize=9)
    ax_boot.legend(fontsize=7.6, loc="upper left", frameon=False)

    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig04_matrices_confusion_y_bootstrap.png", dpi=300, bbox_inches="tight", facecolor=SWISS_WHITE)
    plt.close(fig)

    # --- FIG 05, 06A, 06B, 06C, 07: SHAP GLOBAL, WATERFALLS SIN RECORTE Y ÁRBOL ---
    pre_fitted = bundle["pre_fitted"]
    all_feature_names = bundle["all_feature_names"]
    explainer = bundle["explainer"]

    X_test_trans = pre_fitted.transform(X_test)
    X_test_trans_df = pd.DataFrame(X_test_trans, columns=all_feature_names, index=X_test.index)
    X_test_display_df = X_test_trans_df.copy()
    X_test_display_df["Modalidad: Videoconferencia"] = X_test["VIDEOCONFERENCIA_INT"].values
    X_test_display_df["N° Orden Audiencia en Causa"] = X_test["ORDEN_AUDIENCIA_CAUSA"].values
    X_test_display_df["Mes de Programación (1-12)"] = X_test["MES_PROG"].values
    X_test_display_df["Día Semana Programación (L-S)"] = (X_test["DIA_SEM_PROG"] + 1).values

    rng_shap = np.random.default_rng(42)
    pos_indices = np.where(y_test.values == 1)[0]
    neg_indices = np.where(y_test.values == 0)[0]
    n_sample = 2000
    n_pos_s = int(round(n_sample * y_test.mean()))
    n_neg_s = n_sample - n_pos_s
    sample_pos_idx = rng_shap.choice(pos_indices, size=n_pos_s, replace=False)
    sample_neg_idx = rng_shap.choice(neg_indices, size=n_neg_s, replace=False)
    sample_idx = np.sort(np.concatenate([sample_pos_idx, sample_neg_idx]))

    X_shap_sample = X_test_trans_df.iloc[sample_idx]
    X_shap_display = X_test_display_df.iloc[sample_idx]
    y_shap_sample = y_test.iloc[sample_idx]

    shap_values_obj = explainer(X_shap_sample)
    shap_values_display = shap.Explanation(
        values=shap_values_obj.values,
        base_values=shap_values_obj.base_values,
        data=X_shap_display.values,
        feature_names=all_feature_names,
    )

    # Fig 05: SHAP Beeswarm Global
    from matplotlib.colors import LinearSegmentedColormap
    swiss_beeswarm_cmap = LinearSegmentedColormap.from_list("swiss_bw", [SWISS_BLUE, "#8E6395", SWISS_RED])
    fig = plt.figure(figsize=(11.5, 5.4), dpi=300, facecolor=SWISS_WHITE)
    shap.plots.beeswarm(shap_values_display, max_display=11, color=swiss_beeswarm_cmap, show=False)
    ax_s = plt.gca()
    ax_s.set_xlabel("Contribución SHAP en log-odds (> 0 aumenta riesgo > 60d | < 0 reduce riesgo)", fontsize=9.5, fontweight="bold")
    fig.suptitle(
        "Explicabilidad Global SHAP (Beeswarm) — Muestra Estratificada de Test (n = 2.000, 2024–2025)",
        fontsize=11.5, fontweight="bold", x=0.45, y=0.98, color=SWISS_BLACK
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "fig05_shap_beeswarm_global.png", dpi=300, bbox_inches="tight", facecolor=SWISS_WHITE)
    plt.close(fig)

    # Fig 06a, 06b, 06c: Custom Swiss SHAP Waterfall (100% exact additive decomposition, zero clipped text)
    def plot_swiss_waterfall(sv_row, title_c, out_path, max_display=8):
        base_val = float(sv_row.base_values)
        vals = np.array(sv_row.values, dtype=float)
        data_vals = sv_row.data
        feat_names = sv_row.feature_names

        order = np.argsort(np.abs(vals))[::-1]
        top_n = max_display - 1
        top_idx = order[:top_n]
        rest_idx = order[top_n:]
        rest_val = float(np.sum(vals[rest_idx]))

        items = []
        for idx in top_idx:
            v = float(vals[idx])
            d = data_vals[idx]
            fn = feat_names[idx]
            if isinstance(d, (int, float, np.number)) and float(d).is_integer():
                d_str = f"{int(d)}"
            else:
                d_str = f"{d}"
            items.append((f"{d_str} = {fn}", v))
        if len(rest_idx) > 0:
            items.append((f"Otras {len(rest_idx)} variables", rest_val))

        # En SHAP waterfall se construye desde abajo (E[f(X)]) hacia arriba (f(x)),
        # por lo que invertimos el orden para acumular desde la base hasta la predicción final:
        items_bottom_up = items[::-1]
        n_bars = len(items_bottom_up)
        starts = np.zeros(n_bars)
        widths = np.zeros(n_bars)
        labels_y = []
        curr = base_val
        for i, (lbl, v) in enumerate(items_bottom_up):
            starts[i] = curr
            widths[i] = v
            curr += v
            labels_y.append(lbl)
        fx_val = curr

        fig, ax = plt.subplots(figsize=(10.2, 4.5), dpi=300, facecolor=SWISS_WHITE)
        style_swiss_ax(ax, "x")
        ax.spines["left"].set_visible(False)

        y_pos = np.arange(n_bars)
        all_x = np.concatenate([starts, starts + widths, [base_val, fx_val]])
        x_min, x_max = float(np.min(all_x)), float(np.max(all_x))
        span = max(x_max - x_min, 0.5)
        ax.set_xlim(x_min - 0.18 * span, x_max + 0.22 * span)

        # Líneas guía de E[f(X)] y f(x)
        ax.axvline(base_val, color=SWISS_GREY, linestyle=":", linewidth=1.2, zorder=1)
        ax.axvline(fx_val, color=SWISS_BLACK, linestyle="--", linewidth=1.2, zorder=1)

        for i in range(n_bars):
            s = starts[i]
            w = widths[i]
            col = SWISS_RED if w >= 0 else SWISS_BLUE
            left_x = s if w >= 0 else s + w
            bar_w = abs(w)
            ax.barh(y_pos[i], bar_w, left=left_x, height=0.62, color=col, edgecolor="none", zorder=3)

            # Conector hacia la siguiente barra
            if i < n_bars - 1:
                ax.plot([s + w, s + w], [y_pos[i] + 0.31, y_pos[i + 1] - 0.31], color="#BDBDBD", linestyle="--", linewidth=0.9, zorder=2)

            # Etiqueta numérica: dentro si la barra es ancha (> 22% del rango), fuera si es estrecha
            val_txt = f"{w:+.2f}"
            if bar_w > 0.22 * span:
                ax.text(left_x + bar_w / 2, y_pos[i], val_txt, va="center", ha="center", fontsize=8.8, fontweight="bold", color=SWISS_WHITE, zorder=4)
            else:
                offset = 0.018 * span
                if w >= 0:
                    ax.text(left_x + bar_w + offset, y_pos[i], val_txt, va="center", ha="left", fontsize=8.8, fontweight="bold", color=SWISS_RED, zorder=4)
                else:
                    ax.text(left_x - offset, y_pos[i], val_txt, va="center", ha="right", fontsize=8.8, fontweight="bold", color=SWISS_BLUE, zorder=4)

        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels_y, fontsize=9.2, color=SWISS_BLACK)
        ax.tick_params(axis="y", length=0)
        ax.set_xlabel(f"Escala log-odds  |  Valor Base E[f(X)] = {base_val:+.3f}  →  Salida f(x) = {fx_val:+.3f}", fontsize=9.2, fontweight="bold", color=SWISS_DARK_GREY)
        ax.set_title(title_c, fontsize=10.5, fontweight="bold", loc="left", pad=12, color=SWISS_BLACK)

        plt.tight_layout()
        fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor=SWISS_WHITE)
        plt.close(fig)

    lc = summary["local_cases"]
    waterfall_specs = [
        (
            "Caso_1_VP_Acierto_Severo",
            "fig06a_shap_waterfall_caso1_vp.png",
            f"Caso 1 (VP · Alerta Correcta): J.F. Viña del Mar · Audiencia de Juicio\nReal: {lc['Caso_1_VP_Acierto_Severo']['PLAZO_REAL_DIAS']}d hábiles (y=1) · Predicción XGBoost: p = {lc['Caso_1_VP_Acierto_Severo']['PROBA_XGB']*100:.1f}%",
        ),
        (
            "Caso_2_VN_Acierto_Rapido",
            "fig06b_shap_waterfall_caso2_vn.png",
            f"Caso 2 (VN · Vía Rápida): J.F. San Felipe · Audiencia Inmediata\nReal: {lc['Caso_2_VN_Acierto_Rapido']['PLAZO_REAL_DIAS']}d hábiles (y=0) · Predicción XGBoost: p = {lc['Caso_2_VN_Acierto_Rapido']['PROBA_XGB']*100:.2f}%",
        ),
        (
            "Caso_3_FN_Error_Critico",
            "fig06c_shap_waterfall_caso3_fn.png",
            f"Caso 3 (FN · Error Relevante): J.F. Los Andes · Violencia Intrafamiliar\nReal: {lc['Caso_3_FN_Error_Critico']['PLAZO_REAL_DIAS']}d hábiles (y=1) · Predicción XGBoost: p = {lc['Caso_3_FN_Error_Critico']['PROBA_XGB']*100:.1f}%",
        ),
    ]

    for key_c, fname_c, title_c in waterfall_specs:
        pos_i = lc[key_c]["sample_pos"]
        plot_swiss_waterfall(shap_values_display[pos_i], title_c, FIG_DIR / fname_c, max_display=8)

    print("  Figuras 01–06 actualizadas con éxito.")


def img_to_data_uri(path: Path) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/png;base64,{b64}"


def build_html_deck(summary: dict):
    print("2. Construyendo presentación HTML en diseño Swiss Graphic Design con textos oficiales actualizados...")
    cv = summary["cv_results"]
    te = summary["test_results"]

    fig01_uri = img_to_data_uri(FIG_DIR / "fig01_eda_regimen_y_audiencia.png")
    fig02_uri = img_to_data_uri(FIG_DIR / "fig02_validacion_cruzada_y_regimen.png")
    fig03_uri = img_to_data_uri(FIG_DIR / "fig03_curvas_roc_y_pr_test.png")
    fig04_uri = img_to_data_uri(FIG_DIR / "fig04_matrices_confusion_y_bootstrap.png")
    fig05_uri = img_to_data_uri(FIG_DIR / "fig05_shap_beeswarm_global.png")
    fig06a_uri = img_to_data_uri(FIG_DIR / "fig06a_shap_waterfall_caso1_vp.png")
    fig06b_uri = img_to_data_uri(FIG_DIR / "fig06b_shap_waterfall_caso2_vn.png")
    fig06c_uri = img_to_data_uri(FIG_DIR / "fig06c_shap_waterfall_caso3_fn.png")
    fig07_uri = img_to_data_uri(FIG_DIR / "fig07_arbol_decision_interpretable.png")

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Avance 3 — Tribunales de Familia de la C.A. de Valparaíso · Equipo EMCR</title>

  <!-- Tipografías -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">

  <style>
    /* ===== DESIGN TOKENS — Swiss Graphic Design ===== */
    :root {{
      --red: #D82C2C;
      --black: #1A1A1A;
      --white: #FFFFFF;
      --grey: #A9B2B1;
      --grey-dark: #4A5255;
      --blue: #0033A0;
      --light: #F2F2F2;

      --font-sans: 'Helvetica Neue', Helvetica, Arial, sans-serif;
      --font-mono: 'JetBrains Mono', monospace;

      --radius: 8px;
      --shadow: 0 2px 12px rgba(0,0,0,0.06);
      --border: 1px solid rgba(0,0,0,0.08);

      --sp-xs: 8px;
      --sp-sm: 18px;
      --sp-md: 32px;
      --sp-lg: 64px;
    }}

    /* ===== RESET ===== */
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    html {{
      font-size: 16px;
      scroll-behavior: smooth;
      scroll-snap-type: x mandatory;
    }}

    body {{
      font-family: var(--font-sans);
      color: var(--black);
      background: var(--white);
      line-height: 1.5;
      overflow-x: auto;
      overflow-y: hidden;
      -webkit-font-smoothing: antialiased;
    }}

    /* ===== DECK ===== */
    .deck {{
      display: flex;
      width: max-content;
      height: 100vh;
    }}

    /* ===== SLIDE BASE ===== */
    .slide {{
      width: 100vw;
      height: 100vh;
      min-height: 100dvh;
      flex-shrink: 0;
      scroll-snap-align: start;
      display: flex;
      position: relative;
      overflow: hidden;
    }}

    .slide-inner {{
      width: 100%;
      max-width: 1320px;
      margin: 0 auto;
      padding: 2.0rem 2.5rem 2.0rem 5.2rem;
      display: flex;
      flex-direction: column;
      justify-content: center;
      height: 100%;
      gap: 0.85rem;
    }}

    /* ===== GRID RULER — vertical accent line ===== */
    .ruler {{
      position: absolute;
      left: 3.0%;
      top: 0;
      bottom: 0;
      width: 3px;
      background: var(--red);
    }}

    .ruler--blue {{ background: var(--blue); }}

    /* ===== SLIDE NUMBER ===== */
    .slide-num {{
      position: absolute;
      top: 1.6rem;
      right: 2.5rem;
      font-family: var(--font-mono);
      font-size: 0.85rem;
      font-weight: 500;
      color: var(--grey);
      letter-spacing: 0.05em;
    }}

    /* ===== TYPOGRAPHY ===== */
    .hero-title {{
      font-family: var(--font-sans);
      font-weight: 700;
      font-size: clamp(2.5rem, 4.8vw, 4rem);
      line-height: 1.05;
      letter-spacing: -0.02em;
      color: var(--black);
    }}

    .h1 {{
      font-family: var(--font-sans);
      font-weight: 700;
      font-size: 2.0rem;
      line-height: 1.12;
      letter-spacing: -0.015em;
    }}

    .h2 {{
      font-family: var(--font-sans);
      font-weight: 700;
      font-size: 1.55rem;
      line-height: 1.18;
      letter-spacing: -0.01em;
    }}

    .h3 {{
      font-family: var(--font-sans);
      font-weight: 700;
      font-size: 1.05rem;
      line-height: 1.28;
      margin-bottom: 8px;
    }}

    .subtitle {{
      font-family: var(--font-mono);
      font-size: 0.82rem;
      font-weight: 500;
      color: var(--grey-dark);
      margin-top: 4px;
    }}

    .body {{ font-size: 0.95rem; line-height: 1.52; max-width: 75ch; }}
    .small {{ font-size: 0.86rem; font-weight: 400; line-height: 1.48; }}
    .mono {{ font-family: var(--font-mono); font-size: 0.84rem; font-weight: 500; }}

    .text-red  {{ color: var(--red); }}
    .text-blue {{ color: var(--blue); }}
    .text-grey {{ color: var(--grey-dark); }}
    .text-muted {{ color: var(--grey); }}
    .text-white {{ color: var(--white); }}

    /* ===== LABEL / OVERLINE ===== */
    .label {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 500;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--grey-dark);
      margin-bottom: 2px;
    }}

    /* ===== CARD ===== */
    .card {{
      background: var(--white);
      border: var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 16px 20px;
    }}

    .card--dark {{
      background: var(--black);
      color: var(--white);
      border: none;
    }}

    .card--light {{
      background: var(--light);
      border: none;
      box-shadow: none;
    }}

    /* ===== BULLET LIST IN CARDS ===== */
    .swiss-list {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 7px;
      font-size: 0.88rem;
      line-height: 1.46;
      color: var(--grey-dark);
    }}

    .swiss-list li {{
      position: relative;
      padding-left: 14px;
    }}

    .swiss-list li::before {{
      content: "•";
      position: absolute;
      left: 0;
      color: var(--red);
      font-weight: 700;
    }}

    .card--blue-list .swiss-list li::before {{
      color: var(--blue);
    }}

    .swiss-list strong, .swiss-list b {{
      color: var(--black);
      font-weight: 700;
    }}

    .card--dark .swiss-list {{
      color: rgba(255,255,255,0.82);
    }}

    .card--dark .swiss-list strong {{
      color: var(--white);
    }}

    /* ===== GRIDS ===== */
    .grid-asym--chart-left {{
      display: grid;
      grid-template-columns: 1.42fr 1fr;
      gap: var(--sp-sm);
      align-items: center;
    }}

    .grid-equal--2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: var(--sp-sm);
    }}

    .grid-equal--3 {{
      display: grid;
      grid-template-columns: 1fr 1fr 1fr;
      gap: var(--sp-sm);
    }}

    /* ===== DIVIDER ===== */
    .divider {{
      width: 48px;
      height: 3px;
      background: var(--red);
      margin: 10px 0;
    }}

    .divider--blue {{ background: var(--blue); }}

    /* ===== TABLE ===== */
    .data-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.82rem;
    }}

    .data-table th {{
      text-align: left;
      font-family: var(--font-mono);
      font-weight: 600;
      font-size: 0.71rem;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      color: var(--grey-dark);
      padding: 7px 9px 9px;
      border-bottom: 2px solid var(--black);
    }}

    .data-table td {{
      padding: 7px 9px;
      border-bottom: 1px solid rgba(0,0,0,0.07);
      vertical-align: middle;
    }}

    .data-table tr:last-child td {{ border-bottom: none; }}

    .data-table tr.row-highlight {{
      background: rgba(216, 44, 44, 0.08);
      font-weight: 600;
    }}

    .data-table tr.row-highlight td:first-child {{
      border-left: 3px solid var(--red);
    }}

    /* ===== FIGURE CONTAINER ===== */
    .fig-box {{
      background: var(--white);
      border: var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 8px 12px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }}

    .fig-box img {{
      width: 100%;
      height: auto;
      max-height: 45vh;
      object-fit: contain;
      display: block;
    }}

    /* ===== SLIDE VARIANTS ===== */
    .slide--dark {{
      background: var(--black);
      color: var(--white);
    }}

    .slide--dark .label {{ color: rgba(255,255,255,0.45); }}
    .slide--dark .subtitle {{ color: rgba(255,255,255,0.6); }}

    .slide--light {{
      background: var(--light);
    }}

    /* ===== ANIMATIONS ===== */
    .anim-entry {{
      opacity: 0;
      transform: translateY(12px);
      animation: slideUp 360ms ease-out forwards;
    }}

    .anim-d1 {{ animation-delay: 60ms; }}
    .anim-d2 {{ animation-delay: 120ms; }}

    @keyframes slideUp {{
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    @media (prefers-reduced-motion: reduce) {{
      .anim-entry {{ animation: none; opacity: 1; transform: none; }}
    }}

    /* ===== NAV & GUION DRAWER ===== */
    .nav-hint {{
      position: fixed;
      bottom: 12px;
      left: 2rem;
      font-family: var(--font-mono);
      font-size: 0.72rem;
      color: var(--grey);
      z-index: 100;
      cursor: pointer;
      user-select: none;
    }}

    .guion-box {{
      position: fixed;
      bottom: 38px;
      left: 2rem;
      right: 2rem;
      max-width: 980px;
      background: rgba(26, 26, 26, 0.94);
      color: var(--white);
      padding: 14px 20px;
      border-left: 4px solid var(--red);
      border-radius: var(--radius);
      font-size: 0.88rem;
      line-height: 1.5;
      z-index: 200;
      display: none;
      box-shadow: 0 8px 24px rgba(0,0,0,0.25);
    }}

    .guion-box.active {{
      display: block;
    }}

    /* ===== PRINT / PDF SUPPORT ===== */
    @media print {{
      @page {{ size: 13.333in 7.5in; margin: 0; }}
      html, body {{ overflow: visible; height: auto; }}
      .deck {{ display: block; width: 100%; height: auto; }}
      .slide {{ page-break-after: always; break-after: page; width: 100vw; height: 100vh; }}
      .nav-hint, .guion-box {{ display: none !important; }}
      .anim-entry {{ opacity: 1 !important; transform: none !important; animation: none !important; }}
    }}
  </style>
</head>
<body>

  <!-- GUION -->
  <div class="guion-box" id="guion-box"></div>

  <div class="deck" id="deck">

    <!-- ==================== PORTADA ==================== -->
    <section class="slide slide--dark" id="slide-0" data-guion="Presentación Avance 3 · Equipo EMCR. Tribunales de Familia de la Corte de Apelaciones de Valparaíso (2015–2025).">
      <div class="ruler" style="background: var(--red);"></div>
      <span class="slide-num text-muted">Portada</span>
      <div class="slide-inner" style="justify-content: flex-end; padding-bottom: 5.5rem;">
        <div class="anim-entry">
          <p class="label" style="color: rgba(255,255,255,0.4);">Ciencia de Datos 2026 · Avance 3</p>
          <h1 class="hero-title text-white" style="max-width: 860px; margin-bottom: var(--sp-sm);">
            Rendimiento y<br>explicabilidad en<br>Tribunales de Familia
          </h1>
          <div class="divider" style="margin-bottom: var(--sp-sm);"></div>
          <p class="body" style="color: rgba(255,255,255,0.6); max-width: 580px;">
            Tribunales de Familia de la C.A. de Valparaíso, 2015–2025 · Equipo EMCR
          </p>
        </div>
        <div class="anim-entry anim-d2" style="position: absolute; bottom: 3rem; right: 2.5rem; text-align: right;">
          <p class="small" style="color: rgba(255,255,255,0.45); line-height: 1.8;">
            Cristóbal Rojas<br>Emanuel Herrera<br>Nicholas Espinoza
          </p>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 1 ==================== -->
    <section class="slide" id="slide-1" data-guion="Lámina 1 (≈ 40 s): La ley fija 30 días hábiles para realizar una audiencia de Familia, pero hay esperas de hasta 339. Queremos predecir, al momento de agendar, si la espera superará los 60 días, para que el abogado cobre mejor y proteja a su cliente a tiempo.">
      <div class="ruler ruler--blue"></div>
      <span class="slide-num">1 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h1">1. Motivación y pregunta predictiva</h2>
          <p class="subtitle">Tribunales de Familia de la C.A. de Valparaíso, 2015–2025 · Equipo EMCR</p>
          <div class="divider divider--blue"></div>
        </div>

        <div class="grid-equal--3 anim-entry anim-d1" style="align-items: stretch;">
          <!-- Cuadro izquierdo -->
          <div class="card card--blue-list" style="border-top: 4px solid var(--black);">
            <h3 class="h3">El problema</h3>
            <ul class="swiss-list">
              <li><strong>Plazo legal vs. realidad:</strong> la ley fija 30 días hábiles para realizar la audiencia (Ley 19.968, arts. 59 y 61), pero hay esperas de hasta 339 días.</li>
              <li><strong>Honorarios:</strong> cobrar una tarifa fija sin saber si la audiencia llega en 15 días o en tres meses afecta el margen del estudio.</li>
              <li><strong>Riesgo para el cliente:</strong> en alimentos, cuidado personal o relación directa y regular, esperar más de 60 días obliga a pedir medidas provisorias o escritos de agilización.</li>
            </ul>
          </div>

          <!-- Cuadro central -->
          <div class="card" style="border-top: 4px solid var(--red);">
            <h3 class="h3 text-red">Qué queremos predecir</h3>
            <ul class="swiss-list">
              <li><strong>Pregunta:</strong> cuando el tribunal agenda una audiencia (<span class="mono">T = FECHA_PROGRAMACION</span>), ¿la espera superará los 60 días hábiles, el doble del plazo legal?</li>
              <li><strong>Tarea:</strong> clasificación binaria (<span class="mono">y = 1</span> si la espera supera 60 días hábiles).</li>
              <li><strong>Criterio de éxito:</strong> en el test 2024–2025, un AP de al menos 2,5 veces la prevalencia, un ROC-AUC sobre 0,84 y detectar al menos el 65 % de las demoras severas.</li>
            </ul>
          </div>

          <!-- Cuadro derecho -->
          <div class="card card--blue-list" style="border-top: 4px solid var(--blue);">
            <h3 class="h3 text-blue">Para qué le sirve al abogado</h3>
            <ul class="swiss-list">
              <li><strong>Cobrar mejor:</strong> si el riesgo de demora es ≥ 0,35, conviene cobrar por etapas o agregar una cláusula por tramitación prolongada.</li>
              <li><strong>Anticiparse:</strong> ante una alerta en una audiencia de juicio o preparatoria, puede pedir alimentos provisorios o coordinar los peritajes (SML/DAM) con tiempo.</li>
              <li><strong>Hablar con datos:</strong> le da al cliente una estimación basada en 466.178 audiencias reales, no en la intuición.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 2 ==================== -->
    <section class="slide slide--light" id="slide-2" data-guion="Lámina 2 (≈ 40 s): Usamos 466.178 audiencias de 15 juzgados de Valparaíso, con 8 variables que se conocen al agendar. Los gráficos muestran que la demora se disparó después de la pandemia, y por eso entrenamos desde 2021. También muestran que el tipo de audiencia marca la diferencia: casi la mitad de los juicios superan los 60 días, mientras que las inmediatas nunca lo hacen.">
      <div class="ruler"></div>
      <span class="slide-num">2 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">2. Datos, variables y control de fuga</h2>
          <p class="subtitle">API PJUD: 466.178 audiencias (280.795 causas) en 15 juzgados de Familia, 2015–2025</p>
        </div>

        <div class="card anim-entry anim-d1" style="border-left: 4px solid var(--red); padding: 14px 20px;">
          <h3 class="h3" style="margin-bottom: 6px;">Qué entra al modelo y qué queda fuera</h3>
          <ul class="swiss-list">
            <li><strong>Variable objetivo:</strong> <span class="mono">Y_SEVERA = 1</span> si la espera supera 60 días hábiles. Prevalencia: 23,4 % en train (2021–2023) y 15,6 % en test (2024–2025).</li>
            <li><strong>8 predictores, todos conocidos al agendar:</strong> tribunal, tipo de audiencia, procedimiento, macromateria, videoconferencia, n.º de audiencia en la causa, y mes y día de programación.</li>
            <li><strong>Excluidas por fuga:</strong> <span class="mono">DIAS_TRAMITACION_PREVIA</span>, <span class="mono">DURACION_MINUTOS</span>, <span class="mono">FLG_AUDIENCIA_FRUSTRADA</span> y <span class="mono">TOTAL_AUDIENCIAS_CAUSA</span>, porque se conocen después de T.</li>
          </ul>
        </div>

        <div class="fig-box anim-entry anim-d2">
          <img src="{fig01_uri}" alt="EDA: Cambio de régimen y factor principal Tipo de Audiencia" style="max-height: 44vh;">
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 3 ==================== -->
    <section class="slide" id="slide-3" data-guion="Lámina 3 (≈ 40 s): Comparamos cinco modelos con los mismos folds y un Pipeline sin fuga. Elegimos el de mayor AP en validación, y XGBoost y CatBoost fueron los mejores. Si incluimos los años anteriores a 2021, el recall cae de 48 % a 16 %.">
      <div class="ruler ruler--blue"></div>
      <span class="slide-num">3 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">3. Modelos, pipeline y validación</h2>
          <p class="subtitle">Primero se separa el test por fecha → 5-fold CV en train → evaluación final en test</p>
        </div>

        <div class="card card--light card--blue-list anim-entry anim-d1" style="border-left: 4px solid var(--blue); padding: 13px 20px;">
          <h3 class="h3 text-blue" style="margin-bottom: 5px;">Cómo construimos y validamos los modelos</h3>
          <ul class="swiss-list" style="gap: 5px; font-size: 0.85rem;">
            <li><strong>Modelos comparados:</strong> Dummy (línea base), regresión logística (lineal e interpretable), Random Forest (<span class="mono">max_depth = 12</span>, <span class="mono">min_samples_leaf = 20</span>), y XGBoost y CatBoost (boosting que capta interacciones tribunal × tipo de audiencia).</li>
            <li><strong>Preprocesamiento:</strong> <span class="mono">OneHotEncoder</span> para las 4 categóricas y <span class="mono">StandardScaler</span> para las 4 numéricas, dentro de un <span class="mono">Pipeline</span> que se ajusta solo con train en cada fold. Todos los modelos usan los mismos folds.</li>
            <li><strong>Por qué entrenar desde 2021:</strong> el sistema cambió tras la pandemia. Entrenamos con 2021–2023 (<span class="mono">n = 130.057</span>) y evaluamos en 2024–2025 (<span class="mono">n = 83.410</span>). Con toda la serie 2015–2023, el recall de XGBoost caía de 48 % a 16 %.</li>
            <li><strong>Criterio de elección:</strong> el modelo con mayor AP en CV y mayor recall en el umbral de operación, confirmado en el test.</li>
          </ul>
        </div>

        <div class="fig-box anim-entry anim-d2">
          <img src="{fig02_uri}" alt="Validación Cruzada y Efecto del Cambio de Régimen" style="max-height: 41vh;">
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 4 ==================== -->
    <section class="slide" id="slide-4" data-guion="Lámina 4 (≈ 40 s): En test, XGBoost logra un ROC-AUC de 0,86 y un AP tres veces mejor que el azar. Entre train y test baja apenas 0,03, así que no hay sobreajuste relevante. No usamos accuracy porque un modelo que nunca predice demora ya saca 84 %.">
      <div class="ruler"></div>
      <span class="slide-num">4 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">4. Rendimiento comparado: CV, train y test</h2>
          <p class="subtitle">Clase positiva: demora &gt; 60 días hábiles · Test 2024–2025: n = 83.410, prevalencia 15,6 %</p>
        </div>

        <!-- Tabla sin cambios en cifras -->
        <div class="card anim-entry anim-d1" style="padding: 12px 16px;">
          <table class="data-table">
            <thead>
              <tr>
                <th>Modelo / Algoritmo</th>
                <th>CV 5-Fold AP (±s)</th>
                <th>Train ROC-AUC</th>
                <th>Test ROC-AUC</th>
                <th>Test AP (PR-AUC)</th>
                <th>Acc @0.50</th>
                <th>Prec @0.50</th>
                <th>Recall @0.50</th>
                <th>F1 @0.50</th>
                <th>Prec @0.35</th>
                <th>Recall @0.35</th>
                <th>F1 @0.35</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="mono">0. Dummy Basal (Moda)</span></td>
                <td class="mono">0.234 (±0.000)</td>
                <td class="mono">0.500</td>
                <td class="mono">0.500</td>
                <td class="mono">0.156 (1.0x)</td>
                <td class="mono">0.844</td>
                <td class="mono">0.000</td>
                <td class="mono">0.000</td>
                <td class="mono">0.000</td>
                <td class="mono">0.000</td>
                <td class="mono">0.000</td>
                <td class="mono">0.000</td>
              </tr>
              <tr>
                <td><span class="mono">1. Regresión Logística</span></td>
                <td class="mono">{cv['Regresión Logística']['AP_mean']:.3f} (±{cv['Regresión Logística']['AP_std']:.3f})</td>
                <td class="mono">{te['Regresión Logística']['train_roc_auc']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_roc_auc']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_ap']:.3f} (2.9x)</td>
                <td class="mono">{te['Regresión Logística']['test_acc_50']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_prec_50']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_rec_50']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_f1_50']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_prec_35']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_rec_35']:.3f}</td>
                <td class="mono">{te['Regresión Logística']['test_f1_35']:.3f}</td>
              </tr>
              <tr>
                <td><span class="mono">2. Random Forest</span></td>
                <td class="mono">{cv['Random Forest']['AP_mean']:.3f} (±{cv['Random Forest']['AP_std']:.3f})</td>
                <td class="mono">{te['Random Forest']['train_roc_auc']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_roc_auc']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_ap']:.3f} (3.1x)</td>
                <td class="mono">{te['Random Forest']['test_acc_50']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_prec_50']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_rec_50']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_f1_50']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_prec_35']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_rec_35']:.3f}</td>
                <td class="mono">{te['Random Forest']['test_f1_35']:.3f}</td>
              </tr>
              <tr>
                <td><span class="mono">3. CatBoost (Ensamble)</span></td>
                <td class="mono">{cv['CatBoost']['AP_mean']:.3f} (±{cv['CatBoost']['AP_std']:.3f})</td>
                <td class="mono">{te['CatBoost']['train_roc_auc']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_roc_auc']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_ap']:.3f} (3.1x)</td>
                <td class="mono">{te['CatBoost']['test_acc_50']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_prec_50']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_rec_50']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_f1_50']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_prec_35']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_rec_35']:.3f}</td>
                <td class="mono">{te['CatBoost']['test_f1_35']:.3f}</td>
              </tr>
              <tr class="row-highlight">
                <td><span class="mono text-red">4. XGBoost (Recomendado)</span></td>
                <td class="mono">{cv['XGBoost']['AP_mean']:.3f} (±{cv['XGBoost']['AP_std']:.3f})</td>
                <td class="mono">{te['XGBoost']['train_roc_auc']:.3f}</td>
                <td class="mono">{te['XGBoost']['test_roc_auc']:.3f}</td>
                <td class="mono text-red">{te['XGBoost']['test_ap']:.3f} (3.1x)</td>
                <td class="mono">{te['XGBoost']['test_acc_50']:.3f}</td>
                <td class="mono">{te['XGBoost']['test_prec_50']:.3f}</td>
                <td class="mono">{te['XGBoost']['test_rec_50']:.3f}</td>
                <td class="mono">{te['XGBoost']['test_f1_50']:.3f}</td>
                <td class="mono">{te['XGBoost']['test_prec_35']:.3f}</td>
                <td class="mono text-red">{te['XGBoost']['test_rec_35']:.3f}</td>
                <td class="mono text-red">{te['XGBoost']['test_f1_35']:.3f}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="grid-equal--2 anim-entry anim-d2">
          <!-- Cuadro Overfitting -->
          <div class="card card--light card--blue-list" style="border-left: 4px solid var(--blue);">
            <h3 class="h3 text-blue">¿Hay sobreajuste?</h3>
            <ul class="swiss-list">
              <li><strong>No severo:</strong> el ROC-AUC de XGBoost baja de 0,889 en train a 0,860 en test, una brecha de 0,03. Limitar la complejidad (<span class="mono">max_depth = 6</span>, <span class="mono">subsample = 0,85</span>) ayudó.</li>
              <li><strong>Por qué baja el AP (0,686 en CV → 0,484 en test):</strong> el AP depende de la prevalencia, que cayó de 23,4 % a 15,6 % a medida que los tribunales absorbieron el rezago de la pandemia. Medido contra el azar, el modelo rinde igual: 3,1 veces la línea base.</li>
            </ul>
          </div>

          <!-- Cuadro Accuracy -->
          <div class="card card--light" style="border-left: 4px solid var(--red);">
            <h3 class="h3 text-red">Por qué no usamos accuracy</h3>
            <ul class="swiss-list">
              <li>Un modelo que siempre dice "sin demora" logra 84,4 % de accuracy sin detectar un solo caso.</li>
              <li>Por eso priorizamos el AP, que mide qué tan bien se ordenan los casos de riesgo, y el recall y el F1 en el umbral de operación.</li>
              <li>XGBoost y CatBoost superan a la regresión logística (+3,5 puntos de AP y +11 de recall @0,50) porque captan la interacción tribunal × tipo de audiencia.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 5 ==================== -->
    <section class="slide slide--light" id="slide-5" data-guion="Lámina 5 (≈ 40 s): Los modelos de árboles superan a la regresión logística en ambas curvas. Bajamos el umbral a 0,35 porque no advertir una demora cuesta más que una falsa alarma, y con eso detectamos el 67,5 % de los casos.">
      <div class="ruler ruler--blue"></div>
      <span class="slide-num">5 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">5. Curvas ROC y Precision–Recall, y elección del umbral</h2>
          <p class="subtitle">Probabilidades estimadas sobre el test 2024–2025 (n = 83.410)</p>
        </div>

        <div class="fig-box anim-entry anim-d1">
          <img src="{fig03_uri}" alt="Curvas ROC y Precision-Recall en Test" style="max-height: 46vh;">
        </div>

        <div class="card anim-entry anim-d2" style="border-left: 4px solid var(--red); padding: 14px 20px;">
          <h3 class="h3" style="margin-bottom: 6px;">Qué muestran las curvas y por qué bajamos el umbral</h3>
          <ul class="swiss-list">
            <li><strong>Curvas:</strong> los modelos de árboles quedan sobre la regresión logística, y su AP (0,484) triplica la línea base (0,156).</li>
            <li><strong>Por qué 0,35:</strong> en Familia, no advertir una demora cuesta más que una falsa alarma: se cobra mal y el cliente queda sin medidas a tiempo. Fijamos el umbral por ese criterio, no buscando el mejor resultado en test.</li>
            <li><strong>Resultado en test:</strong> el recall sube de 48,0 % a 67,5 % y el F1 llega a 0,506.</li>
          </ul>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 6 ==================== -->
    <section class="slide" id="slide-6" data-guion="Lámina 6 (≈ 40 s): Con el nuevo umbral detectamos 2.539 demoras más, a cambio de más falsas alarmas. El bootstrap confirma que la ventaja de XGBoost sobre la regresión logística es real.">
      <div class="ruler"></div>
      <span class="slide-num">6 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">6. Matrices de confusión e incertidumbre</h2>
          <p class="subtitle">Test 2024–2025 (n = 83.410) · Bootstrap con B = 500 réplicas</p>
        </div>

        <div class="fig-box anim-entry anim-d1">
          <img src="{fig04_uri}" alt="Matrices de Confusión y Bootstrap en Test" style="max-height: 44vh;">
        </div>

        <div class="grid-equal--2 anim-entry anim-d2">
          <!-- Cuadro Matriz -->
          <div class="card card--light" style="border-left: 4px solid var(--red);">
            <h3 class="h3 text-red">Qué cambia en la práctica</h3>
            <ul class="swiss-list">
              <li><strong>Umbral 0,50:</strong> detecta 6.239 demoras severas, pero se le escapan 6.761 (52,0 %).</li>
              <li><strong>Umbral 0,35:</strong> detecta 8.778 (67,5 %). Avisa 2.539 causas críticas más, a cambio de unas 6.800 falsas alarmas adicionales (cerca de 2,7 por cada acierto extra).</li>
            </ul>
          </div>

          <!-- Cuadro Bootstrap -->
          <div class="card card--light card--blue-list" style="border-left: 4px solid var(--blue);">
            <h3 class="h3 text-blue">Qué nos dice el bootstrap</h3>
            <ul class="swiss-list">
              <li><strong>IC 95 % del AP:</strong> XGBoost [0,475; 0,493] y regresión logística [0,440; 0,459]. La diferencia es +0,035 (IC [+0,029; +0,042]), que no incluye el cero.</li>
              <li><strong>Alcance:</strong> el modelo queda fijo, así que el bootstrap mide la incertidumbre por el tamaño del test, no la que habría al reentrenar con otros datos.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 7 ==================== -->
    <section class="slide slide--light" id="slide-7" data-guion="Lámina 7 (≈ 40 s): En XGBoost, el riesgo sube sobre todo en causas contenciosas y audiencias de juicio, como anticipaba el EDA, y baja casi a cero en las inmediatas. El tribunal también influye, pero esto explica cómo decide el modelo, no qué causa la demora.">
      <div class="ruler ruler--blue"></div>
      <span class="slide-num">7 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">7. ¿En qué se fija el modelo? (SHAP global)</h2>
          <p class="subtitle">Modelo XGBoost · muestra estratificada de 2.000 audiencias del test · salida en log-odds de demora &gt; 60 días</p>
        </div>

        <div class="grid-asym--chart-left anim-entry anim-d1">
          <div class="fig-box" style="padding: 12px;">
            <img src="{fig05_uri}" alt="SHAP Beeswarm Global" style="max-height: 60vh;">
          </div>

          <div class="card" style="border-left: 4px solid var(--black); padding: 20px 22px;">
            <h3 class="h3">En qué se fija el modelo</h3>
            <ul class="swiss-list" style="gap: 11px;">
              <li><strong>Tipo de causa y de audiencia:</strong> lo que más sube el riesgo es que el procedimiento sea contencioso y que la audiencia sea de juicio, en línea con el EDA (η² = 10,9 %). La audiencia inmediata, en cambio, casi descarta la demora.</li>
              <li><strong>El tribunal importa:</strong> La Ligua y Viña del Mar suben el riesgo; San Antonio y Los Andes lo bajan.</li>
              <li><strong>Calendario y modalidad:</strong> las audiencias programadas a fin de año y las por videoconferencia tienden a esperar más.</li>
              <li><strong>Ojo:</strong> SHAP explica cómo decide el modelo, no qué causa la demora. Cambiar de tribunal o de modalidad no garantiza esperar menos.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 8 ==================== -->
    <section class="slide" id="slide-8" data-guion="Lámina 8 (≈ 40 s): Elegimos dos extremos: un juicio en Viña del Mar recibió 87 % de riesgo y tardó 98 días, y una audiencia inmediata en San Felipe recibió un riesgo cercano a cero y se realizó el mismo día. Las mismas variables empujan en sentidos contrarios.">
      <div class="ruler"></div>
      <span class="slide-num">8 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">8. SHAP local: dos aciertos opuestos</h2>
          <p class="subtitle">Elegimos un juicio y una audiencia urgente porque representan los dos extremos de riesgo · XGBoost, log-odds</p>
        </div>

        <div class="grid-equal--2 anim-entry anim-d1">
          <!-- Caso 1 -->
          <div style="display: flex; flex-direction: column; gap: 10px;">
            <div class="fig-box">
              <img src="{fig06a_uri}" alt="Caso 1 SHAP Waterfall" style="max-height: 40vh;">
            </div>
            <div class="card card--light" style="border-left: 4px solid var(--red);">
              <h3 class="h3 text-red" style="margin-bottom: 6px;">Caso 1 · Alerta correcta (RIT 1271-C-1836-2024)</h3>
              <ul class="swiss-list" style="font-size: 0.84rem;">
                <li><strong>Contexto:</strong> audiencia de juicio contenciosa en el Juzgado de Familia de Viña del Mar, programada en diciembre.</li>
                <li><strong>Resultado:</strong> esperó 98 días hábiles. El modelo estimó un riesgo de 87 % (de −1,21 a +1,90 log-odds). Ser de juicio, haberse programado en diciembre y el tribunal suman casi +2,7 log-odds.</li>
                <li><strong>Uso:</strong> el abogado habría podido cobrar como juicio largo y pedir medidas provisorias desde el inicio.</li>
              </ul>
            </div>
          </div>

          <!-- Caso 2 -->
          <div style="display: flex; flex-direction: column; gap: 10px;">
            <div class="fig-box">
              <img src="{fig06b_uri}" alt="Caso 2 SHAP Waterfall" style="max-height: 40vh;">
            </div>
            <div class="card card--light card--blue-list" style="border-left: 4px solid var(--blue);">
              <h3 class="h3 text-blue" style="margin-bottom: 6px;">Caso 2 · Vía rápida (RIT 1268-P-931-2025)</h3>
              <ul class="swiss-list" style="font-size: 0.84rem;">
                <li><strong>Contexto:</strong> audiencia inmediata de medidas de protección en el Juzgado de Familia de San Felipe.</li>
                <li><strong>Resultado:</strong> se realizó el mismo día. El modelo estimó un riesgo de 0,01 % (−8,86 log-odds); solo ser una audiencia inmediata aporta −4,9.</li>
                <li><strong>Contraste:</strong> el tipo de audiencia y el procedimiento empujan en sentido contrario al caso 1.</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 9 ==================== -->
    <section class="slide slide--light" id="slide-9" data-guion="Lámina 9 (≈ 40 s): Aquí está el error más costoso: un 12 % de riesgo para una causa que tardó 91 días. Los tres modelos fallan igual, así que probablemente la demora vino de algo que no está en los datos, como un peritaje.">
      <div class="ruler ruler--blue"></div>
      <span class="slide-num">9 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">9. SHAP local: un error que vale la pena entender</h2>
          <p class="subtitle">Elegimos un falso negativo porque es el error más costoso para el abogado</p>
        </div>

        <div class="grid-asym--chart-left anim-entry anim-d1">
          <div class="fig-box" style="padding: 12px;">
            <img src="{fig06c_uri}" alt="Caso 3 SHAP Waterfall Falso Negativo" style="max-height: 58vh;">
          </div>

          <div class="card" style="border-left: 4px solid var(--red); padding: 18px 22px;">
            <h3 class="h3 text-red">Caso 3 · Falso negativo (RIT 1264-F-416-2023)</h3>
            <ul class="swiss-list" style="gap: 9px;">
              <li><strong>Contexto:</strong> audiencia de VIF en el Juzgado de Familia de Los Andes, programada el 23-02-2024. Era la 4.ª audiencia de la causa.</li>
              <li><strong>Resultado:</strong> esperó 91 días hábiles, pero XGBoost estimó 12 % de riesgo (RF 14,5 %, regresión logística 4,9 %).</li>
              <li><strong>Qué muestra SHAP:</strong> ser la 4.ª audiencia sube el riesgo (+1,02), pero el tribunal ágil (−0,64), que no sea contenciosa (−0,34) ni de juicio (−0,28) pesan más y dejan la predicción en −1,99 log-odds.</li>
              <li><strong>Explicación probable:</strong> la demora vino de algo que no está en los datos, como peritajes del SML o DAM, exhortos o problemas de notificación.</li>
              <li><strong>Lección:</strong> los tres modelos fallan igual. No es un problema de ajuste, sino de información que falta.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LÁMINA 10 ==================== -->
    <section class="slide slide--dark" id="slide-10" data-guion="Lámina 10 (≈ 40 s): Recomendamos XGBoost con umbral 0,35, que detecta dos de cada tres demoras severas. Su límite son los datos que el PJUD no registra, y el siguiente paso es agregar la congestión reciente y cruzar con sentencias.">
      <div class="ruler" style="background: var(--red);"></div>
      <span class="slide-num text-muted">10 / 10</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h1 text-white">10. Conclusiones</h2>
          <p class="subtitle">Modelo recomendado, principal limitación y próximo paso</p>
          <div class="divider"></div>
        </div>

        <div class="grid-equal--3 anim-entry anim-d1" style="align-items: stretch;">
          <!-- Cuadro 1 -->
          <div class="card card--dark" style="background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12); border-top: 4px solid var(--red);">
            <h3 class="h3 text-white">Recomendamos XGBoost con umbral 0,35</h3>
            <ul class="swiss-list" style="gap: 9px;">
              <li><strong>Rendimiento:</strong> es el mejor en el test 2024–2025 (ROC-AUC 0,860; AP 0,484, frente a 0,449 de la regresión logística y 0,156 del azar).</li>
              <li><strong>Ventaja real:</strong> el IC 95 % de la diferencia de AP con la regresión logística, [+0,029; +0,042], no incluye el cero.</li>
              <li><strong>Coherencia jurídica:</strong> SHAP muestra que el modelo asigna más riesgo a los juicios contenciosos y casi ninguno a las audiencias inmediatas.</li>
              <li><strong>En la práctica:</strong> detecta 2 de cada 3 demoras severas (67,5 %).</li>
            </ul>
          </div>

          <!-- Cuadro 2 -->
          <div class="card card--dark" style="background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12); border-top: 4px solid var(--grey);">
            <h3 class="h3 text-white">Principal limitación</h3>
            <ul class="swiss-list" style="gap: 9px;">
              <li>El PJUD solo registra las audiencias realizadas y sus datos administrativos.</li>
              <li>No vemos los pasos intermedios del expediente (peritajes, incidentes, notificaciones) ni las audiencias suspendidas, lo que genera un sesgo de supervivencia.</li>
              <li>Como mostró el caso 3, eso pone un techo al recall cuando la demora nace fuera del registro.</li>
            </ul>
          </div>

          <!-- Cuadro 3 -->
          <div class="card card--dark" style="background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12); border-top: 4px solid var(--blue);">
            <h3 class="h3 text-white">Próximo paso</h3>
            <ul class="swiss-list" style="gap: 9px;">
              <li><strong>Congestión reciente:</strong> agregar la mediana de espera y el volumen agendado en los últimos 30 días por tribunal × tipo de audiencia, usando solo datos anteriores a T.</li>
              <li><strong>Sentencias:</strong> cruzar con las 40.446 sentencias de Familia de juris.pjud.cl (reporte 05) para estimar no solo la próxima espera, sino la duración total del juicio.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== CIERRE ==================== -->
    <section class="slide slide--dark" id="slide-11" data-guion="Ronda de preguntas (3 minutos).">
      <div class="ruler" style="background: var(--red);"></div>
      <span class="slide-num text-muted">Cierre</span>
      <div class="slide-inner" style="align-items: center; justify-content: center; text-align: center; padding-left: 2.5rem;">
        <div class="anim-entry">
          <div style="width: 64px; height: 3px; background: var(--red); margin: 0 auto var(--sp-md);"></div>
          <h2 class="hero-title text-white" style="font-size: clamp(3rem, 6vw, 5rem);">Preguntas</h2>
          <p class="body" style="color: rgba(255,255,255,0.45); margin-top: var(--sp-sm);">
            Cristóbal · Emanuel · Nicholas
          </p>
        </div>
      </div>
    </section>

    <!-- ==================== ANEXO 1 ==================== -->
    <section class="slide slide--light" id="slide-12" data-guion="Anexo 1: Árbol entrenado aparte con fines ilustrativos; no es un componente de XGBoost.">
      <div class="ruler ruler--blue"></div>
      <span class="slide-num">Anexo 1</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">Anexo 1: Un árbol pequeño (max_depth = 3)</h2>
          <p class="subtitle">Árbol entrenado aparte con fines ilustrativos; no es un componente de XGBoost</p>
        </div>

        <div class="fig-box anim-entry anim-d1">
          <img src="{fig07_uri}" alt="Árbol pequeño max_depth=3" style="max-height: 48vh;">
        </div>

        <div class="card card--blue-list anim-entry anim-d2" style="border-left: 4px solid var(--blue); padding: 14px 20px;">
          <h3 class="h3 text-blue" style="margin-bottom: 6px;">Por qué no basta con un árbol</h3>
          <ul class="swiss-list">
            <li>Un árbol de profundidad 3 se puede seguir a mano: corta por audiencia de juicio, procedimiento y tribunal. Pero predice peor que el ensamble.</li>
            <li>Random Forest y XGBoost combinan cientos de árboles, así que para explicarlos se necesita SHAP.</li>
          </ul>
        </div>
      </div>
    </section>

    <!-- ==================== ANEXO 2 ==================== -->
    <section class="slide" id="slide-13" data-guion="Anexo 2: Respuestas de respaldo para la ronda de preguntas del profesor.">
      <div class="ruler"></div>
      <span class="slide-num">Anexo 2</span>
      <div class="slide-inner">
        <div class="anim-entry">
          <h2 class="h2">Anexo 2: Respuestas a las preguntas de defensa</h2>
          <p class="subtitle">Respaldo para la ronda de preguntas</p>
        </div>

        <!-- Fila superior: P1, P2, P3 -->
        <div class="grid-equal--3 anim-entry anim-d1">
          <div class="card card--light" style="border-left: 4px solid var(--red); padding: 14px 18px;">
            <h3 class="h3 text-red" style="font-size: 0.96rem;">¿Qué significa un error del modelo para el problema?</h3>
            <ul class="swiss-list" style="font-size: 0.83rem;">
              <li>Un falso negativo deja al cliente sin medidas a tiempo y al estudio cobrando de menos; una falsa alarma solo adelanta trámites.</li>
              <li>Por eso priorizamos el recall y usamos el AP en vez de accuracy: con una demora del 15,6 %, un modelo que nunca la predice saca 84,4 %.</li>
            </ul>
          </div>

          <div class="card card--light card--blue-list" style="border-left: 4px solid var(--blue); padding: 14px 18px;">
            <h3 class="h3 text-blue" style="font-size: 0.96rem;">¿Qué evidencia permite elegir entre los modelos?</h3>
            <ul class="swiss-list" style="font-size: 0.83rem;">
              <li>XGBoost tiene el mayor AP en CV (0,686) y en test (0,484), y el IC 95 % de su ventaja sobre la regresión logística no incluye el cero.</li>
              <li>No hay fuga (variables conocidas al agendar, preprocesamiento dentro del Pipeline) ni sobreajuste relevante (ROC-AUC 0,889 en train y 0,860 en test).</li>
            </ul>
          </div>

          <div class="card card--light card--blue-list" style="border-left: 4px solid var(--black); padding: 14px 18px;">
            <h3 class="h3" style="font-size: 0.96rem;">¿Las variables relevantes coinciden con el EDA?</h3>
            <ul class="swiss-list" style="font-size: 0.83rem;">
              <li>Sí: el tipo de audiencia, que en el EDA explicaba el 10,9 % de la variabilidad, aparece entre las primeras en SHAP junto al procedimiento contencioso.</li>
              <li>También coincide la brecha entre tribunales: La Ligua y Viña del Mar suben el riesgo, y San Antonio y Los Andes lo bajan.</li>
            </ul>
          </div>
        </div>

        <!-- Fila inferior: P4 y P5 -->
        <div class="grid-equal--2 anim-entry anim-d2">
          <div class="card card--light" style="border-left: 4px solid var(--red); padding: 14px 18px;">
            <h3 class="h3 text-red" style="font-size: 0.96rem;">¿Cómo se explica un acierto y un error, y qué falta antes de usarlo?</h3>
            <ul class="swiss-list" style="font-size: 0.83rem;">
              <li>El acierto (caso 1) junta juicio, contencioso y un tribunal lento. El error (caso 3) parece una causa rápida, pero la demora vino de algo que no está en los datos.</li>
              <li>Antes de usarlo hay que recalibrar las probabilidades con datos recientes y agregar información del expediente (peritajes, notificaciones).</li>
            </ul>
          </div>

          <div class="card card--light card--blue-list" style="border-left: 4px solid var(--blue); padding: 14px 18px;">
            <h3 class="h3 text-blue" style="font-size: 0.96rem;">¿Cómo eligieron el umbral 0,35?</h3>
            <ul class="swiss-list" style="font-size: 0.83rem;">
              <li>Por criterio de negocio: no advertir una demora cuesta más que una falsa alarma, así que priorizamos el recall.</li>
              <li>No lo elegimos optimizando en test; como mejora, validaríamos el umbral en la validación cruzada de train.</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

  </div><!-- /deck -->

  <script>
    const slides   = document.querySelectorAll('.slide');
    const guionBox = document.getElementById('guion-box');
    const total    = slides.length;
    let current    = 0;

    function updateGuion() {{
      const g = slides[current].getAttribute('data-guion') || '';
      guionBox.innerHTML = '<strong>Guion de exposición:</strong> ' + g;
    }}

    function toggleGuion() {{
      guionBox.classList.toggle('active');
      updateGuion();
    }}

    function goTo(index) {{
      if (index < 0 || index >= total) return;
      current = index;
      slides[current].scrollIntoView({{ behavior: 'smooth', inline: 'start' }});
      updateGuion();
    }}

    document.addEventListener('keydown', (e) => {{
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown') {{ e.preventDefault(); goTo(current + 1); }}
      if (e.key === 'ArrowLeft'  || e.key === 'ArrowUp'   || e.key === 'PageUp')   {{ e.preventDefault(); goTo(current - 1); }}
      if (e.key === 'Home') {{ e.preventDefault(); goTo(0); }}
      if (e.key === 'End')  {{ e.preventDefault(); goTo(total - 1); }}
      if (e.key === 'g' || e.key === 'G') {{ e.preventDefault(); toggleGuion(); }}
    }});

    const observer = new IntersectionObserver((entries) => {{
      entries.forEach(entry => {{
        if (entry.isIntersecting) {{
          const idx = Array.from(slides).indexOf(entry.target);
          if (idx !== -1) {{
            current = idx;
            updateGuion();
          }}
        }}
      }});
    }}, {{ root: null, threshold: 0.6 }});

    slides.forEach(s => observer.observe(s));
    updateGuion();
  </script>
</body>
</html>
"""

    HTML_OUT_REPORTS.write_text(html, encoding="utf-8")
    print(f"  HTML guardado en: {HTML_OUT_REPORTS}")
    try:
        if HTML_OUT_DOCS.parent.exists():
            HTML_OUT_DOCS.write_text(html, encoding="utf-8")
            print(f"  Copia HTML guardada en: {HTML_OUT_DOCS}")
    except Exception as e:
        print(f"  Nota: no se pudo copiar a D:\\ ({e})")


# =========================================================================
# 3. GENERACIÓN DE PPTX EN EL MISMO SISTEMA DE DISEÑO SUIZO MINIMALISTA
# =========================================================================
RGB_RED = RGBColor(216, 44, 44)      # #D82C2C
RGB_BLUE = RGBColor(0, 51, 160)      # #0033A0
RGB_BLACK = RGBColor(26, 26, 26)     # #1A1A1A
RGB_WHITE = RGBColor(255, 255, 255)  # #FFFFFF
RGB_GREY = RGBColor(169, 178, 177)   # #A9B2B1
RGB_DARK_GREY = RGBColor(90, 98, 101)# #5A6265
RGB_LIGHT = RGBColor(242, 242, 242)  # #F2F2F2


def setup_swiss_slide(prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_RED, slide_num_str="01 / 10", overline="", title="", is_dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    # Fondo
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = bg_rgb
    bg.line.fill.background()

    # Ruler vertical izquierdo (estilo Swiss Graphic Design)
    ruler = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(0), Inches(0.045), prs.slide_height)
    ruler.fill.solid()
    ruler.fill.fore_color.rgb = ruler_rgb
    ruler.line.fill.background()

    # Número de lámina arriba a la derecha
    tb_num = slide.shapes.add_textbox(Inches(11.5), Inches(0.32), Inches(1.4), Inches(0.35))
    p_num = tb_num.text_frame.paragraphs[0]
    p_num.alignment = PP_ALIGN.RIGHT
    p_num.text = slide_num_str
    p_num.font.name = "Consolas"
    p_num.font.size = Pt(10.5)
    p_num.font.bold = True
    p_num.font.color.rgb = RGB_GREY

    if overline:
        tb_ov = slide.shapes.add_textbox(Inches(0.72), Inches(0.32), Inches(10.5), Inches(0.3))
        p_ov = tb_ov.text_frame.paragraphs[0]
        p_ov.text = overline.upper()
        p_ov.font.name = "Consolas"
        p_ov.font.size = Pt(9.5)
        p_ov.font.bold = True
        p_ov.font.color.rgb = RGB_GREY if is_dark else RGB_DARK_GREY

    if title:
        tb_t = slide.shapes.add_textbox(Inches(0.72), Inches(0.58), Inches(11.8), Inches(0.55))
        tb_t.text_frame.word_wrap = True
        p_t = tb_t.text_frame.paragraphs[0]
        p_t.text = title
        p_t.font.name = "Arial"
        p_t.font.size = Pt(21)
        p_t.font.bold = True
        p_t.font.color.rgb = RGB_WHITE if is_dark else RGB_BLACK

    return slide


def add_swiss_card(slide, left, top, width, height, label_text, title_text, bullets, accent_rgb=RGB_RED, card_bg=RGB_WHITE, is_dark_card=False, body_size=10.0):
    # Fondo de tarjeta
    card = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = RGB_BLACK if is_dark_card else card_bg
    if is_dark_card:
        card.line.fill.background()
    else:
        card.line.color.rgb = RGBColor(225, 225, 225)
        card.line.width = Pt(0.75)

    # Borde izquierdo de acento suizo (4px)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.06), Inches(height))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent_rgb
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.10), Inches(width - 0.28), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True

    first_para = True
    if label_text:
        p_lbl = tf.paragraphs[0]
        first_para = False
        p_lbl.text = label_text.upper()
        p_lbl.font.name = "Consolas"
        p_lbl.font.size = Pt(8.5)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = accent_rgb
        p_lbl.space_after = Pt(2)

    if title_text:
        p_tit = tf.paragraphs[0] if first_para else tf.add_paragraph()
        first_para = False
        p_tit.text = title_text
        p_tit.font.name = "Arial"
        p_tit.font.size = Pt(12.5)
        p_tit.font.bold = True
        p_tit.font.color.rgb = RGB_WHITE if is_dark_card else RGB_BLACK
        p_tit.space_after = Pt(4)

    for b in bullets:
        p = tf.paragraphs[0] if first_para else tf.add_paragraph()
        first_para = False
        p.text = b
        p.font.name = "Arial"
        p.font.size = Pt(body_size)
        p.font.color.rgb = RGBColor(220, 225, 228) if is_dark_card else RGB_DARK_GREY
        p.space_after = Pt(3)


def build_swiss_pptx(summary: dict):
    print("3. Construyendo presentación PPTX con estética Swiss Graphic Design...")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    cv = summary["cv_results"]
    te = summary["test_results"]
    bs = summary["bootstrap_summary"]
    lc = summary["local_cases"]
    c1 = lc["Caso_1_VP_Acierto_Severo"]
    c2 = lc["Caso_2_VN_Acierto_Rapido"]
    c3 = lc["Caso_3_FN_Error_Critico"]

    # --- SLIDE 1: PORTADA SUIZA ---
    s1 = setup_swiss_slide(prs, bg_rgb=RGB_BLACK, ruler_rgb=RGB_RED, slide_num_str="01 / 10", is_dark=True)
    tb1 = s1.shapes.add_textbox(Inches(0.85), Inches(2.1), Inches(9.5), Inches(3.8))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p0 = tf1.paragraphs[0]
    p0.text = "CIENCIA DE DATOS 2026 · AVANCE 3"
    p0.font.name = "Consolas"
    p0.font.size = Pt(10.5)
    p0.font.color.rgb = RGB_GREY
    p0.space_after = Pt(10)

    p1 = tf1.add_paragraph()
    p1.text = "Rendimiento y\nexplicabilidad en\nTribunales de Familia"
    p1.font.name = "Arial"
    p1.font.size = Pt(42)
    p1.font.bold = True
    p1.font.color.rgb = RGB_WHITE
    p1.space_after = Pt(16)

    # Divider rojo
    div1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(5.35), Inches(0.75), Inches(0.05))
    div1.fill.solid()
    div1.fill.fore_color.rgb = RGB_RED
    div1.line.fill.background()

    tb1_sub = s1.shapes.add_textbox(Inches(0.85), Inches(5.55), Inches(8.5), Inches(0.9))
    p_sub = tb1_sub.text_frame.paragraphs[0]
    p_sub.text = "Predicción de congestión severa (> 60 días hábiles) · Región de Valparaíso · Corte 30"
    p_sub.font.name = "Arial"
    p_sub.font.size = Pt(13)
    p_sub.font.color.rgb = RGB_GREY

    tb1_team = s1.shapes.add_textbox(Inches(9.5), Inches(5.4), Inches(3.3), Inches(1.5))
    p_tm = tb1_team.text_frame.paragraphs[0]
    p_tm.alignment = PP_ALIGN.RIGHT
    p_tm.text = "Cristóbal Rojas\nEmanuel Herrera\nNicholas Espinoza"
    p_tm.font.name = "Arial"
    p_tm.font.size = Pt(11)
    p_tm.font.color.rgb = RGB_GREY

    # --- SLIDE 2: MOTIVACIÓN Y OBJETIVO ---
    s2 = setup_swiss_slide(
        prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_BLUE, slide_num_str="02 / 10",
        overline="01 · Motivación y objetivo",
        title="Anticipar la congestión severa al instante de agendar"
    )
    add_swiss_card(
        s2, 0.72, 1.35, 5.8, 2.75,
        "Problema Jurídico y Económico",
        "Brecha entre el SLA legal (30d) y la realidad (hasta 339d)",
        [
            "La Ley N° 19.968 (Arts. 59 y 61) exige celebrar audiencia en ≤ 30 días hábiles, pero en Valparaíso la espera real llega a 339 días hábiles.",
            "Para un estudio jurídico, cotizar tarifa fija sin prever una demora > 60 días hábiles erosiona el margen operativo y retrasa medidas cautelares."
        ],
        accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=10.5
    )
    add_swiss_card(
        s2, 0.72, 4.35, 5.8, 2.65,
        "Pregunta Predictiva en T = FECHA_PROGRAMACION",
        "«¿Superará la audiencia los 60 días hábiles de espera (y = 1)?»",
        [
            "Al dictarse la resolución que fija audiencia en cualquiera de los 15 Juzgados de Familia de la C.A. de Valparaíso, predecimos si ocurrirá Congestión Severa (> 2x plazo legal)."
        ],
        accent_rgb=RGB_RED, is_dark_card=True, body_size=10.5
    )
    add_swiss_card(s2, 6.8, 1.35, 2.9, 2.75, "Tarea y Clase Positiva", "Clasificación Binaria", ["Y_SEVERA = 1 si espera > 60 días hábiles L–S; 0 si ≤ 60 días."], accent_rgb=RGB_RED)
    add_swiss_card(s2, 9.95, 1.35, 2.9, 2.75, "Criterio de Éxito", "Meta en Test (2024–25)", ["ROC-AUC > 0.84, AP > 2.5x el azar y Recall ≥ 65% en umbral operativo."], accent_rgb=RGB_RED)
    add_swiss_card(s2, 6.8, 4.35, 2.9, 2.65, "Utilidad 1 · Smart Pricing", "Honorarios por Hitos", ["Si P(y=1) ≥ 0.35, estructurar cobro escalonado en vez de suma alzada."], accent_rgb=RGB_BLUE)
    add_swiss_card(s2, 9.95, 4.35, 2.9, 2.65, "Utilidad 2 · Litigación", "Cautelares Tempranas", ["Solicitar alimentos provisorios y peritajes SML/DAM desde el día 1."], accent_rgb=RGB_BLUE)

    # --- SLIDE 3: DATOS, X, Y Y EDA ---
    s3 = setup_swiss_slide(
        prs, bg_rgb=RGB_LIGHT, ruler_rgb=RGB_RED, slide_num_str="03 / 10",
        overline="02 · Datos, variables X, y y hallazgos del EDA",
        title="466.178 audiencias (280.795 causas RIT) sin fuga de información"
    )
    add_swiss_card(
        s3, 0.72, 1.25, 5.95, 1.85,
        "Variable Objetivo (y) y Exclusión Anti-Fuga",
        "Y_SEVERA = 1 (> 60d hábiles): 23.4% Train | 15.6% Test",
        [
            "Excluidas por ocurrir post-T (Zero Leakage): DIAS_TRAMITACION_PREVIA, FECHA_AUDIENCIA, DURACION_MINUTOS, FLG_AUDIENCIA_FRUSTRADA y TOTAL_AUDIENCIAS_CAUSA."
        ],
        accent_rgb=RGB_RED, is_dark_card=True, body_size=9.5
    )
    add_swiss_card(
        s3, 6.9, 1.25, 5.95, 1.85,
        "Entradas Válidas en T = FECHA_PROGRAMACION (X — 8 Predictores)",
        "4 Categóricas + 4 Numéricas/Binarias",
        [
            "Categóricas: TRIBUNAL (15 juzgados), TIPO_AUDIENCIA, TIPO_PROCEDIMIENTO, MACRO_MATERIA.",
            "Numéricas: VIDEOCONFERENCIA (0/1), ORDEN_AUDIENCIA_CAUSA, MES_PROG (1–12), DIA_SEM_PROG."
        ],
        accent_rgb=RGB_BLUE, card_bg=RGB_WHITE, body_size=9.5
    )
    s3.shapes.add_picture(str(FIG_DIR / "fig01_eda_regimen_y_audiencia.png"), Inches(0.72), Inches(3.25), width=Inches(12.13))

    # --- SLIDE 4: SOLUCIÓN Y VALIDACIÓN ---
    s4 = setup_swiss_slide(
        prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_BLUE, slide_num_str="04 / 10",
        overline="03 · Solución y comparación válida",
        title="Familias de algoritmos, Pipeline sin fuga y partición por régimen"
    )
    add_swiss_card(s4, 0.72, 1.22, 2.88, 1.85, "0 · Línea Base", "Dummy Basal", ["Predice la moda (y=0). Piso de referencia (AP = prevalencia)."], accent_rgb=RGB_GREY, card_bg=RGB_LIGHT, body_size=9.2)
    add_swiss_card(s4, 3.80, 1.22, 2.88, 1.85, "1 · Lineal Paramétrico", "Regresión Logística", ["Efectos aditivos en log-odds (OneHot + StandardScaler)."], accent_rgb=RGB_BLACK, card_bg=RGB_LIGHT, body_size=9.2)
    add_swiss_card(s4, 6.88, 1.22, 2.88, 1.85, "2 · Ensamble Bagging", "Random Forest", ["150 árboles (depth=12, leaf=20). Reduce varianza."], accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=9.2)
    add_swiss_card(s4, 9.96, 1.22, 2.88, 1.85, "3 · Ensambles Boosting", "XGBoost & CatBoost", ["Árboles secuenciales (depth=6, lr=0.08). Capturan interacciones."], accent_rgb=RGB_RED, card_bg=RGB_LIGHT, body_size=9.2)
    s4.shapes.add_picture(str(FIG_DIR / "fig02_validacion_cruzada_y_regimen.png"), Inches(0.72), Inches(3.22), width=Inches(12.13))

    # --- SLIDE 5: RENDIMIENTO I — TABLA DE MÉTRICAS ---
    s5 = setup_swiss_slide(
        prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_RED, slide_num_str="05 / 10",
        overline="04 · Rendimiento comparado — Métricas",
        title="Métricas en CV (5-Fold), Train y Test Out-of-Time (Prevalencia = 15.59%)"
    )
    rows_data = [
        ["Algoritmo (Pipeline)", "CV 5-Fold AP (±s)", "Train AUC", "Test AUC", "Test AP (Lift)", "Acc @0.50", "Prec @0.50", "Recall @0.50", "F1 @0.50", "Prec @0.35", "Recall @0.35", "F1 @0.35"],
        ["0. Dummy Basal", "0.234 (±0.000)", "0.500", "0.500", "0.156 (1.0x)", "0.844", "0.000", "0.000", "0.000", "0.000", "0.000", "0.000"],
        [
            "1. Regresión Logística",
            f"{cv['Regresión Logística']['AP_mean']:.3f} (±{cv['Regresión Logística']['AP_std']:.3f})",
            f"{te['Regresión Logística']['train_roc_auc']:.3f}", f"{te['Regresión Logística']['test_roc_auc']:.3f}",
            f"{te['Regresión Logística']['test_ap']:.3f} (2.9x)", f"{te['Regresión Logística']['test_acc_50']:.3f}",
            f"{te['Regresión Logística']['test_prec_50']:.3f}", f"{te['Regresión Logística']['test_rec_50']:.3f}",
            f"{te['Regresión Logística']['test_f1_50']:.3f}", f"{te['Regresión Logística']['test_prec_35']:.3f}",
            f"{te['Regresión Logística']['test_rec_35']:.3f}", f"{te['Regresión Logística']['test_f1_35']:.3f}"
        ],
        [
            "2. Random Forest",
            f"{cv['Random Forest']['AP_mean']:.3f} (±{cv['Random Forest']['AP_std']:.3f})",
            f"{te['Random Forest']['train_roc_auc']:.3f}", f"{te['Random Forest']['test_roc_auc']:.3f}",
            f"{te['Random Forest']['test_ap']:.3f} (3.1x)", f"{te['Random Forest']['test_acc_50']:.3f}",
            f"{te['Random Forest']['test_prec_50']:.3f}", f"{te['Random Forest']['test_rec_50']:.3f}",
            f"{te['Random Forest']['test_f1_50']:.3f}", f"{te['Random Forest']['test_prec_35']:.3f}",
            f"{te['Random Forest']['test_rec_35']:.3f}", f"{te['Random Forest']['test_f1_35']:.3f}"
        ],
        [
            "3. CatBoost",
            f"{cv['CatBoost']['AP_mean']:.3f} (±{cv['CatBoost']['AP_std']:.3f})",
            f"{te['CatBoost']['train_roc_auc']:.3f}", f"{te['CatBoost']['test_roc_auc']:.3f}",
            f"{te['CatBoost']['test_ap']:.3f} (3.1x)", f"{te['CatBoost']['test_acc_50']:.3f}",
            f"{te['CatBoost']['test_prec_50']:.3f}", f"{te['CatBoost']['test_rec_50']:.3f}",
            f"{te['CatBoost']['test_f1_50']:.3f}", f"{te['CatBoost']['test_prec_35']:.3f}",
            f"{te['CatBoost']['test_rec_35']:.3f}", f"{te['CatBoost']['test_f1_35']:.3f}"
        ],
        [
            "4. XGBoost (Elegido)",
            f"{cv['XGBoost']['AP_mean']:.3f} (±{cv['XGBoost']['AP_std']:.3f})",
            f"{te['XGBoost']['train_roc_auc']:.3f}", f"{te['XGBoost']['test_roc_auc']:.3f}",
            f"{te['XGBoost']['test_ap']:.3f} (3.1x)", f"{te['XGBoost']['test_acc_50']:.3f}",
            f"{te['XGBoost']['test_prec_50']:.3f}", f"{te['XGBoost']['test_rec_50']:.3f}",
            f"{te['XGBoost']['test_f1_50']:.3f}", f"{te['XGBoost']['test_prec_35']:.3f}",
            f"{te['XGBoost']['test_rec_35']:.3f}", f"{te['XGBoost']['test_f1_35']:.3f}"
        ],
    ]
    t_shape = s5.shapes.add_table(len(rows_data), 12, Inches(0.72), Inches(1.25), Inches(12.13), Inches(2.95))
    tbl = t_shape.table
    col_w = [1.85, 1.22, 0.88, 0.88, 1.12, 0.82, 0.82, 0.90, 0.82, 0.88, 0.92, 0.82]
    for idx_c, cw in enumerate(col_w):
        tbl.columns[idx_c].width = Inches(cw)
    for r_i, row in enumerate(rows_data):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
            p.font.name = "Consolas" if (r_i > 0 and c_i > 0) else "Arial"
            p.font.size = Pt(9.0 if r_i > 0 else 9.2)
            p.font.bold = (r_i == 0 or r_i == 5 or c_i == 0)
            cell.fill.solid()
            if r_i == 0:
                cell.fill.fore_color.rgb = RGB_BLACK
                p.font.color.rgb = RGB_WHITE
            elif r_i == 5:
                cell.fill.fore_color.rgb = RGBColor(252, 235, 235)
                p.font.color.rgb = RGB_RED if c_i in (0, 4, 10, 11) else RGB_BLACK
            else:
                cell.fill.fore_color.rgb = RGB_WHITE if r_i % 2 == 1 else RGB_LIGHT
                p.font.color.rgb = RGB_BLACK

    add_swiss_card(
        s5, 0.72, 4.45, 3.9, 2.55, "Trampa del Accuracy", "Por qué priorizamos AP y Recall",
        ["Dummy logra 84.4% de Accuracy prediciendo siempre 0 (Recall = 0%). Priorizamos Average Precision (AP) para ranking en desbalance y Recall @0.35."],
        accent_rgb=RGB_RED, card_bg=RGB_LIGHT, body_size=9.5
    )
    add_swiss_card(
        s5, 4.83, 4.45, 3.9, 2.55, "Diagnóstico Train vs Test", "Sin sobreajuste severo",
        ["ROC-AUC pasa de 0.889 (Train) a 0.860 (Test, Δ = 0.029). La variación nominal de AP responde a la menor prevalencia en 2024–25 (15.6% vs 23.4%), manteniendo el lift de 3.1x."],
        accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=9.5
    )
    add_swiss_card(
        s5, 8.95, 4.45, 3.9, 2.55, "Salto No Lineal", "Árboles vs Regresión Logística",
        ["XGBoost supera a Reg. Logística en +3.5 pts de AP y +11.4 pts de Recall (@0.50) gracias a las interacciones específicas Tribunal × Tipo de Audiencia."],
        accent_rgb=RGB_BLACK, card_bg=RGB_LIGHT, body_size=9.5
    )

    # --- SLIDE 6: RENDIMIENTO II — CURVAS ROC, PR Y ERRORES ---
    s6 = setup_swiss_slide(
        prs, bg_rgb=RGB_LIGHT, ruler_rgb=RGB_BLUE, slide_num_str="06 / 10",
        overline="05 · Rendimiento comparado — Gráficos y errores",
        title="Curvas ROC y Precision–Recall, calibración de umbral y Bootstrap"
    )
    s6.shapes.add_picture(str(FIG_DIR / "fig03_curvas_roc_y_pr_test.png"), Inches(0.72), Inches(1.22), width=Inches(12.13))
    add_swiss_card(
        s6, 0.72, 5.38, 3.9, 1.75, "Costo Asimétrico (FN vs FP)", "",
        ["Un Falso Negativo (no advertir demora > 60d) implica subvalorar honorarios y omitir cautelares. Un Falso Positivo solo activa prevención contractual."],
        accent_rgb=RGB_RED, card_bg=RGB_WHITE, body_size=9.2
    )
    add_swiss_card(
        s6, 4.83, 5.38, 3.9, 1.75, "Umbral 0.50 -> 0.35 (Matriz)", "",
        ["Bajar el umbral a 0.35 eleva los aciertos severos de 6.239 (48.0%) a 8.778 casos (Recall = 67.5%), rescatando +2.539 causas críticas y maximizando F1 (0.506)."],
        accent_rgb=RGB_BLUE, card_bg=RGB_WHITE, body_size=9.2
    )
    add_swiss_card(
        s6, 8.95, 5.38, 3.9, 1.75, "Bootstrap en Test (B = 500)", "",
        [f"AP XGB = 0.484 [{bs['XGBoost_AP_ci95'][0]:.3f}, {bs['XGBoost_AP_ci95'][1]:.3f}]. ΔAP (XGB−LR) = +{bs['Diff_XGB_LR_point']:.3f} (IC 95% [+{bs['Diff_XGB_LR_ci95'][0]:.3f}, +{bs['Diff_XGB_LR_ci95'][1]:.3f}] > 0)."],
        accent_rgb=RGB_BLACK, card_bg=RGB_WHITE, body_size=9.2
    )

    # --- SLIDE 7: EXPLICABILIDAD GLOBAL SHAP ---
    s7 = setup_swiss_slide(
        prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_RED, slide_num_str="07 / 10",
        overline="06 · Explicabilidad global (XAI)",
        title="Comportamiento global del modelo XGBoost (SHAP Beeswarm en Test)"
    )
    s7.shapes.add_picture(str(FIG_DIR / "fig05_shap_beeswarm_global.png"), Inches(0.72), Inches(1.30), width=Inches(7.75))
    add_swiss_card(
        s7, 8.65, 1.30, 4.2, 1.75, "Muestra y Escala Declarada", "n = 2.000 (Test 2024–25) · Log-Odds",
        ["TreeExplainer sobre muestra estratificada de Test. Eje horizontal en log-odds (base E[f(X)] = −1.209)."],
        accent_rgb=RGB_RED, is_dark_card=True, body_size=9.2
    )
    add_swiss_card(
        s7, 8.65, 3.20, 4.2, 1.95, "Impulsores de Congestión (SHAP > 0)", "Coherencia con EDA (η² = 10.9%)",
        ["Procedimiento Contencioso y Audiencia de Juicio (+0.94 log-odds), mayor N° Orden de Audiencia, Mes 12 y tribunales saturados (La Ligua, Viña del Mar)."],
        accent_rgb=RGB_RED, card_bg=RGB_LIGHT, body_size=9.2
    )
    add_swiss_card(
        s7, 8.65, 5.30, 4.2, 1.80, "Vía Rápida (SHAP < 0) y No Causalidad", "Prioridad Cautelar Legal",
        ["Audiencia Inmediata (−4.88), Protección/VIF y juzgados ágiles (San Antonio, Los Andes) reducen el riesgo. Nota: SHAP describe asociaciones del modelo, no causalidad."],
        accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=9.2
    )

    # --- SLIDE 8: EXPLICABILIDAD LOCAL I — CASOS 1 Y 2 ---
    s8 = setup_swiss_slide(
        prs, bg_rgb=RGB_LIGHT, ruler_rgb=RGB_BLUE, slide_num_str="08 / 10",
        overline="07 · Explicabilidad local — Parte I",
        title="Contraste de dos aciertos reales en Test (SHAP Waterfall)"
    )
    s8.shapes.add_picture(str(FIG_DIR / "fig06a_shap_waterfall_caso1_vp.png"), Inches(0.72), Inches(1.25), width=Inches(5.9))
    s8.shapes.add_picture(str(FIG_DIR / "fig06b_shap_waterfall_caso2_vn.png"), Inches(6.95), Inches(1.25), width=Inches(5.9))
    add_swiss_card(
        s8, 0.72, 4.85, 5.9, 2.25,
        f"Caso 1 · Verdadero Positivo · RIT {c1['ID_CAUSA_RIT']}",
        f"Real: {c1['PLAZO_REAL_DIAS']} días hábiles (y=1) | Predicción: p = {c1['PROBA_XGB']*100:.1f}% (f(x) = +1.904)",
        [
            "Juicio Contencioso en J.F. Viña del Mar (dic-2024): Audiencia de Juicio (+0.94), Mes 12 (+0.92) y Viña del Mar (+0.83) suman +3.11 log-odds sobre la base (−1.209). Justifica cobro por hitos y cautelares."
        ],
        accent_rgb=RGB_RED, card_bg=RGB_WHITE, body_size=9.5
    )
    add_swiss_card(
        s8, 6.95, 4.85, 5.9, 2.25,
        f"Caso 2 · Verdadero Negativo · RIT {c2['ID_CAUSA_RIT']}",
        f"Real: {c2['PLAZO_REAL_DIAS']} días hábiles (y=0) | Predicción: p = {c2['PROBA_XGB']*100:.2f}% (f(x) = −8.859)",
        [
            "Audiencia Inmediata de Protección en J.F. San Felipe (jul-2025): En dirección opuesta al Caso 1, la prioridad cautelar (Inmediata: −4.88, No Contenciosa: −0.91) descarta cualquier congestión."
        ],
        accent_rgb=RGB_BLUE, card_bg=RGB_WHITE, body_size=9.5
    )

    # --- SLIDE 9: EXPLICABILIDAD LOCAL II — CASO 3 ERROR FORENSE ---
    s9 = setup_swiss_slide(
        prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_RED, slide_num_str="09 / 10",
        overline="07 · Explicabilidad local — Parte II",
        title="Caso 3: Diagnóstico forense de un error relevante (Falso Negativo)"
    )
    s9.shapes.add_picture(str(FIG_DIR / "fig06c_shap_waterfall_caso3_fn.png"), Inches(0.72), Inches(1.30), width=Inches(7.35))
    add_swiss_card(
        s9, 8.30, 1.30, 4.55, 2.25,
        f"Caso 3 · Falso Negativo · RIT {c3['ID_CAUSA_RIT']}",
        f"Espera Real: {c3['PLAZO_REAL_DIAS']} días (y=1) vs Pred: {c3['PROBA_XGB']*100:.1f}%",
        [
            f"Audiencia VIF en J.F. Los Andes (4ª audiencia). Los 3 modelos asignan baja probabilidad (XGB={c3['PROBA_XGB']*100:.1f}%, RF={c3['PROBA_RF']*100:.1f}%, LR={c3['PROBA_LR']*100:.1f}%)."
        ],
        accent_rgb=RGB_RED, is_dark_card=True, body_size=9.8
    )
    add_swiss_card(
        s9, 8.30, 3.75, 4.55, 3.35,
        "Explicación Jurídica y de Ciencia de Datos",
        "Varianza por diligencias externas no registradas",
        [
            "Aunque Orden = 4 suma +1.02 log-odds, las variables estructurales observables (J.F. Los Andes: −0.64, VIF: −0.34, No Juicio: −0.28) empujan f(x) a −1.988.",
            "Causa raíz: En Familia, una causa en tribunal ágil demora > 90 días cuando el juez ordena peritajes externos (SML/DAM) o hay trabas de notificación por receptor que no figuran en la tabla administrativa."
        ],
        accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=9.8
    )

    # --- SLIDE 10: CONCLUSIÓN Y DECISIÓN ---
    s10 = setup_swiss_slide(
        prs, bg_rgb=RGB_BLACK, ruler_rgb=RGB_RED, slide_num_str="10 / 10",
        overline="08 · Conclusión y decisión",
        title="Síntesis ejecutiva: Modelo recomendado, limitación y mejora",
        is_dark=True
    )
    add_swiss_card(
        s10, 0.72, 1.35, 3.9, 5.65,
        "1 · Modelo Recomendado",
        "XGBoost + Pipeline (Umbral 0.35)",
        [
            "Evidencia cuantitativa: Mayor discriminación en Test 2024–2025 (ROC-AUC = 0.860, AP = 0.484, lift 3.1x) con ventaja estadísticamente significativa sobre Reg. Logística (ΔAP = +0.035, IC 95% > 0).",
            "Impacto y XAI: Detecta el 67.5% de las demoras severas (8.778 casos) con reglas SHAP coherentes con la Ley N° 19.968."
        ],
        accent_rgb=RGB_RED, card_bg=RGBColor(38, 38, 38), is_dark_card=True, body_size=10.2
    )
    add_swiss_card(
        s10, 4.83, 1.35, 3.9, 5.65,
        "2 · Limitación Principal",
        "Variables Exógenas y Supervivencia",
        [
            "Factores latentes del expediente: El registro estadístico de agendamiento no captura solicitudes de peritajes (SML/DAM), incidentes ni demoras de notificación por receptor (Caso 3).",
            "Sesgo de supervivencia: Solo reporta audiencias efectivamente realizadas, omitiendo las suspendidas antes de su ejecución."
        ],
        accent_rgb=RGB_GREY, card_bg=RGBColor(38, 38, 38), is_dark_card=True, body_size=10.2
    )
    add_swiss_card(
        s10, 8.95, 1.35, 3.9, 5.65,
        "3 · Siguiente Mejora",
        "Rolling Backlog 30d + Jurimetría",
        [
            "1. Cola dinámica autorregresiva: Calcular en T la mediana móvil de espera y volumen agendado en los últimos 30 días por Tribunal × Audiencia.",
            "2. Integración con Jurimetría PJUD: Cruzar con las 40.446 sentencias de Familia extraídas de juris.pjud.cl para predecir duración total del litigio."
        ],
        accent_rgb=RGB_BLUE, card_bg=RGBColor(38, 38, 38), is_dark_card=True, body_size=10.2
    )

    # --- SLIDE 11: ANEXO 1 ---
    s11 = setup_swiss_slide(
        prs, bg_rgb=RGB_LIGHT, ruler_rgb=RGB_BLUE, slide_num_str="Anexo 01",
        overline="Respaldo Técnico · Taller 6",
        title="Matrices de confusión (@0.50 vs @0.35), Bootstrap y Árbol Simple (max_depth = 3)"
    )
    s11.shapes.add_picture(str(FIG_DIR / "fig04_matrices_confusion_y_bootstrap.png"), Inches(0.72), Inches(1.20), width=Inches(12.13))
    s11.shapes.add_picture(str(FIG_DIR / "fig07_arbol_decision_interpretable.png"), Inches(0.72), Inches(4.35), width=Inches(12.13))

    # --- SLIDE 12: ANEXO 2 ---
    s12 = setup_swiss_slide(
        prs, bg_rgb=RGB_WHITE, ruler_rgb=RGB_RED, slide_num_str="Anexo 02",
        overline="Respaldo de Defensa Oral · Sección 5 de Avance 3.pdf",
        title="Respuestas ejecutivas a las 4 preguntas orientadoras de la pauta"
    )
    add_swiss_card(
        s12, 0.72, 1.30, 5.9, 2.70,
        "1 · ¿Qué significa un error del modelo para el problema?",
        "Asimetría de costos entre Falso Negativo y Falso Positivo",
        ["Un Falso Negativo implica cotizar tarifa plana subvalorada y omitir cautelares urgentes en un juicio que tardará > 60 días hábiles. Por ello calibramos el umbral a 0.35, elevando el Recall a 67.5%."],
        accent_rgb=RGB_RED, card_bg=RGB_LIGHT, body_size=10.0
    )
    add_swiss_card(
        s12, 6.95, 1.30, 5.9, 2.70,
        "2 · ¿Qué evidencia permite elegir entre los dos modelos?",
        "Superioridad en CV, Test Out-of-Time y Bootstrap Pareado",
        ["XGBoost supera a Reg. Logística en 5-Fold CV (AP 0.686 vs 0.578) y en Test 2024–25 (AP 0.484 vs 0.449; ROC-AUC 0.860 vs 0.827), con ΔAP = +0.035 estadísticamente significativo (IC 95% [+0.029, +0.042] > 0)."],
        accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=10.0
    )
    add_swiss_card(
        s12, 0.72, 4.25, 5.9, 2.75,
        "3 · ¿Coinciden las explicaciones SHAP con el EDA?",
        "Consistencia total con η² = 10.9% y brecha territorial",
        ["El Beeswarm confirma que TIPO_AUDIENCIA (Juicio +0.94 vs Inmediata −4.88) y la brecha entre los 15 juzgados (Viña del Mar / La Ligua vs San Antonio / Los Andes) lideran las predicciones, tal como mostró el EDA."],
        accent_rgb=RGB_BLUE, card_bg=RGB_LIGHT, body_size=10.0
    )
    add_swiss_card(
        s12, 6.95, 4.25, 5.9, 2.75,
        "4 · ¿Cómo se explica un acierto/error y qué limitación resolver?",
        "Descomposición en log-odds y variables de cola móvil",
        ["El Caso 1 (VP, 98d) acumula señales positivas de Juicio + Viña del Mar + Diciembre; el Caso 3 (FN, 91d) falla por peritajes externos (SML/DAM) no registrados. Se resolverá agregando el Rolling Backlog de 30 días."],
        accent_rgb=RGB_RED, card_bg=RGB_LIGHT, body_size=10.0
    )

    prs.save(PPTX_OUT)
    print(f"  PPTX guardado en: {PPTX_OUT}")


def main():
    with open(SUMMARY_PATH, "r", encoding="utf-8") as f:
        summary = json.load(f)
    regenerate_swiss_figures(summary)
    build_html_deck(summary)
    build_swiss_pptx(summary)
    print("Proceso completado exitosamente.")


if __name__ == "__main__":
    main()
