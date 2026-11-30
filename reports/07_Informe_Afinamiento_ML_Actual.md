# Informe Técnico de Diagnóstico y Plan de Afinamiento del Modelo de Machine Learning

**Proyecto:** Inteligencia Judicial y Eficiencia Procesal (PJUD Chile — Competencia Familia, C.A. de Valparaíso)  
**Equipo:** EMCR  
**Fecha:** 29 de noviembre de 2026  
**Fuentes Auditadas:** `data/processed/audiencias_preparadas_modelo.parquet`, `src/avance3_pipeline.py`, `src/export_portable_avance3.py`, `src/App/pages/6.- Modelado y XAI.py`, `reports/figures_avance3/avance3_metrics_summary.json` y `Presentacion_TCdD.pdf` (Rúbrica Presentación Final).

---

## Resumen Ejecutivo

El pipeline supervisado actual del proyecto (**Avance 3**) está sólidamente estructurado en torno a una tarea de **clasificación binaria sin fuga de futuro** en el instante de agendamiento ($T = \text{FECHA\_PROGRAMACION}$), logrando con **XGBoost (8 predictores)** un **`ROC-AUC = 0,8605`** y un **`PR-AUC (Average Precision) = 0,4843`** (`3,11×` sobre el azar) en el conjunto de prueba *Out-of-Time* (`2024–2025`, $n = 83.410$).

Sin embargo, la auditoría forense del código, los datos y la **Rúbrica de la Presentación Final (`Presentacion_TCdD.pdf`)** reveló **cuatro hallazgos clave** para afinar el sistema:

1. **Requisito obligatorio faltante para la Presentación Final (Sección 4.A de la rúbrica):** La pauta exige comparar explícitamente el modelo clasificador final contra **una Regresión Logística que utiliza una sola característica** sobre las mismas observaciones de prueba. Hoy la plataforma compara contra `Dummy` (0 variables) y `Regresión Logística` completa (8 variables), pero omite la logística univariada (`TRIBUNAL_CORTO` logra `ROC-AUC = 0,7175`; `TIPO_AUDIENCIA` logra `ROC-AUC = 0,6090`).
2. **Variable sin fuga descartada por error (`DIAS_DESPACHO_AGENDAMIENTO`):** En `6.- Modelado y XAI.py` se excluyó `DIAS_DESPACHO_AGENDAMIENTO` asumiendo que contenía `FECHA_AUDIENCIA`. La verificación sobre las 466.178 filas demuestra un **100,0% de identidad exacta** con $(\text{FECHA\_PROGRAMACION} - \text{FECHA\_INGRESO})$ (`diferencia máxima = 0 días`), por lo que es **100% observable en $T$** y libre de *data leakage*.
3. **Salto empírico de rendimiento mediante Ingeniería de Atributos Dinámica ($< T$):** Al incorporar variables estrictamente pasadas (antigüedad al despacho, historial previo de la causa `ID_CAUSA_RIT`, memoria móvil de audiencias ya realizadas antes de $T$ en los últimos 60 días y presión de agendamiento de 30 días), el rendimiento en el mismo Test `2024–2025` sube de **`ROC-AUC = 0,8605` a `0,8894–0,8938`**, el **`PR-AUC` sube de `0,4843` a `0,6024` (`+11,81 pp`)**, el **`Brier Score` baja de `0,1063` a `0,0885` (`-16,7%`)** y el **`Accuracy (@0,50)` sube de `84,60%` a `87,78%–88,11%`** (superando con holgura el `84,41%` del clasificador `Dummy`).
4. **Bugs puntuales y desalineación documental a corregir antes de la defensa:** Valor por defecto inexistente de `MACRO_MATERIA` (`"Ordinario_Contencioso_C"`) en el simulador en vivo, tildes inconsistentes en nombres de tribunales y diferencias menores de redondeo/conteo entre `README.md`, `06_Avance_3_Modelado_y_XAI_Justificacion.md` y `avance3_metrics_summary.json`.

---

## 1. Volumen de Datos, Cobertura y Particiones de Modelado

### 1.1 Ficha Volumétrica del Activo Consolidado

| Dimensión Técnica | Valor Verificado | Detalle / Observación |
| :--- | :---: | :--- |
| **Archivo fuente** | `audiencias_preparadas_modelo.parquet` | Compresión columnar Snappy |
| **Volumen total de registros** | **466.178 filas** | Audiencias realizadas en competencia `FAMILIA` |
| **Dimensionalidad tabular** | **36 columnas** | 20 de origen API PJUD saneadas + 16 derivadas |
| **Causas judiciales únicas (`ID_CAUSA_RIT`)** | **280.795 causas** | Promedio global de `1,66` audiencias realizadas por causa |
| **Cobertura territorial** | **15 tribunales** | Jurisdicción `C.A. DE VALPARAISO` (`COD_CORTE = 30`) |
| **Completitud e integridad** | **0 nulos / 0 duplicados** | `100,00%` completitud en las `16.782.408` celdas |
| **Tamaño físico / en memoria** | **10,77 MB / 237,82 MB** | Carga completa en `< 0,15 s` |

### 1.2 Evolución Anual del Volumen y Deriva de Régimen (`ANO_PROG = FECHA_PROGRAMACION.year`)

> [!NOTE]
> El dataset contiene audiencias **realizadas** entre 2015 y 2025, pero al indexar por el instante de decisión $T = \text{FECHA\_PROGRAMACION}$ aparecen **3.023 audiencias programadas en 2014** para celebrarse en 2015 (`463.155 + 3.023 = 466.178`). Esto explica la diferencia entre el total del archivo (`466.178`) y la suma `Train 2015–2023 + Test 2024–2025` (`379.745 + 83.410 = 463.155`).

