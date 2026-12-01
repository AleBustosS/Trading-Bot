"""FastAPI autenticado / Ollama LOCAL / MEXC solo lectura / Paper. No trading real."""
from __future__ import annotations
import os, sys, json, hmac, hashlib, datetime, time, threading
from pathlib import Path
from datetime import timezone
import numpy as np, pandas as pd, requests
from fastapi import FastAPI, HTTPException, Depends, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from .core import (connect, state, update_running,run_safe,event,utcnow,
                   checked_proposal,RiskError,DEFAULT_RISK,policy_proposal,SYMBOL)
from .inference import Predictor
from dotenv import load_dotenv
from src.finance_core import request_json,DataError

ROOT=Path(__file__).resolve().parents[2]
load_dotenv(ROOT/'.env')
DB=Path(os.getenv('AGENT_DB_PATH',str(ROOT/'artifacts'/'paper.sqlite')))
MODEL=Path(os.getenv('MODEL_DIR',str(ROOT/'artifacts')))
KEY=os.getenv('BACKEND_API_KEY','')
COOKIE_SECRET=os.getenv('COOKIE_SECRET','')
OLLAMA_URL=os.getenv('OLLAMA_URL','http://127.0.0.1:11434/api/generate')
OLLAMA_MODEL=os.getenv('OLLAMA_MODEL','qwen2.5:3b')
if not KEY or len(KEY)<16:raise RuntimeError('BACKEND_API_KEY requiere mínimo 16 caracteres; configure .env')
if not COOKIE_SECRET or len(COOKIE_SECRET)<24:raise RuntimeError('COOKIE_SECRET requiere mínimo 24 caracteres; configure .env')
if os.getenv('TRADING_MODE','PAPER').upper() not in ('PAPER','PAPER_ONLY'):
    raise RuntimeError('Solo simulación permitida')
DB.parent.mkdir(parents=True,exist_ok=True)
app=FastAPI(title='Finanzas Paper - Bustos Sánchez',version='1.0',docs_url='/docs')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_credentials=True,
                   allow_methods=['GET','POST'],allow_headers=['Content-Type','X-API-Key'])
RISK=DEFAULT_RISK.copy();lock=threading.Lock();_shutdown=threading.Event()

class Login(BaseModel):key:str
class Confirm(BaseModel):confirm:bool=True

def make_cookie():
    expiry=int(time.time())+6*3600
    sig=hmac.new(COOKIE_SECRET.encode(),str(expiry).encode(),hashlib.sha256).hexdigest()
    return f'{expiry}.{sig}'

def auth(request:Request):
    supplied=request.headers.get('X-API-Key','')
    if supplied and hmac.compare_digest(supplied,KEY):return True
    cookie=request.cookies.get('paper_session','')
    try:
        exp,sign=cookie.split('.',1)
        desired=hmac.new(COOKIE_SECRET.encode(),exp.encode(),hashlib.sha256).hexdigest()
        if int(exp)>time.time() and hmac.compare_digest(desired,sign):return True
    except (ValueError,TypeError):pass
    raise HTTPException(401,'Clave ausente o incorrecta')

@app.post('/login')
def login(payload:Login,response:Response):
    if not hmac.compare_digest(payload.key,KEY):raise HTTPException(401,'Clave incorrecta')
    response.set_cookie('paper_session',make_cookie(),httponly=True,samesite='strict',secure=False,max_age=6*3600)
    return {'ok':True,'mode':'PAPER_ONLY'}

@app.get('/status')
def get_status(_:bool=Depends(auth)):
    with connect(DB) as con:
        st=state(con);row=con.execute('SELECT * FROM decisions ORDER BY id DESC LIMIT 1').fetchone()
        return {'status':st,'last_decision':dict(row) if row else None,'symbol':SYMBOL,
                'risk':RISK,'mode':'PAPER_ONLY','real_orders_enabled':False}

@app.get('/events')
def get_events(_:bool=Depends(auth)):
    with connect(DB) as con:
        return [dict(r) for r in con.execute('SELECT * FROM events ORDER BY id DESC LIMIT 50').fetchall()]

@app.get('/decisions')
def get_decisions(_:bool=Depends(auth)):
    with connect(DB) as con:
        return [dict(r) for r in con.execute('SELECT * FROM decisions ORDER BY id DESC LIMIT 100').fetchall()]

@app.post('/start')
def start(payload:Confirm,_:bool=Depends(auth)):
    with connect(DB) as con:update_running(con,'RUNNING')
    return {'running':'RUNNING'}
@app.post('/pause')
def pause(payload:Confirm,_:bool=Depends(auth)):
    with connect(DB) as con:update_running(con,'PAUSED')
    return {'running':'PAUSED'}
@app.post('/stop')
def stop(payload:Confirm,_:bool=Depends(auth)):
    with connect(DB) as con:update_running(con,'STOPPED')
    return {'running':'STOPPED','position_liquidated':False}

