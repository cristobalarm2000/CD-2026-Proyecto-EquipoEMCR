# Guion Cronometrado y Banco Q&A — Presentación Final (Módulo Streamlit)

**Asignatura:** Taller de Ciencia de Datos — Profesor Jesús A. Parra (`Presentacion_TCdD.pdf`)  
**Estructura Total de Exposición:** **7 minutos** (`~3,5 min Power BI` + **`~3,5 min Streamlit`**) + **`3 min` Preguntas y Cambio de Grupo**  
**Pantalla de Inicio en Streamlit:** `http://localhost:8502` $\rightarrow$ **`6.- Modelado y XAI`** $\rightarrow$ pestaña por defecto **`0 · 🎯 Presentación Final (Métricas & Demo en Vivo)`**  
**Repositorio GitHub Oficial:** https://github.com/cristobalarm2000/CD-2026-Proyecto-EquipoEMCR

---

## 1. Transición desde Power BI hacia Streamlit (~15 segundos)

> **Cierre Power BI $\rightarrow$ Apertura Streamlit:**  
> *"Como acabamos de ver en Power BI, una audiencia en Familia tarda en mediana 26 días hábiles, pero la cola supera los 60 días hábiles en un 15,6% de las audiencias recientes, concentrándose en tipos procesales como Juicio y en juzgados congestionados. Para pasar del diagnóstico histórico a la acción anticipada al momento de agendar, construimos nuestra solución predictiva en Streamlit."*

---

## 2. Guion Cronometrado para Streamlit (`3 min 15 s`, minutos 3:30 – 6:45)

### Bloque 1 · Contexto, Solución Base y Valor del Modelo Final (`0:55`, min 3:30 – 4:25)
**Qué mostrar en pantalla:** Parte superior de **`0 · 🎯 Presentación Final (Métricas & Demo en Vivo)`** (recuadro superior + Tabla Comparativa §4.A + botón **Repositorio GitHub**).

- **Instante y Clase Objetivo:** *"Nuestro modelo predice exactamente en **`T = FECHA_PROGRAMACION`** —sin ninguna fuga de futuro— si la audiencia caerá en **Congestión Severa (`Y_SEVERA = 1`, más de 60 días hábiles L–S)**, es decir, más del doble del SLA legal de 30 días de la Ley N° 19.968."*
- **Partición y Comparación Justa:** *"Entrenamos con validación temporal expansiva con purga de 60+ días hábiles sobre `2021–2023` (`130.057` filas) y evaluamos una sola vez sobre las **mismas `83.410` audiencias futuras de `Test 2024–2025`** (`52.442` causas únicas, `15,59%` positivas)."*
- **Lectura de la Tabla (§4.A):**
  1. *"Partimos contrastando dos Dummies basales: el **Dummy Mayoritario (`Todo=0`)** marca `84,4%` de Accuracy aparente pero **`0%` de Recall y `F1 = 0,0000`**; al **invertirlo hacia la clase minoritaria (`Todo=1`)**, captura el `100%` de las demoras con **`F1 = 0,2697`** a costa de desplomar la Accuracy a `15,6%`."*
  2. *"Con una **Regresión Logística de 1 variable** usando solo el Tribunal (`TRIBUNAL_CORTO`), el `ROC-AUC` es `0,7175`, `PR-AUC = 0,3356`, `F1 = 0,3625` y el **Recall llega apenas al `25,4%`**, porque dentro de un mismo juzgado conviven audiencias urgentes e inmediatas con juicios largos."*
  3. *"Al incorporar ritual procesal y el estado dinámico de cola realizada `< T` (37 variables), nuestro **Modelo Final Calibrado (`XGBoost+RF + Prior-Shift`)** sube el **`ROC-AUC` a `0,9055`**, duplica prácticamente el **`PR-AUC` a `0,6321` (`Lift 4,06×`)**, alcanza **`F1 = 0,6105`** (`Recall = 66,3%`, `Accuracy = 86,8%`, `Precision = 56,6%`) superando ampliamente a ambos Dummies, y reduce el error de calibración `ECE` de `0,089` a **`0,0082`**."*

---

### Bloque 2 · Demostración de Predicción en Vivo (`1:35`, min 4:25 – 6:00)
**Qué mostrar en pantalla:** Bloque B (**Simulador LegalTech + Escenarios rápidos + Controles en vivo + TreeSHAP**).

