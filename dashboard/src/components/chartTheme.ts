import { ColorType, CrosshairMode, type DeepPartial, type ChartOptions } from 'lightweight-charts';

export function chartOptions(): DeepPartial<ChartOptions> {
  return {
    autoSize: true,
    layout: {
      background: { type: ColorType.Solid, color: 'rgba(0,0,0,0)' },
      textColor: '#a89a88',
      fontFamily: 'JetBrains Mono, ui-monospace, monospace',
      fontSize: 11,
      attributionLogo: false,
    },
    grid: {
      vertLines: { color: 'rgba(231,177,90,0.05)' },
      horzLines: { color: 'rgba(231,177,90,0.05)' },
    },
    crosshair: {
      mode: CrosshairMode.Normal,
      vertLine: { color: 'rgba(231,177,90,0.35)', width: 1, labelBackgroundColor: '#3a2d1c' },
      horzLine: { color: 'rgba(231,177,90,0.35)', width: 1, labelBackgroundColor: '#3a2d1c' },
    },
    rightPriceScale: { borderColor: 'rgba(231,177,90,0.16)' },
    timeScale: {
      borderColor: 'rgba(231,177,90,0.16)',
      timeVisible: true,
      secondsVisible: false,
      rightOffset: 3,
    },
  };
}
