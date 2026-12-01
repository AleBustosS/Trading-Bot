"""Historical next-open replay of frozen predictions. No future inputs to decisions."""
from pathlib import Path
import pandas as pd
import numpy as np
from agent.backend.risk_policy import *
ROOT=Path(__file__).parent; A=ROOT/'artifacts'
def main():
    data=pd.read_csv(A/'datos_originales.csv').set_index('date'); pred=pd.read_csv(A/'predicciones_TE.csv')
    rows=[]; cash=CAPITAL; qty=entry=0.; fees=0.; wins=[]; basis=0.; peak=CAPITAL; bh_qty=0.; bh_cash=CAPITAL
    for i,r in enumerate(pred.itertuples(index=False)):
        d=data.loc[r.date_target]; op=float(d.open); cl=float(d.close); f=float(r.predicted_return); action='HOLD'; cost=0.; before=cash+qty*op
        trigger=exit_signal(op,entry,f) if qty else None
        if trigger:
            gross=qty*op*(1-SLIP); cost=gross*FEE; cash+=gross-cost; wins.append(gross-cost-basis); qty=0.; entry=0.; action=trigger
        elif qty==0 and f>DELTA:
            q=size(cash,before,op); entry=op*(1+SLIP); gross=q*entry
            if gross>=5: qty=q; cost=gross*FEE; basis=gross+cost; cash-=basis; action='BUY'
        if i==0:
            bh_qty=CAPITAL/(op*(1+SLIP)*(1+FEE)); bh_cash=0.
        fees+=cost; equity=cash+qty*cl; peak=max(peak,equity)
        rows.append(dict(issued=r.date_emit,target=r.date_target,forecast=f,execution_open=op,action=action,stop=entry*(1-STOP) if qty else None,take=entry*(1+TAKE) if qty else None,quantity=qty,cash=cash,equity=equity,drawdown=equity/peak-1,fee=cost,buyhold=bh_cash+bh_qty*cl*(1-SLIP)*(1-FEE),cash_baseline=CAPITAL))
    df=pd.DataFrame(rows); df.to_csv(A/'final_backtest.csv',index=False)
    stats={'net_return':df.equity.iloc[-1]/CAPITAL-1,'buyhold_return':df.buyhold.iloc[-1]/CAPITAL-1,'cash_return':0.,'max_drawdown':df.drawdown.min(),'fees':fees,'closed_trades':len(wins),'win_rate':float(np.mean(np.array(wins)>0)) if wins else None,'open_position':float(qty),'n_days':len(df),'rmse':float(np.sqrt(np.mean((pred.actual_return-pred.predicted_return)**2))),'zero_rmse':float(np.sqrt(np.mean(pred.actual_return**2)))}
    import json
    (A/'final_metrics.json').write_text(json.dumps(stats,indent=2));print(stats)
if __name__=='__main__':main()