1. **Predicción Inicial en Vivo (~25 s):**
   - *"Veamos cómo lo usa un abogado en vivo. Carguemos el caso de alto riesgo: **`J.F. Viña del Mar`**, **`Audiencia de Juicio Contenciosa`**, **`Mes 12 (Diciembre)`**, causa ingresada hace `85` días."*
   - *"El modelo entrega una probabilidad calibrada de **`45,8%`**, clasificándola en **🔴 Zona Roja (Congestión Severa, umbral `≥ 35%`)**, con mediana empírica de `71` días (`P25–P75: 54–96d`) y un **`84%`** de exceder el SLA legal de 30 días."*
   - *"Abajo, **TreeSHAP en vivo** muestra por qué: la saturación reciente de esa celda tribunal–audiencia–procedimiento empuja fuertemente el riesgo al alza."*
2. **Modificación de Entradas en Vivo (~45 s) *(requisito clave §4.B)*:**
   - **Acción en vivo (obligatorio modificar controles frente al profesor):**
     - Hacer clic en **`🟡 Riesgo Moderado · Preparatoria Valparaíso (Mar)`** (o cambiar manualmente en vivo el `Tribunal` a **`J.F. Limache`**, o cambiar `Audiencia` a **`INMEDIATA` / `PROTECCIÓN`** y `Mes` a **`6 - Junio`** / presionar **`🟢 Vía Rápida`**).
     - Mejor aún: haz **1 clic en `🟡 Riesgo Moderado`** (`Valparaíso · Preparatoria`, baja a **`22,3%`** en **🟡 Zona Amarilla**) y luego **cambia manualmente un selector en vivo** (por ejemplo, cambia `Tribunal` a `J.F. Viña del Mar` o cambia a `INMEDIATA` en `MEDIDAS DE PROTECCION` $\rightarrow$ cae bajo `1%` en **🟢 Zona Verde**).
   - **Significado práctico para el abogado:** *"Así, en 2 segundos el estudio decide: en **Zona Roja**, descarta tarifa plana, cobra por hitos procesales y solicita alimentos provisorios desde el día uno; en **Zona Verde**, tramita con tarifa estándar."*

---

### Bloque 3 · Condiciones, Limitaciones y Cierre (`0:45`, min 6:00 – 6:45)
**Qué mostrar en pantalla:** Recuadro naranja **`⚠️ Condiciones y Limitaciones de Uso Relevantes`** + enlace al **Repositorio GitHub**.

- **3 Limitaciones Honestas y Escalabilidad Probada:**
  1. *"Primero, **calibración territorial específica**: nuestro MVP de referencia cubre los **15 juzgados de Familia de la C.A. de Valparaíso** —y ya probamos la escalabilidad replicando el pipeline completo en la **Región Metropolitana** (`530.580` audiencias, selector superior en vivo), confirmando que cada jurisdicción requiere su propio entrenamiento y calibración."*
  2. *"Segundo, **sesgo de supervivencia y factores exógenos latentes**: la API PJUD registra audiencias realizadas y no captura eventos externos posteriores al agendamiento, como demoras de peritajes **SML/DAM** o dificultades de notificación personal por receptor."*
  3. *"Tercero, **apoyo decisional**: cuantifica riesgo estadístico para planificación y tarifas, no causalidad directa ni criterio jurídico sustantivo."*
- **Cierre Conectado al Repositorio:**
  - *"Todo el desarrollo completo —notebooks de ETL y EDA, pipeline reproducible sin fuga de futuro, batería de **14 pruebas automatizadas en verde** y el código de esta app— queda respaldado en nuestro **repositorio GitHub** enlazado en pantalla. Muchas gracias, quedamos atentos a sus preguntas."*

---

## 3. Banco de Preguntas y Respuestas (Defensa Oral — 3 Minutos)

1. **¿Por qué su modelo usa 37 variables si en el avance anterior eran 8? ¿No hay fuga de información (`data leakage`)?**
   - **Respuesta:** Todas las 29 variables adicionales se construyen **estrictamente en el pasado `< T = FECHA_PROGRAMACION`**: antigüedad de la causa (`FECHA_PROGRAMACION - FECHA_INGRESO`), audiencias previas de la misma causa celebradas *antes* de $T$, y tasas/plazos móviles de audiencias ya realizadas antes de $T$ (`[T-60d, T-1d]`) desagregadas por `Tribunal × Audiencia × Procedimiento`. Las **16 columnas futuras** (incluyendo `FECHA_AUDIENCIA` y `PLAZO_AGENDAMIENTO` de la propia fila) están excluidas y certificadas mediante `test_future_perturbation_invariance` (si se corrompe todo el futuro $\ge T_0$, los atributos pasados no cambian en un solo bit).

