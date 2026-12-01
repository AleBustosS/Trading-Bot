from datetime import datetime,timedelta,timezone
from pathlib import Path
import sys
import numpy as np,pandas as pd,pytest
from src.finance_core import audit,engineer,make_samples,time_split,DataError,controlled_failures,backtest,validate_shapes

def fixtures(n=1605):
    # DATOS SINTÉTICOS, EXCLUSIVOS PARA TESTS; NO son resultados del mercado.
    dates=pd.date_range('2021-01-01',periods=n,freq='D',tz='UTC')
    p=100*np.exp(.0001*np.arange(n)+.007*np.sin(np.arange(n)/20))
    return pd.DataFrame({'date':dates,'open':p*.999,'high':p*1.02,'low':p*.98,'close':p,'volume':np.ones(n)})

def test_feature_dates_no_leakage():
    d=engineer(fixtures());X,I,y,m=make_samples(d)
    assert len(X)>=1500 and X.shape[1]==20
    assert (m['date_emit']<m['date_target']).all()
    assert (m['date_input_start']<=m['date_emit']).all()
    assert np.isclose(y[0],d['r'].iloc[21]);assert np.isclose(X[0,-1],d['r'].iloc[20])
    tr,va,te=time_split(len(y));assert m.date_target.iloc[tr[-1]]<m.date_target.iloc[va[0]]
    assert m.date_target.iloc[va[-1]]<m.date_target.iloc[te[0]]

def test_four_errors():
    df=fixtures(); out=controlled_failures(df)
    assert len(out)==4
    assert (out.respuesta=='DETENIDO').sum()==2
    assert (out.respuesta=='RECUPERADO').sum()==2

def test_backward_no_fill_and_audit():
    d=fixtures();d.loc[4,'close']=-2
    clean,rep=audit(d);assert rep['precios_invalidos']==1
    assert len(clean)==len(d)-1
    assert pd.isna(engineer(clean)['vol20'].iloc[0])

def test_missing_dimensions():
    with pytest.raises(DataError,match='Dimensiones'):
        validate_shapes(np.zeros((2,19)),np.zeros(2))

def test_backtest_fees_and_buyhold():
    d=engineer(fixtures());X,I,y,m=make_samples(d)
    l,s=backtest(m.iloc[:6],np.ones(6,dtype=bool),fee=.001)
    assert s['operations']==2 # comprar primero y vender último cierre
    assert s['closed_trades']==1
    assert s['fees_total']>0
    assert (l['equity']>=0).all()
