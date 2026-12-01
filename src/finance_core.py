"""Núcleo reproducible de la práctica: MEXC spot, indicadores y backtest causal.
Sin órdenes reales. Autora: Alejandra Bustos Sánchez.
"""
from __future__ import annotations
import json, math, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
import requests
from sklearn.metrics import mean_absolute_error, mean_squared_error

API = 'https://api.mexc.com'
SYMBOL = 'BTCUSDT'
WINDOW = 20
COLS = ['date','open','high','low','close','volume','quote_volume','close_time']

class DataError(ValueError): pass

def request_json(path: str, params: dict, retries: int=3, timeout: int=20):
    for attempt in range(retries):
        try:
            r = requests.get(API+path, params=params, timeout=timeout)
            if r.status_code in (418, 429, 500, 502, 503, 504):
                raise requests.HTTPError(f'HTTP {r.status_code} (intento {attempt+1}/{retries})')
            r.raise_for_status()
            out = r.json()
            if isinstance(out, dict) and 'code' in out and out.get('code') not in (200,0):
                raise DataError(f'API MEXC: {out}')
            return out
        except (requests.RequestException, ValueError) as ex:
            if attempt == retries-1:
                raise DataError(f'Descarga fallida de {path}, {SYMBOL}: {ex}') from ex
            time.sleep(min(2**attempt, 4))
    raise DataError('No se pudo obtener respuesta')

def download_daily(symbol=SYMBOL, start='2019-01-01', end=None):
    """Paginar por bloques de 300 días. MEXC puede limitar la antigüedad.
    Para reproducibilidad se conserva la respuesta en datos_originales.csv.
    Solo velas ya cerradas: close_time < instante UTC actual.
    """
    if end is None: end = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    st = pd.Timestamp(start, tz='UTC'); en = pd.Timestamp(end, tz='UTC')
    if en <= st: raise DataError('Fin debe ser posterior a inicio')
    chunks = []
    while st < en:
        stop = min(st + pd.Timedelta(days=300), en)
        params={'symbol':symbol,'interval':'1d','startTime':int(st.timestamp()*1000),
                'endTime':int(stop.timestamp()*1000)-1,'limit':1000}
        rows = request_json('/api/v3/klines', params)
        if not isinstance(rows,list): raise DataError(f'Formato API inesperado: {type(rows)}')
        for row in rows:
            if len(row) < 7: raise DataError('Vela con longitud incorrecta')
            chunks.append({'date':pd.to_datetime(row[0],unit='ms',utc=True),
                           'open':float(row[1]),'high':float(row[2]),
                           'low':float(row[3]),'close':float(row[4]),
                           'volume':float(row[5]),'close_time':int(row[6]),
                           'quote_volume':float(row[7]) if len(row)>7 else np.nan})
        st = stop
        time.sleep(.12)
    if not chunks: raise DataError('MEXC devolvió 0 velas; no se sustituyen por datos inventados.')
    df=pd.DataFrame(chunks)
    df=df[df['close_time'] < int(datetime.now(timezone.utc).timestamp()*1000)]
    return df.sort_values('date').reset_index(drop=True)

def audit(df:pd.DataFrame, min_obs:int=1500):
    if df is None or len(df)==0: raise DataError('Conjunto vacío: no se permite entrenar')
    required={'date','open','high','low','close'}
    missing=required-set(df.columns)
    if missing: raise DataError(f'Faltan columnas obligatorias: {missing}')
    data=df.copy(); data['date']=pd.to_datetime(data['date'],utc=True,errors='coerce')
    missing_dates=int(data['date'].isna().sum())
    data=data.dropna(subset=['date'])
    duplicates=int(data.duplicated('date').sum())
    unordered=not data['date'].is_monotonic_increasing
    data=data.sort_values('date').drop_duplicates('date',keep='last').reset_index(drop=True)
    for col in ['open','high','low','close']:
        data[col]=pd.to_numeric(data[col],errors='coerce').replace([np.inf,-np.inf],np.nan)
    bad=~np.isfinite(data[['open','high','low','close']]).all(axis=1)
    bad |= (data[['open','high','low','close']]<=0).any(axis=1)
    bad |= (data['high'] < data[['open','low','close']].max(axis=1)) | (data['low'] > data[['open','high','close']].min(axis=1))
    bad_rows=int(bad.sum()); data=data.loc[~bad].reset_index(drop=True)
    for col in ['volume','quote_volume']:
        if col in data: data[col]=pd.to_numeric(data[col],errors='coerce')
    if len(data)<min_obs: raise DataError(f'Solo {len(data)} cierres válidos: se requieren al menos {min_obs}. Revise disponibilidad histórica y fuente.')
    report={'filas_entrada':len(df),'fechas_invalidas':missing_dates,'fechas_duplicadas':duplicates,
            'orden_original_incorrecto':bool(unordered),'precios_invalidos':bad_rows,
            'filas_validas':len(data),'inicio':data['date'].min().isoformat(),
            'fin':data['date'].max().isoformat(),
            'faltantes_por_campo':{c:int(data[c].isna().sum()) for c in data.columns}}
    return data, report