| Año Programación (`ANO_PROG`) | Audiencias ($n$) | Causas Únicas | Plazo Medio (días háb.) | Mediana (días háb.) | P75 (días) | P90 (días) | `% > 30d` (`Y_SLA30`) | `% > 60d` (`Y_SEVERA`) | Régimen Operativo |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **2014** *(cola inicial)* | 3.023 | 3.020 | 33,80 | 32,0 | 41,0 | 53,0 | 54,58% | 4,70% | Excluido (corte izquierdo) |
| **2015** | 44.513 | 29.719 | 20,89 | 19,0 | 28,0 | 39,0 | 20,78% | 1,71% | Pre-Pandemia |
| **2016** | 43.303 | 28.757 | 22,35 | 21,0 | 30,0 | 42,0 | 24,73% | 2,30% | Pre-Pandemia |
| **2017** | 42.836 | 28.681 | 24,72 | 24,0 | 34,0 | 46,0 | 32,40% | 3,57% | Pre-Pandemia |
| **2018** | 43.469 | 28.993 | 25,77 | 24,0 | 35,0 | 47,0 | 34,75% | 4,58% | Pre-Pandemia |
| **2019** | 43.403 | 29.086 | 25,49 | 24,0 | 35,0 | 48,0 | 36,06% | 4,66% | Pre-Pandemia |
| **2020** | 32.164 | 21.920 | 31,40 | 27,0 | 46,0 | 60,0 | 45,79% | 9,75% | Shock Pandemia (Ley 21.226) |
| **2021** | 44.635 | 30.016 | 43,25 | 37,0 | 58,0 | 87,0 | 58,54% | **23,17%** | **Train Vigente** |
| **2022** | 42.176 | 29.310 | 44,86 | 41,0 | 61,0 | 84,0 | 61,98% | **25,15%** | **Train Vigente (Pico)** |
| **2023** | 43.246 | 30.540 | 40,30 | 38,0 | 58,0 | 76,0 | 57,85% | **22,03%** | **Train Vigente (Ley 21.394)** |
| **2024** | 44.244 | 29.616 | 34,58 | 28,0 | 52,0 | 73,0 | 46,57% | **18,37%** | **Test Out-of-Time** |
| **2025** | 39.166 | 26.317 | 31,77 | 26,0 | 47,0 | 66,0 | 44,59% | **12,44%** | **Test Out-of-Time** |
| **TOTAL** | **466.178** | **280.795** | **31,37** | **26,0** | **43,0** | **64,0** | **42,11%** | **11,59%** | Universo Consolidado |

### 1.3 Particiones de Entrenamiento y Evaluación

| Partición | Rango `ANO_PROG` | Filas ($n$) | % del Total | Causas Únicas | Positivos `Y_SEVERA=1` | Prevalencia `Y_SEVERA` | Prevalencia `Y_SLA30` | Rol en el Pipeline |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Pre-2015** | `2014` | 3.023 | 0,65% | 3.020 | 142 | 4,70% | 54,58% | Descartado por truncamiento izquierdo |
| **Pre-Pandemia** | `2015–2020` | 249.688 | 53,56% | 152.623 | 10.434 | 4,18% | 31,77% | Descartado en ajuste principal por cambio de régimen |
| **Train Histórico** | `2015–2023` | 379.745 | 81,46% | 230.525 | 40.910 | 10,77% | 41,24% | Experimento de sensibilidad al sesgo histórico |
| **Train Vigente (Oficial)** | **`2021–2023`** | **130.057** | **27,90%** | **82.099** | **30.476** | **23,43%** | **59,43%** | **Ajuste de modelos y 5-Fold CV** |
| **Test Out-of-Time (Oficial)** | **`2024–2025`** | **83.410** | **17,89%** | **52.442** | **13.000** | **15,59%** | **45,64%** | **Evaluación ciega futura y Bootstrap** |

- **Traslape longitudinal de causas (`Train 2021–2023` $\cap$ `Test 2024–2025`):** Existen **4.057 causas (`ID_CAUSA_RIT`)** de tramitación plurianual con audiencias tempranas en `2021–2023` y audiencias posteriores en `2024–2025`, equivalentes a **7.545 filas de Test (`9,05%`)**. Esto es natural en operación temporal real ($T$ futuro), pero justifica reportar el Bootstrap agrupado por `ID_CAUSA_RIT` (ya implementado en calibración) y usar `StratifiedGroupKFold` / validación temporal dentro de `Train`.
- **Descompresión de prevalencia entre Train y Test (`23,43%` $\rightarrow$ `15,59%`, y `18,37%` en 2024 $\rightarrow$ `12,44%` en 2025):** Explica por qué cualquier modelo estático sin memoria reciente tiende a **sobreestimar la probabilidad media** en 2025, haciendo indispensable la calibración y/o variables móviles de cola reciente.

---

## 2. Variables Objetivo ($Y$) y Variables Predictoras ($X$)

### 2.1 Especificación de Variables Objetivo ($Y$)

1. **Variable Objetivo Principal del Clasificador (`Y_SEVERA` — Binaria):**
   $$Y_{\text{SEVERA}} = \begin{cases} 1 & \text{si } \text{PLAZO\_AGENDAMIENTO} > 60 \text{ días hábiles (Lunes a Sábado)} \\ 0 & \text{si } \text{PLAZO\_AGENDAMIENTO} \le 60 \text{ días hábiles} \end{cases}$$
   - **Clase de interés (positiva):** `1` (**Congestión Severa**, más del doble del plazo legal máximo de 30 días de los Arts. 59 y 61 de la Ley N° 19.968).
   - **Justificación de negocio:** Superar 60 días hábiles equivale a casi 3 meses calendario de espera, umbral donde colapsa la rentabilidad de una tarifa plana y se vuelve obligatorio activar medidas cautelares provisorias (alimentos/régimen comunicacional).

