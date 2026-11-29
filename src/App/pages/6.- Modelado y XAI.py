"""
Página 6 · Modelado Supervisado, Calibración, Explicabilidad (XAI) y Comparador Territorial — Avance 3

Unifica:
- El pipeline de clasificación supervisada, validación cruzada 5-Fold, Bootstrap 95% y explicabilidad global/local SHAP (Talleres 5 y 6).
- Los aportes de calibración isotónica, Bootstrap agrupado por causa (`ID_CAUSA_RIT`), desglose probabilístico en 3 tramos legales
  (`Rápido ≤ 15 d`, `Estándar 16–30 d`, `Demora > 30 d`), rango `P25–P75` frente a la mediana regional y Comparador Territorial Georreferenciado
  de los 15 tribunales con competencia en Familia de la C.A. de Valparaíso.
- Portabilidad total (JSON/NPZ sin dependencia de `data/` ni `pickle` acoplado a versión).
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    import xgboost as xgb
    _HAS_XGB = True
except Exception:
    xgb = None
    _HAS_XGB = False

# -----------------------------------------------------------------------------
# Configuración de Página (solo si se ejecuta fuera de Inicio.py)
# -----------------------------------------------------------------------------
if not st.session_state.get("_page_cfg_done", False):
    try:
        st.set_page_config(
            page_title="6.- Modelado y XAI - Inteligencia Judicial",
            page_icon="🤖",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except Exception:
        pass

_VER = tuple(int(x) for x in st.__version__.split(".")[:2])
ANCHO = {"width": "stretch"} if _VER >= (1, 50) else {"use_container_width": True}

COLOR_PRIMARIO = "#2E6F95"
COLOR_TRAMO = {"Rápido": "#2A9D8F", "Estándar": "#E9B949", "Demora": "#D1495B"}
ESCALA_MAPA = "YlOrRd"

TILDES = {
    "continuacion": "continuación", "proteccion": "protección", "adopcion": "adopción",
    "transaccion": "transacción", "genero": "género", "mediacion": "mediación",
    "oposicion": "oposición", "revision": "revisión", "suspension": "suspensión",
    "citacion": "citación",
}


def texto_bonito(txt: str) -> str:
    palabras = [TILDES.get(p, p) for p in str(txt).lower().split()]
    return " ".join(palabras).capitalize()


def tarjeta_html(titulo: str, valor: str, color: str, nota: str = "") -> str:
    return (
        f"<div style='border-left:6px solid {color}; padding:0.55rem 0.85rem; border-radius:6px; "
        f"background:rgba(127,127,127,0.06); margin-bottom:0.35rem'>"
        f"<div style='font-size:0.82rem;opacity:0.78'>{titulo}</div>"
        f"<div style='font-size:1.75rem;font-weight:700;color:{color};line-height:1.2'>{valor}</div>"
        f"<div style='font-size:0.78rem;opacity:0.72'>{nota}</div></div>"
    )


# -----------------------------------------------------------------------------
# Localización Robusta de Archivos y Artefactos del Avance 3
# -----------------------------------------------------------------------------
CURRENT_DIR = Path(__file__).resolve().parent
BASE_DIR = None
for p in [CURRENT_DIR] + list(CURRENT_DIR.parents):
    if (p / "reports" / "figures_avance3").exists() or ((p / "src").exists() and (p / "reports").exists()):
        BASE_DIR = p
        break
if BASE_DIR is None:
    BASE_DIR = Path(__file__).resolve().parents[2]

FIG_DIR = BASE_DIR / "reports" / "figures_avance3"
SUMMARY_JSON = FIG_DIR / "avance3_metrics_summary.json"
PORTABLE_SIM_JSON = FIG_DIR / "avance3_portable_simulator.json"
XGB_BOOSTER_JSON = FIG_DIR / "avance3_xgb_booster.json"
RF_TREES_NPZ = FIG_DIR / "avance3_rf_trees.npz"

PPTX_PATH = BASE_DIR / "reports" / "Presentacion_Avance_3_EquipoEMCR.pptx"
NB_PATH = BASE_DIR / "notebooks" / "04_Modelado_y_XAI_Avance3.ipynb"
MD_REPORT_PATH = BASE_DIR / "reports" / "06_Avance_3_Modelado_y_XAI_Justificacion.md"


@st.cache_data(show_spinner=False)
def cargar_resumen_avance3():
    if SUMMARY_JSON.exists():
        with open(SUMMARY_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


@st.cache_data(show_spinner=False)
def cargar_bytes_entregable(ruta_str: str):
    ruta = Path(ruta_str)
    if ruta.exists():
        return ruta.read_bytes()
    return None


@st.cache_resource(show_spinner="Cargando motor predictivo portable, tramos y mapa territorial...")
def cargar_motor_portable():
    if not PORTABLE_SIM_JSON.exists():
        return None
    with open(PORTABLE_SIM_JSON, "r", encoding="utf-8") as f:
        meta = json.load(f)

    booster = None
    xgb_raw = None
    if XGB_BOOSTER_JSON.exists():
        if _HAS_XGB:
            try:
                booster = xgb.Booster()
                booster.load_model(str(XGB_BOOSTER_JSON))
            except Exception:
                booster = None
        if booster is None:
            with open(XGB_BOOSTER_JSON, "r", encoding="utf-8") as f:
                xgb_raw = json.load(f)

    rf_arrays = None
    if RF_TREES_NPZ.exists():
        with np.load(RF_TREES_NPZ, allow_pickle=False) as data:
            rf_arrays = {k: data[k] for k in data.files}

    return {
        "meta": meta,
        "booster": booster,
        "xgb_raw": xgb_raw,
        "rf_arrays": rf_arrays,
    }


def codificar_fila_portable(fila_dict: dict, meta: dict) -> np.ndarray:
    """Reproduce exactamente ColumnTransformer(OneHotEncoder + StandardScaler) en NumPy puro."""
    partes = []
    for col, cats in zip(meta["cat_cols"], meta["ohe_categories"]):
        val = str(fila_dict[col])
        partes.extend(1.0 if c == val else 0.0 for c in cats)
    for col, mu, sc in zip(meta["num_cols"], meta["scaler_mean"], meta["scaler_scale"]):
        partes.append((float(fila_dict[col]) - float(mu)) / float(sc))
    return np.asarray([partes], dtype=np.float32)


def predecir_xgb_json_fallback(x_vec: np.ndarray, xgb_raw: dict) -> float:
    """Evalúa los árboles JSON de XGBoost en Python/NumPy puro si la librería `xgboost` no está disponible."""
    x0 = x_vec[0]
    learner = xgb_raw["learner"]
    raw_bs = learner["learner_model_param"]["base_score"]
    if isinstance(raw_bs, str):
        raw_bs = raw_bs.strip("[]")
    p0 = min(max(float(raw_bs), 1e-6), 1.0 - 1e-6)
    margin = float(np.log(p0 / (1.0 - p0)))
    for tree in learner["gradient_booster"]["model"]["trees"]:
        left = tree["left_children"]
        right = tree["right_children"]
        s_idx = tree["split_indices"]
        s_cond = tree["split_conditions"]
        weights = tree["base_weights"]
        node = 0
        while left[node] != -1:
            node = left[node] if x0[s_idx[node]] < s_cond[node] else right[node]
        margin += float(weights[node])
    return float(1.0 / (1.0 + np.exp(-margin)))


def inferir_en_vivo(fila_dict: dict, motor: dict):
    """Ejecuta inferencia simultánea en XGBoost, Random Forest, Regresión Logística y TreeSHAP."""
    meta = motor["meta"]
    x_vec = codificar_fila_portable(fila_dict, meta)
    x0 = x_vec[0]

    z_lr = float(np.dot(x0, meta["lr_coef"]) + meta["lr_intercept"])
    p_lr = float(1.0 / (1.0 + np.exp(-z_lr)))

    rf_arr = motor.get("rf_arrays")
    if rf_arr is not None:
        cl, cr, feat, thr, prob1 = rf_arr["cl"], rf_arr["cr"], rf_arr["feat"], rf_arr["thr"], rf_arr["prob1"]
        n_trees = cl.shape[0]
        acc_rf = 0.0
        for t_i in range(n_trees):
            node = 0
            while cl[t_i, node] != -1:
                node = cl[t_i, node] if x0[feat[t_i, node]] <= thr[t_i, node] else cr[t_i, node]
            acc_rf += float(prob1[t_i, node])
        p_rf = acc_rf / n_trees
    else:
        p_rf = p_lr

    booster = motor.get("booster")
    if booster is not None and _HAS_XGB:
        dm = xgb.DMatrix(x_vec)
        p_xgb = float(booster.predict(dm)[0])
        contribs = booster.predict(dm, pred_contribs=True)[0]
        shap_vals = contribs[:-1].astype(float)
        base_val = float(contribs[-1])
    elif motor.get("xgb_raw") is not None:
        p_xgb = predecir_xgb_json_fallback(x_vec, motor["xgb_raw"])
        shap_vals = x0 * np.asarray(meta["lr_coef"], dtype=float)
        base_val = float(meta["lr_intercept"])
    else:
        p_xgb = p_lr
        shap_vals = x0 * np.asarray(meta["lr_coef"], dtype=float)
        base_val = float(meta["lr_intercept"])

    return {
        "p_xgb": p_xgb,
        "p_rf": p_rf,
        "p_lr": p_lr,
        "shap_vals": shap_vals,
        "base_val": base_val,
        "feature_names": meta["all_feature_names"],
    }


resumen = cargar_resumen_avance3()
motor_vivo = cargar_motor_portable()

# -----------------------------------------------------------------------------
# Barra Lateral: Descarga Directa de Entregables del Avance 3 (Cacheada)
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📦 Entregables Avance 3")
    st.caption("Descarga directa de archivos oficiales:")

    pptx_bytes = cargar_bytes_entregable(str(PPTX_PATH))
    if pptx_bytes is not None:
        st.download_button(
            label="📊 Descargar Presentación (.pptx)",
            data=pptx_bytes,
            file_name="Presentacion_Avance_3_EquipoEMCR.pptx",
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            **ANCHO,
        )

    nb_bytes = cargar_bytes_entregable(str(NB_PATH))
    if nb_bytes is not None:
        st.download_button(
            label="📓 Descargar Notebook (.ipynb)",
            data=nb_bytes,
            file_name="04_Modelado_y_XAI_Avance3.ipynb",
            mime="application/x-ipynb+json",
            **ANCHO,
        )

    md_bytes = cargar_bytes_entregable(str(MD_REPORT_PATH))
    if md_bytes is not None:
        st.download_button(
            label="📄 Descargar Informe (.md)",
            data=md_bytes,
            file_name="06_Avance_3_Modelado_y_XAI_Justificacion.md",
            mime="text/markdown",
            **ANCHO,
        )

    st.markdown("---")
    st.info(
        "⚖️ **Metodología Integrada (Talleres 5 y 6):**\n"
        "- **Alerta Severa:** Clasificación Binaria (`> 60` días hábiles) + Tramos SLA (`≤15d`, `16–30d`, `>30d`).\n"
        "- **Train:** Régimen Vigente `2021–2023` ($n=130.057$).\n"
        "- **Test:** Out-of-Time `2024–2025` ($n=83.410$).\n"
        "- **XAI & Territorio:** `SHAP TreeExplainer` en *log-odds* + Mapa de 15 Tribunales."
    )

st.title("🤖 6.- Modelado Supervisado, Calibración, Explicabilidad (XAI) y Comparador Territorial")
st.caption(
    "Avance 3 · Predicción de Plazos y Alerta de Congestión Severa (> 60 días hábiles) al momento de agendar "
    "(T = FECHA_PROGRAMACION) · C.A. de Valparaíso (15 Tribunales, 466.178 audiencias)"
)

if resumen is None:
    st.error(f"⚠️ No se encontró el resumen de métricas en `{SUMMARY_JSON}`. Verifica que la carpeta `reports/figures_avance3` esté presente.")
    st.stop()

SECCIONES = [
    "1 · Diseño, X, y & Régimen",
    "2 · Validación Cruzada & Rendimiento",
    "3 · Curvas ROC/PR, Calibración & Bootstrap",
    "4 · Explicabilidad Global y Local (SHAP)",
    "5 · Simulador LegalTech con SHAP en Vivo",
    "6 · Comparador Territorial de Tribunales",
]

seccion = st.radio("Navegación Avance 3", SECCIONES, horizontal=True, label_visibility="collapsed")
st.divider()

# =============================================================================
# SECCIÓN 1: MOTIVACIÓN, FORMULACIÓN (X, Y, T) Y CAMBIO DE RÉGIMEN
# =============================================================================
if seccion == SECCIONES[0]:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🏛️ Universo Auditado", f"{resumen['dataset_total_rows']:,} audiencias", f"{resumen['dataset_total_cases']:,} causas RIT")
    c2.metric("🎯 Train Régimen Vigente", f"{resumen['train_recent_rows']:,} filas", f"2021–2023 (Prev: {resumen['train_recent_prev']*100:.1f}%)")
    c3.metric("🧪 Test Out-of-Time", f"{resumen['test_rows']:,} filas", f"2024–2025 (Prev: {resumen['test_prev']*100:.1f}%)")
    c4.metric("🏆 Mejor ROC-AUC / AP", f"{resumen['test_results']['XGBoost']['test_roc_auc']:.3f}", f"AP = {resumen['test_results']['XGBoost']['test_ap']:.3f} (3,1x azar)")

    col_a, col_b = st.columns([1.15, 1])
    with col_a:
        st.markdown("#### 🎯 Pregunta Predictiva y Utilidad para Estudios Jurídicos")
        st.info(
            "**Pregunta Predictiva:** *Al instante $T = \\text{FECHA\\_PROGRAMACION}$ en que el tribunal dicta la resolución que "
            "agenda una audiencia de Familia, ¿superará la espera los **60 días hábiles** ($y = 1$, más del doble del plazo legal de "
            "30 días del Art. 59 y 61 de la Ley N° 19.968), y cuál es su probabilidad en cada tramo legal (`≤15d`, `16–30d`, `>30d`)?*\n\n"
            "**Decisiones que habilita en la firma legal:**\n"
            "1. **Estructuración de honorarios y flujo de caja (*Smart Pricing*):** Evitar pactar honorarios fijos subvalorados en causas que demorarán > 3 meses calendario.\n"
            "2. **Gestión preventiva procesal y competencia territorial:** Presentar cautelares provisorias (alimentos/cuidado personal) o evaluar tribunales legalmente competentes cuando el modelo alerta congestión severa.\n"
            "3. **Transparencia con el patrocinado:** Sustituir promesas genéricas por probabilidades calibradas y rangos típicos `P25–P75` por juzgado."
        )
    with col_b:
        st.markdown("#### 🛡️ Control Estricto de Fuga de Información (*Zero Data Leakage*)")
        st.success(
            "**Variables Predictoras $X$ válidas en $T = \\text{FECHA\\_PROGRAMACION}$ (8 atributos):**\n"
            "- **Estructurales:** `TRIBUNAL` (15 juzgados), `TIPO_AUDIENCIA`, `TIPO_PROCEDIMIENTO`, `MACRO_MATERIA`.\n"
            "- **Operativas e Históricas de la Causa:** `VIDEOCONFERENCIA` (0/1), `ORDEN_AUDIENCIA_CAUSA` (1ª, 2ª, 3ª...).\n"
            "- **Estacionalidad del Agendamiento:** `MES_PROG` (1–12), `DIA_SEM_PROG` (Lunes–Sábado).\n\n"
            "**Variables Excluidas por Fuga (*Data Leakage*):**\n"
            "- `DIAS_TRAMITACION_PREVIA` y `DIAS_DESPACHO_AGENDAMIENTO` (calculadas con `FECHA_AUDIENCIA`), `FECHA_AUDIENCIA`, `DURACION_MINUTOS`, `FLG_AUDIENCIA_FRUSTRADA`, `TOTAL_AUDIENCIAS_CAUSA`."
        )

    if (FIG_DIR / "fig01_eda_regimen_y_audiencia.png").exists():
        st.image(
            str(FIG_DIR / "fig01_eda_regimen_y_audiencia.png"),
            caption="Figura 1: Quiebre estructural post-2020 (Leyes 21.226 y 21.394) y poder discriminante de TIPO_AUDIENCIA (η² = 10,9%).",
            **ANCHO,
        )

# =============================================================================
# SECCIÓN 2: VALIDACIÓN CRUZADA Y TABLA COMPARATIVA DE RENDIMIENTO
# =============================================================================
elif seccion == SECCIONES[1]:
    st.markdown("#### 📊 Protocolo de Validación: Separar Test $\\rightarrow$ Cross-Validation en Train $\\rightarrow$ Evaluar en Test")
    st.markdown(
        "Siguiendo estrictamente la metodología de **Taller 5 y Taller 6**, el preprocesamiento (`ColumnTransformer`: "
        "`OneHotEncoder(handle_unknown='ignore')` + `StandardScaler()`) se encapsula dentro de un `Pipeline` para ajustarse "
        "exclusivamente sobre el subconjunto de entrenamiento en cada uno de los **5 folds estratificados (`StratifiedKFold`)**."
    )

    cv_rows = []
    for m_name, d_cv in resumen["cv_results"].items():
        cv_rows.append({
            "Modelo": m_name,
            "ROC-AUC Medio (CV)": round(d_cv["ROC_AUC_mean"], 4),
            "Desv. Est. ROC-AUC (ddof=1)": round(d_cv["ROC_AUC_std"], 4),
            "AP Media (CV)": round(d_cv["AP_mean"], 4),
            "Desv. Est. AP (ddof=1)": round(d_cv["AP_std"], 4),
            "Recall Medio @0.50": round(d_cv["Recall_mean"], 4),
            "Precision Media @0.50": round(d_cv["Precision_mean"], 4),
            "F1 Medio @0.50": round(d_cv["F1_mean"], 4),
        })
    st.markdown("**Tabla 1: Estabilidad en Validación Cruzada Estratificada (5-Fold `StratifiedKFold` sobre Train 2021–2023, $n = 130.057$)**")
    st.dataframe(pd.DataFrame(cv_rows).set_index("Modelo"), **ANCHO)

    test_rows = []
    for m_name, d_te in resumen["test_results"].items():
        test_rows.append({
            "Algoritmo": m_name,
            "ROC-AUC (Train)": round(d_te["train_roc_auc"], 4),
            "ROC-AUC (Test)": round(d_te["test_roc_auc"], 4),
            "AP (Train)": round(d_te["train_ap"], 4),
            "AP (Test)": round(d_te["test_ap"], 4),
            "Accuracy (Test @0.50)": round(d_te["test_acc_50"], 4),
            "Precision (Test @0.50)": round(d_te["test_prec_50"], 4),
            "Recall (Test @0.50)": round(d_te["test_rec_50"], 4),
            "F1-Score (Test @0.50)": round(d_te["test_f1_50"], 4),
            "Precision (Test @0.35)": round(d_te["test_prec_35"], 4),
            "Recall (Test @0.35)": round(d_te["test_rec_35"], 4),
            "F1-Score (Test @0.35)": round(d_te["test_f1_35"], 4),
        })
    st.markdown("**Tabla 2: Rendimiento Comparado en Conjunto de Prueba Out-of-Time (2024–2025, $n = 83.410$, Prevalencia Positiva = 15,6%)**")
    st.dataframe(pd.DataFrame(test_rows).set_index("Algoritmo"), **ANCHO)

    if (FIG_DIR / "fig02_validacion_cruzada_y_regimen.png").exists():
        st.image(
            str(FIG_DIR / "fig02_validacion_cruzada_y_regimen.png"),
            caption="Figura 2: Comparación de estabilidad en 5-Fold CV y demostración empírica del sesgo por cambio de régimen al entrenar con 2015–2023 vs 2021–2023.",
            **ANCHO,
        )

# =============================================================================
# SECCIÓN 3: CURVAS ROC/PR, CALIBRACIÓN DE PROBABILIDADES Y BOOTSTRAP EN TEST
# =============================================================================
elif seccion == SECCIONES[2]:
    st.markdown("#### 📈 Evaluación Continua (`predict_proba`), Calibración de Probabilidades y Bootstrap ($B = 500$)")
    if (FIG_DIR / "fig03_curvas_roc_y_pr_test.png").exists():
        st.image(
            str(FIG_DIR / "fig03_curvas_roc_y_pr_test.png"),
            caption="Figura 3: Curvas ROC y Precision–Recall en Test (2024–2025) con línea basal de prevalencia positiva (15,6%) y puntos operativos (0.50 vs 0.35).",
            **ANCHO,
        )

    if (FIG_DIR / "fig04_matrices_confusion_y_bootstrap.png").exists():
        st.image(
            str(FIG_DIR / "fig04_matrices_confusion_y_bootstrap.png"),
            caption="Figura 4: Matrices de confusión de XGBoost en Test (umbral 0.50 vs 0.35) y distribución Bootstrap del Average Precision (AP).",
            **ANCHO,
        )

    bs = resumen["bootstrap_summary"]
    col1, col2 = st.columns(2)
    with col1:
        st.info(
            "**⚖️ Justificación Jurídica del Umbral Operativo ($0,50 \\rightarrow 0,35$):**\n"
            "- **Falso Negativo (FN — No anticipar una demora $> 60$ días):** Alto costo económico y reputacional para el estudio jurídico (subcotización de honorarios fijos, falta de medidas cautelares oportunas, pérdida de confianza del cliente).\n"
            "- **Falso Positivo (FP — Alerta preventiva en causa que se agenda $\\le 60$ días):** Bajo costo (preparar tempranamente la prueba documental/pericial).\n"
            "- Al calibrar el umbral en validación a **0,35**, el **Recall en Test sube de 48,6% a 67,9%** (detectando **8.831 de las 13.002 demoras severas**), incrementando además el F1-Score global a **0,510**."
        )
    with col2:
        st.success(
            f"**🎲 Incertidumbre en Test vía Bootstrap Percentil 95% ($B = {bs['B']}$ réplicas, modelo fijo):**\n"
            f"- **XGBoost AP:** `{bs['XGBoost_AP_point']:.4f}` · IC 95%: `[{bs['XGBoost_AP_ci95'][0]:.4f}, {bs['XGBoost_AP_ci95'][1]:.4f}]`\n"
            f"- **Random Forest AP:** `{bs['RandomForest_AP_point']:.4f}` · IC 95%: `[{bs['RandomForest_AP_ci95'][0]:.4f}, {bs['RandomForest_AP_ci95'][1]:.4f}]`\n"
            f"- **Regresión Logística AP:** `{bs['LogReg_AP_point']:.4f}` · IC 95%: `[{bs['LogReg_AP_ci95'][0]:.4f}, {bs['LogReg_AP_ci95'][1]:.4f}]`\n"
            f"- **Diferencia Pareada $\\Delta\\text{{AP}}$ (XGBoost $-$ LogReg):** `+{bs['Diff_XGB_LR_point']:.4f}` · IC 95%: `[+{bs['Diff_XGB_LR_ci95'][0]:.4f}, +{bs['Diff_XGB_LR_ci95'][1]:.4f}]` (el 0 queda totalmente excluido; superioridad estadísticamente robusta)."
        )

    # --- Aporte Integrado: Curva de Calibración ("¿Las probabilidades dicen la verdad?") + Bootstrap por Causa ---
    if motor_vivo is not None and "calibration_test_2425" in motor_vivo["meta"]:
        st.markdown("---")
        st.markdown("#### 🎯 ¿Las probabilidades dicen la verdad? — Curva de Calibración y Bootstrap Agrupado por Causa (`ID_CAUSA_RIT`)")
        cal_data = motor_vivo["meta"]["calibration_test_2425"]
        c_cal1, c_cal2 = st.columns([1.2, 1])

        with c_cal1:
            fig_cal = go.Figure()
            fig_cal.add_scatter(
                x=[0, 1], y=[0, 1], mode="lines",
                name="Calibración perfecta (Diagonal)",
                line=dict(dash="dot", color="#7F8C8D", width=1.8),
            )
            estilos_cal = [
                ("XGBoost_Sin_Calibrar", "#C0392B", "solid", 3.0),
                ("XGBoost_Calibrado_Isotonico", "#2A9D8F", "solid", 2.8),
                ("Random_Forest", "#2E6F95", "dash", 2.0),
                ("Regresion_Logistica", "#E67E22", "dot", 2.0),
            ]
            for clave_m, col_m, dash_m, lw_m in estilos_cal:
                if clave_m in cal_data:
                    item = cal_data[clave_m]
                    cv_d = item["curve"]
                    fig_cal.add_scatter(
                        x=cv_d["prob_predicha"],
                        y=cv_d["frecuencia_real"],
                        mode="lines+markers",
                        name=f"{item['label']} (Brier={item['brier']:.3f})",
                        line=dict(color=col_m, dash=dash_m, width=lw_m),
                        marker=dict(size=7),
                    )
            fig_cal.update_layout(
                template="plotly_white",
                title="Curva de Confiabilidad por Deciles en Prueba Ciega (2024–2025)",
                xaxis=dict(title="Probabilidad predicha por el modelo", tickformat=".0%", range=[0, 0.92]),
                yaxis=dict(title="Frecuencia real observada (> 60 días)", tickformat=".0%", range=[0, 0.92]),
                height=420,
                margin=dict(l=10, r=10, t=45, b=10),
                legend=dict(orientation="h", yanchor="top", y=-0.18, x=0),
            )
            st.plotly_chart(fig_cal, **ANCHO)

        with c_cal2:
            st.caption(
                f"Dado que una misma causa (`ID_CAUSA_RIT`) puede registrar múltiples audiencias ({cal_data['n_test']:,} audiencias "
                f"en {cal_data['n_unique_cases_test']:,} causas únicas en Test), se reportan los intervalos de confianza al 95% "
                "remuestreando **causas completas** (Bootstrap de Poisson por grupo):"
            )
            filas_cal = []
            for k_c in ["XGBoost_Calibrado_Isotonico", "XGBoost_Sin_Calibrar", "Random_Forest", "Regresion_Logistica"]:
                if k_c in cal_data:
                    it = cal_data[k_c]
                    filas_cal.append({
                        "Variante": it["label"],
                        "Brier ↓": f"{it['brier']:.4f}",
                        "IC 95% Brier (por causa)": f"[{it['brier_ci95_causa'][0]:.4f}, {it['brier_ci95_causa'][1]:.4f}]",
                        "Log-Loss ↓": f"{it['log_loss']:.4f}",
                        "IC 95% Log-Loss": f"[{it['log_loss_ci95_causa'][0]:.4f}, {it['log_loss_ci95_causa'][1]:.4f}]",
                    })
            st.dataframe(pd.DataFrame(filas_cal), hide_index=True, **ANCHO)
            st.info(
                "💡 **Lectura de Calibración por Cambio de Nivel:** Como la congestión severa bajó de **23,4% (2021–2023)** a **15,6% (2024–2025)** "
                "tras absorberse el rezago pandémico, los modelos entrenados hasta 2023 quedan levemente *conservadores* (curva bajo la diagonal: "
                "sobreestiman levemente el riesgo). Reservar 2023 para **calibración isotónica** mejora el Brier Score y acerca las probabilidades a la diagonal."
            )

# =============================================================================
# SECCIÓN 4: EXPLICABILIDAD GLOBAL Y LOCAL (SHAP + ÁRBOL PEDAGÓGICO)
# =============================================================================
elif seccion == SECCIONES[3]:
    st.markdown("#### 🔍 Explicabilidad Global (`shap.plots.beeswarm`) sobre Muestra Estratificada de Test ($n = 2.000$)")
    st.caption(
        "Nota Metodológica (Taller 6): SHAP cuantifica cómo cada atributo desplaza la predicción del modelo desde el valor base "
        "E[f(X)] en escala log-odds. Explica el comportamiento del modelo y NO constituye prueba de causalidad directa."
    )

    if (FIG_DIR / "fig05_shap_beeswarm_global.png").exists():
        st.image(
            str(FIG_DIR / "fig05_shap_beeswarm_global.png"),
            caption="Figura 5: Gráfico Beeswarm de SHAP Global en muestra identificada de Test (n = 2.000 audiencias de 2024–2025).",
            **ANCHO,
        )

    st.markdown("---")
    st.markdown("#### 🔬 Explicabilidad Local (`shap.plots.waterfall`): 3 Observaciones Concretas del Conjunto de Prueba")
    tab_c1, tab_c2, tab_c3, tab_tree = st.tabs([
        "🔴 Caso 1: Acierto Crítico (Verdadero Positivo)",
        "🟢 Caso 2: Acierto Vía Rápida (Verdadero Negativo)",
        "⚠️ Caso 3: Error Forense (Falso Negativo)",
        "🌳 Árbol Individual Pequeño (max_depth=3)",
    ])

    with tab_c1:
        c_info = resumen["local_cases"]["Caso_1_VP_Acierto_Severo"]
        st.markdown(
            f"**Observación Test `idx={c_info['test_index']}` (`ID_CAUSA_RIT: {c_info['ID_CAUSA_RIT']}`)** · "
            f"**Tribunal:** {c_info['TRIBUNAL']} · **Audiencia:** `{c_info['TIPO_AUDIENCIA']}` · **Procedimiento:** `{c_info['TIPO_PROCEDIMIENTO']}`\n\n"
            f"- **Valor Real ($y$):** `{c_info['PLAZO_REAL_DIAS']} días hábiles` ($y = 1$, Congestión Severa $> 60$d)\n"
            f"- **Predicción ($\\hat{{y}}$):** Probabilidad XGBoost = `{c_info['PROBA_XGB']:.1%}` (Random Forest = `{c_info['PROBA_RF']:.1%}`, Reg. Logística = `{c_info['PROBA_LR']:.1%}`)\n"
            f"- **Descomposición Aditiva SHAP (log-odds):** Valor Base $E[f(X)] = {c_info['BASE_VALUE_LOGODDS']:.3f} \\rightarrow f(x) = {c_info['FX_LOGODDS']:.3f}$"
        )
        if (FIG_DIR / "fig06a_shap_waterfall_caso1_vp.png").exists():
            st.image(str(FIG_DIR / "fig06a_shap_waterfall_caso1_vp.png"), **ANCHO)

    with tab_c2:
        c_info = resumen["local_cases"]["Caso_2_VN_Acierto_Rapido"]
        st.markdown(
            f"**Observación Test `idx={c_info['test_index']}` (`ID_CAUSA_RIT: {c_info['ID_CAUSA_RIT']}`)** · "
            f"**Tribunal:** {c_info['TRIBUNAL']} · **Audiencia:** `{c_info['TIPO_AUDIENCIA']}` · **Procedimiento:** `{c_info['TIPO_PROCEDIMIENTO']}`\n\n"
            f"- **Valor Real ($y$):** `{c_info['PLAZO_REAL_DIAS']} días hábiles` ($y = 0$, Agendamiento Ágil $\\le 60$d)\n"
            f"- **Predicción ($\\hat{{y}}$):** Probabilidad XGBoost = `{c_info['PROBA_XGB']:.1%}` (Random Forest = `{c_info['PROBA_RF']:.1%}`, Reg. Logística = `{c_info['PROBA_LR']:.1%}`)\n"
            f"- **Descomposición Aditiva SHAP (log-odds):** Valor Base $E[f(X)] = {c_info['BASE_VALUE_LOGODDS']:.3f} \\rightarrow f(x) = {c_info['FX_LOGODDS']:.3f}$"
        )
        if (FIG_DIR / "fig06b_shap_waterfall_caso2_vn.png").exists():
            st.image(str(FIG_DIR / "fig06b_shap_waterfall_caso2_vn.png"), **ANCHO)

    with tab_c3:
        c_info = resumen["local_cases"]["Caso_3_FN_Error_Critico"]
        st.markdown(
            f"**Observación Test `idx={c_info['test_index']}` (`ID_CAUSA_RIT: {c_info['ID_CAUSA_RIT']}`)** · "
            f"**Tribunal:** {c_info['TRIBUNAL']} · **Audiencia:** `{c_info['TIPO_AUDIENCIA']}` · **Procedimiento:** `{c_info['TIPO_PROCEDIMIENTO']}`\n\n"
            f"- **Valor Real ($y$):** `{c_info['PLAZO_REAL_DIAS']} días hábiles` ($y = 1$, Demora Severa $> 60$d)\n"
            f"- **Predicción ($\\hat{{y}}$):** Probabilidad XGBoost = `{c_info['PROBA_XGB']:.1%}` (Falso Negativo: los 3 modelos asignaron baja probabilidad por tratarse de una audiencia VIF en un tribunal habitualmente ágil)\n"
            f"- **Diagnóstico Forense del Error:** La demora real de {c_info['PLAZO_REAL_DIAS']} días obedece a factores **no observables** en la tabla de agendamiento estructurado (ej. solicitud de peritajes externos SML/DAM, falta de notificación por receptor judicial o suspensión de común acuerdo)."
        )
        if (FIG_DIR / "fig06c_shap_waterfall_caso3_fn.png").exists():
            st.image(str(FIG_DIR / "fig06c_shap_waterfall_caso3_fn.png"), **ANCHO)

    with tab_tree:
        st.markdown(
            "**Árbol de Decisión Individual Pequeño (`max_depth=3`)**: Tal como enfatiza el *Taller 6*, visualizar un árbol simple "
            "permite comprender cortes explícitos e interacciones jerárquicas, sin confundirlo con la explicación del ensamble completo."
        )
        if (FIG_DIR / "fig07_arbol_decision_interpretable.png").exists():
            st.image(str(FIG_DIR / "fig07_arbol_decision_interpretable.png"), **ANCHO)

# =============================================================================
# SECCIÓN 5: SIMULADOR PREDICTIVO LEGALTECH (TRAMOS SLA + ALERTA >60D + SHAP EN VIVO)
# =============================================================================
elif seccion == SECCIONES[4]:
    st.markdown("#### ⚖️ Simulador Predictivo en Vivo: Tramos Legales SLA, Alerta Multi-Modelo y Explicación SHAP")
    st.caption(
        "Configura los parámetros de una audiencia al momento de su programación (T = FECHA_PROGRAMACION). "
        "Combina probabilidades por tramo legal (Ley 19.968), rango empírico P25–P75 frente a la región e inferencia XGBoost + TreeSHAP en vivo."
    )

    if motor_vivo is None:
        st.error("⚠️ No se encontraron los artefactos portables del simulador en `reports/figures_avance3/`.")
        st.stop()

    meta_sim = motor_vivo["meta"]
    catalogs = meta_sim["catalogs"]

    MESES_NOMBRES = {
        1: "1 - Enero (Previo a Feriado Judicial)",
        2: "2 - Febrero (Turnos de Verano)",
        3: "3 - Marzo (Pico Anual de Ingresos)",
        4: "4 - Abril", 5: "5 - Mayo", 6: "6 - Junio", 7: "7 - Julio", 8: "8 - Agosto",
        9: "9 - Septiembre", 10: "10 - Octubre", 11: "11 - Noviembre",
        12: "12 - Diciembre (Cierre Anual / Choque Febrero)",
    }

    with st.container(border=True):
        r1_c1, r1_c2, r1_c3, r1_c4 = st.columns(4)
        with r1_c1:
            trib_list = catalogs["tribunales"]
            default_trib = trib_list.index("J.F. Viña del Mar") if "J.F. Viña del Mar" in trib_list else 0
            trib_sel = st.selectbox("🏛️ Tribunal de Familia:", trib_list, index=default_trib)
        with r1_c2:
            aud_list = catalogs["tipos_audiencia"]
            default_aud = aud_list.index("AUDIENCIA DE JUICIO") if "AUDIENCIA DE JUICIO" in aud_list else 0
            aud_sel = st.selectbox("📋 Tipo de Audiencia:", aud_list, index=default_aud, format_func=texto_bonito)
        with r1_c3:
            proc_list = catalogs["tipos_procedimiento"]
            default_proc = proc_list.index("CONTENCIOSA") if "CONTENCIOSA" in proc_list else 0
            proc_sel = st.selectbox("⚖️ Tipo de Procedimiento:", proc_list, index=default_proc, format_func=texto_bonito)
        with r1_c4:
            mat_list = catalogs["macro_materias"]
            default_mat = mat_list.index("Ordinario_Contencioso_C") if "Ordinario_Contencioso_C" in mat_list else 0
            mat_sel = st.selectbox("📂 Macro-Materia (Prefijo RIT):", mat_list, index=default_mat)

        r2_c1, r2_c2, r2_c3 = st.columns([1.2, 1, 1.4])
        with r2_c1:
            mod_sel = st.selectbox("💻 Modalidad Comparecencia:", ["Presencial (0)", "Videoconferencia / Remota (1)"], index=0)
        with r2_c2:
            orden_sel = st.number_input("🔢 N° Orden Audiencia en Causa:", min_value=1, max_value=15, value=1, step=1)
        with r2_c3:
            mes_sel = st.selectbox(
                "📅 Mes en que ingresas la solicitud:",
                list(MESES_NOMBRES.keys()),
                index=11,
                format_func=lambda m: MESES_NOMBRES[m],
                help="Captura la estacionalidad de la cola judicial al pedir hora (ej. solicitar en noviembre/diciembre choca con la reducción de salas de febrero y el pico de marzo).",
            )

        umbral_sel = st.slider(
            "🎯 Umbral Operativo de Decisión para Alerta de Congestión Severa (> 60 días hábiles):",
            min_value=0.15, max_value=0.80, value=0.35, step=0.05,
            help="Umbral recomendado para estudios jurídicos: 0.35 (prioriza Recall = 67,9%). Umbral por defecto: 0.50."
        )

    fila_sim = {
        "TRIBUNAL_CORTO": trib_sel,
        "TIPO_AUDIENCIA": aud_sel,
        "TIPO_PROCEDIMIENTO": proc_sel,
        "MACRO_MATERIA": mat_sel,
        "VIDEOCONFERENCIA_INT": 1 if "1" in mod_sel else 0,
        "ORDEN_AUDIENCIA_CAUSA": int(orden_sel),
        "MES_PROG": int(mes_sel),
        "DIA_SEM_PROG": 1,  # Día hábil neutro fijo (variable administrativa no controlada por el litigante)
    }

    pair_key = f"{trib_sel}|||{aud_sel}"
    emp_info = meta_sim["empirical_pair"].get(pair_key)
    if emp_info is None or emp_info.get("n", 0) < 10:
        emp_info = meta_sim["empirical_tribunal"].get(
            trib_sel, {"n": 0, "p25": 15, "mediana": 30, "p75": 50, "p90": 75, "y_severa_mean": 0.16}
        )

    p25_emp = int(emp_info.get("p25", max(0, int(emp_info["mediana"]) // 2)))
    mediana_emp = int(emp_info["mediana"])
    p75_emp = int(emp_info["p75"])
    p90_emp = int(emp_info["p90"])
    n_emp = int(emp_info["n"])

    pred_live = inferir_en_vivo(fila_sim, motor_vivo)
    p_xgb_sim = pred_live["p_xgb"]
    p_rf_sim = pred_live["p_rf"]
    p_lr_sim = pred_live["p_lr"]
    es_alerta = p_xgb_sim >= umbral_sel

    k1, k2, k3, k4 = st.columns(4)
    k1.metric(
        "🔥 Probabilidad XGBoost (> 60d)",
        f"{p_xgb_sim*100:.1f}%",
        "🚨 ALERTA CONGESTIÓN SEVERA" if es_alerta else "✅ RIESGO MODERADO / NORMAL",
        delta_color="inverse" if es_alerta else "normal",
    )
    k2.metric("🌲 Random Forest / 📈 Reg. Logística", f"RF: {p_rf_sim*100:.1f}%", f"LogReg: {p_lr_sim*100:.1f}%", delta_color="off")
    k3.metric("⏱️ Rango Típico P25–P75 (Mediana)", f"{p25_emp}–{p75_emp} d ({mediana_emp}d)", f"n = {n_emp:,} audiencias (2021–25)", delta_color="off")
    k4.metric("⚠️ Cola Crítica (Percentil 90)", f"{p90_emp} días hábiles", "Límite legal Ley 19.968: 30d", delta_color="off")

    # --- Bloque Superior Integrado: 3 Tramos Legales SLA + Rango P25-P75 vs Promedio Regional ---
    tramo_map = meta_sim.get("tramo_probs_2425", {})
    tramos_vals = (
        tramo_map.get(f"{trib_sel}|||{proc_sel}|||{aud_sel}")
        or tramo_map.get(f"*|||{proc_sel}|||{aud_sel}")
        or [0.30, 0.25, 0.45]
    )
    p_rap, p_est, p_dem = float(tramos_vals[0]), float(tramos_vals[1]), float(tramos_vals[2])
    med_reg_aud = float(meta_sim.get("regional_median_by_audiencia_2425", {}).get(aud_sel, mediana_emp))

    b_izq, b_der = st.columns([1.35, 1])
    with b_izq:
        st.markdown("##### 📊 Probabilidad por Tramo Legal de Espera (Ley N° 19.968: SLA 30 días)")
        tc1, tc2, tc3 = st.columns(3)
        tc1.markdown(tarjeta_html("Rápido · ≤ 15 días", f"{p_rap:.0%}", COLOR_TRAMO["Rápido"], "Vía prioritaria / inmediata"), unsafe_allow_html=True)
        tc2.markdown(tarjeta_html("Estándar · 16–30 días", f"{p_est:.0%}", "#C99A1E", "Dentro de plazo legal"), unsafe_allow_html=True)
        tc3.markdown(tarjeta_html("Demora · > 30 días", f"{p_dem:.0%}", COLOR_TRAMO["Demora"], "Excede SLA legal 30d"), unsafe_allow_html=True)

        fig_tramo = go.Figure()
        for nom_t, val_t in [("Rápido", p_rap), ("Estándar", p_est), ("Demora", p_dem)]:
            fig_tramo.add_bar(
                x=[val_t], y=[""], orientation="h", name=nom_t,
                marker_color=COLOR_TRAMO[nom_t],
                text=f"{nom_t} {val_t:.0%}" if val_t >= 0.11 else "",
                textposition="inside", insidetextanchor="middle",
            )
        fig_tramo.update_layout(
            template="plotly_white", barmode="stack", showlegend=False,
            xaxis=dict(tickformat=".0%", range=[0, 1]),
            height=95, margin=dict(l=5, r=5, t=5, b=20),
        )
        st.plotly_chart(fig_tramo, **ANCHO)

    with b_der:
        st.markdown("##### 📏 Rango Típico (`P25–P75`) frente a la Mediana Regional")
        fig_rng = go.Figure()
        fig_rng.add_bar(
            x=[max(p75_emp - p25_emp, 1)], base=[p25_emp], y=[trib_sel],
            orientation="h", marker_color=COLOR_PRIMARIO, opacity=0.35,
            name="Rango típico P25–P75", width=0.45,
        )
        fig_rng.add_scatter(
            x=[mediana_emp], y=[trib_sel], mode="markers+text",
            marker=dict(size=15, color=COLOR_PRIMARIO),
            text=[f"Mediana: {mediana_emp} d"], textposition="top center", name="Mediana Tribunal",
        )
        fig_rng.add_vline(
            x=med_reg_aud, line_dash="dot", line_color="#D1495B", line_width=2,
            annotation_text=f"Mediana regional ({med_reg_aud:.0f} d)", annotation_position="top right",
        )
        fig_rng.update_layout(
            template="plotly_white", showlegend=False,
            xaxis=dict(title="Días hábiles de espera", range=[0, max(p75_emp, med_reg_aud, 35) * 1.25]),
            height=195, margin=dict(l=10, r=15, t=25, b=30),
        )
        st.plotly_chart(fig_rng, **ANCHO)

    st.markdown("---")
    # --- Bloque Inferior: Descomposición Aditiva TreeSHAP en Vivo + Recomendación Jurídica ---
    col_sh, col_rec = st.columns([1.35, 1])
    with col_sh:
        vals = pred_live["shap_vals"]
        base_v = pred_live["base_val"]
        f_names = pred_live["feature_names"]
        fx_v = base_v + float(np.sum(vals))

        cand_idx = [i for i in np.argsort(np.abs(vals))[::-1] if "Día Semana" not in f_names[i] and "DIA_SEM" not in f_names[i]]
        top_idx = cand_idx[:8]
        top_names = [
            f_names[i].replace("Mes de Programación (1-12)", "Mes ingreso solicitud (1-12)")
            for i in top_idx
        ][::-1]
        top_vals = [float(vals[i]) for i in top_idx][::-1]
        colors_bar = ["#C0392B" if v > 0 else "#2980B9" for v in top_vals]

        fig_shap_live = go.Figure(
            go.Bar(
                x=top_vals,
                y=top_names,
                orientation="h",
                marker_color=colors_bar,
                text=[f"{v:+.2f}" for v in top_vals],
                textposition="outside",
            )
        )
        fig_shap_live.update_layout(
            template="plotly_white",
            title=f"Explicación Local TreeSHAP en Vivo (log-odds: Base E[f(X)]={base_v:+.2f} → f(x)={fx_v:+.2f})",
            xaxis_title="Contribución SHAP (log-odds: Rojo aumenta riesgo >60d | Azul reduce riesgo)",
            yaxis_title="",
            height=360,
            margin=dict(l=10, r=45, t=45, b=35),
        )
        st.plotly_chart(fig_shap_live, **ANCHO)

    with col_rec:
        st.markdown("#### 💼 Recomendación Operativa para el Estudio Jurídico")
        if es_alerta:
            st.error(
                f"**🚨 ALERTA DE CONGESTIÓN SEVERA ($\\hat{{p}} = {p_xgb_sim*100:.1f}\\% \\ge {umbral_sel*100:.0f}\\%$)**\n\n"
                f"1. **Cláusula de Honorarios:** No cotizar tarifa plana simple. Estructurar cobro por hitos procesales dado que el P75 en `{trib_sel}` alcanza **{p75_emp} días hábiles** (y el P90 llega a **{p90_emp} días**).\n"
                "2. **Acción Cautelar Inmediata:** Solicitar regulación provisoria (alimentos/cuidado personal) en el mismo escrito para proteger al cliente durante la espera.\n"
                "3. **Preparación Probatoria:** Solicitar oficios y peritajes (SML/DAM) con al menos 45 días de anticipación para evitar reprogramaciones."
            )
        else:
            st.success(
                f"**✅ AGENDAMIENTO DENTRO DE RANGO NORMAL ($\\hat{{p}} = {p_xgb_sim*100:.1f}\\% < {umbral_sel*100:.0f}\\%$)**\n\n"
                f"1. **Plazo Esperado:** El rango típico en `{trib_sel}` es de **{p25_emp}–{p75_emp} días hábiles** (mediana **{mediana_emp} días**).\n"
                "2. **Estrategia de Sala:** Priorizar notificación rápida y tener minuta de conciliación/prueba lista en el corto plazo.\n"
                "3. **Advertencia Forense (Caso Local 3):** Si el juez ordena peritajes externos (SML/DAM), el plazo real puede saltar sobre 75 días pese al bajo riesgo basal."
            )

# =============================================================================
# SECCIÓN 6: COMPARADOR TERRITORIAL DE TRIBUNALES (MAPA + RANKING IC 95%)
# =============================================================================
elif seccion == SECCIONES[5]:
    st.markdown("#### 🗺️ Comparador Territorial de los 15 Tribunales de Familia (Jurisdicción C.A. de Valparaíso)")
    st.caption(
        "Cuando la ley admite competencia territorial relativa opcional (ej. elección entre domicilio del alimentario o demandado), "
        "compara geográficamente y con intervalos de confianza al 95% el desempeño reciente (2024–2025) de los juzgados."
    )

    if motor_vivo is None or "court_grid_2425" not in motor_vivo["meta"]:
        st.error("⚠️ No se encontró la grilla georreferenciada de tribunales.")
        st.stop()

    G = pd.DataFrame(motor_vivo["meta"]["court_grid_2425"])
    METRICAS_MAPA = {
        "Probabilidad XGBoost de espera severa (> 60 d)": ("p_severa_xgb", "{:.0%}"),
        "Mediana real de espera 2024–2025 (días)": ("mediana", "{:.0f} d"),
        "Probabilidad de demora sobre plazo legal (> 30 d)": ("p_demora", "{:.0%}"),
    }

    procs_ord = G.groupby("TIPO_PROCEDIMIENTO")["n"].sum().sort_values(ascending=False).index.tolist()
    cm1, cm2, cm3 = st.columns([1, 1.15, 1.15])
    def_p_idx = procs_ord.index("CONTENCIOSA") if "CONTENCIOSA" in procs_ord else 0
    proc_c = cm1.selectbox("⚖️ Tipo de Procedimiento:", procs_ord, index=def_p_idx, format_func=texto_bonito)

    auds_ord = (
        G[G["TIPO_PROCEDIMIENTO"] == proc_c]
        .groupby("TIPO_AUDIENCIA")["n"]
        .sum()
        .sort_values(ascending=False)
        .index.tolist()
    )
    def_a_idx = auds_ord.index("AUDIENCIA PREPARATORIA") if "AUDIENCIA PREPARATORIA" in auds_ord else 0
    aud_c = cm2.selectbox("📋 Tipo de Audiencia:", auds_ord, index=def_a_idx, format_func=texto_bonito)
    metrica_lbl = cm3.selectbox("🎨 Colorear mapa por:", list(METRICAS_MAPA.keys()))
    col_m, fmt_m = METRICAS_MAPA[metrica_lbl]

    sub_g = G[(G["TIPO_PROCEDIMIENTO"] == proc_c) & (G["TIPO_AUDIENCIA"] == aud_c) & (G["n"] >= 15)].copy()
    if sub_g.empty:
        sub_g = G[(G["TIPO_PROCEDIMIENTO"] == proc_c) & (G["TIPO_AUDIENCIA"] == aud_c) & (G["n"] > 0)].copy()

    tribs_disp = sub_g["TRIBUNAL_CORTO"].tolist()
    def_tribs = [row["TRIBUNAL_CORTO"] for _, row in sub_g.iterrows() if not row["ES_ISLA"]]
    if not def_tribs:
        def_tribs = tribs_disp

    elegidos = st.multiselect(
        "🏛️ Tribunales legalmente competentes a comparar (mín. 15 casos en 2024–2025 para estimación robusta):",
        tribs_disp,
        default=def_tribs,
    )
    sub_g = sub_g[sub_g["TRIBUNAL_CORTO"].isin(elegidos)].copy()

    if sub_g.empty:
        st.warning("Selecciona al menos un tribunal con datos disponibles para comparar.")
    else:
        sub_g = sub_g.sort_values("mediana").reset_index(drop=True)
        mas_rapido = sub_g.iloc[0]
        sub_g["Comparación"] = np.where(
            sub_g["TRIBUNAL_CORTO"] == mas_rapido["TRIBUNAL_CORTO"],
            "Más rápido",
            np.where(sub_g["mediana_ic_inf"] <= mas_rapido["mediana_ic_sup"], "Sin diferencia clara", "Más lento"),
        )
        vmin, vmax = float(sub_g[col_m].min()), float(sub_g[col_m].max())
        rango_c = (vmin, vmax) if vmax > vmin else (vmin * 0.9, vmax * 1.1 + 1e-3)

        col_mapa, col_rank = st.columns([1.15, 1])
        with col_mapa:
            en_mapa = sub_g[~sub_g["ES_ISLA"]].copy()
            en_mapa["etiqueta"] = en_mapa["CIUDAD"] + " · " + en_mapa[col_m].map(fmt_m.format)
            en_mapa["tam"] = np.sqrt(en_mapa["n"].clip(lower=1))

            if hasattr(px, "scatter_map"):
                fig_map = px.scatter_map(
                    en_mapa, lat="LAT", lon="LON", color=col_m, size="tam", size_max=26, text="etiqueta",
                    color_continuous_scale=ESCALA_MAPA, range_color=rango_c, zoom=7.35,
                    center={"lat": -32.93, "lon": -71.15}, map_style="carto-positron-nolabels",
                    hover_name="TRIBUNAL_CORTO",
                    hover_data={
                        "PROVINCIA": True, "TIPO_JUZGADO": True, "mediana": ":.0f",
                        "p_demora": ":.0%", "p_severa_xgb": ":.0%", "n": True,
                        "tam": False, "LAT": False, "LON": False, "etiqueta": False, col_m: False,
                    },
                    labels={
                        "PROVINCIA": "Provincia", "TIPO_JUZGADO": "Competencia",
                        "mediana": "Mediana (d)", "p_demora": "P(> 30 d)",
                        "p_severa_xgb": "Riesgo XGB (> 60 d)", "n": "Audiencias 2024–25",
                    },
                )
            else:
                fig_map = px.scatter_mapbox(
                    en_mapa, lat="LAT", lon="LON", color=col_m, size="tam", size_max=26, text="etiqueta",
                    color_continuous_scale=ESCALA_MAPA, range_color=rango_c, zoom=7.35,
                    center={"lat": -32.93, "lon": -71.15}, mapbox_style="carto-positron",
                    hover_name="TRIBUNAL_CORTO",
                )
            fig_map.update_traces(textposition="top right", textfont=dict(size=11, color="#1A1A1A"))
            fig_map.update_layout(
                height=540, margin=dict(l=0, r=0, t=40, b=0),
                title=dict(text=f"{metrica_lbl} · Región de Valparaíso", font=dict(size=14)),
                coloraxis_colorbar=dict(
                    title="", tickformat=".0%" if col_m != "mediana" else "", len=0.6, thickness=12
                ),
            )
            st.plotly_chart(fig_map, **ANCHO)

            islas = sub_g[sub_g["ES_ISLA"]]
            if not islas.empty:
                ip = islas.iloc[0]
                st.caption(
                    f"🏝️ **{ip['TRIBUNAL_CORTO']}** (fuera del recuadro continental): mediana **{ip['mediana']:.0f} d** · "
                    f"P(> 30 d) **{ip['p_demora']:.0%}** · Riesgo > 60 d **{ip['p_severa_xgb']:.0%}** ($n={int(ip['n'])}$)."
                )

        with col_rank:
            norm_vals = ((sub_g[col_m] - rango_c[0]) / max(rango_c[1] - rango_c[0], 1e-9)).clip(0, 1).tolist()
            colores_rk = px.colors.sample_colorscale(ESCALA_MAPA, norm_vals)
            fig_rk = go.Figure(
                go.Bar(
                    y=sub_g["CIUDAD"],
                    x=sub_g["mediana"],
                    orientation="h",
                    marker_color=colores_rk,
                    marker_line=dict(color="#555", width=0.6),
                    error_x=dict(
                        type="data",
                        array=(sub_g["mediana_ic_sup"] - sub_g["mediana"]).fillna(0),
                        arrayminus=(sub_g["mediana"] - sub_g["mediana_ic_inf"]).fillna(0),
                        color="#333",
                    ),
                    text=[
                        f"{m:.0f} d" + ("  ≈" if c == "Sin diferencia clara" else "")
                        for m, c in zip(sub_g["mediana"], sub_g["Comparación"])
                    ],
                    textposition="inside",
                    insidetextanchor="start",
                    customdata=np.stack(
                        [sub_g["p25"], sub_g["p75"], sub_g["p_demora"], sub_g["p_severa_xgb"], sub_g["n"]], axis=1
                    ),
                    hovertemplate=(
                        "<b>%{y}</b><br>Mediana: %{x:.0f} d<br>Rango P25–P75: %{customdata[0]:.0f}–%{customdata[1]:.0f} d"
                        "<br>P(> 30 d): %{customdata[2]:.0%}<br>Riesgo XGB (> 60 d): %{customdata[3]:.1%}"
                        "<br>Audiencias 2024–25: %{customdata[4]:.0f}<extra></extra>"
                    ),
                )
            )
            fig_rk.update_yaxes(autorange="reversed")
            fig_rk.update_xaxes(
                title="Mediana de espera 2024–2025 (días hábiles) · barra negra = IC 95% Bootstrap",
                range=[0, float(sub_g["mediana_ic_sup"].max()) * 1.12 + 2],
            )
            fig_rk.update_layout(
                template="plotly_white",
                title=dict(text="Ranking de Eficiencia: del más rápido al más lento", font=dict(size=14)),
                height=540,
                margin=dict(l=10, r=15, t=40, b=35),
            )
            st.plotly_chart(fig_rk, **ANCHO)
            st.caption("`≈` indica que su intervalo de confianza al 95% se superpone con el del tribunal más rápido.")

        if len(sub_g) > 1:
            lento = sub_g.iloc[-1]
            claro = lento["Comparación"] == "Más lento"
            st.success(
                f"🏆 **{mas_rapido['TRIBUNAL_CORTO']}** registra la menor espera para esta audiencia "
                f"(mediana **{mas_rapido['mediana']:.0f} días**; riesgo severo XGBoost **{mas_rapido['p_severa_xgb']:.1%}**). "
                f"Frente a **{lento['TRIBUNAL_CORTO']}** (**{lento['mediana']:.0f} días**), la brecha es de "
                f"**{lento['mediana'] - mas_rapido['mediana']:.0f} días hábiles**"
                + (" y es **estadísticamente significativa** (IC 95% sin solapamiento)." if claro else ", aunque sus intervalos de confianza se cruzan.")
            )

        with st.expander("📋 Ver tabla comparativa detallada y criterios de uso responsable", expanded=False):
            tabla_c = sub_g[[
                "TRIBUNAL_CORTO", "PROVINCIA", "TIPO_JUZGADO", "n",
                "mediana", "p25", "p75", "p_rapido", "p_demora", "p_severa_xgb", "Comparación"
            ]].copy()
            tabla_c["Rango P25–P75"] = tabla_c["p25"].map("{:.0f}".format) + "–" + tabla_c["p75"].map("{:.0f}".format) + " d"
            tabla_c = tabla_c.drop(columns=["p25", "p75"]).rename(columns={
                "TRIBUNAL_CORTO": "Tribunal",
                "PROVINCIA": "Provincia",
                "TIPO_JUZGADO": "Tipo",
                "n": "Audiencias (2024–25)",
                "mediana": "Mediana (d)",
                "p_rapido": "P(≤ 15 d)",
                "p_demora": "P(> 30 d)",
                "p_severa_xgb": "Riesgo XGB (> 60 d)",
            })
            st.dataframe(
                tabla_c.style.format({
                    "Mediana (d)": "{:.0f}",
                    "P(≤ 15 d)": "{:.0%}",
                    "P(> 30 d)": "{:.0%}",
                    "Riesgo XGB (> 60 d)": "{:.1%}",
                }),
                hide_index=True,
                **ANCHO,
            )
            st.caption(
                "**Uso jurídico responsable:** El comparador orienta la planificación cuando la ley otorga opciones legítimas de competencia relativa; "
                "muestra asociación observacional (no causalidad) e informa siempre el tamaño muestral ($n$) y su incertidumbre."
            )
