# Trading Bot · Entrega final
Alejandra Bustos Sánchez | Universidad Iberoamericana León

Aplicación académica BTC/USDT, exclusivamente paper trading. React + FastAPI + PyTorch + Ollama + SQLite. MEXC se consulta solo para precios y reglas públicas.

## Arranque local (Windows PowerShell)
1. Clonar este repositorio y abrir una terminal en la carpeta raíz.
2. `python -m pip install -r requirements.txt`
3. `Copy-Item .env.example .env` y editar `.env` con dos secretos propios, distintos y aleatorios. No compartirlos. Usar una base SQLite nueva para esta versión.
4. Instalar Ollama desde https://ollama.com y ejecutar `ollama pull qwen2.5:3b`; mantener Ollama abierto.
5. `python -m uvicorn agent.backend.app:app --host 127.0.0.1 --port 8000`
6. En otra terminal: `cd agent/frontend`, `npm install`, `npm run dev`. Abrir http://localhost:5173 y entrar con la clave privada.
7. Pulsar Iniciar y Procesar vela. Revisar decisión y bitácora. Si una dependencia falla, se pausa. No hay conexión de órdenes reales.

## Evidencia reproducible
Desde la raíz: `python final_backtest.py` y `python -m pytest -q`. Los datos, predicciones congeladas y pesos vienen de los avances. Los resultados finales están en `artifacts/final_metrics.json`, `final_backtest.csv` y `final_tests.txt`. Los informes previos son históricos, no describen las reglas finales.

## Reglas finales
Capital 100,000 USDT, comisión 0.1% y deslizamiento 0.05% por lado. Long únicamente: no deuda, apalancamiento ni venta en corto. Señal al cierre t, ejecución simulada a apertura t+1. Entrada cuando pronóstico >0.1%; salida cuando pronóstico <=0.1%, apertura <= stop (2% bajo entrada) o >= take (4% sobre entrada). Salidas antes de nuevas entradas; no reentrada en el mismo ciclo. Tamaño máximo 25% del patrimonio, riesgo objetivo 1% incluyendo costos al stop, limitado al efectivo disponible. Un salto de precio puede superar el riesgo objetivo; los niveles se revisan solo en aperturas, no son órdenes intradía. El límite diario de 3% bloquea entradas cuando se alcanza dentro del día observado; no garantiza pérdidas máximas. LLM propone y explica; el motor determinista valida o sustituye la acción y registra ambas. Las respuestas inválidas pausan el ciclo. La demostración local registró una compra para la vela del 30 de noviembre y mantenimiento de posición para la del 2 de diciembre de 2026. El backtest usa la política determinista sin invocar Ollama y no representa rentabilidad futura.

## Resultados fuera de muestra
428 velas, retorno neto marcado a mercado -4.33%, comprar y mantener -32.40% (valor de liquidación neto), efectivo 0%. Drawdown máximo 11.78%; 96 operaciones cerradas, 41.67% ganadoras; comisiones 4,619.31 USDT. Queda posición abierta al final; no se presenta como liquidada. RMSE 0.022736 frente a referencia cero 0.022534: no supera la referencia predictiva ni al efectivo. No se ajustaron parámetros buscando mejorar el test. Los límites son decisiones de diseño prudenciales, no óptimos comprobados. El objetivo del 100/100 no puede garantizarse con estos resultados.

## Arquitectura y funcionamiento

```mermaid
flowchart LR
 M[MEXC: datos públicos] --> P[MLP: 20 retornos diarios]
 P --> L[Qwen / Ollama: propuesta]
 L --> R[Motor determinista de riesgo]
 R --> S[SQLite: decisiones y cartera]
 S --> A[FastAPI]
 A --> U[React: dashboard]
```

La MLP tiene 32 neuronas ocultas y semilla 11. El rendimiento simple es P(t)/P(t-1)-1. El LLM no tiene autoridad para enviar órdenes ni cambiar los límites. El dashboard explica el flujo, las reglas, las métricas y el historial.

## Evidencia de ejecución local

| Vela | Pronóstico | Propuesta | Acción final | Patrimonio USDT |
|---|---:|---|---|---:|
| 2026-11-30 | +0.115% | BUY | BUY | 99,962.51 |
| 2026-12-02 | +0.192% | BUY | KEEP_POSITION | 99,680.49 |

En la segunda observación, el motor validó HOLD aunque Qwen propuso comprar. La cartera conservó 0.419203 BTC y 74,975.03 USDT de efectivo. La latencia de Ollama fue 62.84 segundos. La bitácora conserva un error anterior de timeout de 45 segundos y la pausa correspondiente; el backend actual permite 180 segundos.

## Evaluación y limitaciones

![Curvas de validación de los avances](artifacts/curvas_validacion.png)

La figura corresponde a los avances del entrenamiento, no al backtest final. Consultar [métricas finales](artifacts/final_metrics.json), [contrato del modelo](artifacts/contrato_modelo.json) y [registro de pruebas](artifacts/final_tests.txt). Este último registra 16 pruebas aprobadas en una ejecución previa. No se han verificado en vivo todos los escenarios de salida ni la última corrección visual.

## Informe y capturas

El informe académico documenta arquitectura, modelo, riesgo, ejecución local y resultados. Las capturas de la demostración se incorporan al PDF de entrega.
