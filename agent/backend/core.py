"""Motor Paper BTCUSDT/MEXC. Ninguna función firma ni envía órdenes reales."""
import json, math, sqlite3, time, hmac, os
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from typing import Optional

from .risk_policy import CAPITAL, FEE, SLIP, STOP, TAKE, RISK, EXPOSURE, DELTA, size, exit_signal
SYMBOL='BTCUSDT'; START_CAPITAL=CAPITAL

class RiskError(ValueError): pass

DEFAULT_RISK={'max_exposure':EXPOSURE,'max_daily_loss':0.03,'max_age_hours':36,
              'min_notional':5.0,'base_qty_step':0.000001,'slippage':0.0005,
              'fee':FEE,'capital_initial':CAPITAL,'stop_loss':STOP,'take_profit':TAKE,'risk_per_trade':RISK}

def utcnow():return datetime.now(timezone.utc).isoformat()

def connect(db_path):
    con=sqlite3.connect(str(db_path))
    con.row_factory=sqlite3.Row
    con.execute('PRAGMA journal_mode=WAL')
    con.executescript('''
    CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY CHECK(id=1),running TEXT NOT NULL,
       cash REAL NOT NULL,quantity REAL NOT NULL,entry_cost REAL NOT NULL,
       last_equity REAL NOT NULL,day_start_equity REAL NOT NULL,day_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS processed(date_candle TEXT PRIMARY KEY,processed_utc TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY AUTOINCREMENT,candle TEXT UNIQUE NOT NULL,
       proposed TEXT NOT NULL,final_action TEXT NOT NULL,forecast REAL NOT NULL,justification TEXT,
       execution_open REAL,quantity REAL,cost REAL,equity REAL,latency_ms REAL,created_utc TEXT);
    CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,time_utc TEXT,kind TEXT,message TEXT);
    ''')
    con.execute("INSERT OR IGNORE INTO settings VALUES (1,'STOPPED',100000,0,0,100000,100000,?)",(utcnow()[:10],))
    con.commit();return con

def event(con,kind,message):
    con.execute('INSERT INTO events(time_utc,kind,message) VALUES(?,?,?)',(utcnow(),kind,str(message)[:700]))
    con.commit()

def state(con):return dict(con.execute('SELECT * FROM settings WHERE id=1').fetchone())

def update_running(con,value):
    if value not in ('RUNNING','PAUSED','STOPPED'):raise RiskError('Estado no permitido')
    con.execute('UPDATE settings SET running=? WHERE id=1',(value,));con.commit()
    event(con,'CONTROL',f'Status cambiado a {value}; detener NO liquida posición')

def checked_proposal(text,symbol,candle):
    try:j=json.loads(text)
    except (json.JSONDecodeError,TypeError) as e:raise RiskError(f'JSON inválido del LLM: {e}') from e
    if not isinstance(j,dict):raise RiskError('JSON debe ser un objeto')
    if j.get('symbol')!=symbol:raise RiskError('Símbolo rechazado por el validador')
    if j.get('candle_date')!=candle:raise RiskError('La fecha de vela del LLM no coincide')
    act=str(j.get('action','')).upper()
    if act not in ('BUY','HOLD','SELL'):raise RiskError('Acción no permitida')
    justification=j.get('reason','')
    if not isinstance(justification,str) or len(justification)>200:raise RiskError('Justificación inválida')
    return act,justification

def check_fresh(candle_close_utc,now=None,max_age_hours=36):
    now=now or datetime.now(timezone.utc)
    t=datetime.fromisoformat(str(candle_close_utc).replace('Z','+00:00'))
    if t.tzinfo is None:raise RiskError('Fecha de vela sin zona horaria')
    delta=(now-t).total_seconds()/3600
    if delta<0:raise RiskError('Vela todavía abierta: no utilizar cierre futuro')
    if delta>max_age_hours:raise RiskError(f'Dato atrasado {delta:.1f} h > {max_age_hours} h')

def quantize_down(q,step):
    if step<=0:raise RiskError('Paso mínimo inválido')
    return math.floor(q/step+1e-10)*step