def engineer(df:pd.DataFrame, window=WINDOW):
    d=df.sort_values('date').copy().reset_index(drop=True)
    d['r']=d['close'].pct_change()
    d['sma20']=d['close'].rolling(20,min_periods=20).mean()
    d['sma_dist20']=d['close']/d['sma20'] - 1.
    d['vol20']=d['r'].rolling(20,min_periods=20).std(ddof=1)
    if not np.isfinite(d['r'].iloc[1:].to_numpy()).all(): raise DataError('Rendimientos no finitos')
    return d

def make_samples(d, window=WINDOW, forecast_future=False):
    """Cada fila usa r[i-window+1 : i+1] disponibles hasta emisión i.
    Etiqueta r[i+1]. Fecha objetivo corresponde a i+1. Sin leakage.
    """
    lag=[]; ind=[]; y=[]; rows=[]
    last = len(d) if forecast_future else len(d)-1
    for i in range(window,last):
        r=d['r'].iloc[i-window+1:i+1].to_numpy(dtype=float)
        tech=d[['sma_dist20','vol20']].iloc[i].to_numpy(dtype=float)
        if not np.isfinite(r).all() or not np.isfinite(tech).all(): continue
        if not forecast_future and not np.isfinite(d['r'].iloc[i+1]): continue
        lag.append(r); ind.append(tech)
        row={'date_input_start':d['date'].iloc[i-window+1], 'date_emit':d['date'].iloc[i],
             'date_target':(d['date'].iloc[i+1] if i+1<len(d) else d['date'].iloc[i]+pd.Timedelta(days=1)),
             'close_emit':float(d['close'].iloc[i]),
             'sma20':float(d['sma20'].iloc[i]),
             'execution_open':float(d['open'].iloc[i+1]) if i+1<len(d) else np.nan,
             'execution_close':float(d['close'].iloc[i+1]) if i+1<len(d) else np.nan}
        rows.append(row)
        if not forecast_future: y.append(float(d['r'].iloc[i+1]))
    if not lag: raise DataError('No hay ventanas válidas (forma esperada: n x 20)')
    X=np.array(lag,dtype=np.float32); I=np.array(ind,dtype=np.float32)
    assert X.ndim==2 and X.shape[1]==window
    return X,I,np.array(y,dtype=np.float32),pd.DataFrame(rows)

def time_split(n:int):
    if n<100: raise DataError(f'Ejemplos insuficientes: {n} (mínimo práctico 100)')
    ntr=int(.7*n); nva=int(.85*n)
    return np.arange(ntr),np.arange(ntr,nva),np.arange(nva,n)

def validate_shapes(X, y, width=WINDOW):
    if X.ndim!=2 or X.shape[1]!=width or X.shape[0]!=len(y):
        raise DataError(f'Dimensiones inválidas: recibido {X.shape}, y={y.shape}; esperado (n,{width}) y (n,)')
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise DataError('Ventanas o etiquetas no finitas')

def metrics(y,p):
    y=np.asarray(y); p=np.asarray(p)
    if len(y)==0 or len(y)!=len(p) or not (np.isfinite(y).all() and np.isfinite(p).all()):
        raise DataError('Métricas: arreglos vacíos, no finitos o incompatibles')
    # Cero solo cuenta como acierto si ambos son cero.
    return {'MAE':float(mean_absolute_error(y,p)),
            'RMSE':float(np.sqrt(mean_squared_error(y,p))),
            'direccion':float((np.sign(y)==np.sign(p)).mean())}

