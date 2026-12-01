# Práctica de Deep Learning para Finanzas + agente IA (modo Paper)
**Estudiante:** Alejandra Bustos Sánchez  
**Docente:** Rubén Miguel Rodríguez Rangel  
**Universidad:** Universidad Iberoamericana León  
**Activo:** BTC/USDT; MEXC Spot, velas diarias, UTC  
**Estado de la entrega:** CÓDIGO IMPLEMENTADO / entrenamiento T4 y pruebas Ollama-MEXC pendientes de ejecución en los entornos requeridos.

> **IMPORTANTE.** No contiene métricas de mercado falsificadas, GPU T4 fabricada, resultados de trading prometidos ni demostraciones simuladas presentadas como reales. Los resultados CSV faltantes se generan automáticamente **solo cuando se complete la ejecución auténtica**. El archivo de informe inicial es metodológico; al finalizar Colab se sustituye con el informe de resultados real.

## I. Práctica (capítulos 7–11)

### Ruta de ejecución más sencilla
1. Descargar este ZIP y abrir `Practica_DL_Finanzas_Alejandra_Bustos.ipynb` en [Google Colab](https://colab.research.google.com/).
2. **Entorno de ejecución → Cambiar tipo → GPU T4**. Verificar que se asignó **T4**, no L4/A100/CPU. Se detiene si no hay T4 real.
3. Ejecutar **todas las celdas en orden**. El notebook reconstruye sus propios módulos, instala paquetes, descarga **BTC/USDT real** desde la API pública de MEXC, comprueba al menos 1,500 observaciones y entrena MLP/LSTM sobre la T4.
4. Al terminar, guardar la salida de `nvidia-smi` y descargar el ZIP de `artifacts` generado por la última celda. Conservar el notebook **ejecutado**, sus gráficas y el enlace compartido con permisos de lectura.
5. Si MEXC no proporciona 1,500 velas válidas en ese rango o una consulta falla, **se interrumpe** (no se inventan velas ni se reemplaza la fuente de manera silenciosa). Consultar la bitácora y conseguir un histórico verificable del mismo par/exchange (o adaptar el activo y documentarlo).

### Ejecución local alternativa (solo pruebas y CPU)
```bash
python -m pip install -r requirements.txt
python -m pytest -q tests
# La siguiente orden requiere Colab con T4: aborta correctamente sin T4
python -m src.entrenar
```

### Contenidos que el pipeline produce tras ejecutar T4
- `datos_originales.csv`, `datos_procesados.csv`, `ficha_fuente.json`, `auditoria.csv`.
- `particiones.csv`, `alineacion_muestra.json`, `pruebas_errores.csv`.
- `experimentos.csv`, `curvas_*.csv`, `curvas_validacion.png`, `ventanas_expansivas.csv`, `repeticiones_semillas.csv`.
- `comparacion_indicadores_VA.csv`, `umbrales_VA.csv`, `configuracion_congelada.json`.
- `predicciones_TE.csv`, `prediccion_futura.csv`, `simulacion.csv`, `patrimonios_comparados.csv`, `resumen_trading_TE.json`.
- Modelo ganador: `modelo_final.pt`+`escaladores.joblib`, o `modelo_lineal.joblib`, o `modelo_cero.txt` + `contrato_modelo.json`.
- Evidencia `evidencia_nvidia_smi.txt`, `evidencia_gpu.json`, `ejecucion_completa.json`.

### Decisiones metodológicas
- Predicción desde cierre de día *t* del rendimiento simple próximo cierre: `close(t+1)/close(t)-1`.
- 20 rezagos, dos indicadores `close/SMA20−1` y desviación muestral 20 de rendimientos diarios no anualizados.
- Partición cronológica por etiqueta: **70% entrenamiento, 15% validación, 15% prueba**. Ajuste de escalas **solo con TR**. TE se usa **una vez** tras congelar modelo/umbral/regla.
- Baselines: cero y regresión lineal. MLP y LSTM: 3 tamaños (16, 32, 64), EarlyStopping y restauración de pesos, mejor configuración repetida con 3 semillas.
- Ventanas expansivas: 3, **dentro de TR** con reajuste solo sobre historia previa. Modelo con y sin indicadores comparado sobre mismos ejemplos VA.
- Umbrales positivos predefinidos: 0.0005, 0.001, 0.002, 0.0035 y 0.005. Comparar señales con/sin filtro SMA20. Seleccionar por rendimiento neto VA (empate: menor drawdown).
- Backtest: capital 100,000 USDT; fee académico 0.1% compra/venta; emisión cierre *t*, ejecución apertura *t+1*, contabilización al cierre; sin short/lev.
- Reportar **rentabilidad obtenida**. **No garantizar +20%** ni superioridad de DL: métricas reales podrían refutar la hipótesis.

## II. Proyecto final del agente de IA (secciones 14–16)
### Requisitos
- Python 3.11+, Node.js 20+, Ollama **instalado localmente** y modelo disponible; internet para MEXC Spot lectura.
- Resultados del notebook colocados en la carpeta `artifacts/` de este proyecto. **Modelo obligatorio**, de la misma fuente/variable que las velas de entrada.

### Instalación
```bash
python -m pip install -r requirements.txt
# En una terminal local (instalar Ollama previamente):
ollama pull qwen2.5:3b
ollama serve
# Copiar .env.example a .env y reemplazar ambas claves con valores aleatorios fuertes.
# No subir nunca .env al repositorio, solo .env.example.
python -m uvicorn agent.backend.app:app --host 127.0.0.1 --port 8000
```
En otra terminal:
```bash
cd agent/frontend
npm install
npm run dev
```
Abrir `http://127.0.0.1:5173`. Se exige autenticación en el backend antes de iniciar, pausar, detener o consultar decisiones. El frontend nunca contiene las claves prefijadas en código o variables `VITE_`.

### Flujo implementado
MEXC solo lectura → velas cerradas (UTC) → features del modelo → predicción → Ollama local devuelve JSON validado → límites de riesgo fijos → orden **simulada** a la apertura siguiente → persistencia SQLite → frontend. Polling cada 60 segundos, con procesamiento idempotente de una sola decisión por vela diaria. Si falla dato/Ollama/modelo, **PAUSA**.

Configuración académica del agente: capital 50,000 USDT, coste 0.0% para el ejercicio, deslizamiento modelado 0.05%, exposición máxima 90%, pérdida diaria máxima 3%, dato ≤ 36 horas, parámetros de respaldo 0.000001 BTC y 5 USDT para pruebas aisladas. En ejecución **se consultan** el paso de cantidad y el mínimo del símbolo a través de `MEXC /api/v3/exchangeInfo`; si la respuesta no permite verificarlos, el agente se pausa sin operar. Los valores locales de respaldo no son reglas bursátiles garantizadas.

> No existe función de firma ni envío de órdenes reales. MEXC informa que su API no tiene sandbox. No se distribuyen credenciales reales. `STOP` bloquea entradas, **no** implica liquidar lo que ya exista en Paper.

### 20 ciclos y comparación con/sin LLM
Después de completar Colab y arrancar **Ollama local de verdad**:
```bash
python -m agent.replay
```
Genera `artifacts/replay_20_decisiones_REALES.csv` y `replay_comparacion.csv` con 20 velas del periodo **TE histórico**, etiquetadas **REPLAY**; compara modelo sin LLM, agente con LLM y comprar/mantener en mismo periodo, capital, exposición, deslizamiento y fee. No presenta esos ciclos como velas actuales ni como prueba de ejecución diaria real. El comando **falla y detiene** si Ollama o los artefactos reales no están disponibles.

### Nueve errores, tests y restricciones
```bash
python -m pytest -q tests
```
Pruebas automatizadas: API fuera, dato atrasado, Ollama detenido, JSON inválido, clave mala, saldo insuficiente, evento duplicado, recuperación SQLite tras reinicio, STOP. Además, chequeos de fugas y cuatro fallos controlados del dataset. Las pruebas utilizan **valores sintéticos explícitamente identificados**; no sustituyen la demostración con infraestructura real.

### Seguridad y limitaciones
- API privada por cookie `HttpOnly` con HMAC y/o `X-API-Key` en CLI; variables secretas solo backend.
- No publicar `.env`, `paper.sqlite` ni logs con tokens. Utilizar HTTPS/reverse proxy si no es solo localhost.
- Probar manualmente exactitud del tamaño mínimo y precisión del símbolo desde `exchangeInfo` actualizado.
- Un LLM no recibe credenciales y no puede modificar límites; propuestas inválidas se rechazan.
- Este motor es académico. **No es asesoría financiera ni sistema para operar con dinero real.**

## III. Estado y entrega verificable
**Generado y probado en este paquete:** código de modelos, backtest, arquitectura agent/backend y frontend, casos de pruebas, informe metodológico, especificación, notebook autocontenido.  
**Pendiente de acreditar en los equipos correspondientes:** datos MEXC descargados y validados, entrenamiento y métricas reales de T4, notebook con salidas, dashboard ejecutado contra Ollama local, 20 ciclos replay reales, capturas, enlace Colab.

Al finalizar, volver a ejecutar:
```bash
python -m src.report_pdf
```
para reescribir `docs/Informe_DL_Finanzas_Alejandra_Bustos.pdf` usando las métricas obtenidas.

## Referencias
- Rodríguez Rangel, R. M. (2026). *Práctica de Deep Learning para Finanzas. Protocolo y guía del alumno* (PDF aportado para el curso).
- MEXC. (s. f.). *Spot v3 API. Market data endpoints*: https://www.mexc.io/api-docs/spot-v3/market-data-endpoints
- MEXC. (s. f.). *API y política de ausencia de sandbox*: https://www.mexc.com/es/mexc-api
- Google Research. (s. f.). *Colaboratory FAQ*: https://research.google.com/colaboratory/faq.html
