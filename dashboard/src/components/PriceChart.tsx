import { useEffect, useRef, useState, type ReactNode } from 'react';
import {
  LineStyle,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type LogicalRange,
  type SeriesMarker,
  type UTCTimestamp,
} from 'lightweight-charts';
import { pct, px } from '../adapter/format';
import type { CandleChart, SeriesPoint } from '../types/hive';
import { CHART_SYMBOLS } from '../types/hive';
import { chartOptions } from './chartTheme';

interface Overlays {
  ema50: boolean;
  ema200: boolean;
  atrStop: boolean;
  vwap: boolean;
  bands: boolean;
  supertrend: boolean;
  rsi: boolean;
  macd: boolean;
  adx: boolean;
}

const HERO: Overlays = {
  ema50: true,
  ema200: true,
  atrStop: true,
  vwap: false,
  bands: false,
  supertrend: false,
  rsi: true,
  macd: false,
  adx: false,
};

const TOGGLES: Array<{ key: keyof Overlays; label: string }> = [
  { key: 'ema50', label: 'EMA50' },
  { key: 'ema200', label: 'EMA200' },
  { key: 'atrStop', label: 'ATR STOP' },
  { key: 'vwap', label: 'VWAP' },
  { key: 'bands', label: 'BB / KC' },
  { key: 'supertrend', label: 'SUPERTREND' },
  { key: 'rsi', label: 'RSI' },
  { key: 'macd', label: 'MACD' },
  { key: 'adx', label: 'ADX' },
];

function unix(ts: string): UTCTimestamp {
  return Math.floor(new Date(ts).getTime() / 1000) as UTCTimestamp;
}

function line(chart: IChartApi, color: string, style?: LineStyle, width = 2) {
  return chart.addLineSeries({
    color,
    lineWidth: width as 1 | 2 | 3 | 4,
    lineStyle: style,
    priceLineVisible: false,
    lastValueVisible: false,
    crosshairMarkerVisible: false,
  });
}

function setLine(series: ISeriesApi<'Line'>, data: readonly SeriesPoint[]) {
  series.setData(data.map((point) => ({ time: unix(point.ts), value: point.value })));
}

function bindRange(charts: IChartApi[]) {
  let applying = false;
  const offs = charts.map((chart) => {
    const handler = (range: LogicalRange | null) => {
      if (!range || applying) return;
      applying = true;
      for (const other of charts) {
        if (other !== chart) other.timeScale().setVisibleLogicalRange(range);
      }
      applying = false;
    };
    chart.timeScale().subscribeVisibleLogicalRangeChange(handler);
    return () => chart.timeScale().unsubscribeVisibleLogicalRangeChange(handler);
  });
  return () => offs.forEach((off) => off());
}

