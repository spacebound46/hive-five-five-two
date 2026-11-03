import argparse, json, os
from datetime import datetime, timezone
import numpy as np
import pandas as pd


def load_csv(path):
    df = pd.read_csv(path)
    required = ['timestamp','open','high','low','close','volume']
    missing = [c for c in required if c not in df.columns]
    if missing: raise ValueError(f'Missing columns: {missing}')
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
    df = df.sort_values('timestamp').drop_duplicates('timestamp').set_index('timestamp')
    for c in required[1:]: df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df.dropna(subset=required[1:])
    if (df[['open','high','low','close']] <= 0).any().any(): raise ValueError('Invalid non-positive OHLC')
    if (df['high'] < df[['open','close','low']].max(axis=1)).any() or (df['low'] > df[['open','close','high']].min(axis=1)).any(): raise ValueError('Invalid OHLC rows')
    return df


def download(ticker, period, out):
    import yfinance as yf
    raw = yf.download(ticker, period=period, interval='1h', auto_adjust=True, prepost=False, progress=False, group_by='column')
    if raw.empty: raise RuntimeError('No data returned by yfinance')
    if isinstance(raw.columns, pd.MultiIndex): raw.columns = raw.columns.get_level_values(0)
    raw = raw.rename(columns={c:c.lower() for c in raw.columns})
    raw = raw.rename_axis('timestamp').reset_index()
    raw['timestamp'] = pd.to_datetime(raw['timestamp'], utc=True)
    raw = raw[['timestamp','open','high','low','close','volume']]
    raw.to_csv(out, index=False)
    return out


