# Especificación técnica — Agente BTC/USDT paper

**Autora:** Alejandra Bustos Sánchez.

## Contrato de ciclo
Entrada: símbolo BTCUSDT, velas MEXC 1d ordenadas por apertura UTC, solo velas cerradas para el pronóstico; apertura del siguiente día utilizada solo después de conocerse, para ejecución Paper. Features: 20 retornos simples, distancia a SMA20 y volatilidad muestral de 20 retornos cuando el modelo validado lo requiere. Modelo y escaladores cargados desde `artifacts` con contrato JSON.

Propuesta JSON local Ollama: `{"action":"BUY|HOLD|SELL","symbol":"BTCUSDT","candle_date":"AAAA-MM-DD","reason":"..."}`. Rechazo de JSON no válido, otra fecha, otro símbolo o acción prohibida. Solo el backend guarda los secretos y administra claves.

Estado: efectivo, BTC, patrimonio, último día registrado, riesgo, pronóstico. El backend no ejecuta compras reales: no utiliza credenciales de trading ni implementa endpoints privados de órdenes. SQLite hace la transacción idempotente por fecha.

## Reglas configuradas y auditoría
- Capital inicial Paper: 50,000 USDT; fee supuesto 0%; exposición máxima 90%; pérdida diaria máxima 3%; antigüedad máxima del dato 36 horas; deslizamiento supuesto 0.05%; sin ventas en corto ni apalancamiento.
- Consultar reglas del símbolo a MEXC `exchangeInfo` para tamaño mínimo y precisión. No inventar tamaño de lote definitivo.
- Polling programado cada minuto para detectar la apertura de **una nueva vela diaria**; esto no genera una observación nueva cada minuto.
- STOP: bloquea futuras órdenes; conserva posición existente; no vende implícitamente.
- Al fallar fuentes/dependencias o ser inválida una propuesta: PAUSE y bitácora, evitando orden.

## Nueve escenarios que se deben presentar
1. MEXC sin respuesta o rate limit.
2. Dato atrasado/candela sin cerrar.
3. Ollama no disponible.
4. JSON de Ollama inválido.
5. Clave privada incorrecta.
6. Saldo insuficiente o importe mínimo no satisfecho.
7. Evento de vela repetido.
8. Reinicio de backend y recuperación del estado de SQLite.
9. STOP antes de una decisión y rechazo posterior.

Para demostrar cada escenario, conservar petición, respuesta, evento registrado, persistencia y ausencia de operación indebida. Las pruebas de unidad del paquete muestran comportamiento lógico, no sustituyen evidencia audiovisual o logs de infraestructura real.

## Comparación histórica justa
Script `python -m agent.replay` usa 20 decisiones del periodo TE ya generadas, precios MEXC originales, 50,000 USDT, fee de 0.0%, deslizamiento de 0.05% y misma exposición del 90% para: (a) señales del modelo sin LLM, (b) agente con respuesta real Ollama y (c) comprar/mantener. Reporta patrimonio final, retorno, drawdown, tasa de acierto por operaciones cerradas, operaciones, latencia del LLM y propuestas rechazadas. Se separa de datos vivos y se etiqueta REPLAY.

## Riesgos y límites
El riesgo operativo no se delega al LLM. No se asegura rentabilidad. Un backtest es retrospectivo y no valida trading real. Una predicción de retorno cierre-cierre no implica que toda esa variación pueda capturarse operando a la apertura siguiente. El agente final se entrega solo tras validar modelos, hardware y controles.