2. **Variables Objetivo Auxiliares / Alternativas en la Plataforma:**
   - **3 Tramos Legales SLA (`Rápido ≤ 15d`, `Estándar 16–30d`, `Demora > 30d`):** Modelados hoy en `export_portable_avance3.py` mediante un estimador jerárquico Bayesiano **Dirichlet-Multinomial ($\alpha = 10$)**. En `Test (2024–2025)` su distribución es: `Rápido = 30,59%`, `Estándar = 23,77%`, `Demora = 45,64%`.
   - **Plazo Continuo (`PLAZO_AGENDAMIENTO` en días hábiles, rango `0–339`):** Resumido empíricamente en el simulador vía cuantiles `P25–Mediana–P75–P90` por `(TRIBUNAL, TIPO_AUDIENCIA)` debido a su fuerte asimetría derecha y colas pesadas.

### 2.2 Las 8 Variables Predictoras Actuales ($X_{\text{actual}}$) y su Codificación

Todas las entradas actuales se evalúan en el instante exacto $T = \text{FECHA\_PROGRAMACION}$. El `ColumnTransformer` genera **46 columnas numéricas** (42 *One-Hot* + 4 estandarizadas con `StandardScaler`):

| # | Variable en Código | Tipo y Transformación | Cardinalidad (Global / Train 21–23) | Rol Jurídico-Operativo |
| :---: | :--- | :--- | :---: | :--- |
| 1 | `TRIBUNAL_CORTO` | Categórica (`OneHotEncoder`) | 15 / 15 | Capacidad instalada, dotación de salas y carga territorial del juzgado. |
| 2 | `TIPO_AUDIENCIA` | Categórica (`OneHotEncoder`) | 12 / 12 | Ritual procesal: separa bloques largos (`AUDIENCIA DE JUICIO`) de audiencias urgentes (`INMEDIATA`). *Nota:* `AUDIENCIA CON MEDIACION` aparece en Train pero no en Test. |
| 3 | `TIPO_PROCEDIMIENTO` | Categórica (`OneHotEncoder`) | 12 / 10 | Vía procesal (`CONTENCIOSA`, `VIOLENCIA INTRAFAMILIAR`, `MEDIDAS DE PROTECCION`, `CUMPLIMIENTO`, etc.). *Nota:* `EXHORTOS` y `APERCIBIMIENTO` aparecen en Test y quedan en vector nulo vía `handle_unknown='ignore'`. |
| 4 | `MACRO_MATERIA` | Categórica (`OneHotEncoder`) | 5 / 5 | Agrupación macro derivada del prefijo RIT (`Litigación Contenciosa`, `Medidas Cautelares y Vulnerabilidad`, `Ejecución y Alimentos (Cumplimiento)`, `Actos No Contenciosos y Voluntarios`, `Otros Procedimientos`). |
| 5 | `VIDEOCONFERENCIA_INT` | Binaria `0/1` (`StandardScaler`) | 2 / 2 | Modalidad telemática fijada en la resolución que programa la audiencia. |
| 6 | `ORDEN_AUDIENCIA_CAUSA` | Discreta `1..43` (`StandardScaler`) | 43 / 36 | Número correlativo de audiencia dentro de la causa `ID_CAUSA_RIT` hasta $T$. |
| 7 | `MES_PROG` | Cíclica tratada lineal `1..12` (`StandardScaler`) | 12 / 12 | Estacionalidad mensual (feriado judicial de febrero y pico de marzo). |
| 8 | `DIA_SEM_PROG` | Ordinal `0..5` L–S (`StandardScaler`) | 6 / 6 | Día de la semana en que el tribunal dicta la programación. |

### 2.3 Auditoría de las 28 Columnas Restantes del Parquet: Fuga Real vs. Señal Desaprovechada

| Categoría | Columnas del Parquet | Diagnóstico de Validez en $T = \text{FECHA\_PROGRAMACION}$ |
| :--- | :--- | :--- |
| **Identificadores / Constantes** | `COD_CORTE`, `CORTE`, `COMPETENCIA`, `COD_TRIBUNAL`, `RIT`, `ID_CAUSA_RIT`, `FLG_CRUCE_2023`, `ANO_PROCESO`, `EPOCA_NORMATIVA` | Metadatos constantes en Valparaíso/Familia, llaves primarias o particionadores de régimen. |
| **Fuga de Información Real (*Prohibidas*)** | `FECHA_AUDIENCIA`, `ANO_AUDIENCIA`, `MES_AUDIENCIA`, `TRIMESTRE_AUDIENCIA`, `DIA_SEMANA_AUDIENCIA`, `HORA_INICIO`, `HORA_FIN`, `BLOQUE_HORARIO`, `DURACION_MINUTOS`, `TRAMO_DURACION`, `FLG_AUDIENCIA_FRUSTRADA`, `TOTAL_AUDIENCIAS`, `DIAS_TRAMITACION_PREVIA`, `TOTAL_AUDIENCIAS_CAUSA`, `PLAZO_AGENDAMIENTO`, `TRAMO_AGENDAMIENTO` | **Exclusión correcta.** Todas dependen de la fecha futura de realización, de la duración efectiva en sala o del conteo futuro total de audiencias de la causa. |
| **Redundantes con `ORDEN_AUDIENCIA_CAUSA`** | `ES_AUDIENCIA_INICIAL` ($\equiv \text{ORDEN}=1$), `ES_CONTINUACION` (contenida en `TIPO_AUDIENCIA`) | Ya capturadas por las variables 2 y 6. |
| **¡SEÑAL VÁLIDA EN $T$ HOY DESAPROVECHADA!** | **`FECHA_INGRESO`** y **`DIAS_DESPACHO_AGENDAMIENTO`** | **¡Hallazgo clave!** Se verificó en las 466.178 filas que `DIAS_DESPACHO_AGENDAMIENTO == (FECHA_PROGRAMACION - FECHA_INGRESO).days` al **100,0%** (`error máx = 0`). Fue excluida por error creyendo que usaba `FECHA_AUDIENCIA`. Mide la antigüedad acumulada de la causa al día de agendar y aporta fuerte señal predictiva sin fuga alguna. |