def max_dd(values):
    v=np.r_[1e5,np.asarray(values,dtype=float)]
    return float((v/np.maximum.accumulate(v)-1).min())

def backtest(meta:pd.DataFrame, signals, capital=100000.,fee=.001, force_first=None):
    """Predicción al cierre t, orden al open de t+1; EOD en close de t+1.
    Si force_first='buyhold', compra desde la primera ejecución.
    Señales=bool de exposición objetivo. No recompra si ya hay posición.
    El último cierre liquida siempre. Opera 100% del efectivo sujeto a coste.
    """
    if len(meta)!=len(signals) or not len(meta): raise DataError('Backtest: longitud inválida')
    cash=float(capital); qty=0.; trades=[]; log=[]; costs=0.; entry_cost=0.; actions=0
    for j,(_,row) in enumerate(meta.reset_index(drop=True).iterrows()):
        op=float(row.execution_open); cl=float(row.execution_close)
        if not np.isfinite([op,cl]).all() or op<=0 or cl<=0: raise DataError('Precios de ejecución inválidos')
        target = force_first=='buyhold' or bool(signals[j])
        order='HOLD'; charge=0.
        if target and qty==0:
            qty=cash/(op*(1+fee)); traded=qty*op; charge=traded*fee
            entry_cost=cash; cash=max(0.,cash-traded-charge);order='BUY';actions+=1
        elif not target and qty>0:
            gross=qty*op; charge=gross*fee;cash+=gross-charge
            trades.append({'profit_net':float(gross-charge-entry_cost)})
            qty=0.; entry_cost=0.;order='SELL';actions+=1
        if j==len(meta)-1 and qty>0:
            gross=qty*cl; exfee=gross*fee;cash+=gross-exfee
            trades.append({'profit_net':float(gross-exfee-entry_cost)})
            qty=0.;entry_cost=0.;charge+=exfee;order=order+'+FINAL_SELL'; actions+=1
        costs+=charge
        equity=cash+qty*cl
        log.append({'date_emit':row.date_emit,'date_execution':row.date_target,'price_open':op,
                    'price_close':cl,'signal':int(target),'order':order,'quantity':qty,
                    'cash':cash,'fees':charge,'equity':equity})
    out=pd.DataFrame(log)
    values=out['equity'].to_numpy()
    stats={'net_return':float(values[-1]/capital-1), 'max_drawdown':max_dd(values),
           'operations':int(actions), 'closed_trades':len(trades),
           'win_rate':float(np.mean([t['profit_net']>0 for t in trades])) if trades else None,
           'fees_total':float(costs),'final_equity':float(values[-1])}
    return out,stats

def controlled_failures(df):
    """Cuatro pruebas deliberadas, sin tocar datos originales."""
    cases=[]
    small=df.iloc[:min(len(df),100)].copy()
    experiments=[('conjunto_vacio',lambda:audit(small.iloc[0:0],min_obs=1)),
        ('fecha_duplicada',lambda: audit(pd.concat([small,small.iloc[[0]]],ignore_index=True),min_obs=1)),
        ('precio_invalido',lambda: audit(small.assign(close=lambda d: d['close'].mask(d.index==0,-1)),min_obs=1)),
        ('dimension_incorrecta',lambda: validate_shapes(np.zeros((3,19)),np.zeros(3)))]
    for name,fn in experiments:
        try:
            if name in ('fecha_duplicada','precio_invalido'):
                _,rep=fn()
                expected= rep['fechas_duplicadas'] if name=='fecha_duplicada' else rep['precios_invalidos']
                assert expected==1
                cases.append({'fallo':name,'respuesta':'RECUPERADO','detalle':f'1 fila detectada y excluida; verificación {expected==1}'})
            else:
                fn()
                raise AssertionError(f'{name} debió detener el flujo')
        except DataError as e:
            cases.append({'fallo':name,'respuesta':'DETENIDO','detalle':str(e)})
    return pd.DataFrame(cases)
