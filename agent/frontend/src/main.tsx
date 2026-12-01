import React, {useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
type Status={status:{running:string;cash:number;quantity:number;last_equity:number};last_decision?:{candle:string;forecast:number;proposed:string;final_action:string;justification:string;latency_ms:number;equity:number}|null;symbol:string;risk:{max_exposure:number;max_daily_loss:number;max_age_hours:number;stop_loss:number;take_profit:number;risk_per_trade:number;fee:number;slippage:number};mode:string;real_orders_enabled:boolean};
function App(){
 const [key,setKey]=useState(''),[logged,setLogged]=useState(false),[status,setStatus]=useState<Status|null>(null);
 const [events,setEvents]=useState<Array<{time_utc:string;kind:string;message:string}>>([]);
 const [message,setMessage]=useState('Inicia sesión con la clave de backend. Ninguna orden es real.');
 async function call(path:string,method='GET',payload?:unknown){
  const r=await fetch('/api'+path,{method,credentials:'include',headers:{'Content-Type':'application/json'},body:payload?JSON.stringify(payload):undefined});
  const txt=await r.json();if(!r.ok)throw new Error(txt.detail || 'Error del servidor');return txt;
 }
 async function login(e:React.FormEvent){e.preventDefault();try{await call('/login','POST',{key});setKey('');setLogged(true);await refresh();setMessage('Sesión autenticada: modo PAPER');}catch(ex){setMessage(String(ex));setKey('');}}
 async function refresh(){try{const [s,ev]=await Promise.all([call('/status'),call('/events')]);setStatus(s);setEvents(ev);}catch(ex){setMessage(String(ex));setLogged(false);}}
 async function control(name:'start'|'pause'|'stop'|'cycle'){try{const res=await call('/'+name,'POST',{confirm:true});setMessage(JSON.stringify(res));await refresh();}catch(ex){setMessage(String(ex));await refresh();}}
 useEffect(()=>{if(!logged)return;const n=window.setInterval(refresh,15000);return()=>window.clearInterval(n)},[logged]);
 return <main className="shell">
  <header><div className="brand">BUSTOS <span>×</span> HORTA <small>LAB FINANCIERO</small></div><strong className="pill">SIMULACIÓN • SIN ÓRDENES REALES</strong></header>
  <section className="intro"><p className="eyebrow">Deep Learning + Ollama local + MEXC</p><h1>Agente financiero<br/><em>modo Paper.</em></h1><p>BTC / USDT · Modelo entrenado en Colab T4 · Riesgo determinista y trazabilidad en SQLite</p></section>
  {!logged?<form onSubmit={login} className="login"><label htmlFor="secret">Clave de acceso privada</label><div><input id="secret" type="password" autoComplete="off" value={key} onChange={e=>setKey(e.target.value)} placeholder="Clave almacenada en el servidor" required/><button>Entrar</button></div><p>La sesión usa una cookie HttpOnly. La clave no se guarda en el navegador.</p></form>:
   <><div className="controls"><button onClick={()=>control('start')}>▶ Iniciar</button><button onClick={()=>control('pause')}>Ⅱ Pausar</button><button className="danger" onClick={()=>control('stop')}>■ Detener</button><button className="outline" onClick={()=>control('cycle')}>Procesar vela</button></div>
   <div className="stats"><article><label>Estado</label><strong>{status?.status.running||'—'}</strong></article><article><label>Patrimonio simulado</label><strong>{status?.status.last_equity.toLocaleString('en-US',{minimumFractionDigits:2})||'—'} <small>USDT</small></strong></article><article><label>Efectivo</label><strong>{status?.status.cash.toFixed(2)||'—'}</strong></article><article><label>BTC en cartera</label><strong>{status?.status.quantity.toFixed(7)||'—'}</strong></article></div>
   <div className="columns"><article className="panel"><h2>Última decisión</h2><dl><dt>Vela</dt><dd>{status?.last_decision?.candle||'Sin decisiones'}</dd><dt>Pronóstico</dt><dd>{status?.last_decision? (status.last_decision.forecast*100).toFixed(3)+'%':'—'}</dd><dt>Acción propuesta</dt><dd>{status?.last_decision?.proposed||'—'}</dd><dt>Acción Paper</dt><dd>{status?.last_decision?.final_action||'—'}</dd><dt>Motivo</dt><dd>{status?.last_decision?.justification||'—'}</dd><dt>Latencia Ollama</dt><dd>{status?.last_decision?.latency_ms?.toFixed(1)||'—'} ms</dd></dl></article>
   <article className="panel"><h2>Controles de riesgo</h2><p>Exposición máxima: <b>{status?status.risk.max_exposure*100:0}%</b></p><p>Pérdida diaria máxima: <b>{status?status.risk.max_daily_loss*100:0}%</b></p><p>Antigüedad máxima del dato: <b>{status?.risk.max_age_hours} h</b></p><p>Stop loss: <b>2%</b> · Take profit: <b>4%</b> (revisión diaria)</p><p>Riesgo objetivo: 1% · Comisión: 0.1% · Deslizamiento: 0.05%</p><p className="secure">Las reglas no pueden ser modificadas por el LLM. Detener no liquida la posición.</p></article></div>
   <section className="panel"><h2>Bitácora de eventos</h2>{events.length?events.map((x,i)=><p key={i} className="log"><time>{x.time_utc.slice(0,19)}</time><b>{x.kind}</b>{x.message}</p>):<p>Sin eventos registrados.</p>}</section>
   </>}
  <footer role="status">{message}</footer><p className="credits">Alejandra Bustos Sánchez · Proyecto académico · No es asesoría financiera</p>
 </main>
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