---

## 3. `ROC-AUC` y Tablas de Métricas del Pipeline Actual (Avance 3)

> [!IMPORTANT]
> Los valores exactos siguientes provienen directamente del artefacto oficial ejecutado [`reports/figures_avance3/avance3_metrics_summary.json`](../reports/figures_avance3/avance3_metrics_summary.json).

### 3.1 Estabilidad en Validación Cruzada Estratificada (`Train 2021–2023`, $n = 130.057$, Prevalencia = `23,43%`)

| Modelo (`Pipeline` con OHE + `StandardScaler`) | CV 5-Fold `ROC-AUC` ($\mu \pm s$) | CV 5-Fold `PR-AUC / AP` ($\mu \pm s$) | CV `Accuracy` (@0,50) | CV `Precision` (@0,50) | CV `Recall` (@0,50) | CV `F1-Score` (@0,50) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **0. Dummy Basal (`most_frequent`)** | `0,5000 ± 0,0000` | `0,2343 ± 0,0000` | `0,7657 ± 0,0000` | `0,0000 ± 0,0000` | `0,0000 ± 0,0000` | `0,0000 ± 0,0000` |
| **1. Regresión Logística (8 vars)** | `0,8286 ± 0,0035` | `0,5775 ± 0,0048` | `0,8040 ± 0,0018` | `0,6395 ± 0,0076` | `0,3747 ± 0,0081` | `0,4725 ± 0,0068` |
| **2. Random Forest (`max_depth=12`)** | `0,8705 ± 0,0024` | `0,6659 ± 0,0037` | `0,8209 ± 0,0009` | `0,7377 ± 0,0080` | `0,3659 ± 0,0134` | `0,4890 ± 0,0102` |
| **3. XGBoost (`max_depth=6`, 200 árb.)** | `0,8829 ± 0,0020` | `0,6857 ± 0,0040` | `0,8323 ± 0,0012` | `0,6949 ± 0,0063` | `0,5070 ± 0,0090` | `0,5862 ± 0,0049` |
| **4. CatBoost (`depth=6`, 300 iter.)** | **`0,8834 ± 0,0023`** | **`0,6860 ± 0,0055`** | **`0,8327 ± 0,0014`** | `0,6953 ± 0,0057` | **`0,5094 ± 0,0071`** | **`0,5879 ± 0,0044`** |

### 3.2 Rendimiento Out-of-Time en Conjunto de Prueba (`Test 2024–2025`, $n = 83.410$, Prevalencia = `15,59%`)

