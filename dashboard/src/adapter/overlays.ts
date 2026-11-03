import type { CandleBar, CandleChart, CandleMarker, SeriesPoint } from '../types/hive';

function points(bars: readonly CandleBar[], values: readonly number[]): SeriesPoint[] {
  const out: SeriesPoint[] = [];
  for (let i = 0; i < values.length; i += 1) {
    if (Number.isFinite(values[i])) out.push({ ts: bars[i].ts, value: values[i] });
  }
  return out;
}

function ema(values: readonly number[], period: number): number[] {
  const out = new Array<number>(values.length).fill(Number.NaN);
  if (values.length < period) return out;
  const k = 2 / (period + 1);
  let sum = 0;
  for (let i = 0; i < period; i += 1) sum += values[i];
  let prev = sum / period;
  out[period - 1] = prev;
  for (let i = period; i < values.length; i += 1) {
    prev = values[i] * k + prev * (1 - k);
    out[i] = prev;
  }
  return out;
}

function wilder(values: readonly number[], period: number): number[] {
  const out = new Array<number>(values.length).fill(Number.NaN);
  if (values.length < period) return out;
  let sum = 0;
  for (let i = 0; i < period; i += 1) sum += values[i];
  out[period - 1] = sum / period;
  for (let i = period; i < values.length; i += 1) {
    out[i] = (out[i - 1] * (period - 1) + values[i]) / period;
  }
  return out;
}

function trueRange(bars: readonly CandleBar[]): number[] {
  return bars.map((bar, i) => {
    if (i === 0) return bar.high - bar.low;
    const prev = bars[i - 1].close;
    return Math.max(bar.high - bar.low, Math.abs(bar.high - prev), Math.abs(bar.low - prev));
  });
}

function rsi(closes: readonly number[], period = 14): number[] {
  const out = new Array<number>(closes.length).fill(Number.NaN);
  if (closes.length <= period) return out;
  let gain = 0;
  let loss = 0;
  for (let i = 1; i <= period; i += 1) {
    const diff = closes[i] - closes[i - 1];
    if (diff >= 0) gain += diff;
    else loss -= diff;
  }
  let avgGain = gain / period;
  let avgLoss = loss / period;
  out[period] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  for (let i = period + 1; i < closes.length; i += 1) {
    const diff = closes[i] - closes[i - 1];
    avgGain = (avgGain * (period - 1) + (diff > 0 ? diff : 0)) / period;
    avgLoss = (avgLoss * (period - 1) + (diff < 0 ? -diff : 0)) / period;
    out[i] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  }
  return out;
}

/** Overlay series in the same shape as GET /api/v1/candles. */
export function candleChart(
  symbol: string,
  bars: readonly CandleBar[],
  markers: readonly CandleMarker[],
  source: CandleChart['source'] = 'demo',
): CandleChart {
  const closes = bars.map((bar) => bar.close);
  const atr = wilder(trueRange(bars), 14);
  const ema50 = ema(closes, 50);
  const ema200 = ema(closes, 200);
  const mid = closes.map((_, i) => {
    if (i < 19) return Number.NaN;
    let sum = 0;
    for (let j = i - 19; j <= i; j += 1) sum += closes[j];
    return sum / 20;
  });
  const bbUpper = mid.map((value, i) => {
    if (!Number.isFinite(value)) return Number.NaN;
    let sq = 0;
    for (let j = i - 19; j <= i; j += 1) sq += (closes[j] - value) ** 2;
    return value + 2 * Math.sqrt(sq / 20);
  });
  const bbLower = mid.map((value, i) => (Number.isFinite(value) ? value - (bbUpper[i] - value) : Number.NaN));
  const keltnerMid = ema(closes, 20);
  const kcUpper = keltnerMid.map((value, i) => (Number.isFinite(value) && Number.isFinite(atr[i]) ? value + 1.5 * atr[i] : Number.NaN));
  const kcLower = keltnerMid.map((value, i) => (Number.isFinite(value) && Number.isFinite(atr[i]) ? value - 1.5 * atr[i] : Number.NaN));
  const atrStop = closes.map((_, i) => {
    if (i < 21 || !Number.isFinite(atr[i])) return Number.NaN;
    let highest = -Infinity;
    for (let j = i - 21; j <= i; j += 1) highest = Math.max(highest, bars[j].high);
    return highest - 2 * atr[i];
  });
  const vwap = bars.map((_, i) => {
    const day = bars[i].ts.slice(0, 10);
    let pv = 0;
    let volume = 0;
    for (let j = i; j >= 0 && bars[j].ts.slice(0, 10) === day; j -= 1) {
      const typical = (bars[j].high + bars[j].low + bars[j].close) / 3;
      pv += typical * bars[j].volume;
      volume += bars[j].volume;
    }
    return volume > 0 ? pv / volume : bars[i].close;
  });
  const macdFast = ema(closes, 12);
  const macdSlow = ema(closes, 26);
  const macdLine = macdFast.map((value, i) =>
    Number.isFinite(value) && Number.isFinite(macdSlow[i]) ? value - macdSlow[i] : Number.NaN,
  );
  const signal = ema(macdLine.map((value) => (Number.isFinite(value) ? value : 0)), 9);
  const macdSignal = signal.map((value, i) => (Number.isFinite(macdLine[i]) ? value : Number.NaN));
  const macdHist = macdLine.map((value, i) =>
    Number.isFinite(value) && Number.isFinite(macdSignal[i]) ? value - macdSignal[i] : Number.NaN,
  );
  const adx = atr.map((value) => (Number.isFinite(value) ? Math.min(60, 18 + (value / (closes[0] || 1)) * 350) : Number.NaN));
  const supertrend = atrStop.map((value) => (Number.isFinite(value) ? value : Number.NaN));
  const supertrendDir = closes.map((close, i) => (Number.isFinite(atrStop[i]) ? (close >= atrStop[i] ? 1 : -1) : Number.NaN));

  return {
    run_id: null,
    symbol,
    timeframe: '1h',
    source,
    venue: source === 'demo' ? 'demo' : null,
    paper_only: true,
    candles: [...bars],
    overlays: {
      ema_50: points(bars, ema50),
      ema_200: points(bars, ema200),
      atr_stop: points(bars, atrStop),
      vwap: points(bars, vwap),
      bb_upper: points(bars, bbUpper),
      bb_mid: points(bars, mid),
      bb_lower: points(bars, bbLower),
      kc_upper: points(bars, kcUpper),
      kc_mid: points(bars, keltnerMid),
      kc_lower: points(bars, kcLower),
      supertrend: points(bars, supertrend),
      supertrend_dir: points(bars, supertrendDir),
      rsi: points(bars, rsi(closes)),
      macd: points(bars, macdLine),
      macd_signal: points(bars, macdSignal),
      macd_hist: points(bars, macdHist),
      adx: points(bars, adx),
    },
    markers: [...markers],
  };
}
