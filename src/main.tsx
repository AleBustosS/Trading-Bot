import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Activity, ArrowDownRight, ArrowUpRight, Bitcoin, ChartNoAxesCombined, CircleDollarSign,
  ClipboardList, FlaskConical, Pause, Play, RotateCcw, ShieldCheck, Square, Wallet,
} from 'lucide-react';
import { change, DEMO_CANDLES, fullDate, INITIAL_CAPITAL, INITIAL_VISIBLE_CANDLES, price, signedPercent } from './demo';
import { PriceChart } from './PriceChart';
import './styles.css';

type RunState = 'Lista' | 'En curso' | 'En pausa' | 'Detenida' | 'Finalizada';
type Run = { status: RunState; visible: number };
type Period = 7 | 30 | 90;

const INITIAL_RUN: Run = { status: 'Lista', visible: INITIAL_VISIBLE_CANDLES };
const periods: Period[] = [7, 30, 90];
const ADVANCE_MS = 1800;
const statusText: Record<RunState, string> = {
  Lista: 'Inicia para recorrer las velas de demostración.',
  'En curso': 'La gráfica incorpora una vela por paso.',
  'En pausa': 'Reanuda para continuar desde la última vela.',
  Detenida: 'Inicia para continuar o reinicia el recorrido.',
  Finalizada: 'Reinicia para reproducir la muestra de nuevo.',
};