| Modelo | Train `ROC-AUC` | **Test `ROC-AUC`** | **Test `PR-AUC` (Lift)** | Acc (@0,50) | Prec (@0,50) | Rec (@0,50) | F1 (@0,50) | Acc (@0,35) | Prec (@0,35) | **Rec (@0,35)** | **F1 (@0,35)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0. Dummy Basal** | `0,5000` | `0,5000` | `0,1559` (1,00×) | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,8441` | `0,0000` | `0,0000` | `0,0000` |
| **1. Regresión Logística** | `0,8290` | `0,8265` | `0,4493` (2,88×) | `0,8372` | `0,4713` | `0,3658` | `0,4119` | `0,8176` | `0,4353` | `0,5724` | `0,4945` |
| **2. Random Forest** | `0,8738` | `0,8518` | `0,4795` (3,08×) | **`0,8541`** | **`0,5478`** | `0,3650` | `0,4381` | `0,8065` | `0,4168` | `0,6041` | `0,4932` |
| **3. CatBoost** | `0,8880` | **`0,8608`** | `0,4801` (3,08×) | `0,8468` | `0,5089` | **`0,4809`** | **`0,4945`** | `0,7949` | `0,4048` | `0,6718` | `0,5052` |
| **4. XGBoost (Actual)** | `0,8894` | `0,8605` | **`0,4843` (3,11×)** | `0,8460` | `0,5065` | `0,4799` | `0,4928` | `0,7949` | `0,4052` | **`0,6752`** | **`0,5065`** |

### 3.3 Matrices de Confusión, Calibración Probabilística y Sensibilidad de Régimen (Test `2024–2025`)

- **Matrices de Confusión por Modelo en Test ($N = 83.410$: `70.410` Normales $\le 60\text{d}$ y `13.000` Severas $> 60\text{d}$):**

| Modelo y Umbral Operativo | Verdaderos Negativos (VN) | Falsos Positivos (FP) | Falsos Negativos (FN) | Verdaderos Positivos (VP) |
| :--- | :---: | :---: | :---: | :---: |
| **Regresión Logística ($\tau = 0,50$)** | 65.075 | 5.335 | 8.245 | 4.755 |
| **Random Forest ($\tau = 0,50$)** | 66.493 | 3.917 | 8.255 | 4.745 |
| **CatBoost ($\tau = 0,50$)** | 64.377 | 6.033 | 6.748 | 6.252 |
| **XGBoost ($\tau = 0,50$)** | 64.330 | 6.080 | 6.761 | 6.239 |
| **XGBoost ($\tau = 0,35$, Estudio Jurídico)** | **57.526** | **12.884** | **4.222** | **8.778** |

- **Calibración y Bootstrap Agrupado por Causa (`ID_CAUSA_RIT`, `52.442` causas en Test):**

| Variante Evaluada en Test (`2024–2025`) | Brier Score $\downarrow$ | IC 95% Brier (por causa) | Log-Loss $\downarrow$ | IC 95% Log-Loss (por causa) |
| :--- | :---: | :---: | :---: | :---: |
| **XGBoost + Calibración Isotónica (Ajusta 21–22, Calibra 2023)** | **`0,1045`** | `[0,1022, 0,1069]` | `0,3318` | `[0,3251, 0,3395]` |
| **XGBoost Régimen 2021–2023 (Sin poscalibrar)** | `0,1064` | `[0,1041, 0,1088]` | **`0,3273`** | `[0,3213, 0,3337]` |
| **Random Forest (2021–2023)** | `0,1055` | `[0,1034, 0,1076]` | `0,3341` | `[0,3285, 0,3400]` |
| **Regresión Logística (2021–2023)** | `0,1096` | `[0,1075, 0,1119]` | `0,3506` | `[0,3448, 0,3567]` |

- **Sensibilidad al Cambio de Régimen (`Train 2015–2023` vs `Train 2021–2023` sobre el mismo Test `2024–2025`):**
  - Entrenar `XGBoost` con toda la historia `2015–2023` hunde el `ROC-AUC` de **`0,8605` a `0,8045`**, el `PR-AUC` de **`0,4843` a `0,3677`** y el `Recall (@0,50)` de **`47,99%` a `16,38%`**, debido a que la baja prevalencia pre-pandemia (`4,18%`) sesga las probabilidades hacia abajo.

---

## 4. Baselines Exigidos por la Rúbrica Final (`Presentacion_TCdD.pdf`)

La rúbrica oficial de la Presentación Final (**Sección 4.A y Categoría 3, 25% de la nota**) establece textualmente:
> *"Clasificación: declarar cuál es la clase de interés (positiva) y comparar el modelo final con **una regresión logística que utiliza una sola característica**. Mostrar accuracy, precision y recall; incorporar ROC-AUC y/o el comportamiento Precision–Recall cuando sea pertinente, especialmente si existe desbalance de clases."*

Se evaluaron las **8 Regresiones Logísticas univariadas** sobre exactamente las mismas particiones (`Train 2021–2023`, $n = 130.057$ $\rightarrow$ `Test 2024–2025`, $n = 83.410$):

### 4.1 Tabla Completa de Regresiones Logísticas de 1 Sola Característica (Test `2024–2025`)

| Referencia / Modelo Univariado | `ROC-AUC` | `PR-AUC` | Brier $\downarrow$ | Log-Loss $\downarrow$ | Acc (@0,50) | Prec (@0,50) | Rec (@0,50) | F1 (@0,50) | Acc (@0,35) | Prec (@0,35) | Rec (@0,35) | F1 (@0,35) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dummy Basal (0 características)** | `0,5000` | `0,1559` | `0,1377` | `0,4515` | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,8441` | `0,0000` | `0,0000` | `0,0000` |
| **Logística 1-Var: `TRIBUNAL_CORTO`** *(Mejor 1-Var)* | **`0,7175`** | **`0,3356`** | **`0,1218`** | **`0,3998`** | **`0,8607`** | **`0,6321`** | `0,2542` | **`0,3625`** | `0,8607` | `0,6321` | `0,2542` | `0,3625` |
| **Logística 1-Var: `TIPO_PROCEDIMIENTO`** | `0,6456` | `0,2184` | `0,1318` | `0,4306` | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,8441` | `0,0000` | `0,0000` | `0,0000` |
| **Logística 1-Var: `MACRO_MATERIA`** | `0,6434` | `0,2152` | `0,1317` | `0,4307` | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,8441` | `0,0000` | `0,0000` | `0,0000` |
| **Logística 1-Var: `TIPO_AUDIENCIA`** | `0,6090` | `0,2251` | `0,1340` | `0,4324` | `0,7930` | `0,3276` | **`0,3118`** | `0,3195` | `0,7930` | `0,3276` | `0,3118` | `0,3195` |
| **Logística 1-Var: `ORDEN_AUDIENCIA_CAUSA`** | `0,5570` | `0,1684` | `0,1380` | `0,4520` | `0,8440` | `0,0000` | `0,0000` | `0,0000` | `0,8414` | `0,0249` | `0,0005` | `0,0009` |
| **Logística 1-Var: `VIDEOCONFERENCIA_INT`** | `0,5321` | `0,1669` | `0,1371` | `0,4470` | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,7372` | `0,2028` | `0,2341` | `0,2173` |
| **Logística 1-Var: `DIA_SEM_PROG`** | `0,5019` | `0,1568` | `0,1377` | `0,4515` | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,8441` | `0,0000` | `0,0000` | `0,0000` |
| **Logística 1-Var: `MES_PROG`** *(lineal)* | `0,4597` | `0,1486` | `0,1393` | `0,4554` | `0,8441` | `0,0000` | `0,0000` | `0,0000` | `0,8441` | `0,0000` | `0,0000` | `0,0000` |

> [!TIP]
> **Interpretación clave para la defensa oral:** Ni `TRIBUNAL_CORTO` por sí solo (`ROC-AUC = 0,7175`, detecta apenas el `25,4%` de las demoras severas) ni `TIPO_AUDIENCIA` por sí sola (`ROC-AUC = 0,6090`, `Recall = 31,2%`) logran resolver el problema aisladamente, porque un juicio ordinario en Viña del Mar se comporta de forma opuesta a una audiencia inmediata en ese mismo tribunal. El valor real del modelo surge de combinar las variables y capturar la interacción `TRIBUNAL × TIPO_AUDIENCIA × PROCEDIMIENTO × ESTADO DE COLA`.

### 4.2 Referencia Complementaria en Regresión Continua (`PLAZO_AGENDAMIENTO` en días hábiles)

Por completitud metodológica frente a la Sección 4.A de la rúbrica, si se formulara `PLAZO_AGENDAMIENTO` como regresión directa sobre el mismo Test `2024–2025`:

