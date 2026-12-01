# Trading Bot · Entrega final
Alejandra Bustos Sánchez | Universidad Iberoamericana León

Aplicación académica BTC/USDT, exclusivamente paper trading. React + FastAPI + PyTorch + Ollama + SQLite. MEXC se consulta solo para precios y reglas públicas.

## Arranque local (Windows PowerShell)
1. Descomprimir el ZIP. Abrir una terminal en la carpeta raíz.
2. `python -m pip install -r requirements.txt`
3. `Copy-Item .env.example .env` y editar `.env` con dos secretos propios, distintos y aleatorios. No compartirlos. Usar una base SQLite nueva para esta versión.
4. Instalar Ollama desde https://ollama.com y ejecutar `ollama pull qwen2.5:3b`; mantener Ollama abierto.
5. `python -m uvicorn agent.backend.app:app --host 127.0.0.1 --port 8000`
6. En otra terminal: `cd agent/frontend`, `npm install`, `npm run dev`. Abrir http://localhost:5173 y entrar con la clave privada.
7. Pulsar Iniciar y Procesar vela. Revisar decisión y bitácora. Si una dependencia falla, se pausa. No hay conexión de órdenes reales.

## Evidencia reproducible
Desde la raíz: `python final_backtest.py` y `python -m pytest -q`. Los datos, predicciones congeladas y pesos vienen de los avances. Los resultados finales están en `artifacts/final_metrics.json`, `final_backtest.csv` y `final_tests.txt`. Los informes previos son históricos, no describen las reglas finales.

## Reglas finales
Capital 100,000 USDT, comisión 0.1% y deslizamiento 0.05% por lado. Long únicamente: no deuda, apalancamiento ni venta en corto. Señal al cierre t, ejecución simulada a apertura t+1. Entrada cuando pronóstico >0.1%; salida cuando pronóstico <=0.1%, apertura <= stop (2% bajo entrada) o >= take (4% sobre entrada). Salidas antes de nuevas entradas; no reentrada en el mismo ciclo. Tamaño máximo 25% del patrimonio, riesgo objetivo 1% incluyendo costos al stop, limitado al efectivo disponible. Un salto de precio puede superar el riesgo objetivo; los niveles se revisan solo en aperturas, no son órdenes intradía. El límite diario de 3% bloquea entradas cuando se alcanza dentro del día observado; no garantiza pérdidas máximas. LLM propone y explica; el motor determinista valida o sustituye la acción y registra ambas. Las respuestas inválidas pausan el ciclo. No hay evidencia de ejecución Ollama/MEXC en vivo de esta versión; se necesita la prueba local indicada arriba. El backtest usa la política determinista sin invocar Ollama y no representa rentabilidad futura.

## Resultados fuera de muestra
428 velas, retorno neto marcado a mercado -4.33%, comprar y mantener -32.40% (valor de liquidación neto), efectivo 0%. Drawdown máximo 11.78%; 96 operaciones cerradas, 41.67% ganadoras; comisiones 4,619.31 USDT. Queda posición abierta al final; no se presenta como liquidada. RMSE 0.022736 frente a referencia cero 0.022534: no supera la referencia predictiva ni al efectivo. No se ajustaron parámetros buscando mejorar el test. Los límites son decisiones de diseño prudenciales, no óptimos comprobados. El objetivo del 100/100 no puede garantizarse con estos resultados.
