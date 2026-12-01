# Control final de entrega · Alejandra Bustos Sánchez

## Qué está incluido ahora
- Informe académico inicial de ocho páginas, organizado por capítulos 7, 8, 9, 10 y 11 e integración del agente.
- Notebook de Google Colab autocontenido para descarga, depuración, entrenamiento real de MLP/LSTM en T4, validación, TE y pronóstico futuro.
- Módulos de Python, tests y scripts para reporte PDF actualizado con resultados observados.
- React/TypeScript, FastAPI, Ollama, simulación Paper con capital inicial 50,000 y persistencia SQLite.
- 14 tests locales que pasan sobre datos de prueba explícitamente sintéticos.

## Qué NO es una evidencia ya acreditada
1. **No existe una sesión Colab T4 ejecutada en este entorno:** `evidencia_nvidia_smi.txt`, checkpoints entrenados y curvas con datos reales se crean exclusivamente en Colab.
2. **No se han descargado 1,500 velas reales desde esta sesión:** se requiere internet hacia el endpoint MEXC; si no está disponible, el notebook se detiene.
3. **No hay prueba de rentabilidad +20%, ni de superioridad de redes:** son resultados contingentes, no deben fabricarse.
4. **No hay 20 ciclos reales de Ollama local y MEXC:** el replay implementado produce el archivo correspondiente únicamente después de conectarse a Ollama y contar con datos reales.
5. **No se ha creado un enlace Colab compartible:** se debe guardar la copia ejecutada en Drive y cambiar permisos a lectores.

## Pasos pendientes ineludibles para obtener una entrega evaluable
1. Abrir `Practica_DL_Finanzas_Alejandra_Bustos.ipynb` en Google Colab y seleccionar GPU T4.
2. Ejecutar todas las celdas, guardar notebook con salidas y descargar `Resultados_Colab_Alejandra_Bustos.zip`.
3. Sustituir la carpeta `artifacts/` vacía del paquete por los archivos del ZIP de Colab. El informe actualizado viene en `docs/` dentro de ese ZIP.
4. En el ordenador del equipo: instalar Ollama local y `qwen2.5:3b`, configurar dos secretos fuertes en `.env`, ejecutar FastAPI, React y `python -m agent.replay` para 20 velas históricas verificables.
5. Conservar capturas de la interfaz, Ollama local, rechazo de claves, pruebas de los nueve escenarios y exportación SQLite, además de `replay_comparacion.csv`.
6. Compartir en Drive el `.ipynb` **con salidas guardadas** y comprobar permisos de lectura antes de enviar.

## Rúbricas de referencia
**Práctica (100 pts):** datos (10), TR/VA/TE (15), modelos (12), T4 (10), validación (12), métricas (12), errores (15), agente/simulación (9), reproducibilidad (5).

**Agente final (100 pts):** integración/modelo (15), autenticación y secretos (10), MEXC/Paper (15), ciclo (15), riesgo/control (10), errores/persistencia (15), evaluación (10), entrega reproducible (10).

> El documento original asigna 0/10 a T4 si no existe entrenamiento demostrable y advierte que un agente no se declara terminado con componentes sin evidenciar. Esta carpeta no debe entregarse afirmando esas pruebas todavía.