| Modelo de Regresión Continua | `MAE` (días) $\downarrow$ | `RMSE` (días) $\downarrow$ | `MAPE` ($y>0$) $\downarrow$ | $R^2$ $\uparrow$ |
| :--- | :---: | :---: | :---: | :---: |
| **1. Predicción Constante (Media de Train = 42,8d)** | `23,11` | `26,98` | `186,6%` | `-0,1426` |
| **2. Regresión Lineal 1-Var (`TIPO_AUDIENCIA`)** | `21,18` | `25,21` | `177,6%` | `0,0021` |
| **3. XGBRegressor Actual (8 variables)** | `15,50` | `20,99` | `127,3%` | `0,3085` |
| **4. XGBRegressor Afinado (Variables propuestas §5)** | **`13,15`** | **`18,38`** | **`103,6%`** | **`0,4696`** |

Esto demuestra cuantitativamente **por qué la formulación híbrida elegida por el equipo (Clasificación probabilística de riesgo + Rango intercuartil `P25–P75`) es superior a una regresión puntual**: la varianza exógena no observable en el agendamiento (peritajes SML/DAM, notificaciones frustradas) limita el $R^2$ puntual, mientras que la clasificación de congestión severa alcanza `ROC-AUC = 0,86–0,89`.

---

## 5. Diagnóstico y Experimentos de Afinamiento del ML Actual (*Zero Data Leakage*)

### 5.1 Diagnóstico del Esquema de Validación Interna (`CV` vs `Test`)

En el pipeline actual, `XGBoost` obtiene `ROC-AUC = 0,8829` en `5-Fold StratifiedKFold` pero baja a `0,8605` en `Test (2024–2025)` (`-0,0224`). Evaluamos tres esquemas en `Train (2021–2023)` para aislar la causa exacta de esa brecha:

| Esquema de Validación en Train (`2021–2023`) | `ROC-AUC` Validación | `PR-AUC (AP)` Validación | Diagnóstico |
| :--- | :---: | :---: | :--- |
| `StratifiedKFold (5 folds, shuffle=True)` *(Actual)* | `0,8829 ± 0,0020` | `0,6857 ± 0,0040` | Optimista en `+0,022` porque mezcla audiencias del mismo mes/año entre train y validación. |
| `StratifiedGroupKFold (grupos = ID_CAUSA_RIT)` | `0,8829 ± 0,0021` | `0,6852 ± 0,0051` | Descarta fuga intra-causa (`-0,0005` AP); agrupar por RIT es buena práctica pero no era la fuente del optimismo. |
| **Validación Temporal (`Train 2021–2022` $\rightarrow$ `Val 2023`)** | **`0,8585`** | **`0,6202`** | **Predice con exactitud milimétrica el `ROC-AUC` real en Test `2024–2025` (`0,8605`).** |

### 5.2 Ablación Empírica de Nuevas Variables 100% Observables en $T = \text{FECHA\_PROGRAMACION}$

Diseñamos y evaluamos sobre el mismo `Train (2021–2023)` $\rightarrow$ `Test (2024–2025)` seis bloques de ingeniería de características con **cero fuga de futuro** (todas las ventanas móviles usan `.shift(1)` o filtran estrictamente `FECHA_AUDIENCIA <= T - 1 día`):

1. **Bloque 1 — `PREFIJO_RIT` exacto:** Letra original del RIT (`C`, `P`, `F`, `X`, `Z`, `A`, `V`, `I`, `T`, `R`).
2. **Bloque 2 — Antigüedad al Despacho (`LOG_DIAS_DESPACHO`):** $\ln(1 + \text{DIAS\_DESPACHO\_AGENDAMIENTO}) = \ln(1 + (\text{FECHA\_PROGRAMACION} - \text{FECHA\_INGRESO}))$.
3. **Bloque 3 — Historial Longitudinal Previo de la Causa (`< T`):** `DIAS_DESDE_PROG_PREVIA_CAUSA` (días transcurridos desde la programación anterior del mismo `ID_CAUSA_RIT`), `PREV_TIPO_AUD` y `MISMO_TIPO_AUD_PREVIA` (detecta reprogramaciones/continuaciones reales).
4. **Bloque 4 — Fase Estacional Cíclica:** $\sin\left(\frac{2\pi \cdot \text{DOY}}{365,25}\right)$, $\cos\left(\frac{2\pi \cdot \text{DOY}}{365,25}\right)$ y `DIA_MES_PROG` (captura el feriado judicial de febrero sin el salto artificial entre mes `12` y mes `1` que hoy produce `MES_PROG = 0,4597` de AUC lineal).
5. **Bloque 5 — Flujo de Entrada Agendado en `[T-30d, T-1d]`:** `PROG_30D_TRIB`, `JUICIOS_30D_TRIB` y `RATIO_PRESION_30D_TRIB` (volumen agendado en los 30 días previos frente a la media anual del mismo tribunal).
6. **Bloque 6 — Memoria de Cola Realizada antes de $T$ (`FECHA_AUDIENCIA` $\in [T-61\text{d}, T-1\text{d}]$):** `TASA_SEV_REALIZADA_60D_TRIB`, `PLAZO_MEDIO_REALIZADO_60D_TRIB`, `PAR_TASA_SEV_REAL_60D` y `PAR_PLAZO_MEDIO_REAL_60D` (suavizadas con prior Bayesiano empírico; usan **únicamente audiencias ya celebradas antes del día $T$**).

