export type Candle = { date: string; close: number };

export const INITIAL_CAPITAL = 50_000;
export const INITIAL_VISIBLE_CANDLES = 90;

const DAY = 86_400_000;
const FIRST_DAY = Date.UTC(2026, 7, 14);
const anchors = [
  54_575, 55_980, 54_900, 56_620, 58_900, 57_125, 59_640,
  60_600, 59_180, 61_950, 60_470, 62_080, 64_500, 63_770,
  66_420, 65_090, 66_820, 68_150, 67_432.80,
];
const nextCloses = [
  67_945.20, 68_080.31, 67_680.66, 67_360.21, 68_200.23,
  68_574.11, 69_009.50, 68_639.33, 69_312.48, 69_140.14,
  69_887.60, 69_445.18,
];

function candle(index: number, close: number): Candle {
  return {
    date: new Date(FIRST_DAY + index * DAY).toISOString(),
    close: Math.round(close * 100) / 100,
  };
}

const history = Array.from({ length: INITIAL_VISIBLE_CANDLES }, (_, index) => {
  const scaled = (index / (INITIAL_VISIBLE_CANDLES - 1)) * (anchors.length - 1);
  const left = Math.floor(scaled);
  const right = Math.min(left + 1, anchors.length - 1);
  const phase = scaled - left;
  const close = anchors[left] + (anchors[right] - anchors[left]) * phase;
  const variation = Math.sin(phase * Math.PI) * Math.sin(index * 2.15) * 425;
  return candle(index, close + variation);
});

export const DEMO_CANDLES = [
  ...history,
  ...nextCloses.map((close, index) => candle(INITIAL_VISIBLE_CANDLES + index, close)),
];

const moneyFormat = new Intl.NumberFormat('es-MX', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const dateFormat = new Intl.DateTimeFormat('es-MX', {
  day: 'numeric', month: 'short', timeZone: 'UTC',
});
const fullDateFormat = new Intl.DateTimeFormat('es-MX', {
  day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
});

export function price(value: number) {
  return moneyFormat.format(value);
}

export function shortDate(date: string) {
  return dateFormat.format(new Date(date));
}

export function fullDate(date: string) {
  return fullDateFormat.format(new Date(date));
}

export function change(from: number, to: number) {
  return (to / from - 1) * 100;
}

export function signedPercent(value: number) {
  return `${value > 0 ? '+' : ''}${value.toFixed(2)}%`;
}