2. **¿Por qué comparan contra `Logística 1-Var (TRIBUNAL_CORTO)` y qué aporta realmente el modelo complejo?**
   - **Respuesta:** Porque el tribunal es el predictor estructural más fuerte por sí solo (`ROC-AUC = 0,7175`), pero es ciego a qué audiencia se pide y en qué momento del año. Dentro de un mismo juzgado, una `INMEDIATA` de `VIF` tarda ~`0–5` días y un `JUICIO CONTENCIOSO` puede tardar `>70` días. Nuestro modelo captura esa interacción con la congestión reciente, duplicando casi el `PR-AUC` (`0,3356 → 0,6321`) y subiendo el Recall de `25,4%` a `66,3%`.

3. **En 2025 la congestión bajó de `18,4%` a `12,4%`. ¿Por qué no cayó el rendimiento del modelo?**
   - **Respuesta:** Precisamente por tres decisiones: (i) entrenar solo en el régimen post-pandemia (`2021–2023`, excluyendo el régimen pre-2020 de `~2%` de demora), (ii) alimentar el modelo con ventanas móviles de audiencias realizadas en los últimos 30/60 días `< T` (que detectan la descompresión gradual de la agenda), y (iii) aplicar calibración **Saerens *Prior-Shift*** en espacio logit, logrando en `2025` un `ROC-AUC = 0,9094` y un `ECE = 0,0149`.

4. **¿Por qué elegir umbral $\tau^* = 0,35$ en lugar de `0,50`?**
   - **Respuesta:** Por asimetría de costos en la práctica legal: omitir una demora severa (Falso Negativo: pactar tarifa plana baja y dejar al cliente meses sin alimentos provisorios) cuesta más del doble que tomar una precaución preventiva (Falso Positivo). Optimizando `F1` y costos sobre el conjunto OOF de `2023` (antes de ver Test `2024–2025`), fijamos $\tau^* = 0,35$, lo que sube el Recall de `48,5%` (`@0,50`) a `66,3%` (`@0,35`).

5. **En el caso del Simulador para un abogado externo, ¿de dónde salen las variables de "estado de cola del tribunal"?**
   - **Respuesta:** En operación real, el abogado solo ingresa los 7 datos visibles de su solicitud (Tribunal, Audiencia, Procedimiento, Materia, Modalidad, N° Orden, Antigüedad y Mes). La plataforma inyecta automáticamente en *background* el estado actualizado de congestión reciente de ese tribunal (`latest_tribunal_state` / `latest_cell3_state` desde `avance3_portable_simulator.json`), manteniendo la interfaz simple y 100% libre de pickle.

6. **¿Por qué existe un `33,7%` de casos positivos que el modelo no marca como Zona Roja?**
   - **Respuesta:** Auditar los Falsos Negativos reales (como `RIT 1264-P-449-2024` en `J.F. Los Andes`: Protección con espera real de `82` días pese a cola media de `11` días) mostró que provienen de **choques exógenos posteriores a la programación** que no existen en la base del PJUD: demora de informes externos (SML, DAM), imposibilidad de notificar personalmente por receptor judicial o suspensiones de común acuerdo.

7. **¿Por qué incluyen un Dummy Basal Mayoritario (`Todo=0`) y un Dummy Invertido (`Todo=1`)?**
   - **Respuesta:** Porque en clases desbalanceadas (`15,6%` positivas en Valparaíso), el Dummy mayoritario (`Todo=0`) aparenta un `84,4%` de Accuracy con **`F1 = 0`** y **`Recall = 0%`** (nunca detecta congestión). Al invertirlo hacia la clase minoritaria (`Todo=1`), el Dummy pasa a **`F1 = 0,2697`** (`Recall = 100%`, `Acc = 15,6%`), entregando un piso real de comparación; en **RM** (`40,9%` positivas), el Dummy invertido alcanza incluso **`F1 = 0,5804`**, superando a la Logística de 1 variable (`0,5754`), mientras nuestro modelo final los supera a ambos (`F1 = 0,6105` en Valparaíso y `0,6782` en RM).

8. **¿El proyecto escala fuera de Valparaíso (por ejemplo a Santiago / Región Metropolitana)?**
   - **Respuesta:** Sí, ya quedó implementado e integrado en el selector superior de la app (`src/rm_pipeline.py`). Ingestamos `2020–2025` completo para las Cortes de Santiago (`90`) y San Miguel (`91`) con **`530.580` audiencias** (`100%` de rescate 2023), logrando en `Test 2024–2025` ($n=174.865$) **`ROC-AUC = 0,7995`**, **`PR-AUC = 0,7176`** y revelando brechas críticas intrarregionales (`1° J.F. Santiago 8,3%` vs `J.F. San Bernardo 64,5%` de congestión severa).