| Experimento de Ablación (`XGBoost`, Test `2024–2025`, $n=83.410$) | `ROC-AUC` | $\Delta$ `ROC-AUC` | `PR-AUC` | $\Delta$ `PR-AUC` | Brier $\downarrow$ | Log-Loss $\downarrow$ | Acc (@0,50) | F1 (@0,50) | F1 (@0,35) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0. XGBoost Base Actual (8 vars)** | `0,8604` | — | `0,4857` | — | `0,1063` | `0,3272` | `0,8475` | `0,4953` | `0,5097` |
| **1. Base + `PREFIJO_RIT` (aislado)** | `0,8597` | `-0,0007` | `0,4836` | `-0,0021` | `0,1064` | `0,3275` | `0,8472` | `0,4965` | `0,5088` |
| **2. Base + Antigüedad Despacho (`LOG_DIAS_DESPACHO`)** | `0,8665` | **`+0,0061`** | `0,5024` | **`+0,0167`** | `0,1042` | `0,3211` | `0,8474` | `0,4929` | `0,5248` |
| **3. Base + Historial Causa (`< T`)** | `0,8701` | **`+0,0097`** | `0,5144` | **`+0,0287`** | `0,1028` | `0,3183` | `0,8504` | `0,5108` | `0,5391` |
| **4. Base + Calendario Cíclico (aislado)** | `0,8586` | `-0,0018` | `0,4831` | `-0,0026` | `0,1062` | `0,3277` | `0,8471` | `0,4884` | `0,5063` |
| **5. Base + Flujo Agendado 30d (aislado)** | `0,8553` | `-0,0051` | `0,4735` | `-0,0122` | `0,1122` | `0,3433` | `0,8327` | `0,4997` | `0,5077` |
| **6. Base + Cola Realizada 60d (`FECHA_AUD < T`)** | `0,8701` | **`+0,0097`** | **`0,5574`** | **`+0,0717`** | **`0,0942`** | **`0,3007`** | **`0,8736`** | `0,5109` | `0,5516` |
| **7. Parsimonioso Ganador (Bloques 2 + 3 + 6: 16 vars)** | **`0,8834`** | **`+0,0230`** | **`0,5846`** | **`+0,0989`** | **`0,0903`** | **`0,2877`** | **`0,8781`** | **`0,5421`** | **`0,5635`** |
| **8. Completo Sinérgico (Bloques 1..6: 23 vars)** | **`0,8894`** | **`+0,0290`** | **`0,6024`** | **`+0,1167`** | **`0,0886`** | **`0,2814`** | **`0,8774`** | **`0,5415`** | **`0,5747`** |

> [!IMPORTANT]
> **Por qué ocurre la sinergia entre los Bloques 5 y 6:** El flujo agendado en 30 días (`PROG_30D_TRIB`, Bloque 5) usado *aisladamente* es ambiguo (agendar más audiencias puede significar mayor dotación de jueces o saturación). Pero cuando el árbol conoce simultáneamente la **cola realizada de 60 días (`TASA_SEV_REALIZADA_60D`, Bloque 6)** y la **fase estacional (Bloque 4)**, distingue una sobrecarga sobre un juzgado ya congestionado de un juzgado ágil con alta capacidad, elevando el `PR-AUC` hasta **`0,6024`**.

### 5.3 Tabla Comparativa de Todos los Modelos con el Set Afinado (`Test 2024–2025`, $n = 83.410$)

Parámetros regularizados en ensambles: `learning_rate = 0,05–0,06`, `min_child_weight = 15`, `colsample_bytree = 0,75`, `subsample = 0,85`, `reg_lambda = 2,0`, y poscalibración sobre el año `2023`:

| Modelo Afinado (23 vars sin fuga) | **Test `ROC-AUC`** | **Test `PR-AUC` (Lift)** | **Brier** $\downarrow$ | **Log-Loss** $\downarrow$ | **Acc (@0,50)** | Prec (@0,50) | Rec (@0,50) | F1 (@0,50) | Acc (@0,35) | Prec (@0,35) | Rec (@0,35) | **F1 (@0,35)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Regresión Logística Afinada** | `0,8660` | `0,5564` (3,57×) | `0,0962` | `0,3140` | `0,8646` | `0,5947` | `0,4125` | `0,4871` | `0,8436` | `0,4986` | `0,5883` | `0,5398` |
| **Random Forest Afinado (`depth=14`)** | `0,8865` | `0,5970` (3,83×) | `0,0893` | `0,2872` | **`0,8811`** | `0,6859` | `0,4373` | `0,5341` | `0,8563` | `0,5351` | `0,5960` | `0,5639` |
| **HistGradientBoosting (`scikit-learn`)** | `0,8893` | `0,5999` (3,85×) | `0,0886` | `0,2823` | `0,8769` | `0,6471` | **`0,4628`** | **`0,5397`** | `0,8589` | `0,5411` | `0,6235` | `0,5794` |
| **CatBoost Afinado (`depth=6`, 400 it.)** | `0,8927` | `0,5952` (3,82×) | `0,0886` | **`0,2796`** | `0,8766` | `0,6468` | `0,4593` | `0,5372` | `0,8545` | `0,5287` | `0,6107` | `0,5667` |
| **XGBoost Afinado (Sin poscalibrar)** | `0,8894` | `0,5998` (3,85×) | `0,0886` | `0,2813` | `0,8778` | `0,6548` | `0,4565` | `0,5379` | `0,8596` | `0,5439` | `0,6135` | `0,5766` |
| **XGBoost Afinado + Calib. Isotónica (2023)** | `0,8927` | `0,5930` (3,80×) | `0,0890` | `0,2839` | `0,8741` | **`0,7068`** | `0,3282` | `0,4483` | `0,8420` | `0,4953` | **`0,7197`** | `0,5867` |
| **XGBoost Afinado + Calib. Sigmoide (2023)** | **`0,8938`** | **`0,6012` (3,86×)** | **`0,0885`** | `0,2949` | `0,8773` | `0,6669` | `0,4250` | `0,5192` | **`0,8712`** | **`0,5868`** | `0,5877` | **`0,5872`** |

---

## 6. Inconsistencias Técnicas Detectadas en el Repositorio

