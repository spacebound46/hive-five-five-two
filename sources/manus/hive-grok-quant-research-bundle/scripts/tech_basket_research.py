import argparse, json, os
from pathlib import Path
import numpy as np
import pandas as pd

BASKET=['QQQ','XLK','SMH','IGV','SOXX','VGT','FDN','CIBR']
BARS_PER_YEAR=252*6.5

def download_data(period='2y', outdir='tech_basket_data'):
    import yfinance as yf
    Path(outdir).mkdir(exist_ok=True)
    for s in BASKET:
        path=Path(outdir)/f'{s}_hourly.csv'
        raw=yf.download(s,period=period,interval='1h',auto_adjust=True,prepost=False,progress=False,group_by='column')
        if raw.empty: raise RuntimeError(f'No data for {s}')
        if isinstance(raw.columns,pd.MultiIndex): raw.columns=raw.columns.get_level_values(0)
        raw=raw.rename(columns={c:c.lower() for c in raw.columns}).rename_axis('timestamp').reset_index()
        raw['timestamp']=pd.to_datetime(raw['timestamp'],utc=True)
        raw=raw[['timestamp','open','high','low','close','volume']]
        raw.to_csv(path,index=False)
    return outdir

def load(path):
    d=pd.read_csv(path); d['timestamp']=pd.to_datetime(d.timestamp,utc=True); d=d.sort_values('timestamp').drop_duplicates('timestamp').set_index('timestamp')
    for c in ['open','high','low','close','volume']: d[c]=pd.to_numeric(d[c],errors='coerce')
    return d.dropna(subset=['open','high','low','close','volume'])

def backtest(symbol,d,stop_atr=2.5,commission=.001,slippage=.0005,frequency='daily',cash=100000):
    x=d.copy(); x['fast']=x.close.rolling(50).mean(); x['slow']=x.close.rolling(200).mean(); pc=x.close.shift(1); tr=pd.concat([x.high-x.low,(x.high-pc).abs(),(x.low-pc).abs()],axis=1).max(axis=1); x['atr']=tr.rolling(20).mean()
    cross_up=(x.fast>x.slow)&(x.fast.shift(1)<=x.slow.shift(1)); cross_dn=(x.fast<x.slow)&(x.fast.shift(1)>=x.slow.shift(1))
    key=x.index.tz_convert('UTC').to_period('D' if frequency=='daily' else 'W').astype(str); eval_bar=key!=pd.Series(key,index=x.index).shift(-1)
    eq=cash; shares=0; entry=np.nan; stop=np.nan; entry_time=None; initial_dist=np.nan; mae=0.; mfe=0.; trades=[]; curve=[]
    def close(ts,px,reason):
        nonlocal eq,shares,entry,stop,entry_time,initial_dist,mae,mfe
        fee=shares*px*commission; pnl=shares*(px-entry)-fee; eq+=shares*px-fee
        trades.append({'symbol':symbol,'entry_time':entry_time.isoformat(),'exit_time':ts.isoformat(),'entry_price':float(entry),'exit_price':float(px),'shares':int(shares),'pnl':float(pnl),'reason':reason,'initial_stop_distance':float(initial_dist),'mae_price':float(mae),'mfe_price':float(mfe),'mae_r':float(mae/initial_dist) if initial_dist>0 else np.nan,'mfe_r':float(mfe/initial_dist) if initial_dist>0 else np.nan})
        shares=0; entry=np.nan; stop=np.nan; entry_time=None; initial_dist=np.nan; mae=0.; mfe=0.
    for i in range(1,len(x)):
        ts=x.index[i]; r=x.iloc[i]; prev=x.iloc[i-1]
        if shares:
            mae=min(mae,r.low-entry); mfe=max(mfe,r.high-entry)
        if shares and bool(eval_bar.iloc[i]) and bool(cross_dn.iloc[i-1]): close(ts,r.open*(1-slippage),'signal')
        if shares and r.open<=stop: close(ts,r.open*(1-slippage),'gap_stop')
        elif shares and r.low<=stop: close(ts,stop*(1-slippage),'stop')
        if not shares and bool(eval_bar.iloc[i]) and bool(cross_up.iloc[i-1]) and np.isfinite(prev.atr) and prev.atr>0:
            px=r.open*(1+slippage); dist=stop_atr*prev.atr; qty=max(0,min(int(eq*.01/dist),int(eq/px)))
            if qty: eq-=qty*px+qty*px*commission; shares=qty; entry=px; stop=px-dist; entry_time=ts; initial_dist=dist
        curve.append((ts,eq+shares*r.close))
    if shares: close(x.index[-1],x.iloc[-1].close*(1-slippage),'end')
    e=pd.Series(dict(curve)).sort_index(); ret=e.pct_change().dropna(); dd=e/e.cummax()-1; wins=[t['pnl'] for t in trades if t['pnl']>0]; losses=[t['pnl'] for t in trades if t['pnl']<=0]; gl=abs(sum(losses)); years=max((e.index[-1]-e.index[0]).total_seconds()/31557600,1/365); cagr=(e.iloc[-1]/cash)**(1/years)-1
    return {'symbol':symbol,'frequency':frequency,'stop_atr':stop_atr,'final_equity':float(e.iloc[-1]),'total_return':float(e.iloc[-1]/cash-1),'cagr':float(cagr),'max_drawdown':float(dd.min()),'sharpe':float(ret.mean()/ret.std()*np.sqrt(BARS_PER_YEAR)) if ret.std()>0 else np.nan,'trades':len(trades),'profit_factor':float(sum(wins)/gl) if gl else np.inf,'avg_mae_r':float(np.mean([t['mae_r'] for t in trades])) if trades else np.nan,'avg_mfe_r':float(np.mean([t['mfe_r'] for t in trades])) if trades else np.nan}, e, trades

