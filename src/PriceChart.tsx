import { useState } from 'react';
import type { KeyboardEvent, PointerEvent } from 'react';
import { change, price, shortDate, signedPercent } from './demo';
import type { Candle } from './demo';

const VIEW_WIDTH = 760;
const VIEW_HEIGHT = 258;
const PLOT = { top: 14, right: 697, bottom: 224, left: 2 };

export function PriceChart({ candles }: { candles: Candle[] }) {
  const [selected, setSelected] = useState<number | null>(null);
  const values = candles.map(({ close }) => close);
  const span = Math.max(100, Math.max(...values) - Math.min(...values));
  const step = span > 9000 ? 4000 : span > 4500 ? 2000 : span > 1500 ? 1000 : 500;
  const low = Math.floor((Math.min(...values) - span * 0.08) / step) * step;
  const high = Math.ceil((Math.max(...values) + span * 0.08) / step) * step;
  const xAt = (index: number) => PLOT.left + index * (PLOT.right - PLOT.left) / (candles.length - 1);
  const yAt = (value: number) => PLOT.bottom - (value - low) * (PLOT.bottom - PLOT.top) / (high - low);
  const ticks = Array.from({ length: (high - low) / step + 1 }, (_, i) => low + i * step);
  const points = candles.map(({ close }, index) => `${xAt(index)},${yAt(close)}`);
  const dateLabels = Array.from({ length: 5 }, (_, index) => Math.round(index * (candles.length - 1) / 4));
  const last = candles.length - 1;
  const marker = selected ?? last;
  const hovered = candles[Math.min(marker, last)];
  const markerX = xAt(Math.min(marker, last));

  function move(event: PointerEvent<SVGSVGElement>) {
    const svg = event.currentTarget;
    const transform = svg.getScreenCTM();
    if (!transform) return;
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(transform.inverse());
    const index = Math.round((point.x - PLOT.left) * last / (PLOT.right - PLOT.left));
    setSelected(Math.min(last, Math.max(0, index)));
  }

  function navigate(event: KeyboardEvent<SVGSVGElement>) {
    if (event.key === 'Escape') {
      setSelected(null);
      return;
    }
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    const movement = event.key === 'ArrowLeft' ? -1 : 1;
    setSelected(Math.min(last, Math.max(0, marker + movement)));
  }

  return (
    <>
      <div className="chart-summary">
        <div className="chart-price">{price(hovered.close)} <span>USDT</span></div>
        <span className="chart-caption">
          {selected === null
            ? `${signedPercent(change(values[0], values[last]))} en el periodo`
            : shortDate(hovered.date)}
        </span>
      </div>
      <svg
        className="price-chart"
        viewBox={`0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}`}
        role="img"
        aria-label={`Gráfica: ${shortDate(hovered.date)}, ${price(hovered.close)} USDT. Usa las flechas para recorrer fechas.`}
        tabIndex={0}
        onPointerMove={move}
        onPointerLeave={() => setSelected(null)}
        onKeyDown={navigate}
        onBlur={() => setSelected(null)}
      >
        <defs>
          <linearGradient id="price-fill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#4bdab1" stopOpacity=".25" />
            <stop offset="100%" stopColor="#4bdab1" stopOpacity=".015" />
          </linearGradient>
        </defs>
        {ticks.map((value) => (
          <g key={value}>
            <line x1={PLOT.left} x2={PLOT.right} y1={yAt(value)} y2={yAt(value)} className="chart-grid" />
            <text x={PLOT.right + 12} y={yAt(value) + 4} className="chart-axis">
              {new Intl.NumberFormat('es-MX').format(value)}
            </text>
          </g>
        ))}
        <polygon points={`${PLOT.left},${PLOT.bottom} ${points.join(' ')} ${PLOT.right},${PLOT.bottom}`} fill="url(#price-fill)" />
        <polyline points={points.join(' ')} className="chart-line" />
        {selected !== null && (
          <line x1={markerX} x2={markerX} y1={PLOT.top} y2={PLOT.bottom} className="chart-marker-line" />
        )}
        <circle cx={markerX} cy={yAt(hovered.close)} r="5" className="chart-marker" />
        {dateLabels.map((index, labelIndex) => (
          <text
            key={index}
            x={xAt(index)}
            y={VIEW_HEIGHT - 6}
            className="chart-axis"
            textAnchor={labelIndex === 0 ? 'start' : labelIndex === 4 ? 'end' : 'middle'}
          >
            {shortDate(candles[index].date)}
          </text>
        ))}
      </svg>
    </>
  );
}