def backtest(df, cash=100000, commission=0.0003, slippage=0.0002, fast=20, slow=80, atr_n=20, stop_atr=2.5, max_alloc=1.0):
    x = df.copy()
    x['fast'] = x.close.rolling(fast).mean()
    x['slow'] = x.close.rolling(slow).mean()
    prev_close = x.close.shift(1)
    tr = pd.concat([x.high-x.low, (x.high-prev_close).abs(), (x.low-prev_close).abs()], axis=1).max(axis=1)
    x['atr'] = tr.rolling(atr_n).mean()
    x['entry_sig'] = (x.fast > x.slow) & (x.close > x.high.shift(1))
    x['exit_sig'] = (x.fast < x.slow) | (x.close < x.fast)
    equity = cash; shares = 0; stop = np.nan; entry_px = np.nan; entry_time = None; trades=[]; curve=[]
    for i in range(1, len(x)):
        row, prev = x.iloc[i], x.iloc[i-1]
        ts = x.index[i]
        # signal decisions use only the completed prior bar; exits execute at this bar open.
        if shares and bool(prev.exit_sig):
            px = row.open * (1-slippage)
            fee = shares*px*commission; pnl = shares*(px-entry_px)-fee
            equity += shares*px-fee
            trades.append({'entry_time':entry_time.isoformat(),'exit_time':ts.isoformat(),'entry':entry_px,'exit':px,'shares':shares,'pnl':pnl,'reason':'signal'})
            shares=0; stop=np.nan; entry_px=np.nan; entry_time=None
        # hard stop: gap through stop exits at open; otherwise stop price. Conservative stop-first handling.
        if shares:
            if row.open <= stop:
                px = row.open*(1-slippage)
                fee=shares*px*commission; pnl=shares*(px-entry_px)-fee
                equity += shares*px-fee
                trades.append({'entry_time':entry_time.isoformat(),'exit_time':ts.isoformat(),'entry':entry_px,'exit':px,'shares':shares,'pnl':pnl,'reason':'gap_stop'})
                shares=0; stop=np.nan; entry_px=np.nan; entry_time=None
            elif row.low <= stop:
                px = stop*(1-slippage)
                fee=shares*px*commission; pnl=shares*(px-entry_px)-fee
                equity += shares*px-fee
                trades.append({'entry_time':entry_time.isoformat(),'exit_time':ts.isoformat(),'entry':entry_px,'exit':px,'shares':shares,'pnl':pnl,'reason':'stop'})
                shares=0; stop=np.nan; entry_px=np.nan; entry_time=None
        if not shares and bool(prev.entry_sig) and np.isfinite(prev.atr) and prev.atr > 0:
            px = row.open*(1+slippage); stop_dist=stop_atr*prev.atr
            risk_budget=equity*0.01; by_risk=int(risk_budget/stop_dist); by_alloc=int(equity*max_alloc/px)
            qty=max(0, min(by_risk, by_alloc))
            if qty:
                fee=qty*px*commission; equity -= qty*px+fee
                shares=qty; entry_px=px; stop=px-stop_dist; entry_time=ts
        mark=equity + shares*row.close
        curve.append((ts, mark))
    if shares:
        row=x.iloc[-1]; px=row.close*(1-slippage); fee=shares*px*commission; pnl=shares*(px-entry_px)-fee
        equity += shares*px-fee
        trades.append({'entry_time':entry_time.isoformat(),'exit_time':x.index[-1].isoformat(),'entry':entry_px,'exit':px,'shares':shares,'pnl':pnl,'reason':'end'})
        shares=0
    eq=pd.Series(dict(curve)).sort_index()
    if eq.empty: raise RuntimeError('Insufficient data for selected parameters')
    rets=eq.pct_change().dropna(); peak=eq.cummax(); dd=eq/peak-1
    wins=[t['pnl'] for t in trades if t['pnl']>0]; losses=[t['pnl'] for t in trades if t['pnl']<=0]
    years=max((eq.index[-1]-eq.index[0]).total_seconds()/31557600, 1/365)
    total_return=eq.iloc[-1]/cash-1; cagr=(eq.iloc[-1]/cash)**(1/years)-1
    ann=np.sqrt(252*6.5) # approximate regular-session hourly bars
    vol=rets.std()*ann; sharpe=(rets.mean()/rets.std()*ann) if rets.std()>0 else np.nan
    downside=rets[rets<0].std(); sortino=(rets.mean()/downside*ann) if downside and downside>0 else np.nan
    gross_win=sum(wins); gross_loss=abs(sum(losses))
    turnover=sum(t['shares']*(t['entry']+t['exit']) for t in trades)/cash
    return {'start':eq.index[0].isoformat(),'end':eq.index[-1].isoformat(),'bars':len(df),'trades':len(trades),'final_equity':float(eq.iloc[-1]),'total_return':float(total_return),'cagr':float(cagr),'volatility':float(vol),'sharpe':float(sharpe),'sortino':float(sortino),'max_drawdown':float(dd.min()),'calmar':float(cagr/abs(dd.min())) if dd.min()<0 else np.nan,'profit_factor':float(gross_win/gross_loss) if gross_loss else np.inf,'expectancy':float(np.mean([t['pnl'] for t in trades])) if trades else np.nan,'win_rate':float(len(wins)/len(trades)) if trades else np.nan,'avg_win':float(np.mean(wins)) if wins else 0.0,'avg_loss':float(np.mean(losses)) if losses else 0.0,'largest_loss':float(min([t['pnl'] for t in trades], default=0.0)),'turnover_notional_multiple':float(turnover),'commission':commission,'slippage':slippage,'fast':fast,'slow':slow,'atr_n':atr_n,'stop_atr':stop_atr,'max_alloc':max_alloc}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--ticker',default='QQQ'); ap.add_argument('--period',default='2y'); ap.add_argument('--csv'); ap.add_argument('--download-out',default='qqq_2y_hourly.csv'); ap.add_argument('--output',default='results.json'); ap.add_argument('--commission',type=float,default=0.0003); ap.add_argument('--slippage',type=float,default=0.0002); ap.add_argument('--fast',type=int,default=20); ap.add_argument('--slow',type=int,default=80); ap.add_argument('--atr-n',type=int,default=20); ap.add_argument('--stop-atr',type=float,default=2.5); ap.add_argument('--cash',type=float,default=100000); args=ap.parse_args()
    path=args.csv or download(args.ticker,args.period,args.download_out)
    df=load_csv(path); result=backtest(df,cash=args.cash,commission=args.commission,slippage=args.slippage,fast=args.fast,slow=args.slow,atr_n=args.atr_n,stop_atr=args.stop_atr)
    result.update({'ticker':args.ticker,'data_file':os.path.abspath(path),'retrieved_utc':datetime.now(timezone.utc).isoformat() if not args.csv else None,'adjustment_basis':'yfinance auto_adjust=True' if not args.csv else 'as supplied in CSV','timezone':'UTC','hours':'regular session only / prepost=False' if not args.csv else 'documented by source CSV'})
    with open(args.output,'w') as f: json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