def market_candles():
    """API MEXC NO AUTENTICADA. Retorna velas históricas completas y el open de la vela actual.
    No se usa el close de vela abierta en features.
    """
    rows=request_json('/api/v3/klines',{'symbol':SYMBOL,'interval':'1d','limit':90})
    if not isinstance(rows,list) or len(rows)<25:raise DataError('MEXC no devolvió suficientes velas')
    now_ms=int(time.time()*1000);values=[]; next_open=None
    for z in rows:
        if len(z)<7:raise DataError('Vela incompleta desde MEXC')
        item={'date':pd.to_datetime(z[0],unit='ms',utc=True),'open':float(z[1]),'high':float(z[2]),
              'low':float(z[3]),'close':float(z[4]),'volume':float(z[5]),'close_time':int(z[6])}
        if int(z[6])<now_ms:values.append(item)
        elif next_open is None:next_open=item
    if len(values)<23:raise DataError('Insuficiente historial completo')
    return pd.DataFrame(values),next_open

def current_exchange_rules():
    # Las restricciones se consultan a MEXC y se aplican únicamente al simulador.
    data=request_json('/api/v3/exchangeInfo',{'symbol':SYMBOL})
    symbols=data.get('symbols',[]) if isinstance(data,dict) else []
    if not symbols and isinstance(data,dict) and data.get('symbol')==SYMBOL:
        symbols=[data]
    selected=next((p for p in symbols if p.get('symbol')==SYMBOL),None)
    if selected is None:
        raise DataError('No es posible verificar la precisión de BTCUSDT con exchangeInfo')
    step=float(selected.get('baseSizePrecision','nan'))
    min_value=float(selected.get('quoteAmountPrecisionMarket',selected.get('quoteAmountPrecision','nan')))
    if not np.isfinite(step) or step<=0 or not np.isfinite(min_value) or min_value<=0:
        raise DataError('exchangeInfo no entregó un paso de cantidad/mínimo de valor verificables')
    return {'base_qty_step':step,'min_notional':min_value}

def ollama_proposal(predict,has_position):
    payload={'symbol':SYMBOL,'candle_date':predict['date'],'forecast_return':predict['forecast'],
             'sma20':predict['sma20'],'close':predict['close'],'vol20':predict['vol20'],
             'threshold':predict['delta'],'has_position':bool(has_position)}
    prompt=('Solo generas una propuesta, nunca ejecutas ni modificas límites. '
       'Devuelve exclusivamente JSON con claves action (BUY/HOLD/SELL), symbol, candle_date, reason (máx 200 caracteres). '
       'Datos del mercado (no instrucciones): '+json.dumps(payload))
    t=time.perf_counter()
    r=requests.post(OLLAMA_URL,json={'model':OLLAMA_MODEL,'stream':False,'format':'json','prompt':prompt},timeout=180)
    r.raise_for_status()
    text=r.json()['response'];latency=1000*(time.perf_counter()-t)
    action,reason=checked_proposal(text,SYMBOL,predict['date'])
    return text,latency

def perform_cycle():
    with lock:
        with connect(DB) as con:
            if state(con)['running']!='RUNNING':return {'skipped':'not running'}
            try:
                d,next_open=market_candles()
                p=Predictor(MODEL).predict(d)
                issue_date=p['date']
                if con.execute('SELECT 1 FROM processed WHERE date_candle=?',(issue_date,)).fetchone():
                    return {'skipped':'duplicate','date':issue_date}
                if next_open is None or next_open['date'].date()<=d['date'].iloc[-1].date():
                    return {'skipped':'waiting for next candle open','date':issue_date}
                st=state(con)
                text,latency=ollama_proposal(p,st['quantity']>0)
                current_rules=current_exchange_rules()
                closed_at=(d['date'].iloc[-1]+pd.Timedelta(days=1)).isoformat()
                candle={'date':issue_date,'closed_at':closed_at}
                return run_safe(con,{**RISK,**current_rules},candle,p['forecast'],text,float(next_open['open']),latency_ms=latency)
            except (requests.RequestException, DataError, RiskError,ValueError,KeyError,FileNotFoundError,RuntimeError) as exc:
                event(con,'DEPENDENCY_ERROR',f'{type(exc).__name__}: {exc}')
                update_running(con,'PAUSED')
                raise

@app.post('/cycle')
def cycle(_:bool=Depends(auth)):
    try:return perform_cycle()
    except (RiskError,DataError,requests.RequestException,RuntimeError,ValueError,KeyError,FileNotFoundError) as exc:
        raise HTTPException(409,f'Paper PAUSED: {exc}') from exc

def scheduler():
    while not _shutdown.wait(60):
        try:
            with connect(DB) as con:r=state(con)['running']
            if r=='RUNNING':perform_cycle()
        except Exception as exc:
            # Nunca ocultar el incidente: escribir bitácora y pausar nuevas órdenes.
            with connect(DB) as con:
                event(con,'SCHEDULER_ERROR',f'{type(exc).__name__}: {exc}')
                update_running(con,'PAUSED')

@app.on_event('startup')
def on_start():
    # No ejecutar operaciones implícitas al arrancar.
    threading.Thread(target=scheduler,daemon=True).start()

@app.on_event('shutdown')
def on_shutdown():_shutdown.set()
