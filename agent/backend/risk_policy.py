"""Shared long-only paper execution policy. No exchange order interface."""
import math
CAPITAL=100000.; FEE=.001; SLIP=.0005; STOP=.02; TAKE=.04; RISK=.01; EXPOSURE=.25; DELTA=.001

def size(cash, equity, price, step=.000001):
    fill=price*(1+SLIP)
    loss=fill*(1+FEE)-fill*(1-STOP)*(1-SLIP)*(1-FEE)
    return max(0,math.floor(min(cash/(fill*(1+FEE)),equity*EXPOSURE/fill,equity*RISK/loss)/step)*step)

def exit_signal(open_price, entry, forecast):
    if open_price<=entry*(1-STOP):return 'STOP_LOSS'
    if open_price>=entry*(1+TAKE):return 'TAKE_PROFIT'
    if forecast<=DELTA:return 'INVALIDACION'
    return None
