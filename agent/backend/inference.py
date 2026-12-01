"""Predicción local; usa pesos/escaladores de la práctica sin reentrenar."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from src.finance_core import engineer, make_samples, DataError

class Predictor:
    def __init__(self, folder):
        self.folder=Path(folder)
        f=self.folder/'contrato_modelo.json'
        if not f.exists():raise DataError('No existe modelo entrenado. Ejecute primero la práctica en Colab T4.')
        self.cfg=json.loads(f.read_text(encoding='utf-8'))
        self.kind=self.cfg['kind'];self.enhanced=bool(self.cfg['enhanced'])
        if self.kind=='Lineal':self.obj=joblib.load(self.folder/'modelo_lineal.joblib')
        elif self.kind in ('MLP','LSTM'):
            import torch
            from src.entrenar import MLPN, LSTMN
            self.torch=torch
            self.scalers=joblib.load(self.folder/'escaladores.joblib')
            h=int(self.cfg['hidden'])
            self.net=MLPN(20+(2 if self.enhanced else 0),h) if self.kind=='MLP' else LSTMN(h,2 if self.enhanced else 0)
            self.net.load_state_dict(torch.load(self.folder/'modelo_final.pt',map_location='cpu',weights_only=True));self.net.eval()
    def predict(self,df):
        d=engineer(df)
        x,i,_,meta=make_samples(d,forecast_future=True)
        x=x[-1:];i=i[-1:]
        if self.kind=='Cero':pred=0.
        elif self.kind=='Lineal':
            arr=np.c_[x,i] if self.enhanced else x
            pred=float(self.obj['model'].predict(self.obj['scaler'].transform(arr))[0])
        else:
            torch=self.torch;sc=self.scalers
            xx=torch.tensor(sc['lag'].transform(x),dtype=torch.float32)
            ii=torch.tensor(sc['indic'].transform(i),dtype=torch.float32)
            with torch.no_grad():z=float(self.net(xx,ii if self.enhanced else None).item())
            pred=float(sc['y'].inverse_transform([[z]])[0,0])
        if not np.isfinite(pred):raise DataError('Predicción no finita')
        return {'forecast':pred,'close':float(d['close'].iloc[-1]),
                'sma20':float(d['sma20'].iloc[-1]),'vol20':float(d['vol20'].iloc[-1]),
                'date':str(d['date'].iloc[-1].date()),'delta':float(self.cfg['delta']),
                'use_filter':bool(self.cfg['use_sma_filter'])}