export function PriceChart({
  charts,
  initial = 'BTC/USD',
}: {
  charts: Partial<Record<(typeof CHART_SYMBOLS)[number], CandleChart>>;
  initial?: (typeof CHART_SYMBOLS)[number];
}) {
  const priceRef = useRef<HTMLDivElement>(null);
  const rsiRef = useRef<HTMLDivElement>(null);
  const macdRef = useRef<HTMLDivElement>(null);
  const adxRef = useRef<HTMLDivElement>(null);
  const [symbol, setSymbol] = useState<(typeof CHART_SYMBOLS)[number]>(initial);
  const [overlays, setOverlays] = useState<Overlays>(HERO);
  const chart = charts[symbol];
  const candles = chart?.candles ?? [];
  const last = candles[candles.length - 1];
  const prev = candles[Math.max(0, candles.length - 25)];
  const change = last && prev ? last.close / prev.close - 1 : 0;

  useEffect(() => {
    if (!priceRef.current || !chart || chart.candles.length === 0) return;
    const created: IChartApi[] = [];
    const make = (node: HTMLDivElement) => {
      const next = createChart(node, chartOptions());
      created.push(next);
      return next;
    };
    const price = make(priceRef.current);
    const series = price.addCandlestickSeries({
      upColor: '#3dbe8b',
      downColor: '#e25b6a',
      borderVisible: false,
      wickUpColor: '#3dbe8b',
      wickDownColor: '#e25b6a',
      priceLineColor: 'rgba(231,177,90,0.4)',
    });
    series.setData(
      chart.candles.map((bar) => ({
        time: unix(bar.ts),
        open: bar.open,
        high: bar.high,
        low: bar.low,
        close: bar.close,
      })),
    );
    const markers: SeriesMarker<UTCTimestamp>[] = [...chart.markers]
      .map((marker) => ({
        time: unix(marker.ts),
        position: marker.kind === 'entry' ? ('belowBar' as const) : ('aboveBar' as const),
        color: marker.kind === 'entry' ? '#ffd48a' : '#8fd8e6',
        shape: marker.kind === 'entry' ? ('arrowUp' as const) : ('arrowDown' as const),
        text: marker.kind === 'entry' ? 'ENTRY' : 'EXIT',
      }))
      .sort((a, b) => a.time - b.time);
    series.setMarkers(markers);
    const layers = chart.overlays;
    if (overlays.ema50) setLine(line(price, '#e7b15a'), layers.ema_50);
    if (overlays.ema200) setLine(line(price, '#8fd8e6'), layers.ema_200);
    if (overlays.atrStop) setLine(line(price, '#e07a86', LineStyle.Dashed, 1), layers.atr_stop);
    if (overlays.vwap) setLine(line(price, '#f3ecdf', LineStyle.Solid, 1), layers.vwap);
    if (overlays.bands) {
      setLine(line(price, 'rgba(143,216,230,0.85)', LineStyle.Solid, 1), layers.bb_upper);
      setLine(line(price, 'rgba(143,216,230,0.35)', LineStyle.Dotted, 1), layers.bb_mid);
      setLine(line(price, 'rgba(143,216,230,0.85)', LineStyle.Solid, 1), layers.bb_lower);
      setLine(line(price, 'rgba(231,177,90,0.7)', LineStyle.Dashed, 1), layers.kc_upper);
      setLine(line(price, 'rgba(231,177,90,0.7)', LineStyle.Dashed, 1), layers.kc_lower);
    }
    if (overlays.supertrend) setLine(line(price, '#7dcea0', LineStyle.Solid, 2), layers.supertrend);
    if (overlays.rsi && rsiRef.current) {
      const pane = make(rsiRef.current);
      const rsi = line(pane, '#8fd8e6');
      setLine(rsi, layers.rsi);
      rsi.createPriceLine({ price: 70, color: 'rgba(224,122,134,0.55)', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: '' });
      rsi.createPriceLine({ price: 30, color: 'rgba(125,206,160,0.55)', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: '' });
    }
    if (overlays.macd && macdRef.current) {
      const pane = make(macdRef.current);
      const hist = pane.addHistogramSeries({ priceLineVisible: false, lastValueVisible: false });
      hist.setData(layers.macd_hist.map((point) => ({
        time: unix(point.ts),
        value: point.value,
        color: point.value >= 0 ? 'rgba(61,190,139,0.75)' : 'rgba(226,91,106,0.75)',
      })));
      setLine(line(pane, '#e7b15a', LineStyle.Solid, 1), layers.macd);
      setLine(line(pane, '#8fd8e6', LineStyle.Solid, 1), layers.macd_signal);
    }
    if (overlays.adx && adxRef.current) {
      const pane = make(adxRef.current);
      const adx = line(pane, '#ffd48a');
      setLine(adx, layers.adx);
      adx.createPriceLine({ price: 25, color: 'rgba(143,216,230,0.45)', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true, title: '' });
    }
    const unbind = bindRange(created);
    price.timeScale().fitContent();
    const frame = requestAnimationFrame(() => {
      const range = price.timeScale().getVisibleLogicalRange();
      if (!range) return;
      for (const other of created) {
        if (other !== price) other.timeScale().setVisibleLogicalRange(range);
      }
    });
    return () => {
      cancelAnimationFrame(frame);
      unbind();
      created.forEach((item) => item.remove());
    };
  }, [chart, overlays]);

  return (
    <section className="glass flex h-full min-h-0 flex-col">
      <header className="flex flex-wrap items-center gap-2 px-3 pb-2 pt-3">
        <div className="flex gap-1" role="tablist" aria-label="Symbol">
          {CHART_SYMBOLS.map((item) => (
            <button
              key={item}
              type="button"
              className="tab"
              role="tab"
              aria-selected={item === symbol}
              aria-pressed={item === symbol}
              onClick={() => setSymbol(item)}
            >
              {item.split('/')[0]}
            </button>
          ))}
        </div>
        {last && (
          <div className="mono text-[13px]">
            {px(symbol, last.close)} <span className={change >= 0 ? 'text-mint' : 'text-rose'}>{pct(change, 2)}</span>
            <span className="ml-2 text-[10px] text-mute">24 bars</span>
          </div>
        )}
        <span className="ml-auto font-display text-[10px] tracking-[0.2em] text-gold/70">PAPER</span>
      </header>
      <div className="flex flex-wrap gap-1 px-3 pb-2">
        {TOGGLES.map((toggle) => (
          <button
            key={toggle.key}
            type="button"
            className="chip"
            aria-pressed={overlays[toggle.key]}
            onClick={() => setOverlays((current) => ({ ...current, [toggle.key]: !current[toggle.key] }))}
          >
            {toggle.label}
          </button>
        ))}
      </div>
      {!chart && <p className="px-3 py-8 text-center text-[13px] text-mute">No cached candles for {symbol}.</p>}
      <div className="relative min-h-[160px] flex-[1.7]">
        <div ref={priceRef} className="absolute inset-0" />
      </div>
      {overlays.rsi && chart && (
        <Pane label="RSI"><div ref={rsiRef} className="absolute inset-0" /></Pane>
      )}
      {overlays.macd && chart && (
        <Pane label="MACD"><div ref={macdRef} className="absolute inset-0" /></Pane>
      )}
      {overlays.adx && chart && (
        <Pane label="ADX"><div ref={adxRef} className="absolute inset-0" /></Pane>
      )}
    </section>
  );
}

function Pane({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="relative h-[72px] border-t border-gold/10">
      <span className="pointer-events-none absolute left-3 top-1 z-10 font-display text-[9px] tracking-[0.18em] text-mute">{label}</span>
      {children}
    </div>
  );
}
