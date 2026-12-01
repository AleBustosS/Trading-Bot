import json
from datetime import datetime,timezone,timedelta
from agent.backend.core import connect,update_running,process_candle,DEFAULT_RISK,state
from agent.backend.risk_policy import size,STOP,FEE,SLIP

def test_risk_budget():
    q=size(100000,100000,100)
    fill=100*(1+SLIP)
    loss=q*(fill*(1+FEE)-fill*(1-STOP)*(1-SLIP)*(1-FEE))
    assert loss<=1000 and q*fill<=25000

def test_model_gate_and_stop(tmp_path):
    con=connect(tmp_path/'test.sqlite');update_running(con,'RUNNING')
    def step(i,price,f,act):
        t=datetime(2025,1,1,tzinfo=timezone.utc)+timedelta(days=i)
        d=t.date().isoformat(); c={'date':d,'closed_at':(t+timedelta(days=1)).isoformat()}
        p=json.dumps(dict(action=act,symbol='BTCUSDT',candle_date=d,reason='Test'))
        return process_candle(con,DEFAULT_RISK,c,f,p,price,t+timedelta(days=1,minutes=1))
    assert step(0,100,-.01,'BUY')['action']=='CASH'
    assert step(1,100,.01,'BUY')['action']=='BUY'
    assert step(2,95,.01,'HOLD')['action']=='SELL'
    assert state(con)['quantity']==0