function Dashboard() {
  const [run, setRun] = useState<Run>(INITIAL_RUN);
  const [period, setPeriod] = useState<Period>(30);

  useEffect(() => {
    if (run.status !== 'En curso') return;
    const timer = window.setInterval(() => {
      setRun((before) => {
        if (before.status !== 'En curso') return before;
        const visible = Math.min(before.visible + 1, DEMO_CANDLES.length);
        return { visible, status: visible === DEMO_CANDLES.length ? 'Finalizada' : 'En curso' };
      });
    }, ADVANCE_MS);
    return () => window.clearInterval(timer);
  }, [run.status]);

  const latest = DEMO_CANDLES[run.visible - 1];
  const dailyChange = change(DEMO_CANDLES[run.visible - 2].close, latest.close);
  const DailyArrow = dailyChange >= 0 ? ArrowUpRight : ArrowDownRight;
  const isRunning = run.status === 'En curso';
  const replayTotal = DEMO_CANDLES.length - INITIAL_VISIBLE_CANDLES;
  const replayPosition = run.visible - INITIAL_VISIBLE_CANDLES;
  const shownCandles = DEMO_CANDLES.slice(run.visible - period, run.visible);

  return (
    <>
      <header className="topbar">
        <div className="shell topbar-inner">
          <a className="brand" href="#inicio">
            <span className="brand-icon"><ChartNoAxesCombined size={20} aria-hidden="true" /></span>
            <span>Paper Trading</span>
            <span className="version">v0.01</span>
          </a>
          <nav aria-label="Navegación principal">
            <a href="#mercado">Mercado</a>
            <a href="#actividad">Actividad</a>
          </nav>
          <span className="mode"><FlaskConical size={15} aria-hidden="true" /> Modo Paper</span>
        </div>
      </header>

      <main className="shell" id="inicio">
        <section className="intro" aria-labelledby="title">
          <div>
            <h1 id="title">Panel de operación</h1>
            <p>Explora BTC/USDT y controla la reproducción de velas de demostración.</p>
          </div>
          <div className="feed-meta"><span className="feed-dot" /> Datos de demostración</div>
        </section>

        <section aria-label="Resumen de mercado y cuenta" className="metrics">
          <article className="metric">
            <span className="metric-label"><Bitcoin size={17} aria-hidden="true" /> Precio BTC/USDT</span>
            <strong>{price(latest.close)} <small>USDT</small></strong>
            <span className={`metric-note ${dailyChange >= 0 ? 'positive' : 'negative'}`}>
              <DailyArrow size={15} aria-hidden="true" /> {signedPercent(dailyChange)} <span className="muted">última vela</span>
            </span>
          </article>
          <article className="metric">
            <span className="metric-label"><Wallet size={17} aria-hidden="true" /> Patrimonio virtual</span>
            <strong>{price(INITIAL_CAPITAL)} <small>USDT</small></strong>
            <span className="metric-note muted">Capital inicial</span>
          </article>
          <article className="metric">
            <span className="metric-label"><CircleDollarSign size={17} aria-hidden="true" /> Efectivo disponible</span>
            <strong>{price(INITIAL_CAPITAL)} <small>USDT</small></strong>
            <span className="metric-note muted">Saldo de la cuenta Paper</span>
          </article>
          <article className="metric">
            <span className="metric-label"><Activity size={17} aria-hidden="true" /> Posición abierta</span>
            <strong>0.0000 <small>BTC</small></strong>
            <span className="metric-note muted">Sin exposición</span>
          </article>
        </section>

        <div className="workspace">
          <section className="panel market" id="mercado" aria-labelledby="market-title">
            <div className="panel-head market-head">
              <div className="asset">
                <span className="asset-icon"><Bitcoin size={23} aria-hidden="true" /></span>
                <div><h2 id="market-title">BTC/USDT</h2><p>Bitcoin · Cierres diarios en UTC</p></div>
              </div>
              <div className="range" role="group" aria-label="Periodo de la gráfica">
                {periods.map((days) => (
                  <button key={days} type="button" aria-pressed={days === period} onClick={() => setPeriod(days)}>
                    {days}D
                  </button>
                ))}
              </div>
            </div>
            <PriceChart key={period} candles={shownCandles} />
          </section>

          <aside className="side" aria-label="Controles y decisiones">
            <section className="panel runner" aria-labelledby="run-title">
              <div className="panel-head runner-head">
                <h2 id="run-title">Control de sesión</h2>
                <span className={`status ${isRunning ? 'running' : ''}`} role="status"><span />{run.status}</span>
              </div>
              <p>{statusText[run.status]}</p>
              <div className="progress-label">
                <label htmlFor="demo-progress">Velas reproducidas</label>
                <span>{replayPosition} / {replayTotal}</span>
              </div>
              <progress id="demo-progress" value={replayPosition} max={replayTotal} />
              <div className="controls">
                <button className="primary" type="button" disabled={isRunning || run.status === 'Finalizada'} onClick={() => setRun((before) => ({ ...before, status: 'En curso' }))}>
                  <Play size={16} aria-hidden="true" /> {run.status === 'En pausa' ? 'Reanudar' : 'Iniciar demo'}
                </button>
                <button className="icon-button" type="button" aria-label="Pausar demo" title="Pausar demo" disabled={!isRunning} onClick={() => setRun((before) => ({ ...before, status: 'En pausa' }))}>
                  <Pause size={16} aria-hidden="true" />
                </button>
                <button className="icon-button" type="button" aria-label="Detener demo" title="Detener demo" disabled={!isRunning && run.status !== 'En pausa'} onClick={() => setRun((before) => ({ ...before, status: 'Detenida' }))}>
                  <Square size={15} aria-hidden="true" />
                </button>
                <button className="icon-button" type="button" aria-label="Reiniciar demo" title="Reiniciar demo" disabled={run === INITIAL_RUN} onClick={() => setRun(INITIAL_RUN)}>
                  <RotateCcw size={16} aria-hidden="true" />
                </button>
              </div>
            </section>

            <section className="panel signals" aria-labelledby="decision-title">
              <div className="panel-head"><h2 id="decision-title">Decisión del agente</h2><ShieldCheck size={18} aria-hidden="true" /></div>
              <dl>
                <div><dt>Última vela</dt><dd>{fullDate(latest.date)}</dd></div>
                <div><dt>Pronóstico</dt><dd>Pendiente de integración</dd></div>
                <div><dt>Acción propuesta</dt><dd>Sin propuesta</dd></div>
                <div><dt>Validación de riesgo</dt><dd>Sin evaluar</dd></div>
              </dl>
            </section>
          </aside>
        </div>

        <section className="panel activity-panel" id="actividad" aria-labelledby="activity-title">
          <div className="panel-head"><h2 id="activity-title">Historial de operaciones</h2><span className="count">0 operaciones</span></div>
          <div className="empty">
            <span className="empty-icon"><ClipboardList size={21} aria-hidden="true" /></span>
            <div><strong>Sin operaciones registradas</strong><p>En esta versión la demo reproduce precios de muestra.</p></div>
          </div>
        </section>

        <footer>Deep Learning para Finanzas</footer>
      </main>
    </>
  );
}

createRoot(document.getElementById('root')!).render(<StrictMode><Dashboard /></StrictMode>);