1. **Bug en valor por defecto de `MACRO_MATERIA` en el Simulador y Grilla Territorial:**
   - En [`src/App/pages/6.- Modelado y XAI.py`](../src/App/pages/6.-%20Modelado%20y%20XAI.py#L600-L602) y [`src/export_portable_avance3.py`](../src/export_portable_avance3.py#L322) se referencia la cadena `"Ordinario_Contencioso_C"`, la cual no existe en `audiencias_preparadas_modelo.parquet` (donde las categorías reales son `"Litigación Contenciosa"`, `"Medidas Cautelares y Vulnerabilidad"`, `"Ejecución y Alimentos (Cumplimiento)"`, `"Actos No Contenciosos y Voluntarios"` y `"Otros Procedimientos"`).
   - **Efecto actual:** Al abrir el simulador en vivo, `default_mat` cae silenciosamente en el índice `0` (`"Actos No Contenciosos y Voluntarios"`), combinándolo con `"CONTENCIOSA"` + `"AUDIENCIA DE JUICIO"`, una combinación jurídicamente contradictoria. Debe cambiarse a `"Litigación Contenciosa"`.
2. **Desfase de cifras entre documentación Markdown y JSON ejecutado:**
   - En [`README.md`](../README.md#L127-L141) quedaron nombres de una iteración previa (`ANIO_PROGRAMACION`, `ORDEN_EVENTO_CAUSA`, `TIENE_REPROGRAMACION_PREVIA`) y métricas distintas (`CV ROC-AUC = 0,8578` vs `0,8829` real en `avance3_metrics_summary.json`; `13.002` positivos en texto vs `13.000` reales en `cm_50`).
   - En [`reports/06_Avance_3_Modelado_y_XAI_Justificacion.md`](../reports/06_Avance_3_Modelado_y_XAI_Justificacion.md#L58-L75) la tabla de CV reporta `Recall = 0,5679` / `F1 = 0,6226` para XGBoost, mientras que `avance3_metrics_summary.json` registra `Recall = 0,5070` / `F1 = 0,5862`. Conviene sincronizar todos los textos contra una única corrida maestra.
3. **Normalización inconsistente de tildes en `TRIBUNAL_CORTO`:**
   - `avance3_pipeline.py` convierte `"Vina Del Mar"` $\rightarrow$ `"Viña del Mar"`, pero deja `"J.F. Valparaiso"`, `"J.F. Quilpue"` y `"J.L.G. Isla De Pascua"` sin tilde/minúscula, obligando a duplicar entradas en `TRIBUNALES_GEO` dentro de `export_portable_avance3.py`.

---

## 7. Hoja de Ruta Priorizada para Afinar el ML Actual

```mermaid
flowchart LR
    P0["Fase P0 (Inmediata - Rúbrica Final)<br/>1. Agregar Logística 1-Var<br/>2. Corregir bug MACRO_MATERIA<br/>3. Unificar cifras README/App"] --> P1["Fase P1 (Alto Impacto Predictivo)<br/>1. Rescatar DIAS_DESPACHO<br/>2. Cola realizada 60d (<T)<br/>3. Historial previo RIT"]
    P1 --> P2["Fase P2 (Calibración & Producción)<br/>1. Validación temporal 21-22 -> 23<br/>2. Calibración Sigmoide/Isotónica<br/>3. Simulador portable actualizado"]
```

| Prioridad | Acción Concreta de Afinamiento | Archivos a Intervenir | Impacto Medido / Beneficio |
| :---: | :--- | :--- | :--- |
| **P0** | **Incorporar Baseline `Regresión Logística de 1 Característica`** (`TRIBUNAL_CORTO` y `TIPO_AUDIENCIA`) en la tabla comparativa de Test en Streamlit. | `src/avance3_pipeline.py`, `src/App/pages/6.- Modelado y XAI.py` | Cumplimiento directo de la **Rúbrica Presentación Final (`Presentacion_TCdD.pdf`, Sección 4.A y Categoría 3 — 25% de la nota)**. |
| **P0** | **Corregir default `"Litigación Contenciosa"`** en el selector de `MACRO_MATERIA` del simulador y sincronizar cifras con `avance3_metrics_summary.json`. | `src/App/pages/6.- Modelado y XAI.py`, `src/export_portable_avance3.py`, `README.md` | Elimina combinación jurídica incoherente en la demostración en vivo frente a comisión evaluadora. |
| **P1** | **Adoptar el modelo afinado (16 o 23 variables sin fuga):** rescatar `LOG_DIAS_DESPACHO`, historial previo de `ID_CAUSA_RIT` y memoria de cola realizada de 60 días (`FECHA_AUDIENCIA < T`). | `src/avance3_pipeline.py`, `src/export_portable_avance3.py` | Sube `ROC-AUC` de **`0,8605` a `0,8894–0,8938`**, `PR-AUC` de **`0,4843` a `0,6024` (`+11,8 pp`)**, `Accuracy @0,50` de **`84,6%` a `87,8%`** y baja `Brier` en **`-16,7%`**. |
| **P1** | **Mantener UX simple en el Simulador en Vivo:** precalcular en `avance3_portable_simulator.json` las métricas de cola reciente de 60d/30d por tribunal para inyectarlas automáticamente al elegir el juzgado, agregando solo 1 control numérico opcional (`Días desde ingreso de la demanda`, default `24`). | `src/export_portable_avance3.py`, `src/App/pages/6.- Modelado y XAI.py` | Obtiene todo el salto de `ROC-AUC ≈ 0,89` sin complejizar el formulario durante la demostración de 7 minutos. |
| **P2** | **Validación Temporal (`2021–2022` $\rightarrow$ `2023`) + Calibración Post-Hoc (`Sigmoid` / `Isotonic`) + Umbral $\tau$ óptimo:** usar 2023 como fold temporal de validación y calibración antes de evaluar en `2024–2025`. | `src/avance3_pipeline.py`, `src/export_portable_avance3.py` | Elimina el sesgo optimista de `+0,022` del `StratifiedKFold`, alcanza `Brier = 0,0885` y eleva el `F1 (@0,35)` de `0,5065` a **`0,5872`**. |
