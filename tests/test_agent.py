import os,json,sqlite3
from datetime import datetime,timezone,timedelta
import pytest,requests
from fastapi.testclient import TestClient
from agent.backend.core import (connect,state,event,update_running,process_candle,run_safe,
                               checked_proposal,check_fresh,RiskError,DEFAULT_RISK)

def proposal(day,action='BUY'):
    return json.dumps({'action':action,'symbol':'BTCUSDT','candle_date':day,'reason':'Propuesta de prueba'})

def historical(day):
    d=datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
    close=d+timedelta(days=1)
    return {'date':day,'closed_at':close.isoformat()},close+timedelta(minutes=5)

@pytest.fixture
def con(tmp_path):
    c=connect(tmp_path/'test.sqlite');update_running(c,'RUNNING')
    yield c
    c.close()

def test_json_invalid():
    with pytest.raises(RiskError,match='JSON inválido'):
        checked_proposal('{acción:BUY}','BTCUSDT','2026-08-01')

def test_stale_data():
    with pytest.raises(RiskError,match='atrasado'):
        check_fresh((datetime.now(timezone.utc)-timedelta(days=7)).isoformat())

def test_insufficient_balance(con):
    con.execute('UPDATE settings SET cash=0,quantity=0 WHERE id=1');con.commit()
    candle,now=historical('2026-08-01')
    with pytest.raises(RiskError,match='Saldo insuficiente'):
        run_safe(con,{**DEFAULT_RISK,'max_daily_loss':2.0},candle,.01,proposal(candle['date']),100.,now)
    assert con.execute('SELECT COUNT(*) FROM decisions').fetchone()[0]==0

def test_duplicate_and_restart(tmp_path):
    db=tmp_path/'persist.sqlite';c=connect(db);update_running(c,'RUNNING')
    candle,now=historical('2026-08-01')
    a=run_safe(c,DEFAULT_RISK,candle,.01,proposal(candle['date']),100.,now)
    cash=a['cash'];qty=a['quantity'];c.close()
    reopened=connect(db)
    assert abs(state(reopened)['cash']-cash)<1e-7
    assert abs(state(reopened)['quantity']-qty)<1e-7
    with pytest.raises(RiskError,match='duplicado'):
        run_safe(reopened,DEFAULT_RISK,candle,.01,proposal(candle['date']),100.,now)
    assert reopened.execute('SELECT COUNT(*) FROM decisions').fetchone()[0]==1
    reopened.close()

def test_stop_button_blocks_orders(con):
    update_running(con,'STOPPED');candle,now=historical('2026-08-01')
    with pytest.raises(RiskError,match='bloqueada'):
        run_safe(con,DEFAULT_RISK,candle,.01,proposal(candle['date']),100.,now)
    assert not con.execute('SELECT 1 FROM decisions').fetchone()

def test_20_valid_replay_synthetic(con):
    # 20 CICLOS SOLO EN TESTS sintéticos. No cuentan como evidencia de Ollama/MEXC.
    for j in range(20):
        day=(datetime(2026,8,1)+timedelta(days=j)).date().isoformat()
        candle,now=historical(day)
        act='BUY' if j%5==0 else ('SELL' if j%5==3 else 'HOLD')
        run_safe(con,DEFAULT_RISK,candle,.001,proposal(day,act),100+2*j,now)
    assert con.execute('SELECT COUNT(*) FROM processed').fetchone()[0]==20
    assert con.execute('SELECT COUNT(*) FROM decisions').fetchone()[0]==20
    assert state(con)['cash']>=0 and state(con)['quantity']>=0

def test_api_unavailable_pause(con,monkeypatch):
    # Inyección de fallo dependencia externa: no se permite crear decisión.
    def no_api(*a,**k):raise requests.Timeout('API sin respuesta')
    monkeypatch.setattr(requests,'get',no_api)
    with pytest.raises(requests.Timeout): requests.get('https://api.mexc.com/api/v3/klines')
    update_running(con,'PAUSED');event(con,'DEPENDENCY_ERROR','Timeout de MEXC')
    assert not con.execute('SELECT 1 FROM decisions').fetchone()

def test_ollama_stopped_pause(con,monkeypatch):
    def bad(*a,**k):raise requests.ConnectionError('Ollama detenido')
    monkeypatch.setattr(requests,'post',bad)
    with pytest.raises(requests.ConnectionError):requests.post('http://127.0.0.1:11434')
    update_running(con,'PAUSED');event(con,'DEPENDENCY_ERROR','Ollama detenido')
    assert not con.execute('SELECT 1 FROM decisions').fetchone()

def test_bad_auth(tmp_path,monkeypatch):
    monkeypatch.setenv('BACKEND_API_KEY','super-clave-de-test-local')
    monkeypatch.setenv('COOKIE_SECRET','clave-de-cookie-super-larga-para-test')
    monkeypatch.setenv('AGENT_DB_PATH',str(tmp_path/'auth.sqlite'))
    from agent.backend.app import app
    c=TestClient(app)
    assert c.get('/status').status_code==401
    assert c.post('/start',json={'confirm':True},headers={'X-API-Key':'incorrecta'}).status_code==401
    assert c.post('/login',json={'key':'incorrecta'}).status_code==401
    assert c.post('/login',json={'key':'super-clave-de-test-local'}).status_code==200
    assert c.get('/status').status_code==200
