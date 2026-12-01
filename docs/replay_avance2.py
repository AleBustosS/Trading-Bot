"""REPLAY HISTÓRICO. Requiere resultados de MEXC y Ollama REAL en localhost.
No contiene mocks; si Ollama no responde, se detiene sin inventar comparación.
    python -m agent.replay
"""
import os,json,time,math
from pathlib import Path
import pandas as pd,numpy as np,requests
from dotenv import load_dotenv
from agent.backend.core import checked_proposal,policy_proposal,DEFAULT_RISK

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'artifacts'
load_dotenv(ROOT/'.env')
URL=os.getenv('OLLAMA_URL','http://127.0.0.1:11434/api/generate')
MODEL=os.getenv('OLLAMA_MODEL','qwen2.5:3b')

class Ledger:
    def __init__(self,capital=50000,exposure=.9,fee=0,slippage=.0005):
        self.cash=float(capital);self.qty=0.;self.capital=capital;self.exposure=exposure
        self.fee=fee;self.slippage=slippage;self.equities=[];self.trades=[];self.actions=0
        self.entry=0.;self.costs=0.
    def step(self,act,op,cl,last=False):
        order='NOOP';charge=0.
        if act=='BUY' and self.qty==0:
            budget=min(self.cash,(self.cash+self.qty*op)*self.exposure)
            price=op*(1+self.slippage)
            self.qty=math.floor((budget/(price*(1+self.fee)))/.000001)*.000001
            gross=self.qty*price;charge=gross*self.fee
            if gross>=5:
                self.cash-=gross+charge;self.entry=gross+charge;order='BUY';self.actions+=1
            else:self.qty=0.
        if act=='SELL' and self.qty>0:
            gross=self.qty*op*(1-self.slippage);charge=gross*self.fee
            self.cash+=gross-charge;self.trades.append(gross-charge-self.entry)
            self.qty=0.;self.entry=0.;self.actions+=1;order='SELL'
        self.costs+=charge
        eq=self.cash+self.qty*cl
        if last and self.qty>0:
            gross=self.qty*cl*(1-self.slippage);sale_fee=gross*self.fee
            self.trades.append(gross-sale_fee-self.entry)
            self.cash+=gross-sale_fee;self.qty=0.;self.entry=0.;self.actions+=1
            self.costs+=sale_fee;eq=self.cash;order+='+FINAL_SELL'
        self.equities.append(eq)
        return {'equity':eq,'cash':self.cash,'position':self.qty,'order':order}
    def stats(self):
        v=np.r_[self.capital,self.equities];dd=float((v/np.maximum.accumulate(v)-1).min())
        return {'net_return':float(v[-1]/self.capital-1),'max_drawdown':dd,'trades_closed':len(self.trades),
                'operations':self.actions,'win_rate':float(np.mean(np.array(self.trades)>0)) if self.trades else None,
                'fees_total':self.costs,'final_equity':float(v[-1])}

def main():
    predpath=OUT/'predicciones_TE.csv';datapath=OUT/'datos_procesados.csv';cfgpath=OUT/'contrato_modelo.json'
    if not all(p.exists() for p in (predpath,datapath,cfgpath)):
        raise FileNotFoundError('Primero ejecute y descargue los artefactos reales de Colab T4.')
    pred=pd.read_csv(predpath,parse_dates=['date_emit','date_target']).tail(20).copy()
    d=pd.read_csv(datapath,parse_dates=['date']);cfg=json.loads(cfgpath.read_text())
    if len(pred)<20:raise ValueError('Se necesitan 20 velas TE reales (replay), sin simulación ficticia.')
    d['date_key']=pd.to_datetime(d['date'],utc=True).dt.strftime('%Y-%m-%d')
    prices=d.set_index('date_key')
    strategies={'sin_LLM':Ledger(),'con_LLM':Ledger(),'buyhold':Ledger()}
    rows=[];latencies=[]
    for j,r in enumerate(pred.itertuples(index=False)):
        issue=pd.Timestamp(r.date_emit).strftime('%Y-%m-%d');target=pd.Timestamp(r.date_target).strftime('%Y-%m-%d')
        if issue not in prices.index or target not in prices.index:raise ValueError('Fecha fuera de los datos reales')
        info=prices.loc[issue];execution=prices.loc[target]
        p=float(r.predicted_return);delta=float(cfg['delta'])
        model_signal=(p>delta and (not cfg['use_sma_filter'] or float(info['close'])>float(info['sma20'])))
        m=strategies['sin_LLM']
        model_action='BUY' if model_signal and m.qty==0 else ('SELL' if not model_signal and m.qty>0 else 'HOLD')
        payload={'symbol':'BTCUSDT','candle_date':issue,'forecast_return':p,'close':float(info['close']),
                 'sma20':float(info['sma20']),'vol20':float(info['vol20']),
                 'has_position':strategies['con_LLM'].qty>0}
        prompt='Propón acción BUY/HOLD/SELL para Paper. Responde SOLO JSON: action,symbol,candle_date,reason. Datos: '+json.dumps(payload)
        t0=time.perf_counter()
        resp=requests.post(URL,json={'model':MODEL,'prompt':prompt,'stream':False,'format':'json'},timeout=60)
        resp.raise_for_status()
        llm_action,reason=checked_proposal(resp.json()['response'],'BTCUSDT',issue)
        latencies.append((time.perf_counter()-t0)*1000)
        actions={'sin_LLM':model_action,'con_LLM':llm_action,
                 'buyhold':'BUY' if j==0 else 'HOLD'}
        day={'issued':issue,'executed':target,'forecast':p,'real_return':float(r.actual_return),
             'model_action':model_action,'llm_action':llm_action,'llm_reason':reason,
             'llm_latency_ms':latencies[-1]}
        for name,portfolio in strategies.items():
            res=portfolio.step(actions[name],float(execution['open']),float(execution['close']),last=(j==19))
            day[name+'_equity']=res['equity'];day[name+'_order']=res['order']
        rows.append(day)
    pd.DataFrame(rows).to_csv(OUT/'replay_20_decisiones_REALES.csv',index=False)
    comparison=[]
    for name,v in strategies.items():
        comparison.append({'strategy':name,**v.stats(),'avg_latency_ms':float(np.mean(latencies)) if name=='con_LLM' else None,
                           'invalid_proposals':0,'source':'REPLAY 20 velas TE MEXC; Ollama local'})
    pd.DataFrame(comparison).to_csv(OUT/'replay_comparacion.csv',index=False)
    print(pd.DataFrame(comparison).to_string(index=False))
    print('REPLAY HISTÓRICO REAL completado (no es conexión en tiempo real).')

if __name__=='__main__':main()
