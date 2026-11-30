"""
Aplicación Web SaaS LegalTech (Demo para Abogados): /home y /prediccion
====================================================================
Servidor FastAPI alimentado en tiempo real por los artefactos portables
ya entrenados y calibrados (Valparaíso MVP + Región Metropolitana).

Ejecución local:
    python -m uvicorn src.saas_app:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, RedirectResponse
import numpy as np
from pydantic import BaseModel, Field
import xgboost as xgb

from src.export_portable_avance3 import (
    build_simulator_row_from_ui,
    encode_portable_matrix,
    load_portable_engine,
    predict_portable_batch,
)

BASE_DIR = Path(__file__).resolve().parents[1]
FIG_DIR = BASE_DIR / "reports" / "figures_avance3"
WEB_DIR = Path(__file__).resolve().parent / "saas_web"

REGION_SPECS: Dict[str, Dict[str, Any]] = {
    "valpo": {
        "code": "valpo",
        "name": "Región de Valparaíso",
        "jurisdiction": "C.A. de Valparaíso (15 Juzgados de Familia)",
        "portable": FIG_DIR / "avance3_portable_simulator.json",
        "xgb": FIG_DIR / "avance3_xgb_booster.json",
        "rf": FIG_DIR / "avance3_rf_trees.npz",
        "presets": {
            "alta": {
                "label": "Juicio Contencioso · Viña del Mar (Dic)",
                "tribunal": "J.F. Viña del Mar",
                "tipo_audiencia": "AUDIENCIA DE JUICIO",
                "tipo_procedimiento": "CONTENCIOSA",
                "macro_materia": "Litigación Contenciosa",
                "videoconferencia": 0,
                "orden_audiencia": 1,
                "dias_desde_ingreso": 85,
                "mes_solicitud": 12,
            },
            "media": {
                "label": "Preparatoria · Valparaíso (Mar)",
                "tribunal": "J.F. Valparaíso",
                "tipo_audiencia": "AUDIENCIA PREPARATORIA",
                "tipo_procedimiento": "CONTENCIOSA",
                "macro_materia": "Litigación Contenciosa",
                "videoconferencia": 0,
                "orden_audiencia": 1,
                "dias_desde_ingreso": 25,
                "mes_solicitud": 3,
            },
            "baja": {
                "label": "Inmediata Protección · Limache (Jun)",
                "tribunal": "J.F. Limache",
                "tipo_audiencia": "INMEDIATA",
                "tipo_procedimiento": "MEDIDAS DE PROTECCION",
                "macro_materia": "Medidas Cautelares y Vulnerabilidad",
                "videoconferencia": 1,
                "orden_audiencia": 1,
                "dias_desde_ingreso": 5,
                "mes_solicitud": 6,
            },
        },
    },
    "rm": {
        "code": "rm",
        "name": "Región Metropolitana",
        "jurisdiction": "C.A. de Santiago y San Miguel (15 Juzgados de Familia)",
        "portable": FIG_DIR / "avance3_portable_rm.json",
        "xgb": FIG_DIR / "avance3_xgb_rm.json",
        "rf": FIG_DIR / "avance3_rf_rm.npz",
        "presets": {
            "alta": {
                "label": "Juicio Contencioso · San Bernardo (Dic)",
                "tribunal": "J.F. San Bernardo",
                "tipo_audiencia": "AUDIENCIA DE JUICIO",
                "tipo_procedimiento": "CONTENCIOSA",
                "macro_materia": "Litigación Contenciosa",
                "videoconferencia": 0,
                "orden_audiencia": 2,
                "dias_desde_ingreso": 90,
                "mes_solicitud": 12,
            },
            "media": {
                "label": "Preparatoria · Melipilla (Mar)",
                "tribunal": "J.F. Melipilla",
                "tipo_audiencia": "AUDIENCIA PREPARATORIA",
                "tipo_procedimiento": "CONTENCIOSA",
                "macro_materia": "Litigación Contenciosa",
                "videoconferencia": 0,
                "orden_audiencia": 1,
                "dias_desde_ingreso": 24,
                "mes_solicitud": 3,
            },
            "baja": {
                "label": "Inmediata VIF · 1° J.F. Santiago (Jun)",
                "tribunal": "1° J.F. Santiago",
                "tipo_audiencia": "INMEDIATA",
                "tipo_procedimiento": "VIOLENCIA INTRAFAMILIAR",
                "macro_materia": "Medidas Cautelares y Vulnerabilidad",
                "videoconferencia": 1,
                "orden_audiencia": 1,
                "dias_desde_ingreso": 5,
                "mes_solicitud": 6,
            },
        },
    },
}

_ENGINES: Dict[str, Dict[str, Any]] = {}


def get_engine(region: str) -> Dict[str, Any]:
    if region not in REGION_SPECS:
        raise HTTPException(status_code=400, detail=f"Región no soportada: {region}")
    if region not in _ENGINES:
        spec = REGION_SPECS[region]
        if not spec["portable"].exists():
            raise HTTPException(status_code=404, detail=f"Artefactos no encontrados para región {region}")
        _ENGINES[region] = load_portable_engine(spec["portable"], spec["xgb"], spec["rf"])
    return _ENGINES[region]


def _format_es_title(text: str) -> str:
    accents = {
        "PROTECCION": "Protección",
        "ADOPCION": "Adopción",
        "TRANSACCION": "Transacción",
        "GENERO": "Género",
        "MEDIACION": "Mediación",
        "CONTINUACION": "Continuación",
        "OPOSICION": "Oposición",
        "REVISION": "Revisión",
        "CITACION": "Citación",
        "SUSPENSION": "Suspensión",
    }
    lower_words = {"de", "del", "y", "a", "en", "con"}
    out = []
    for i, w in enumerate(text.split()):
        up = w.upper()
        if up in accents:
            out.append(accents[up])
        elif i > 0 and up.lower() in lower_words:
            out.append(up.lower())
        else:
            out.append(up.capitalize())
    return " ".join(out)


def _humanize_shap_driver(feat_name: str, raw_col: str, req: "PredictRequest", meta: dict) -> str:
    """Traduce nombres internos del modelo a lenguaje comprensible para un abogado."""
    aud_bon = _format_es_title(req.tipo_audiencia)
    proc_bon = _format_es_title(req.tipo_procedimiento)
    mapping = {
        "CELL3_TASA_SEV_60D": f"Carga reciente (últimos 60 días) de {req.tribunal} en {aud_bon} ({proc_bon})",
        "CELL3_PLAZO_MEDIO_60D": f"Tiempo promedio real de espera en los últimos 60 días para {aud_bon} en {req.tribunal}",
        "CELL3_TASA_SEV_180D": "Tendencia semestral de congestión del juzgado en esta materia",
        "CELL3_PLAZO_MEDIO_180D": "Plazo medio semestral observado en esta sala y procedimiento",
        "CELL3_TASA_SLA30_60D": "Frecuencia reciente con que el juzgado supera el plazo legal de 30 días (Ley N° 19.968)",
        "CELL3_TASA_SEV_30D": f"Congestión inmediata del último mes en {req.tribunal}",
        "PAR_TASA_SEV_REAL_60D": f"Nivel de saturación reciente en {req.tribunal} para {aud_bon}",
        "PAR_PLAZO_MEDIO_REAL_60D": f"Demora media reciente en {aud_bon} dentro del tribunal",
        "PAR_TASA_SLA30_REAL_60D": "Proporción de audiencias sobre 30 días en este juzgado",
        "PAR_TASA_SEV_REAL_30D": f"Presión del último mes para {aud_bon}",
        "TRIB_PROC_TASA_SEV_60D": f"Carga reciente de causas {proc_bon} en {req.tribunal}",
        "TRIB_PROC_PLAZO_MEDIO_60D": f"Plazo medio reciente para causas {proc_bon} en este juzgado",
        "TASA_SEV_REALIZADA_60D_TRIB": "Nivel general de saturación del juzgado en los últimos 60 días",
        "PLAZO_MEDIO_REALIZADO_60D_TRIB": f"Tiempo promedio general de respuesta de {req.tribunal}",
        "TASA_SEV_REAL_30D_TRIB": "Presión general del tribunal durante los últimos 30 días",
        "PROG_30D_TRIB": f"Volumen total de audiencias agendadas en el último mes en {req.tribunal}",
        "JUICIOS_30D_TRIB": f"Cantidad de juicios agendados que compiten por bloque de sala en {req.tribunal}",
        "RATIO_PRESION_30D_TRIB": "Ritmo actual de ingreso de solicitudes frente al promedio anual del tribunal",
        "RATIO_INFLOW_OUTFLOW_30D": "Balance entre nuevas audiencias programadas y audiencias realizadas en sala",
        "LOG_DIAS_DESPACHO": f"Antigüedad acumulada de la causa desde el ingreso ({req.dias_desde_ingreso} días)",
        "ORDEN_AUDIENCIA_CAUSA": f"Instancia procesal de la solicitud (audiencia N° {req.orden_audiencia} de la causa)",
        "ES_PRIMERA_AUDIENCIA": "Tratarse de primera comparecencia o audiencia posterior dentro del expediente",
        "DIAS_DESDE_PROG_PREVIA_CAUSA": "Tiempo transcurrido desde la audiencia anterior de esta misma causa",
        "PLAZO_AUD_PREVIA_CAUSA": "Espera registrada en la audiencia previa de la causa",
        "MISMO_TIPO_AUD_PREVIA": "Reprogramación o continuación del mismo tipo de audiencia",
        "VIDEOCONFERENCIA_INT": "Modalidad de comparecencia elegida (" + ("Videoconferencia" if req.videoconferencia == 1 else "Presencial") + ")",
        "MES_PROG": f"Estacionalidad del mes de ingreso de la solicitud (Mes {req.mes_solicitud})",
        "SIN_DOY": f"Ciclo estacional anual de la agenda judicial (Mes {req.mes_solicitud})",
        "COS_DOY": f"Ciclo estacional anual de carga de tribunales (Mes {req.mes_solicitud})",
        "CRUZA_FERIADO_FEBRERO": "Proximidad o cruce de la ventana de espera con turnos de verano en febrero",
        "DIA_MES_PROG": "Ubicación del ingreso dentro del calendario mensual",
        "TRIBUNAL_CORTO": f"Capacidad instalada y dotación estructural de {req.tribunal}",
        "TIPO_AUDIENCIA": f"Tipo de audiencia solicitada ({aud_bon})",
        "TIPO_PROCEDIMIENTO": f"Naturaleza del procedimiento ({proc_bon})",
        "MACRO_MATERIA": f"Grupo de materia jurídica ({req.macro_materia})",
        "PREFIJO_RIT": "Clasificación administrativa de la causa (RIT)",
        "PREV_TIPO_AUD": "Historial procesal previo de la causa",
    }
    return mapping.get(raw_col, feat_name)


class PredictRequest(BaseModel):
    region: str = Field(default="valpo")
    tribunal: str
    tipo_audiencia: str
    tipo_procedimiento: str
    macro_materia: str
    videoconferencia: int = Field(default=0, ge=0, le=1)
    orden_audiencia: int = Field(default=1, ge=1, le=20)
    dias_desde_ingreso: int = Field(default=24, ge=0, le=3650)
    mes_solicitud: int = Field(default=12, ge=1, le=12)


app = FastAPI(title="LexPlazo · Predictor Judicial de Familia", version="1.0.0")


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/home")


@app.get("/home", include_in_schema=False)
def home_page():
    return FileResponse(WEB_DIR / "home.html")


@app.get("/prediccion", include_in_schema=False)
def prediction_page():
    return FileResponse(WEB_DIR / "prediccion.html")


@app.get("/api/catalogs")
def get_catalogs(region: str = Query(default="valpo")) -> Dict[str, Any]:
    eng = get_engine(region)
    meta = eng["meta"]
    spec = REGION_SPECS[region]
    available_regions = [
        {"code": k, "name": v["name"], "jurisdiction": v["jurisdiction"]}
        for k, v in REGION_SPECS.items()
        if v["portable"].exists()
    ]
    return {
        "region": region,
        "region_name": spec["name"],
        "jurisdiction": spec["jurisdiction"],
        "available_regions": available_regions,
        "catalogs": meta["catalogs"],
        "defaults": meta.get("default_sim_values", {}),
        "presets": spec["presets"],
        "thresholds": {
            "tau_green": float(meta.get("tau_green", 0.20)),
            "tau_opt": float(meta.get("tau_opt", 0.35)),
        },
        "proc_to_macro": {
            "CONTENCIOSA": "Litigación Contenciosa",
            "VIOLENCIA INTRAFAMILIAR": "Medidas Cautelares y Vulnerabilidad",
            "MEDIDAS DE PROTECCION": "Medidas Cautelares y Vulnerabilidad",
            "CUMPLIMIENTO": "Ejecución y Alimentos (Cumplimiento)",
            "ADOPCION": "Actos No Contenciosos y Voluntarios",
            "TRANSACCION": "Actos No Contenciosos y Voluntarios",
            "VOLUNTARIA": "Actos No Contenciosos y Voluntarios",
            "IDENTIDAD DE GENERO": "Actos No Contenciosos y Voluntarios",
            "EXHORTOS": "Otros Procedimientos",
            "PROTECCION SALUD MENTAL": "Otros Procedimientos",
            "MENORES": "Otros Procedimientos",
            "APERCIBIMIENTO": "Otros Procedimientos",
        },
    }


@app.post("/api/predict")
def predict_wait_time(req: PredictRequest) -> Dict[str, Any]:
    eng = get_engine(req.region)
    meta = eng["meta"]

    X_df, pi_dyn = build_simulator_row_from_ui(
        tribunal=req.tribunal,
        tipo_audiencia=req.tipo_audiencia,
        tipo_procedimiento=req.tipo_procedimiento,
        macro_materia=req.macro_materia,
        videoconferencia_int=int(req.videoconferencia),
        orden_audiencia=int(req.orden_audiencia),
        mes_solicitud=int(req.mes_solicitud),
        dias_desde_ingreso=int(req.dias_desde_ingreso),
        meta=meta,
    )

    p_final = float(predict_portable_batch(X_df, eng, pi_dynamic=pi_dyn)[0])
    tau_green = float(meta.get("tau_green", 0.20))
    tau_opt = float(meta.get("tau_opt", 0.35))

    # Umbrales idénticos al Semáforo de Streamlit
    if p_final >= tau_opt:
        etiqueta = "Demora Alta"
        tier = "alta"
        resumen_corto = "Alta probabilidad de superar los 60 días hábiles de espera (>2× el SLA legal)."
        explicacion_base = (
            f"El caso supera el umbral crítico de la jurisdicción ({tau_opt*100:.0f}%), obteniendo un "
            f"{p_final*100:.1f}% de probabilidad calibrada de superar los 60 días hábiles L–S. "
            f"Esto duplica el plazo legal ordinario de 30 días establecido en la Ley N° 19.968."
        )
        acciones = [
            "Solicitar alimentos provisorios o medidas cautelares desde el primer escrito para evitar perjuicio durante la espera.",
            "Evitar tarifa plana rígida: estructurar honorarios por hitos procesales o etapa de comparecencia.",
            "Si existe competencia territorial alternativa legítima (domicilio del alimentario/demandado), evaluar otro juzgado con menor carga.",
        ]
    elif p_final >= tau_green:
        etiqueta = "Demora Media"
        tier = "media"
        resumen_corto = "Riesgo moderado de retraso sobre el plazo legal estándar de 30 días hábiles."
        explicacion_base = (
            f"La probabilidad estimada de espera severa (>60 días) se ubica en {p_final*100:.1f}%, dentro de la franja "
            f"intermedia ({tau_green*100:.0f}% a {tau_opt*100:.0f}%). Aunque no alcanza el nivel crítico, la causa presenta "
            "riesgo relevante de exceder el plazo ordinario de 30 días hábiles de la Ley N° 19.968."
        )
        acciones = [
            "Incorporar cláusulas de ajuste o rango temporal en la propuesta de honorarios al cliente.",
            "Monitorear la resolución que fija audiencia y anticipar oficios o medios de prueba tempranos.",
            "Evaluar comparecencia remota si agiliza la coordinación con el cliente y peritos.",
        ]
    else:
        etiqueta = "Demora Baja"
        tier = "baja"
        resumen_corto = "Flujo ágil esperado: baja probabilidad de congestión severa (>60 días)."
        explicacion_base = (
            f"La probabilidad de congestión severa (>60 días hábiles) es solo de {p_final*100:.1f}%, por debajo del umbral "
            f"preventivo de {tau_green*100:.0f}%. La combinación de tribunal, tipo de audiencia y momento de ingreso "
            "sugiere un agendamiento ágil y predecible."
        )
        acciones = [
            "Tramitación ordinaria compatible con tarifa estándar y cronograma regular.",
            "Preparar minuta de conciliación y prueba con anticipación, dada la cercanía probable de la sala.",
            "Considerar únicamente contingencias externas posteriores al agendamiento (ej. notificaciones pendientes).",
        ]

    # Estadísticas empíricas históricas de apoyo (priorizando celda exacta 3-vías 2024–25 si tiene n>=15)
    emp_info = None
    for row_g in meta.get("court_grid_2425", []):
        if (
            row_g.get("TRIBUNAL_CORTO") == req.tribunal
            and row_g.get("TIPO_PROCEDIMIENTO") == req.tipo_procedimiento
            and row_g.get("TIPO_AUDIENCIA") == req.tipo_audiencia
            and (row_g.get("n") or 0) >= 15
            and row_g.get("mediana") is not None
        ):
            emp_info = {
                "n": int(row_g["n"]),
                "p25": row_g["p25"],
                "mediana": row_g["mediana"],
                "p75": row_g["p75"],
                "p90": max(int(round(row_g["p75"] * 1.25)), int(round(row_g["mediana"]))),
            }
            break
    if emp_info is None:
        pair_key = f"{req.tribunal}|||{req.tipo_audiencia}"
        emp_info = meta.get("empirical_pair", {}).get(pair_key)
    if emp_info is None or emp_info.get("n", 0) < 10:
        emp_info = meta.get("empirical_tribunal", {}).get(
            req.tribunal, {"n": 0, "p25": 15, "mediana": 30, "p75": 50, "p90": 75}
        )

    tramo_map = meta.get("tramo_probs_2425", {})
    tramos_vals = (
        tramo_map.get(f"{req.tribunal}|||{req.tipo_procedimiento}|||{req.tipo_audiencia}")
        or tramo_map.get(f"*|||{req.tipo_procedimiento}|||{req.tipo_audiencia}")
        or [0.30, 0.25, 0.45]
    )

    # Atribuciones locales reales (TreeSHAP nativo de XGBoost Booster)
    factores_clave: List[Dict[str, Any]] = []
    if eng.get("booster") is not None:
        X_mat = encode_portable_matrix(X_df, meta)
        contribs = eng["booster"].predict(xgb.DMatrix(X_mat), pred_contribs=True)[0][:-1]
        raw_cols = meta["feature_to_raw_col"]
        feat_names = meta["all_feature_names"]

        # Agrupar por raw_col tomando el driver más influyente (misma lógica limpia para no repetir OHE)
        grouped: Dict[str, Dict[str, Any]] = {}
        for j, val_shap in enumerate(contribs):
            rc = raw_cols[j]
            v_f = float(val_shap)
            if abs(v_f) < 1e-6:
                continue
            if rc not in grouped:
                grouped[rc] = {"sum_shap": 0.0, "best_name": feat_names[j], "best_abs": -1.0}
            grouped[rc]["sum_shap"] += v_f
            if abs(v_f) > grouped[rc]["best_abs"]:
                grouped[rc]["best_abs"] = abs(v_f)
                grouped[rc]["best_name"] = feat_names[j]

        ranked = sorted(grouped.items(), key=lambda kv: abs(kv[1]["sum_shap"]), reverse=True)[:5]
        for rc, info in ranked:
            s_val = info["sum_shap"]
            factores_clave.append({
                "factor": _humanize_shap_driver(info["best_name"], rc, req, meta),
                "direccion": "aumenta" if s_val >= 0 else "reduce",
                "impacto_abs": round(abs(s_val), 3),
                "texto_impacto": "Aumenta el tiempo de espera" if s_val >= 0 else "Favorece un agendamiento más rápido",
            })

    return {
        "etiqueta": etiqueta,
        "tier": tier,
        "probabilidad_severa": round(p_final, 4),
        "probabilidad_pct": round(p_final * 100.0, 1),
        "thresholds": {"tau_green": tau_green, "tau_opt": tau_opt},
        "rango_dias": {
            "p25": int(emp_info.get("p25", 15)),
            "mediana": int(emp_info.get("mediana", 30)),
            "p75": int(emp_info.get("p75", 50)),
            "p90": int(emp_info.get("p90", 75)),
            "n_observaciones": int(emp_info.get("n", 0)),
        },
        "tramos_sla": {
            "rapido_15d": round(float(tramos_vals[0]) * 100.0, 1),
            "estandar_30d": round(float(tramos_vals[1]) * 100.0, 1),
            "sobre_30d": round(float(tramos_vals[2]) * 100.0, 1),
        },
        "resumen_corto": resumen_corto,
        "explicacion_etiqueta": explicacion_base,
        "factores_clave": factores_clave,
        "acciones_recomendadas": acciones,
    }
