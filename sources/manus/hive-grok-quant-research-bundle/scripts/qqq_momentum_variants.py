import argparse, json, os
import numpy as np
import pandas as pd
from qqq_momentum_backtest import load_csv


def rsi_strategy(df, cash=100000, commission=0.0003, slippage=0.0002, rsi_n=20, entry_rsi=55, exit_rsi=45, slow=80, atr_n=20, stop_atr=2.5, max_alloc=1.0):
    x=df.copy(); x['slow']=x.close.rolling(slow).mean()
    delta=x.close.diff(); up=delta.clip(lower=0); down=-delta.clip(upper=0)
    avg_up=up.ewm(alpha=1/rsi_n, adjust=False, min_periods=rsi_n).mean(); avg_down=down.ewm(alpha=1/rsi_n, adjust=False, min_periods=rsi_n).mean()
    x['rsi']=100-(100/(1+(avg_up/avg_down.replace(0,np.nan)))); x['rsi']=x['rsi'].fillna(50)
    prev_close=x.close.shift(1); tr=pd.concat([x.high-x.low,(x.high-prev_close).abs(),(x.low-prev_close).abs()],axis=1).max(axis=1); x['atr']=tr.rolling(atr_n).mean()
    x['entry_sig']=(x.close>x.slow)&(x.rsi>entry_rsi); x['exit_sig']=(x.close<x.slow)|(x.rsi<exit_rsi)
    equity=cash; shares=0; stop=np.nan; entry_px=np.nan; entry_time=None; trades=[]; curve=[]
    for i in range(1,len(x)):
        row,prev=x.iloc[i],x.iloc[i-1]; ts=x.index[i]
        def close_trade(px,reason):
            nonlocal equity,shares,stop,entry_px,entry_time
            fee=shares*px*commission; pnl=shares*(px-entry_px)-fee; equity+=shares*px-fee; trades.append({'entry_time':entry_time.isoformat(),'exit_time':ts.isoformat(),'entry':entry_px,'exit':px,'shares':shares,'pnl':pnl,'reason':reason}); shares=0; stop=np.nan; entry_px=np.nan; entry_time=None
        if shares and bool(prev.exit_sig): close_trade(row.open*(1-slippage),'signal')
        if shares:
            if row.open<=stop: close_trade(row.open*(1-slippage),'gap_stop')
            elif row.low<=stop: close_trade(stop*(1-slippage),'stop')
        if not shares and bool(prev.entry_sig) and np.isfinite(prev.atr) and prev.atr>0:
            px=row.open*(1+slippage); stop_dist=stop_atr*prev.atr; qty=max(0,min(int(equity*0.01/stop_dist),int(equity*max_alloc/px)))
            if qty: fee=qty*px*commission; equity-=qty*px+fee; shares=qty; entry_px=px; stop=px-stop_dist; entry_time=ts
        curve.append((ts,equity+shares*row.close))
    if shares: row=x.iloc[-1]; close_px=row.close*(1-slippage); fee=shares*close_px*commission; equity+=shares*close_px-fee; trades.append({'entry_time':entry_time.isoformat(),'exit_time':x.index[-1].isoformat(),'entry':entry_px,'exit':close_px,'shares':shares,'pnl':shares*(close_px-entry_px)-fee,'reason':'end'})
    eq=pd.Series(dict(curve)).sort_index(); rets=eq.pct_change().dropna(); dd=eq/eq.cummax()-1; years=max((eq.index[-1]-eq.index[0]).total_seconds()/31557600,1/365); total=eq.iloc[-1]/cash-1; cagr=(eq.iloc[-1]/cash)**(1/years)-1; ann=np.sqrt(252*6.5); vol=rets.std()*ann; sharpe=rets.mean()/rets.std()*ann if rets.std()>0 else np.nan; downside=rets[rets<0].std(); sortino=rets.mean()/downside*ann if downside and downside>0 else np.nan; wins=[t['pnl'] for t in trades if t['pnl']>0]; losses=[t['pnl'] for t in trades if t['pnl']<=0]; gross_loss=abs(sum(losses)); turnover=sum(t['shares']*(t['entry']+t['exit']) for t in trades)/cash
    return {'strategy':'RSI(20) trend filter','bars':len(df),'start':eq.index[0].isoformat(),'end':eq.index[-1].isoformat(),'trades':len(trades),'final_equity':float(eq.iloc[-1]),'total_return':float(total),'cagr':float(cagr),'volatility':float(vol),'sharpe':float(sharpe),'sortino':float(sortino),'max_drawdown':float(dd.min()),'calmar':float(cagr/abs(dd.min())) if dd.min()<0 else np.nan,'profit_factor':float(sum(wins)/gross_loss) if gross_loss else np.inf,'expectancy':float(np.mean([t['pnl'] for t in trades])) if trades else np.nan,'win_rate':float(len(wins)/len(trades)) if trades else np.nan,'turnover_notional_multiple':float(turnover),'commission':commission,'slippage':slippage,'rsi_n':rsi_n,'entry_rsi':entry_rsi,'exit_rsi':exit_rsi,'slow':slow,'stop_atr':stop_atr,'max_alloc':max_alloc}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--csv',default='qqq_2y_hourly.csv'); ap.add_argument('--output',default='rsi20_results.json'); ap.add_argument('--cash',type=float,default=100000); ap.add_argument('--commission',type=float,default=0.0003); ap.add_argument('--slippage',type=float,default=0.0002); args=ap.parse_args(); r=rsi_strategy(load_csv(args.csv),cash=args.cash,commission=args.commission,slippage=args.slippage); r.update({'ticker':'QQQ','data_file':os.path.abspath(args.csv),'adjustment_basis':'as supplied in CSV','timezone':'UTC'}); json.dump(r,open(args.output,'w'),indent=2,allow_nan=False); print(json.dumps(r,indent=2))
if __name__=='__main__': main()
