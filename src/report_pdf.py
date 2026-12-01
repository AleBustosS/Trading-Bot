"""Informe de máximo ocho páginas. Solo presenta cifras extraídas de artefactos auténticos.
Si no hay ejecución T4 el documento se identifica como MEMORIA METODOLÓGICA.
"""
from pathlib import Path
import json,html
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER,TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'artifacts';DEST=ROOT/'docs'/'Informe_DL_Finanzas_Alejandra_Bustos.pdf'
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
if Path(font).exists():
    pdfmetrics.registerFont(TTFont('DJ',font));FONT='DJ'
else:FONT='Helvetica'
C=colors.HexColor('#0D2E48');A=colors.HexColor('#007D9C');G=colors.HexColor('#4B6072')
styles={
    'title':ParagraphStyle('title',fontName=FONT,fontSize=26,leading=32,textColor=C,spaceAfter=22),
    'h1':ParagraphStyle('h1',fontName=FONT,fontSize=15,leading=21,textColor=C,spaceBefore=7,spaceAfter=13),
    'h2':ParagraphStyle('h2',fontName=FONT,fontSize=10.8,leading=15,textColor=A,spaceBefore=9,spaceAfter=6),
    'body':ParagraphStyle('body',fontName=FONT,fontSize=9.2,leading=15,textColor=C,spaceAfter=8),
    'small':ParagraphStyle('small',fontName=FONT,fontSize=8,leading=12,textColor=G,spaceAfter=5),
    'tag':ParagraphStyle('tag',fontName=FONT,fontSize=9,leading=15,textColor=A,spaceAfter=12),
}