def process_candle(con, risk, candle, forecast, proposal_json, execution_open,
                   now=None, latency_ms=None):
    """Ciclo idempotente. candle incluye {date,closed_at} y execution_open pertenece al día siguiente.
    La propuesta se toma ANTES de ejecutar. Transacción atómica con UNIQUE(date).
    """
    date=str(candle['date']); now=now or datetime.now(timezone.utc)
    if not np.isfinite(forecast):raise RiskError('Pronóstico no finito')
    if not np.isfinite(execution_open) or execution_open<=0:raise RiskError('Precio de ejecución inválido')
    check_fresh(candle['closed_at'],now,risk['max_age_hours'])
    act,reason=checked_proposal(proposal_json,SYMBOL,date)
    try:
        con.execute('BEGIN IMMEDIATE')
        st=state(con)
        if st['running']!='RUNNING':raise RiskError('Operación bloqueada: agente pausado o detenido')
        if con.execute('SELECT 1 FROM processed WHERE date_candle=?',(date,)).fetchone():
            raise RiskError('Evento duplicado: vela ya procesada')
        cash=float(st['cash']);qty=float(st['quantity']);entry=float(st['entry_cost'])
        price=float(execution_open);slip=float(risk['slippage']);fee=float(risk['fee'])
        equity_before=cash+qty*price
        if now.date().isoformat()!=st['day_utc']:
            day_start=equity_before
        else:day_start=float(st['day_start_equity'])
        daily_loss=max(0,(day_start-equity_before)/day_start) if day_start>0 else 1.
        raw_action=act
        trigger=exit_signal(price,entry/qty/(1+fee),forecast) if qty>0 else None
        if trigger: act='SELL'
        elif qty>0: act='HOLD'
        elif forecast>DELTA and daily_loss<float(risk['max_daily_loss']): act='BUY'
        else: act='HOLD'
        if act=='BUY' and cash<=0: raise RiskError('Saldo insuficiente')
        reason=json.dumps({'llm_reason':reason,'llm_action':raw_action,'validated_action':act,'exit_trigger':trigger,'risk':risk,'forecast':float(forecast),'cash_before':cash,'qty_before':qty,'entry_cost_before':entry},ensure_ascii=False)
        final_action='HOLD';cost=0.;trade_qty=0.
        if act=='BUY' and qty==0:
            max_value=equity_before*float(risk['max_exposure'])
            budget=min(cash,max_value)
            fill_price=price*(1+slip)
            trade_qty=size(cash,equity_before,price,float(risk['base_qty_step']))
            gross=fill_price*trade_qty;cost=gross*fee
            if gross<float(risk['min_notional']):raise RiskError('Saldo insuficiente o orden inferior al mínimo')
            if gross+cost>cash+1e-8:raise RiskError('Saldo insuficiente')
            cash-=gross+cost;qty=trade_qty;entry=gross+cost;final_action='BUY'
        elif act=='SELL' and qty>0:
            fill_price=price*(1-slip);trade_qty=qty
            gross=qty*fill_price;cost=gross*fee;cash+=gross-cost;qty=0.;entry=0.;final_action='SELL'
        elif act=='SELL' and qty==0:final_action='CASH'
        elif act=='BUY' and qty>0:final_action='KEEP_POSITION'
        else:final_action='KEEP_POSITION' if qty>0 else 'CASH'
        equity=cash+qty*price
        con.execute('UPDATE settings SET cash=?,quantity=?,entry_cost=?,last_equity=?,day_start_equity=?,day_utc=? WHERE id=1',
            (cash,qty,entry,equity,day_start,now.date().isoformat()))
        con.execute('INSERT INTO processed VALUES(?,?)',(date,utcnow()))
        con.execute('''INSERT INTO decisions(candle,proposed,final_action,forecast,justification,
              execution_open,quantity,cost,equity,latency_ms,created_utc) VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
              (date,raw_action,final_action,float(forecast),reason,price,trade_qty,cost,equity,latency_ms,utcnow()))
        con.commit()
        return {'candle':date,'proposal':act,'action':final_action,'cash':cash,'quantity':qty,
                'equity':equity,'cost':cost,'latency_ms':latency_ms}
    except Exception:
        con.rollback();raise

def run_safe(con,risk,candle,forecast,proposal_json,execution_open,now=None,latency_ms=None):
    try:
        return process_candle(con,risk,candle,forecast,proposal_json,execution_open,now,latency_ms)
    except (RiskError,ValueError,sqlite3.DatabaseError) as e:
        event(con,'ERROR',str(e))
        # Errores de dependencias/validación y pérdida bloquean decisiones siguientes.
        if 'duplicado' not in str(e).lower():update_running(con,'PAUSED')
        raise

def policy_proposal(forecast,delta,with_filter=True,close=None,sma=None,has_position=False):
    signal=forecast>delta and (not with_filter or (close is not None and sma is not None and close>sma))
    return 'BUY' if signal and not has_position else ('HOLD' if signal else ('SELL' if has_position else 'HOLD'))
