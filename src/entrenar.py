"""Ejecución de la práctica completa. REQUIERE NVIDIA T4 REAL en Colab.
Se ejecuta desde raíz del paquete: python -m src.entrenar
"""
from __future__ import annotations
import json, os, random, subprocess, sys, time, platform, traceback
from datetime import datetime, timezone
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import torch, torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import joblib
from .finance_core import (DataError,download_daily,audit,engineer,make_samples,time_split,
                           metrics,backtest,controlled_failures, validate_shapes)

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'artifacts'; OUT.mkdir(exist_ok=True)
SEEDS=[11,29,47]; HIDDENS=[16,32,64]; LR=0.001; MAX_EPOCHS=35; BATCH=64; PATIENCE=6
SYMBOL='BTCUSDT'; WINDOW=20; THRESHOLDS=[.0005,.001,.002,.0035,.005]
logs=[]; experiments=[]

def dump_json(fname,obj):
    (OUT/fname).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf-8')

def seed_all(n):
    random.seed(n);np.random.seed(n);torch.manual_seed(n)
    torch.cuda.manual_seed_all(n)

def gpu_evidence():
    if not torch.cuda.is_available():raise RuntimeError('T4 AUSENTE: torch.cuda.is_available()=False. Entrenamiento profundo DETENIDO.')
    gpu=torch.cuda.get_device_name(0)
    if 'T4' not in gpu.upper():raise RuntimeError(f'Se exige GPU T4, reconocida: {gpu}. Entrenamiento DETENIDO.')
    smi=subprocess.run(['nvidia-smi'],capture_output=True,text=True,check=True)
    (OUT/'evidencia_nvidia_smi.txt').write_text(smi.stdout,encoding='utf-8')
    a=torch.arange(100.,device='cuda'); z=(a*a).sum()
    torch.cuda.synchronize()
    assert z.device.type=='cuda'
    info={'GPU':gpu,'torch':torch.__version__,'CUDA':torch.version.cuda,
          'numpy':np.__version__,'pandas':pd.__version__, 'python':sys.version,
          'cuda_tensor_device':str(z.device),'cuda_tensor_result':float(z.item()),
          'fecha_utc':datetime.now(timezone.utc).isoformat(), 'batch':BATCH,'epochs_max':MAX_EPOCHS,
          'patience':PATIENCE,'seeds':SEEDS}
    dump_json('evidencia_gpu.json',info)
    return info