def P(text,style='body'):return Paragraph(text,styles[style])
def add(story,*paragraphs):story.extend(P(s) for s in paragraphs)
def T(headers,rows,widths=None):
    data=[[P(html.escape(str(x)),'small') for x in headers]]
    for row in rows:data.append([P(html.escape(str(x)),'small') for x in row])
    tbl=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    tbl.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E7F3F8')),
        ('BOX',(0,0),(-1,-1),.5,colors.HexColor('#CBD8E4')),
        ('INNERGRID',(0,0),(-1,-1),.25,colors.HexColor('#D6E1E9')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
    return tbl

def page(canvas,doc):
    canvas.saveState();w,h=A4
    canvas.setStrokeColor(colors.HexColor('#C8D7E0'));canvas.line(1.6*cm,1.50*cm,w-1.6*cm,1.5*cm)
    canvas.setFont(FONT,8);canvas.setFillColor(G)
    canvas.drawString(1.6*cm,1.13*cm,'Bustos Sánchez   |   DL para Finanzas y agente IA')
    canvas.drawRightString(w-1.6*cm,1.13*cm,f'Pág. {doc.page}')
    canvas.restoreState()

def section(story,title):story.append(P(title,'h1'))

def main():
    DEST.parent.mkdir(parents=True,exist_ok=True)
    complete=(OUT/'ejecucion_completa.json').exists()
    results=json.loads((OUT/'ejecucion_completa.json').read_text(encoding='utf-8')) if complete else {}
    cfg=json.loads((OUT/'configuracion_congelada.json').read_text(encoding='utf-8')) if complete else {}
    story=[]
    story.append(Spacer(1,1.5*cm))
    story.append(P('DEEP LEARNING<br/>PARA FINANZAS','title'))
    story.append(P('De la predicción de rendimientos a un agente de trading en papel','tag'))
    story.append(Spacer(1,.4*cm))
    story.append(P('<b>Estudiante:</b> Alejandra Bustos Sánchez'))
    story.append(P('<b>Profesor:</b> Rubén Miguel Rodríguez Rangel'))
    story.append(P('<b>Institución:</b> Universidad Iberoamericana León'))
    story.append(P('<b>Fecha de elaboración:</b> 10 de noviembre de 2026'))
    story.append(P('<b>Activo:</b> BTC/USDT, MEXC Spot, datos diarios UTC'))
    story.append(Spacer(1,.8*cm))
    state='INFORME CON MÉTRICAS REALES GENERADAS POR EL NOTEBOOK' if complete else 'MEMORIA METODOLÓGICA — SIN ENTRENAMIENTO T4 VERIFICADO'
    story.append(P(f'<b>Estado:</b> {html.escape(state)}','tag'))
    story.append(P('Pregunta: ¿los modelos profundos reducen MAE/RMSE frente a pronosticar cero y frente a regresión lineal, y generan señales útiles después del costo académico del 0.10% por operación?'))
    story.append(P('Hipótesis técnica: la distancia del cierre a su SMA20 y la volatilidad muestral de 20 rendimientos podrían aportar información incremental. Esta hipótesis se evalúa en validación, no se da por verdadera por inspección visual.'))
    story.append(P('Los capítulos 7 a 11 forman la <b>práctica</b> (100 puntos). Las secciones 14 a 16 del protocolo corresponden a un <b>proyecto final independiente</b> (otros 100 puntos). El agente completo añade Ollama local, backend autenticado, frontend React y controles Paper.'))
    story.append(P('No se fabrican datos financieros, métricas, ganancias, capturas de Colab o inferencias de Ollama. Las cifras reales aparecen automáticamente solo después de una ejecución completa en el entorno requerido.','small'))
    story.append(PageBreak())

    section(story,'Capítulo 7 · Preparación, auditoría y referencias')
    story.append(P('<b>Qué se hizo.</b> Se implementó consulta de velas diarias BTC/USDT mediante el endpoint público MEXC /api/v3/klines. Se registra fuente, hora de descarga UTC, moneda base BTC/cotizada USDT, calendario 24/7 y la ausencia de ajustes por dividendos. Solo velas cerradas. El archivo original se preserva sin imputar volumen o inventar días.'))
    story.append(P('<b>Auditoría.</b> Se verifica índice único y ordenado, ausencia de precios ≤ 0 o infinitos, coherencia OHLC, al menos 1,500 cierres válidos; se registran duplicados, fechas inválidas y filas excluidas. Los indicadores iniciales sin ventana completa permanecen indefinidos; no se rellenan hacia atrás.'))
    story.append(P('<b>Objetivo.</b> Rendimiento simple y[t] = close[t+1] / close[t] − 1. Entradas: r[t−19] ... r[t]. La fecha de emisión es t, y la fecha objetivo t+1: todos los regresores existen antes de observar la etiqueta.'))
    story.append(P('<b>Partición.</b> TR=primer 70%; VA=siguiente 15%; TE=15% final, siempre por fecha <i>del objetivo</i>. Las transformaciones se ajustan con TR y se reutilizan sin reajustar en VA/TE. Historial anterior puede formar ventanas posteriores; sus objetivos futuros nunca entran en TR.'))
    story.append(T(['Referencia','Definición','Evaluación'],[
        ['Pronóstico nulo','ŷ[t] = 0','MAE y RMSE de TR y VA'],
        ['Regresión lineal','20 rezagos estandarizados solo con TR','MAE y RMSE de TR y VA']],[4*cm,7.1*cm,5.7*cm]))
    story.append(Spacer(1,.4*cm))
    story.append(P('Evidencia generada: datos_originales.csv, datos_procesados.csv, auditoria.csv, particiones.csv, alineacion_muestra.json, series_precio_rend_vol.png. Los valores extremos de precio/retorno se exploran con las series sin eliminar picos económicamente válidos.','small'))
    if complete:
        part=pd.read_csv(OUT/'particiones.csv')
        story.append(T(['Partición','n','Primera etiqueta','Última etiqueta'],[[r.conjunto,r.n,str(r.inicio_objetivo)[:10],str(r.fin_objetivo)[:10]] for r in part.itertuples()],[2.4*cm,2*cm,6.2*cm,6.2*cm]))
    else:story.append(P('Fechas y tamaños observados: pendientes de la descarga real y de la ejecución reproducible en Colab T4.','small'))
    story.append(PageBreak())

    section(story,'Capítulo 8 · Redes profundas MLP y LSTM')
    story.append(P('<b>Justificación.</b> Un MLP aprende relaciones no lineales de 20 rezagos; una LSTM procesa explícitamente la secuencia como [ejemplos × 20 pasos × 1 variable]. En ambas redes la variable dependiente es el mismo retorno de un día; la red profunda no recibe datos adicionales de TE.'))
    story.append(T(['Red','Arquitectura parametrizada','Entrenamiento'],[
        ['MLP','20 → H → H/2 → 1; activaciones ReLU','Adam, lr=.001, lote=64, MSE'],
        ['LSTM','LSTM(entrada=1, ocultas=H) → Dense(1)','Adam, lr=.001, lote=64, MSE']],[2.5*cm,8.3*cm,6*cm]))
    story.append(P('Tres configuraciones por red: H=16, 32, 64; semilla inicial 11. Se selecciona configuración por menor RMSE en VA. Se repite la ganadora con semillas 11, 29 y 47, calculando RMSE promedio y desviación muestral. Épocas máximas: 35; EarlyStopping paciencia 6, con restauración del mejor estado según pérdida VA.'))
    story.append(P('La red trabaja sobre la etiqueta estandarizada con parámetros calculados solo en TR; MAE/RMSE se evalúan <b>en escala original</b>. Se registran versión de PyTorch, CUDA, tiempo, dispositivo, semillas, parámetros entrenables, pérdidas por época y checkpoints.'))
    story.append(P('<b>Control crítico T4:</b> se ejecuta nvidia-smi, se comprueba presencia de Tesla/NVIDIA T4 y se realiza una operación tensorial en cuda. Si la GPU no es T4, el entrenamiento se detiene. Seleccionar “GPU” en Colab no basta como evidencia.'))
    if complete:
        r=pd.read_csv(OUT/'repeticiones_semillas.csv')
        story.append(P('<b>Resultados de tres semillas:</b>'))
        story.append(T(['Red','Ocultas','RMSE VA media','Desv. muestral'],[[x.red,x.hidden,f'{x.rmse_VA_media:.6f}',f'{x.rmse_VA_desv:.6f}'] for x in r.itertuples()],[3*cm,3*cm,5*cm,5.8*cm]))
    else:story.append(P('Las tablas de entrenamiento y sus curvas se generan con cifras reales en artefactos; en esta memoria aún no se atribuye ninguna mejora a DL.','small'))
    story.append(P('Interpretación: una pérdida decreciente en TR no garantiza mejora en VA. Separación creciente entre ambas curvas sugiere sobreajuste; valores altos en ambas sugieren subajuste. Se selecciona con VA y no por la complejidad de la red.','small'))
    story.append(PageBreak())

    section(story,'Capítulo 9 · Validación temporal, selección y señales')
    story.append(P('Se implementaron <b>tres ventanas expansivas dentro de TR</b> para un baseline lineal. En cada corte se ajusta un nuevo escalador sobre el entrenamiento acumulado, y se evalúa el bloque contiguo futuro. Ningún bloque usa información de su propio futuro.'))
    story.append(P('El horizonte obligatorio es de una observación. La ampliación directa/recursiva hasta cinco días y la diferenciación fraccionaria no son exigidas para el puntaje completo. Esta última podría reducir no estacionariedad preservando memoria, pero requeriría selección y pruebas adicionales en VA.'))
    story.append(P('<b>Señales.</b> Se prueban exclusivamente cinco δ positivos predefinidos: 0.05%, 0.10%, 0.20%, 0.35%, 0.50%. Comprado si predicción > δ; efectivo en otro caso. Se contrasta la regla simple con el filtro close[t] > SMA20[t].'))
    story.append(P('El filtro modifica operaciones, no predicciones. El criterio para seleccionar umbral/filtro es mayor <b>rendimiento neto en VA</b>; en empate, drawdown menos profundo. El costo académico de 0.10% se cobra en cada entrada y salida. No confundir δ con costo ni con probabilidad de éxito.'))
    story.append(P('Antes de abrir TE se persiste la configuración elegida en configuracion_congelada.json. TE queda reservado y se utiliza una sola vez. Una modificación posterior a observar TE exigiría nueva prueba independiente.'))
    if complete:
        x=pd.read_csv(OUT/'ventanas_expansivas.csv');story.append(P('Ventanas expansivas verificadas:'))
        story.append(T(['Corte','TR n','VA interna n','MAE','RMSE'],[[q.fold,q.train_n,q.validation_n,f'{q.MAE:.5f}',f'{q.RMSE:.5f}'] for q in x.itertuples()],[2.4*cm,2.5*cm,3.2*cm,4*cm,4*cm]))
        story.append(P(f'<b>Regla congelada:</b> δ={cfg["delta"]*100:.3f}%, con filtro SMA20={cfg["use_sma_filter"]}.'))
    else:story.append(P('Los errores por ventana y la selección del umbral esperan ejecución real; no se confunde simulación sintética con validación financiera.','small'))
    story.append(P('Limitación: tres cortes internos muestran sensibilidad temporal parcial, pero no prueban estabilidad frente a nuevos regímenes de mercado.','small'))
    story.append(PageBreak())

    section(story,'Capítulo 10 · Entorno y transición del agente')
    story.append(P('El agente de refuerzo completo DQN/DDQN no es obligatorio en esta práctica. Se diseñó su entorno con estado, acciones, restricciones, recompensa y ejemplo de transición, como base del proyecto final.'))
    story.append(T(['Componente','Definición'],[
      ['Estado','20 rendimientos conocidos, pronóstico, vol20, efectivo y BTC mantenidos, cierre/sma20 ya observados'],
      ['Acciones','BUY (abrir), HOLD (mantener BTC o seguir en efectivo), SELL (cerrar posición)'],
      ['Restricciones','Sin cortos, apalancamiento ni compra superior al efectivo; costes y fecha de ejecución explícitos'],
      ['Recompensa','Δ patrimonio = efectivo + BTC×cierre del siguiente periodo − patrimonio anterior; después de costos'],
      ['Política','Mapeo estado → acción; una regla de umbral NO es una política RL aprendida']],[3.2*cm,13.6*cm]))
    story.append(P('<b>Transición calculada a mano; EJEMPLO DIDÁCTICO, no cotización MEXC.</b> Estado con 100,000 USDT y 0 BTC; señal BUY al cierre de t; apertura siguiente supuesta 100 USDT, cierre supuesto 102 USDT, costo 0.10% por compra.'))
    story.append(P('Cantidad = 100000 / [100 × (1+0.001)] = <b>999.000999 BTC</b>. Gasto activo ≈ 99,900.10; costo de compra ≈ 99.90; efectivo ≈ 0. Patrimonio al cierre = 999.000999 × 102 ≈ <b>101,898.10</b>. Recompensa = +1,898.10 USDT antes de una futura venta. Al vender se cobraría de nuevo el 0.10%.'))
    story.append(P('DQN aprende aproximaciones Q(s,a) y emplea exploración y memoria de reproducción para disminuir correlaciones; DDQN desacopla selección y evaluación de la acción con red principal y red objetivo para reducir sobreestimación. La experiencia se guarda tras ejecución y observación de recompensa, nunca con el precio futuro anticipado.'))
    story.append(P('Verificación de seguridad: no se permite obtener recompensa por operar a precios disponibles solo después de la decisión ni omitir comisión de salida. El simulador Paper del proyecto final persiste decisiones y rechaza velas duplicadas.','small'))
    story.append(PageBreak())

    section(story,'Capítulo 11 · Indicadores y ablation')
    story.append(P('Se añadieron dos indicadores construidos únicamente con historia disponible al cierre de t. No se hace backfill de sus valores iniciales, ni se seleccionan parámetros usando prueba.'))
    story.append(T(['Indicador','Fórmula','Primera observación válida'],[
      ['SMA20 / distancia','SMA20[t] = media(close[t−19:t]); dist=close[t]/SMA20[t]−1','20.º cierre válido'],
      ['Volatilidad 20','desviación estándar muestral (ddof=1) de r[t−19:t], sin anualizar','21.º cierre válido (20 retornos)']],[3*cm,9.2*cm,4.6*cm]))
    story.append(P('Ablación: versión A = modelo seleccionado con 20 rezagos; B = misma familia, parámetros y fechas de evaluación, incorporando distancia a SMA20 y vol20; se vuelven a ajustar pesos solo con TR y se comparan MAE/RMSE en VA.'))
    story.append(P('Estudio como filtro (independiente de la ablación): estrategia C = pronóstico > δ; D = misma predicción más close[t] > SMA20[t]. Se comparan retorno neto, drawdown y operaciones en VA. El filtro por sí solo no cambia MAE/RMSE.'))
    story.append(P('Se revisan redundancias (distancia a SMA20 y rezagos), correlación y predicciones casi constantes. Se documenta si los indicadores aportan información válida en VA, o solo dimensionalidad y riesgo de sobreajuste. COT queda excluido: es opcional y requiere fecha real de publicación.'))
    if complete:
        tab=pd.read_csv(OUT/'comparacion_indicadores_VA.csv')
        story.append(T(['Versión','MAE VA','RMSE VA'],[[r.version,f'{r.MAE:.6f}',f'{r.RMSE:.6f}'] for r in tab.itertuples()],[7*cm,4.9*cm,4.9*cm]))
        story.append(P('Interpretación: los resultados en VA gobiernan la selección. No se reinterpretan tras observar TE.'))
    else:story.append(P('Conclusión de la hipótesis técnica: <b>NO RESUELTA</b> hasta contar con MAE/RMSE de validación auténtica. No puede afirmarse que SMA20/vol20 mejoren el pronóstico.','small'))
    story.append(P('Diccionario y reproducibilidad: cada archivo de resultados acompaña a un contrato de variables, semilla, GPU, criterio de ajuste, y ventana. Otra persona puede recrear la predicción desde sesión limpia y con la misma fuente.','small'))
    story.append(PageBreak())

    section(story,'Resultados de prueba y simulación')
    story.append(P('Protocolo del backtest: capital inicial 100,000 USDT; postura 100% comprado o 100% en efectivo; costo 0.10% de nocional por comprar y por vender. Al emitir una señal en el cierre t, la orden solo puede ejecutarse en la <b>apertura de t+1</b>. La cartera se valora al cierre de t+1. Una posición abierta no se recompra diariamente. La última posición se liquida al cierre del periodo.'))
    story.append(P('Se comparan siempre desde la misma primera fecha ejecutable: la estrategia seleccionada en VA, comprar y mantener y efectivo; se reportan retorno neto, patrimonio final, máximo drawdown, operaciones, Win Rate de operaciones cerradas, costos totales.'))
    story.append(P('Error = estimado − real. MAE=media(|error|). RMSE=raíz de media(error²). Precisión direccional = fracción de signos exactamente coincidentes, con (0,0) como acierto y signos cero/no-cero como desacierto. Si no hay transacciones cerradas, Win Rate se reporta como no definido.'))
    if complete:
        ex=pd.read_csv(OUT/'experimentos.csv');ss=ex[(ex['split']=='TE')&(ex['chapter']==11)]
        if len(ss):story.append(T(['Modelo','MAE TE','RMSE TE','Dirección'],[[x.model,f'{x.MAE:.6f}',f'{x.RMSE:.6f}',f'{x.direccion:.2%}'] for x in ss.itertuples()],[4*cm,4.3*cm,4.3*cm,4.2*cm]))
        s=results['TE_strategy'];b=results['TE_BH']
        story.append(Spacer(1,.2*cm))
        story.append(T(['Portafolio','Retorno neto','Máx. drawdown','Operaciones'],[
          ['Estrategia',f'{s["net_return"]:.2%}',f'{s["max_drawdown"]:.2%}',s['operations']],
          ['Comprar/mantener',f'{b["net_return"]:.2%}',f'{b["max_drawdown"]:.2%}',b['operations']]
        ],[4*cm,4.3*cm,4.3*cm,4.2*cm]))
        story.append(P(f'<b>Conclusión empírica provisional:</b> retorno neto real de la estrategia en TE = {s["net_return"]:.2%}. No se altera el modelo después de leer este número.'))
    else:
        story.append(P('<b>Sin resultados de TE ejecutados.</b> No es correcto proporcionar MAE, RMSE, retorno, win rate ni evidencia T4 antes de descargar datos y entrenar en Colab. Los campos se actualizan automáticamente después de la ejecución real.'))
    story.append(P('La simulación es histórica y simplificada: no incluye spread variable, liquidez, impuestos, retrasos de ejecución ni deslizamiento académico de la práctica. Las comisiones no equivalen a una tarifa universal.','small'))
    story.append(PageBreak())

    section(story,'Proyecto final independiente · Agente local de IA')
    story.append(P('<b>Arquitectura implementada:</b> React + TypeScript → FastAPI autenticado → lectura pública MEXC + modelo predictivo → Ollama local (propuesta JSON) → validador y controles de riesgo → motor Paper → SQLite → panel de acciones, patrimonio y bitácora. El LLM nunca controla permisos ni ejecuta órdenes reales.'))
    story.append(T(['Pieza','Regla / evidencia disponible'],[
      ['LLM','qwen2.5:3b vía Ollama local; medir latencia real y verificar inferencia fuera de nube'],
      ['Seguridad','API privada, cookie HttpOnly, secretos solo backend, .env.example sin secretos'],
      ['Modo Paper','Capital 50,000 USDT, fee 0.0%; sin short ni apalancamiento; deslizamiento declarado 0.05%'],
      ['Riesgo','Exposición máxima 90%, pérdida diaria máxima 3%, antigüedad del dato ≤36 h; reglas no editables por LLM'],
      ['Operativa','Velas cerradas, pronóstico, JSON acción/símbolo/fecha/motivo, orden ficticia, registro idempotente'],
      ['Persistencia','SQLite conserva efectivo, posición, decisiones, fecha de vela, patrimonio y errores'],
      ['Interfaz','Iniciar, pausar, detener (no liquida), vista de señal, riesgo, efectivo y acciones']],[3.1*cm,13.7*cm]))
    story.append(P('Nueve incidencias definidas: (1) MEXC sin respuesta/límite, (2) dato atrasado, (3) Ollama apagado, (4) JSON mal formado, (5) clave inválida, (6) saldo insuficiente, (7) vela duplicada, (8) reinicio y recuperación, (9) STOP. Las pruebas automatizadas usan datos sintéticos y no sustituyen demostración real.'))
    story.append(P('El script agent/replay.py exige un Ollama local disponible y 20 velas reales previamente descargadas; solo entonces produce comparación de agente con/sin LLM y comprar y mantener, etiquetada <b>REPLAY HISTÓRICO</b>. No está permitido fingir 20 velas diarias nuevas en una sesión corta.'))
    story.append(P('<b>Limitación actual:</b> ' + ('El notebook completó su ejecución; aún corresponde verificar el agente en hardware local.' if complete else 'No hay evidencia verificada de GPU T4, Ollama real, enlace Colab ni 20 ciclos reales. El código y metodología están listos, pero falta ejecutarlos y conservar capturas/salidas.')))
    story.append(P('Observación sobre el protocolo: la página 1 incluye un texto que exige +20% y mejorar regresión lineal, mientras que las páginas 10 y 13 establecen que no se exige rentabilidad positiva ni superar el baseline. Se documenta la contradicción y no se manipula TE para forzar un resultado.','small'))
    story.append(P('Referencias: Rodríguez Rangel (2026), protocolo aportado; MEXC Spot API https://www.mexc.io/api-docs/spot-v3/market-data-endpoints; MEXC sandbox https://www.mexc.com/es/mexc-api; Google Colab FAQ https://research.google.com/colaboratory/faq.html.','small'))
    doc=SimpleDocTemplate(str(DEST),pagesize=A4,rightMargin=1.55*cm,leftMargin=1.55*cm,
        topMargin=1.55*cm,bottomMargin=1.9*cm,title='Informe DL Finanzas Bustos Sánchez',author='Alejandra Bustos Sánchez')
    doc.build(story,onFirstPage=page,onLaterPages=page)
    print('PDF generado:',DEST,'resultado_verificado' if complete else 'informe_metodologico_sin_evidencia')

if __name__=='__main__':main()
