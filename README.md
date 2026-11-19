# Paper Trading · BTC/USDT · v0.01

Interfaz web de la práctica **Deep Learning para Finanzas**. Autora: Alejandra Bustos Sánchez.

La versión v0.01 muestra una cuenta Paper con capital virtual de 50,000 USDT y una serie sintética de cierres diarios de BTC/USDT. Permite seleccionar periodos de 7, 30 o 90 días, consultar cierres individuales y avanzar por las 12 velas de demostración con controles de inicio, pausa, reanudación, detención y reinicio. Los espacios para pronóstico, acción propuesta, riesgo e historial están preparados para una versión posterior.

## Tecnologías

| Capa | Estado en v0.01 |
| --- | --- |
| Interfaz | React, TypeScript, Vite, CSS, SVG y Lucide. |
| Datos de la demo | Serie sintética incluida en TypeScript. Se ejecuta en el navegador. |
| Backend | Pendiente. |
| LLM local | Pendiente. Ollama está previsto en el protocolo para la fase de integración. |

## Ejecutar en tu computadora

Requiere [Node.js](https://nodejs.org/) 22.12 o posterior. Abre la carpeta del proyecto en una terminal.

```bash
npm ci
npm run dev
```

Abre la dirección que imprime Vite, normalmente `http://localhost:5173`. Usa **Iniciar demo** para recorrer la muestra. En la gráfica puedes mover el puntero o usar las flechas del teclado.

Para generar la versión estática y revisar el resultado:

```bash
npm run build
npm run preview
```

## Alcance

El dinero y los precios son de muestra. Esta interfaz no se conecta a un exchange ni ejecuta órdenes. El inicio de sesión de la demo significa empezar a recorrer la serie, no autenticarse en un servicio.

## Publicar en GitHub

Crea un repositorio **Public** y sube el contenido de esta carpeta, incluido `package-lock.json`. La etiqueta de Git para esta entrega es `v0.01`. Las carpetas `node_modules` y `dist` se generan localmente y están en `.gitignore`.
