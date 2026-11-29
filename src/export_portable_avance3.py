"""
Generador de artefactos portables unificados para la Página 6 (Avance 3).
Combina:
1. Motor predictivo portable (OHE, StandardScaler, LogReg, XGBoost JSON + TreeSHAP, RF NumPy .npz)
2. Curvas de calibración (Reliability Diagram) en Test 2024-2025 (sin calibrar vs calibración isotónica 2023)
   + Bootstrap agrupado por causa (ID_CAUSA_RIT) de Brier Score y Log-Loss.
3. Estimador jerárquico Dirichlet-Multinomial (alpha=10) de los 3 tramos legales:
   Rápido (<=15d), Estándar (16-30d), Demora (>30d) + cuantiles P25, Mediana, P75, P90.
4. Grilla georreferenciada de los 15 tribunales de la C.A. de Valparaíso con IC 95% Bootstrap de la mediana
   para el Comparador Territorial de Tribunales.
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.calibration import CalibratedClassifierCV
from sklearn.frozen import FrozenEstimator
from sklearn.base import clone

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_DIR / "data" / "processed" / "audiencias_preparadas_modelo.parquet"
FIG_DIR = BASE_DIR / "reports" / "figures_avance3"
JOBLIB_PATH = FIG_DIR / "avance3_live_models.joblib"

TRIBUNALES_GEO = {
    "J.F. Valparaíso": ("Valparaíso", "Familia", "Valparaíso", -33.0458, -71.6197),
    "J.F. Valparaiso": ("Valparaíso", "Familia", "Valparaíso", -33.0458, -71.6197),
    "J.F. Viña del Mar": ("Viña del Mar", "Familia", "Valparaíso", -33.0246, -71.5518),
    "J.F. Casablanca": ("Casablanca", "Familia", "Valparaíso", -33.3196, -71.4103),
    "J.L.G. Quintero": ("Quintero", "Letras y Garantía", "Valparaíso", -32.7794, -71.5266),
    "J.F. Quilpué": ("Quilpué", "Familia", "Marga Marga", -33.0475, -71.4425),
    "J.F. Quilpue": ("Quilpué", "Familia", "Marga Marga", -33.0475, -71.4425),
    "J.F. Villa Alemana": ("Villa Alemana", "Familia", "Marga Marga", -33.0428, -71.3733),
    "J.F. Limache": ("Limache", "Familia", "Marga Marga", -32.9850, -71.2756),
    "J.F. Quillota": ("Quillota", "Familia", "Quillota", -32.8834, -71.2488),
    "J.F. La Ligua": ("La Ligua", "Familia", "Petorca", -32.4524, -71.2311),
    "J.L.G. Petorca": ("Petorca", "Letras y Garantía", "Petorca", -32.2525, -70.9333),
    "J.F. San Felipe": ("San Felipe", "Familia", "San Felipe de Aconcagua", -32.7507, -70.7251),
    "J.L.G. Putaendo": ("Putaendo", "Letras y Garantía", "San Felipe de Aconcagua", -32.6278, -70.7167),
    "J.F. Los Andes": ("Los Andes", "Familia", "Los Andes", -32.8337, -70.5983),
    "J.F. San Antonio": ("San Antonio", "Familia", "San Antonio", -33.5933, -71.6217),
    "J.L.G. Isla De Pascua": ("Isla de Pascua", "Letras y Garantía", "Isla de Pascua", -27.1500, -109.4333),
    "J.L.G. Isla de Pascua": ("Isla de Pascua", "Letras y Garantía", "Isla de Pascua", -27.1500, -109.4333),
}


def clean_tribunal(s: pd.Series) -> pd.Series:
    return (
        s.str.title()
        .str.replace("Juzgado De Familia De ", "J.F. ", regex=False)
        .str.replace("Juzgado De Letras Y Garantía De ", "J.L.G. ", regex=False)
        .str.replace("Juzgado De Letras Y Garantia De ", "J.L.G. ", regex=False)
        .str.replace("Juzgado De Letras De ", "J.L. ", regex=False)
        .str.replace("Vina Del Mar", "Viña del Mar", regex=False)
        .str.replace("Valparaiso", "Valparaíso", regex=False)
        .str.replace("Quilpue", "Quilpué", regex=False)
        .str.replace("Isla De Pascua", "Isla de Pascua", regex=False)
    )


def clean_tribunal_raw_model(s: pd.Series) -> pd.Series:
    """Exact string format used when training `avance3_live_models.joblib`."""
    return (
        s.str.title()
        .str.replace("Juzgado De Familia De ", "J.F. ", regex=False)
        .str.replace("Juzgado De Letras Y Garantía De ", "J.L.G. ", regex=False)
        .str.replace("Juzgado De Letras Y Garantia De ", "J.L.G. ", regex=False)
        .str.replace("Juzgado De Letras De ", "J.L. ", regex=False)
        .str.replace("Vina Del Mar", "Viña del Mar", regex=False)
    )


def reliability_curve(y_true: np.ndarray, p_pred: np.ndarray, bins: int = 10) -> dict:
    t = pd.DataFrame({"p": p_pred, "y": y_true})
    t["bin"] = pd.qcut(t["p"].rank(method="first"), bins, labels=False)
    g = t.groupby("bin").agg(
        prob_predicha=("p", "mean"),
        frecuencia_real=("y", "mean"),
        n=("y", "size"),
    ).reset_index(drop=True)
    return {
        "prob_predicha": [round(float(x), 5) for x in g["prob_predicha"]],
        "frecuencia_real": [round(float(x), 5) for x in g["frecuencia_real"]],
        "n": [int(x) for x in g["n"]],
    }


def poisson_cluster_bootstrap_ci(losses: np.ndarray, groups: np.ndarray, B: int = 400, seed: int = 42):
    cod = pd.factorize(groups)[0]
    sums = np.bincount(cod, weights=losses.astype(float))
    counts = np.bincount(cod)
    rng = np.random.default_rng(seed)
    stats = np.empty(B, dtype=float)
    for i in range(B):
        w = rng.poisson(1.0, len(sums))
        stats[i] = (w @ sums) / max(w @ counts, 1)
    return round(float(np.percentile(stats, 2.5)), 5), round(float(np.percentile(stats, 97.5)), 5)


def fit_dirichlet_tramos(df_sub: pd.DataFrame, alpha: float = 10.0):
    """Jerarquía Dirichlet-Multinomial: Global -> TIPO_AUDIENCIA -> (PROC, TIPO) -> (TRIB, PROC, TIPO)."""
    p = df_sub["PLAZO_AGENDAMIENTO"].to_numpy()
    y3 = np.select([p <= 15, p <= 30], [0, 1], 2)
    Y_oh = np.eye(3)[y3]
    prior = Y_oh.mean(axis=0)

    df_w = pd.DataFrame({
        "TRIB": df_sub["TRIBUNAL_CORTO"].values,
        "PROC": df_sub["TIPO_PROCEDIMIENTO"].values,
        "AUD": df_sub["TIPO_AUDIENCIA"].values,
        "c0": Y_oh[:, 0], "c1": Y_oh[:, 1], "c2": Y_oh[:, 2],
    })
    g1 = df_w.groupby("AUD")[["c0", "c1", "c2"]].agg(["sum", "count"])
    g2 = df_w.groupby(["PROC", "AUD"])[["c0", "c1", "c2"]].agg(["sum", "count"])
    g3 = df_w.groupby(["TRIB", "PROC", "AUD"])[["c0", "c1", "c2"]].agg(["sum", "count"])

    def predict_cell(trib: str, proc: str, aud: str) -> tuple[float, float, float]:
        prob = prior.copy()
        if aud in g1.index:
            s = np.array([g1.loc[aud, ("c0", "sum")], g1.loc[aud, ("c1", "sum")], g1.loc[aud, ("c2", "sum")]])
            n = float(g1.loc[aud, ("c0", "count")])
            prob = (s + alpha * prob) / (n + alpha)
        if (proc, aud) in g2.index:
            s = np.array([g2.loc[(proc, aud), ("c0", "sum")], g2.loc[(proc, aud), ("c1", "sum")], g2.loc[(proc, aud), ("c2", "sum")]])
            n = float(g2.loc[(proc, aud), ("c0", "count")])
            prob = (s + alpha * prob) / (n + alpha)
        if (trib, proc, aud) in g3.index:
            s = np.array([g3.loc[(trib, proc, aud), ("c0", "sum")], g3.loc[(trib, proc, aud), ("c1", "sum")], g3.loc[(trib, proc, aud), ("c2", "sum")]])
            n = float(g3.loc[(trib, proc, aud), ("c0", "count")])
            prob = (s + alpha * prob) / (n + alpha)
        prob = prob / prob.sum()
        return float(prob[0]), float(prob[1]), float(prob[2])

    return predict_cell


def main():
    print("Cargando modelos y dataset...")
    b = joblib.load(JOBLIB_PATH)
    pre = b["pre_fitted"]
    cat_tr = pre.transformers_[0][1]
    num_tr = pre.transformers_[1][1]
    ohe = cat_tr.steps[-1][1] if hasattr(cat_tr, "steps") else cat_tr
    scaler = num_tr.steps[-1][1] if hasattr(num_tr, "steps") else num_tr
    xgb_clf = b["xgb"].steps[-1][1]
    rf_clf = b["rf"].steps[-1][1]
    lr_clf = b["lr"].steps[-1][1]

    # 1. Guardar XGBoost Booster JSON
    booster = xgb_clf.get_booster()
    booster.save_model(str(FIG_DIR / "avance3_xgb_booster.json"))

    # 2. Guardar Random Forest en arreglos NumPy (.npz sin pickle)
    max_nodes = max(est.tree_.node_count for est in rf_clf.estimators_)
    n_trees = len(rf_clf.estimators_)
    cl = np.full((n_trees, max_nodes), -1, dtype=np.int32)
    cr = np.full((n_trees, max_nodes), -1, dtype=np.int32)
    feat = np.full((n_trees, max_nodes), -2, dtype=np.int32)
    thr = np.zeros((n_trees, max_nodes), dtype=np.float32)
    prob1 = np.zeros((n_trees, max_nodes), dtype=np.float32)
    for t_i, est in enumerate(rf_clf.estimators_):
        tr = est.tree_
        m = tr.node_count
        cl[t_i, :m] = tr.children_left
        cr[t_i, :m] = tr.children_right
        feat[t_i, :m] = tr.feature
        thr[t_i, :m] = tr.threshold
        vals = tr.value[:, 0, :]
        sums = vals.sum(axis=1)
        prob1[t_i, :m] = np.where(sums > 0, vals[:, 1] / sums, 0.0)
    np.savez_compressed(FIG_DIR / "avance3_rf_trees.npz", cl=cl, cr=cr, feat=feat, thr=thr, prob1=prob1)

    # 3. Cargar Parquet para calibración, cuantiles por tramo y mapa territorial
    cols = [
        "TRIBUNAL", "TIPO_AUDIENCIA", "TIPO_PROCEDIMIENTO", "MACRO_MATERIA",
        "VIDEOCONFERENCIA", "ORDEN_AUDIENCIA_CAUSA", "FECHA_PROGRAMACION",
        "PLAZO_AGENDAMIENTO", "ID_CAUSA_RIT"
    ]
    df = pd.read_parquet(DATA_PATH, columns=cols)
    df["FECHA_PROGRAMACION"] = pd.to_datetime(df["FECHA_PROGRAMACION"])
    df["ANO_PROG"] = df["FECHA_PROGRAMACION"].dt.year
    df["MES_PROG"] = df["FECHA_PROGRAMACION"].dt.month
    df["DIA_SEM_PROG"] = df["FECHA_PROGRAMACION"].dt.dayofweek
    df["VIDEOCONFERENCIA_INT"] = df["VIDEOCONFERENCIA"].astype(int)
    df["Y_SEVERA"] = (df["PLAZO_AGENDAMIENTO"] > 60).astype(int)
    df["TRIBUNAL_CORTO"] = clean_tribunal_raw_model(df["TRIBUNAL"])

    feat_cols = list(b["cat_cols"]) + list(b["num_cols"])

    # Verificar que los 15 tribunales tengan entrada en TRIBUNALES_GEO
    tribs_unicos = sorted(df["TRIBUNAL_CORTO"].unique().tolist())
    for t_name in tribs_unicos:
        assert t_name in TRIBUNALES_GEO, f"Tribunal sin coordenadas: {t_name}"

    # 4. Curvas de Calibración y Bootstrap agrupado por ID_CAUSA_RIT en Test 2024-2025
    print("Calculando curvas de calibración y Bootstrap por causa (ID_CAUSA_RIT)...")
    df_tr_2122 = df[df["ANO_PROG"].between(2021, 2022)]
    df_cal_23 = df[df["ANO_PROG"] == 2023]
    df_test = df[df["ANO_PROG"].between(2024, 2025)].reset_index(drop=True)

    y_te = df_test["Y_SEVERA"].to_numpy()
    X_te = df_test[feat_cols]
    p_xgb_te = b["xgb"].predict_proba(X_te)[:, 1]
    p_rf_te = b["rf"].predict_proba(X_te)[:, 1]
    p_lr_te = b["lr"].predict_proba(X_te)[:, 1]

    # Ajustar variante calibrada isotónica (Train 2021-2022 + Calibración Isotónica en 2023)
    xgb_2122 = clone(b["xgb"])
    xgb_2122.fit(df_tr_2122[feat_cols], df_tr_2122["Y_SEVERA"].to_numpy())
    xgb_iso = CalibratedClassifierCV(FrozenEstimator(xgb_2122), method="isotonic")
    xgb_iso.fit(df_cal_23[feat_cols], df_cal_23["Y_SEVERA"].to_numpy())
    p_xgb_iso_te = xgb_iso.predict_proba(X_te)[:, 1]

    eps = 1e-6
    def brier_and_ll(y_arr, p_arr):
        p_c = np.clip(p_arr, eps, 1.0 - eps)
        brier_row = (p_c - y_arr) ** 2
        ll_row = -(y_arr * np.log(p_c) + (1 - y_arr) * np.log(1.0 - p_c))
        b_ci = poisson_cluster_bootstrap_ci(brier_row, df_test["ID_CAUSA_RIT"].to_numpy())
        ll_ci = poisson_cluster_bootstrap_ci(ll_row, df_test["ID_CAUSA_RIT"].to_numpy())
        return {
            "brier": round(float(brier_row.mean()), 4),
            "brier_ci95_causa": list(b_ci),
            "log_loss": round(float(ll_row.mean()), 4),
            "log_loss_ci95_causa": list(ll_ci),
        }

    calibration_info = {
        "n_test": int(len(df_test)),
        "n_unique_cases_test": int(df_test["ID_CAUSA_RIT"].nunique()),
        "XGBoost_Sin_Calibrar": {
            "label": "XGBoost Régimen 2021–2023 (Sin poscalibrar)",
            "curve": reliability_curve(y_te, p_xgb_te, bins=10),
            **brier_and_ll(y_te, p_xgb_te),
        },
        "XGBoost_Calibrado_Isotonico": {
            "label": "XGBoost + Calibración Isotónica (Ajusta 2021–22, Calibra 2023)",
            "curve": reliability_curve(y_te, p_xgb_iso_te, bins=10),
            **brier_and_ll(y_te, p_xgb_iso_te),
        },
        "Random_Forest": {
            "label": "Random Forest (2021–2023)",
            "curve": reliability_curve(y_te, p_rf_te, bins=10),
            **brier_and_ll(y_te, p_rf_te),
        },
        "Regresion_Logistica": {
            "label": "Regresión Logística (2021–2023)",
            "curve": reliability_curve(y_te, p_lr_te, bins=10),
            **brier_and_ll(y_te, p_lr_te),
        },
    }

    # 5. Probabilidades de los 3 Tramos Legales (<=15d, 16-30d, >30d) + Grilla Territorial 2024-2025
    print("Calculando probabilidades por tramo legal y grilla georreferenciada de 15 tribunales...")
    df_rec = df[df["ANO_PROG"].between(2021, 2025)]
    df_2425 = df[df["ANO_PROG"].between(2024, 2025)]
    predict_tramo = fit_dirichlet_tramos(df_2425, alpha=10.0)

    # Cuantiles históricos 2021-2025 para el Simulador (incluye P25, Mediana, P75, P90)
    emp_pair = {}
    for (tr_name, aud_name), grp in df_rec.groupby(["TRIBUNAL_CORTO", "TIPO_AUDIENCIA"]):
        vals_pl = grp["PLAZO_AGENDAMIENTO"].to_numpy()
        emp_pair[f"{tr_name}|||{aud_name}"] = {
            "n": int(len(grp)),
            "p25": int(np.percentile(vals_pl, 25)),
            "mediana": int(np.median(vals_pl)),
            "p75": int(np.percentile(vals_pl, 75)),
            "p90": int(np.percentile(vals_pl, 90)),
            "y_severa_mean": round(float(grp["Y_SEVERA"].mean()), 4),
        }

    emp_trib = {}
    for tr_name, grp in df_rec.groupby("TRIBUNAL_CORTO"):
        vals_pl = grp["PLAZO_AGENDAMIENTO"].to_numpy()
        emp_trib[tr_name] = {
            "n": int(len(grp)),
            "p25": int(np.percentile(vals_pl, 25)),
            "mediana": int(np.median(vals_pl)),
            "p75": int(np.percentile(vals_pl, 75)),
            "p90": int(np.percentile(vals_pl, 90)),
            "y_severa_mean": round(float(grp["Y_SEVERA"].mean()), 4),
        }

    # Mediana regional por (TIPO_PROCEDIMIENTO, TIPO_AUDIENCIA) y por TIPO_AUDIENCIA en 2024-2025
    reg_aud_mediana = {
        aud_k: round(float(grp["PLAZO_AGENDAMIENTO"].median()), 1)
        for aud_k, grp in df_2425.groupby("TIPO_AUDIENCIA")
    }

    # Grilla completa para el Comparador Territorial y los 3 Tramos del Simulador
    # Pares (TIPO_PROCEDIMIENTO, TIPO_AUDIENCIA) observados con volumen real
    combos_pa = (
        df_2425.groupby(["TIPO_PROCEDIMIENTO", "TIPO_AUDIENCIA"])
        .size()
        .reset_index(name="n_total")
        .sort_values("n_total", ascending=False)
    )
    # Macro-materia modal por TIPO_PROCEDIMIENTO para consulta representativa de XGBoost en el mapa
    proc_to_mat = (
        df_2425.groupby("TIPO_PROCEDIMIENTO")["MACRO_MATERIA"]
        .agg(lambda s: s.mode().iloc[0])
        .to_dict()
    )

    rng_cell = np.random.default_rng(0)
    grouped_2425 = {
        k: g["PLAZO_AGENDAMIENTO"].to_numpy(dtype=float)
        for k, g in df_2425.groupby(["TRIBUNAL_CORTO", "TIPO_PROCEDIMIENTO", "TIPO_AUDIENCIA"])
    }

    court_grid = []
    tramo_lookup = {}

    # Construir todas las filas para predicción batch con XGBoost
    grid_rows_meta = []
    grid_X_rows = []
    for _, row_pa in combos_pa.iterrows():
        proc_k = str(row_pa["TIPO_PROCEDIMIENTO"])
        aud_k = str(row_pa["TIPO_AUDIENCIA"])
        mat_k = str(proc_to_mat.get(proc_k, "Ordinario_Contencioso_C"))
        for tr_k in tribs_unicos:
            grid_rows_meta.append((tr_k, proc_k, aud_k))
            grid_X_rows.append({
                "TRIBUNAL_CORTO": tr_k,
                "TIPO_AUDIENCIA": aud_k,
                "TIPO_PROCEDIMIENTO": proc_k,
                "MACRO_MATERIA": mat_k,
                "VIDEOCONFERENCIA_INT": 0,
                "ORDEN_AUDIENCIA_CAUSA": 1,
                "MES_PROG": 6,
                "DIA_SEM_PROG": 1,
            })

    grid_X_df = pd.DataFrame(grid_X_rows)
    grid_p_sev_xgb = b["xgb"].predict_proba(grid_X_df)[:, 1]

    for idx_g, (tr_k, proc_k, aud_k) in enumerate(grid_rows_meta):
        p_rap, p_est, p_dem = predict_tramo(tr_k, proc_k, aud_k)
        tramo_lookup[f"{tr_k}|||{proc_k}|||{aud_k}"] = [
            round(p_rap, 4), round(p_est, 4), round(p_dem, 4)
        ]

        arr_v = grouped_2425.get((tr_k, proc_k, aud_k))
        ciudad_bonita, tipo_juzg, provincia, lat, lon = TRIBUNALES_GEO[tr_k]
        es_isla = "Isla" in ciudad_bonita

        if arr_v is not None and len(arr_v) > 0:
            n_c = int(len(arr_v))
            p25_c = round(float(np.percentile(arr_v, 25)), 1)
            med_c = round(float(np.median(arr_v)), 1)
            p75_c = round(float(np.percentile(arr_v, 75)), 1)
            pct60_c = round(float((arr_v > 60).mean()), 4)
            if n_c >= 5:
                idx_bs = rng_cell.integers(0, n_c, size=(250, n_c))
                muestra_bs = arr_v[idx_bs]
                med_bs = np.median(muestra_bs, axis=1)
                ic_inf = round(float(np.percentile(med_bs, 2.5)), 1)
                ic_sup = round(float(np.percentile(med_bs, 97.5)), 1)
            else:
                ic_inf, ic_sup = p25_c, p75_c
        else:
            n_c = 0
            p25_c = med_c = p75_c = ic_inf = ic_sup = None
            pct60_c = None

        court_grid.append({
            "TRIBUNAL_CORTO": tr_k,
            "CIUDAD": ciudad_bonita,
            "TIPO_JUZGADO": tipo_juzg,
            "PROVINCIA": provincia,
            "LAT": lat,
            "LON": lon,
            "ES_ISLA": es_isla,
            "TIPO_PROCEDIMIENTO": proc_k,
            "TIPO_AUDIENCIA": aud_k,
            "n": n_c,
            "p25": p25_c,
            "mediana": med_c,
            "p75": p75_c,
            "mediana_ic_inf": ic_inf,
            "mediana_ic_sup": ic_sup,
            "p_rapido": round(p_rap, 4),
            "p_estandar": round(p_est, 4),
            "p_demora": round(p_dem, 4),
            "p_severa_xgb": round(float(grid_p_sev_xgb[idx_g]), 4),
            "pct_severa_emp": pct60_c,
        })

    # Respaldo de tramos por (TIPO_PROCEDIMIENTO, TIPO_AUDIENCIA) por si cambia una combinación
    for _, row_pa in combos_pa.iterrows():
        proc_k = str(row_pa["TIPO_PROCEDIMIENTO"])
        aud_k = str(row_pa["TIPO_AUDIENCIA"])
        p_rap, p_est, p_dem = predict_tramo("__NONE__", proc_k, aud_k)
        tramo_lookup[f"*|||{proc_k}|||{aud_k}"] = [
            round(p_rap, 4), round(p_est, 4), round(p_dem, 4)
        ]

    portable = {
        "cat_cols": list(b["cat_cols"]),
        "num_cols": list(b["num_cols"]),
        "ohe_categories": [[str(v) for v in cats] for cats in ohe.categories_],
        "scaler_mean": [float(v) for v in scaler.mean_],
        "scaler_scale": [float(v) for v in scaler.scale_],
        "all_feature_names": list(b["all_feature_names"]),
        "lr_coef": [float(v) for v in lr_clf.coef_[0]],
        "lr_intercept": float(lr_clf.intercept_[0]),
        "catalogs": {
            "tribunales": tribs_unicos,
            "tipos_audiencia": sorted(df_rec["TIPO_AUDIENCIA"].unique().tolist()),
            "tipos_procedimiento": sorted(df_rec["TIPO_PROCEDIMIENTO"].unique().tolist()),
            "macro_materias": sorted(df_rec["MACRO_MATERIA"].unique().tolist()),
        },
        "empirical_pair": emp_pair,
        "empirical_tribunal": emp_trib,
        "regional_median_by_audiencia_2425": reg_aud_mediana,
        "tramo_probs_2425": tramo_lookup,
        "calibration_test_2425": calibration_info,
        "court_grid_2425": court_grid,
    }

    out_json = FIG_DIR / "avance3_portable_simulator.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(portable, f, ensure_ascii=False, separators=(",", ":"))

    kb = out_json.stat().st_size / 1024
    print(f"OK! Artefacto portable guardado en {out_json.name} ({kb:.1f} KB), filas grilla mapa: {len(court_grid)}")


if __name__ == "__main__":
    main()