class MLPN(nn.Module):
    def __init__(self, nfeatures=20, hidden=32):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(nfeatures,hidden),nn.ReLU(),nn.Linear(hidden,hidden//2),
                               nn.ReLU(),nn.Linear(hidden//2,1))
    def forward(self,x,i=None):
        if i is not None:x=torch.cat([x,i],dim=1)
        return self.net(x).squeeze(-1)
class LSTMN(nn.Module):
    def __init__(self, hidden=32, extra=0):
        super().__init__();self.rnn=nn.LSTM(input_size=1,hidden_size=hidden,batch_first=True)
        self.out=nn.Linear(hidden+extra,1)
    def forward(self,x,i=None):
        v,_=self.rnn(x.unsqueeze(-1))
        v=v[:,-1,:]
        if i is not None:v=torch.cat([v,i],dim=1)
        return self.out(v).squeeze(-1)

def scales_fit(X,I,y,tr):
    sx=StandardScaler().fit(X[tr]); si=StandardScaler().fit(I[tr]); sy=StandardScaler().fit(y[tr,None])
    return {'lag':sx,'indic':si,'y':sy}

def tdata(X,I,y,sc,indices,enhanced):
    x=sc['lag'].transform(X[indices]).astype('float32')
    i=sc['indic'].transform(I[indices]).astype('float32')
    yt=sc['y'].transform(y[indices,None]).ravel().astype('float32')
    return (torch.from_numpy(x),torch.from_numpy(i if enhanced else np.empty((len(indices),0),dtype=np.float32)),
            torch.from_numpy(yt))

def train_deep(kind,hidden,seed,X,I,y,tr,va,enhanced=False,tag=''):
    t0=time.perf_counter();seed_all(seed); sc=scales_fit(X,I,y,tr)
    train_ds=TensorDataset(*tdata(X,I,y,sc,tr,enhanced));
    xv,iv,yv=tdata(X,I,y,sc,va,enhanced)
    train_loader=DataLoader(train_ds,batch_size=BATCH,shuffle=True)
    net=MLPN(20+(2 if enhanced else 0),hidden) if kind=='MLP' else LSTMN(hidden,2 if enhanced else 0)
    net=net.cuda();optim=torch.optim.Adam(net.parameters(),lr=LR)
    loss_fn=nn.MSELoss(); best=np.inf; patience=0; history=[]; state=None
    for epoch in range(MAX_EPOCHS):
        net.train(); losses=[]
        for xb,ib,yb in train_loader:
            xb,ib,yb=xb.cuda(),ib.cuda(),yb.cuda()
            optim.zero_grad(set_to_none=True)
            pred=net(xb,ib if enhanced else None)
            loss=loss_fn(pred,yb)
            if not torch.isfinite(loss):raise RuntimeError('Pérdida no finita: revisar datos/escalas')
            loss.backward();optim.step();losses.append(float(loss.item()))
        net.eval()
        with torch.no_grad(): vl=float(loss_fn(net(xv.cuda(),iv.cuda() if enhanced else None),yv.cuda()).item())
        trainloss=float(np.mean(losses));history.append((epoch+1,trainloss,vl))
        if vl<best-1e-6:
            best=vl;patience=0;state={k:v.detach().cpu().clone() for k,v in net.state_dict().items()}
        else:
            patience+=1
        if patience>=PATIENCE:break
    assert state is not None
    net.load_state_dict(state)
    net.eval()
    def predict(indices):
        xx,ii,_=tdata(X,I,y,sc,indices,enhanced)
        with torch.no_grad():
            zz=net(xx.cuda(),ii.cuda() if enhanced else None).cpu().numpy()
        pred=sc['y'].inverse_transform(zz.reshape(-1,1)).ravel()
        if not np.isfinite(pred).all():raise RuntimeError('Predicción no finita')
        return pred
    ptr=predict(tr);pva=predict(va)
    rec={'chapter':8 if not enhanced else 11,'model':kind,'hidden':hidden,'seed':seed,
         'features':'20_retornos+SMA20dist+vol20' if enhanced else '20_retornos',
         'lr':LR,'batch':BATCH,'epochs_max':MAX_EPOCHS,'epochs_used':len(history),
         'trainable_parameters':sum(p.numel() for p in net.parameters() if p.requires_grad),
         'optimizer':'Adam','loss':'MSE_normalizado','device':torch.cuda.get_device_name(0),
         'duration_s':time.perf_counter()-t0,'train_MAE':metrics(y[tr],ptr)['MAE'],
         'train_RMSE':metrics(y[tr],ptr)['RMSE'],
         'VA_MAE':metrics(y[va],pva)['MAE'],'VA_RMSE':metrics(y[va],pva)['RMSE']}
    experiments.append(rec)
    pd.DataFrame(history,columns=['epoch','train_loss','VA_loss']).to_csv(OUT/f"curva_{tag or kind}_{hidden}_{seed}{'_tech' if enhanced else ''}.csv",index=False)
    return {'kind':kind,'hidden':hidden,'seed':seed,'enhanced':enhanced,
            'model':net,'scalers':sc,'predict':predict,'rec':rec, 'history':history}

def plot_data(d):
    fig,axs=plt.subplots(3,1,figsize=(11,9),sharex=True)
    axs[0].plot(d['date'],d['close'],label='Close');axs[0].plot(d['date'],d['sma20'],label='SMA20');axs[0].legend();axs[0].set_ylabel('USDT')
    axs[1].plot(d['date'],d['r']);axs[1].set_ylabel('Retorno diario')
    axs[2].plot(d['date'],d['vol20']);axs[2].set_ylabel('Vol20 (sin anualizar)')
    fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'series_precio_rend_vol.png',dpi=160);plt.close(fig)

def plot_curves(runs):
    fig,ax=plt.subplots(figsize=(9,5))
    for r in runs:
        ar=np.array(r['history']);ax.plot(ar[:,0],ar[:,2],label=f"{r['kind']}-{r['hidden']}-s{r['seed']}")
    ax.set_xlabel('Época');ax.set_ylabel('MSE validación (y estandarizado)');ax.legend(fontsize=7)
    fig.tight_layout();fig.savefig(OUT/'curvas_validacion.png',dpi=150);plt.close(fig)

def linear_fit(X,I,y,tr,enhanced=False):
    sc=StandardScaler().fit(np.c_[X[tr],I[tr]] if enhanced else X[tr]);
    m=LinearRegression().fit(sc.transform(np.c_[X[tr],I[tr]] if enhanced else X[tr]),y[tr])
    def p(ix):return m.predict(sc.transform(np.c_[X[ix],I[ix]] if enhanced else X[ix]))
    return {'kind':'Lineal','enhanced':enhanced,'model':m,'scaler':sc,'predict':p}

def expanding(X,I,y,tr):
    # 3 ventanas con entrenamiento creciente, nunca se evalúa dentro del entrenamiento.
    n=len(tr); bounds=[(.4,.6),(.6,.8),(.8,1.)]; rows=[]
    for fold,(a,b) in enumerate(bounds,1):
        ia=np.arange(0,int(a*n));iv=np.arange(int(a*n),int(b*n))
        fitted=linear_fit(X,I,y,ia)
        rows.append({'fold':fold,'train_n':len(ia),'validation_n':len(iv),
                     **metrics(y[iv],fitted['predict'](iv))})
    pd.DataFrame(rows).to_csv(OUT/'ventanas_expansivas.csv',index=False)
    return rows

def paper_transition_example():
    # Ejemplo hipotético, independiente de cualquier cotización real.
    capital=100000.;open_p=100.;close_p=102.;fee=.001
    qty=capital/(open_p*(1+fee));fee_buy=qty*open_p*fee;value_end=qty*close_p
    example={'estado':{'cash':capital,'position':0,'r_recent':'conocidos hasta t','forecast':.02,'vol20':.015},
        'accion':'COMPRAR','open_t1_ejemplo':open_p,'cost_buy':fee_buy,'units':qty,
        'close_t1_ejemplo':close_p,'equity_t1_before_sale':value_end,
        'reward_t1':value_end-capital,'new_state':{'cash':0,'position':qty,'equity':value_end},
        'nota':'Precios 100 y 102 son únicamente un ejemplo didáctico, NO observaciones de mercado.'}
    dump_json('transicion_manual_ejemplo.json',example)
    return example

def main():
    OUT.mkdir(exist_ok=True);date_download=datetime.now(timezone.utc).isoformat()
    origin=OUT/'datos_originales.csv'
    if origin.exists():
        raw=pd.read_csv(origin,parse_dates=['date'])
        source='Copia local original identificada: '+str(origin)
    else:
        print('Descargando velas históricas reales MEXC...',flush=True)
        raw=download_daily(start='2019-01-01')
        raw.to_csv(origin,index=False)
        source='API pública MEXC /api/v3/klines BTCUSDT interval=1d'
    clean,audit_info=audit(raw,min_obs=1500)
    d=engineer(clean);d.to_csv(OUT/'datos_procesados.csv',index=False)
    dump_json('ficha_fuente.json',{'asset':'BTC/USDT','exchange':'MEXC Spot','base':'BTC','quote':'USDT',
         'timezone':'UTC','calendar':'diario 24/7','splits_or_dividends':'No aplica',
         'source':source,'download_utc':date_download,'first':str(d.date.min()),'last':str(d.date.max()),
         'no_fill_missing_days':True,'audit':audit_info,'window':WINDOW})
    pd.DataFrame([audit_info]).to_csv(OUT/'auditoria.csv',index=False)
    X,I,y,m=make_samples(d);validate_shapes(X,y)
    tr,va,te=time_split(len(y))
    assert m.date_target.iloc[tr[-1]]<m.date_target.iloc[va[0]]<m.date_target.iloc[te[0]]
    partitions=[]
    for name,ix in [('TR',tr),('VA',va),('TE',te)]:
        partitions.append({'conjunto':name,'n':len(ix), 'inicio_objetivo':m.date_target.iloc[ix[0]],
                           'fin_objetivo':m.date_target.iloc[ix[-1]]})
    pd.DataFrame(partitions).to_csv(OUT/'particiones.csv',index=False)
    dump_json('alineacion_muestra.json',m.iloc[0].astype(str).to_dict())
    print('Particiones:',partitions,flush=True)
    plot_data(d)
    failures=controlled_failures(clean)
    failures.to_csv(OUT/'pruebas_errores.csv',index=False)
    print('Pruebas de errores:',failures.to_string(index=False),flush=True)
    paper_transition_example()
    expanding(X,I,y,tr)
    zero=lambda ix:np.zeros(len(ix),dtype=float)
    lin=linear_fit(X,I,y,tr)
    for name,func in [('Cero',zero),('Lineal',lin['predict'])]:
        for split,ix in [('TR',tr),('VA',va)]:
            experiments.append({'chapter':7,'model':name,'features':'20_retornos','split':split,
                                'device':'CPU','seed':None,**metrics(y[ix],func(ix))})
    # T4 requerida antes de cualquier entrenamiento neural y antes de abrir TE.
    gpu_info=gpu_evidence()
    runs=[];repeat=[]
    for kind in ['MLP','LSTM']:
        configs=[train_deep(kind,h,SEEDS[0],X,I,y,tr,va,tag='config') for h in HIDDENS]
        winner=min(configs,key=lambda r:r['rec']['VA_RMSE'])
        # Primera semilla original + dos semillas nuevas = tres repeticiones reales.
        repeated=[winner]+[train_deep(kind,winner['hidden'],s,X,I,y,tr,va,tag='repeticion') for s in SEEDS[1:]]
        rmses=[r['rec']['VA_RMSE'] for r in repeated]
        repeat.append({'red':kind,'hidden':winner['hidden'],'seeds':str(SEEDS),
                       'rmse_VA_media':np.mean(rmses),'rmse_VA_desv':np.std(rmses,ddof=1)})
        runs.extend(configs+repeated[1:])
    pd.DataFrame(repeat).to_csv(OUT/'repeticiones_semillas.csv',index=False)
    plot_curves(runs)
    # Elegir sistema con VA solamente. Cada profundo candidato es el mejor seed de sus 3 repeticiones.
    eligible={'Cero': {'kind':'Cero','predict':zero},'Lineal':lin}
    for kind in ['MLP','LSTM']:
        rr=[r for r in runs if r['kind']==kind]
        chosen=min(rr,key=lambda r:r['rec']['VA_RMSE']);eligible[kind]=chosen
    candidates={name:metrics(y[va],r['predict'](va)) for name,r in eligible.items()}
    chosen_name=min(candidates,key=lambda n:candidates[n]['RMSE'])
    chosen=eligible[chosen_name]
    print('Candidato elegido por VA:',chosen_name,candidates[chosen_name],flush=True)
    # Cap 11: igual familia/modelo con indicadores vs sin indicadores; mismas fechas.
    if chosen_name=='Cero':
        tech={'kind':'Cero','enhanced':True,'predict':zero}
    elif chosen_name=='Lineal':tech=linear_fit(X,I,y,tr,enhanced=True)
    else:
        tech=train_deep(chosen_name,chosen['hidden'],chosen['seed'],X,I,y,tr,va,True,'indicadores')
    compare=pd.DataFrame([{'version':'sin_indicadores',**metrics(y[va],chosen['predict'](va))},
                          {'version':'con_indicadores',**metrics(y[va],tech['predict'](va))}])
    compare.to_csv(OUT/'comparacion_indicadores_VA.csv',index=False)
    # Preservar TE: seleccionar entrada con VA antes de predecir sobre TE.
    if compare.loc[1,'RMSE']<compare.loc[0,'RMSE']:
        final=tech; feature_version='20_retornos_sma_dist_vol20'
    else:final=chosen;feature_version='20_retornos'
    pva=final['predict'](va)
    # Seleccionar regla en VA: max retorno neto y empate menor drawdown.
    rule_candidates=[]
    for delta in THRESHOLDS:
        plain=pva>delta
        filtered=plain & (m.iloc[va]['close_emit'].to_numpy() > m.iloc[va]['sma20'].to_numpy())
        for name,sign in [('sin_filtro',plain),('filtro_sma20',filtered)]:
            _,s=backtest(m.iloc[va].reset_index(drop=True),sign)
            rule_candidates.append({'delta':delta,'rule':name,**s})
    rules=pd.DataFrame(rule_candidates);rules.to_csv(OUT/'umbrales_VA.csv',index=False)
    best=rules.sort_values(['net_return','max_drawdown'],ascending=[False,False]).iloc[0]
    delta=float(best['delta']);use_filter=best['rule']=='filtro_sma20'
    dump_json('configuracion_congelada.json',{'selected_model':final['kind'],'base_VA_choice':chosen_name,
      'feature_version':feature_version,'use_sma_filter':bool(use_filter),'delta':delta,
      'fee_academic':.001,'capital_academic':100000,
      'test_not_used_for_selection':True,'chosen_by':'RMSE_VA y retorno neto VA (empate menor drawdown)'})
    # A PARTIR DE ESTE PUNTO TE ES CONSULTADO SOLO UNA VEZ.
    preds_all={}
    for name,r in [('Cero',eligible['Cero']),('Lineal',eligible['Lineal']),('Final',final)]:
        preds_all[name]={}
        for split,ix in [('TR',tr),('VA',va),('TE',te)]:
            p=r['predict'](ix);preds_all[name][split]=p
            experiments.append({'chapter':11,'model':name,'features':feature_version if name=='Final' else '20_retornos',
                'split':split,'device':gpu_info['GPU'] if r['kind'] in ('MLP','LSTM') else 'CPU',
                'seed':r.get('seed',None),**metrics(y[ix],p)})
    pte=preds_all['Final']['TE']
    te_meta=m.iloc[te].reset_index(drop=True)
    sig=pte>delta
    if use_filter:sig &= te_meta.close_emit.to_numpy()>te_meta.sma20.to_numpy()
    result=te_meta[['date_emit','date_target']].copy()
    result['actual_return']=y[te];result['predicted_return']=pte
    result['error_pred_minus_actual']=pte-y[te]
    result['signal']=np.where(sig,'BUY_OR_HOLD','CASH_OR_SELL')
    result.to_csv(OUT/'predicciones_TE.csv',index=False)
    strategy_log,strategy_stats=backtest(te_meta,sig)
    bh_log,bh_stats=backtest(te_meta,np.ones(len(te),dtype=bool),force_first='buyhold')
    cash_log,cash_stats=backtest(te_meta,np.zeros(len(te),dtype=bool))
    strategy_log.to_csv(OUT/'simulacion.csv',index=False)
    pd.DataFrame({'date':strategy_log.date_execution,'Estrategia':strategy_log.equity,
                  'BuyHold':bh_log.equity,'Efectivo':cash_log.equity}).to_csv(OUT/'patrimonios_comparados.csv',index=False)
    dump_json('resumen_trading_TE.json',{'strategy':strategy_stats,'buy_and_hold':bh_stats,'cash':cash_stats})
    fig,ax=plt.subplots(figsize=(9,4));ax.plot(strategy_log.date_execution,strategy_log.equity,label='Modelo/regla')
    ax.plot(bh_log.date_execution,bh_log.equity,label='Comprar y mantener')
    ax.plot(cash_log.date_execution,cash_log.equity,label='Efectivo')
    ax.legend();fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'patrimonio_TE.png',dpi=170);plt.close(fig)
    # Guardado final del modelo y escaladores para uso exclusivo de inferencia paper.
    import torch as _torch
    config={'kind':final['kind'],'enhanced':bool(final.get('enhanced',False)),
            'hidden':final.get('hidden',None),'seed':final.get('seed',None),
            'features':feature_version,'window':WINDOW,'asset':SYMBOL,
            'delta':delta,'use_sma_filter':bool(use_filter),
            'model_version':'v1-2026-11','trained_on_exchange':'MEXC',
            'execution_rule':'signal close t -> trade open t+1',
            'first_date':str(d.date.min()),'last_training_label_date':str(m.date_target.iloc[tr[-1]])}
    if final['kind'] in ('MLP','LSTM'):
        torch.save(final['model'].cpu().state_dict(),OUT/'modelo_final.pt')
        joblib.dump(final['scalers'],OUT/'escaladores.joblib')
    elif final['kind']=='Lineal':
        joblib.dump({'model':final['model'],'scaler':final['scaler']},OUT/'modelo_lineal.joblib')
    else:(OUT/'modelo_cero.txt').write_text('Pronóstico cero, sin parámetros.',encoding='utf-8')
    dump_json('contrato_modelo.json',config)
    # Pronóstico verdaderamente no observado, con modelo congelado.
    xf,if_,_,mf=make_samples(d,forecast_future=True)
    xf=xf[-1:];if_=if_[-1:]
    if final['kind']=='Cero':future=0.
    elif final['kind']=='Lineal':
        inp=np.c_[xf,if_] if final.get('enhanced') else xf
        future=float(final['model'].predict(final['scaler'].transform(inp))[0])
    else:
        sc=final['scalers'];xx=torch.tensor(sc['lag'].transform(xf),dtype=torch.float32)
        ii=torch.tensor(sc['indic'].transform(if_),dtype=torch.float32)
        final['model'].cpu().eval()
        with torch.no_grad():pred=float(final['model'](xx,ii if final['enhanced'] else None).item())
        future=float(sc['y'].inverse_transform([[pred]])[0,0])
    last=mf.iloc[-1]; signal=future>delta and (not use_filter or last.close_emit>last.sma20)
    pd.DataFrame([{'date_cutoff':last.date_emit,'date_next_period':last.date_target,
       'predicted_return':future,'signal':'BUY_OR_HOLD' if signal else 'CASH_OR_SELL',
       'actual_return':np.nan,'note':'Pendiente de observación; no evaluar anticipadamente.'}]).to_csv(OUT/'prediccion_futura.csv',index=False)
    pd.DataFrame(experiments).to_csv(OUT/'experimentos.csv',index=False)
    dump_json('ejecucion_completa.json',{'finish_utc':datetime.now(timezone.utc).isoformat(),
       'split':partitions,'VA_candidates':candidates,'chosen':config,'TE_strategy':strategy_stats,
       'TE_BH':bh_stats,'future_prediction':future, 'GPU':gpu_info,
       'warning':'Sin obligación matemática de superar 20%; NO optimizar sobre TE.'})
    print('ENTRENAMIENTO COMPLETO / ARTEFACTOS GENERADOS:',OUT,flush=True)
    print('Estadísticas TE:',strategy_stats,'Comprar y mantener:',bh_stats,flush=True)

if __name__=='__main__':
    try: main()
    except Exception as exc:
        OUT.mkdir(exist_ok=True)
        err={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'stage':'pipeline',
             'error':type(exc).__name__,'cause':str(exc),
             'corrective_action':'Revisar conexión/archivos; si GPU != T4 ejecutar en Colab T4. No generar cifras ficticias.',
             'verification':'NO EJECUTADO HASTA FINAL; pendiente de reintento'}
        existing=OUT/'bitacora_errores.csv'
        pd.DataFrame([err]).to_csv(existing,mode='a',header=not existing.exists(),index=False)
        print('DETENIDO SIN FABRICAR RESULTADOS:',err,file=sys.stderr)
        raise