def run_all(data_dir, frequency, stop_atr, commission, slippage):
    results=[]; logs=[]; curves=[]
    for s in BASKET:
        d=load(Path(data_dir)/f'{s}_hourly.csv'); m,e,t=backtest(s,d,stop_atr,commission,slippage,frequency); results.append(m); logs+=t; curves.append(e/e.iloc[0])
    port=pd.concat(curves,axis=1).mean(axis=1); results_df=pd.DataFrame(results); return results_df, pd.DataFrame(logs), port

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--data-dir',default='tech_basket_data'); ap.add_argument('--period',default='2y'); ap.add_argument('--download',action='store_true'); ap.add_argument('--outdir',default='tech_basket_results'); args=ap.parse_args(); Path(args.outdir).mkdir(exist_ok=True)
    if args.download: download_data(args.period,args.data_dir)
    if not Path(args.data_dir).exists(): raise FileNotFoundError('Missing data directory; use --download')
    grid=[]
    for m in [1.5,2.0,2.5,3.0,3.5,4.0]:
        r,log,p=run_all(args.data_dir,'daily',m,.001,.0005); grid.append({'stop_atr':m,'portfolio_return':float(p.iloc[-1]-1),'portfolio_max_drawdown':float((p/p.cummax()-1).min()),'portfolio_sharpe':float(p.pct_change().mean()/p.pct_change().std()*np.sqrt(BARS_PER_YEAR)),'trades':int(len(log)),'avg_profit_factor':float(r.profit_factor.replace(np.inf,np.nan).mean())})
    grid_df=pd.DataFrame(grid); grid_df.to_csv(Path(args.outdir)/'stop_grid_stressed_daily.csv',index=False)
    best=float(grid_df.sort_values(['portfolio_return','portfolio_max_drawdown'],ascending=[False,False]).iloc[0].stop_atr)
    comparisons=[]
    for f in ['daily','weekly']:
        r,log,p=run_all(args.data_dir,f,best,.001,.0005); r.to_csv(Path(args.outdir)/f'{f}_asset_metrics_stressed.csv',index=False); log.to_csv(Path(args.outdir)/f'{f}_trade_logs.csv',index=False); comparisons.append({'frequency':f,'stop_atr':best,'portfolio_return':float(p.iloc[-1]-1),'portfolio_max_drawdown':float((p/p.cummax()-1).min()),'portfolio_sharpe':float(p.pct_change().mean()/p.pct_change().std()*np.sqrt(BARS_PER_YEAR)),'trades':int(len(log)),'turnover_proxy':int(len(log))})
    out={'basket':BASKET,'data_dir':os.path.abspath(args.data_dir),'costs':{'commission':.001,'slippage':.0005},'stop_grid':grid,'selected_stop_atr':best,'rebalancing_comparison':comparisons,'research_only':True}
    json.dump(out,open(Path(args.outdir)/'tech_basket_research_summary.json','w'),indent=2,allow_nan=False); print(json.dumps(out,indent=2))
if __name__=='__main__': main()
