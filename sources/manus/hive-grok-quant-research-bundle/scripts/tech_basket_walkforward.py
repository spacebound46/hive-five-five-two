import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from tech_basket_research import BASKET, load, run_all

MULTIPLIERS=[1.5,2.0,2.5,3.0,3.5,4.0]

def slice_dir(src, dst, start, end):
    Path(dst).mkdir(exist_ok=True)
    for s in BASKET:
        d=load(Path(src)/f'{s}_hourly.csv')
        d=d.loc[(d.index>=start)&(d.index<=end)]
        d.reset_index().to_csv(Path(dst)/f'{s}_hourly.csv',index=False)

def grid(data_dir):
    rows=[]
    for m in MULTIPLIERS:
        _,log,p=run_all(data_dir,'daily',m,.001,.0005)
        r=p.pct_change().dropna(); rows.append({'stop_atr':m,'return':float(p.iloc[-1]-1),'max_drawdown':float((p/p.cummax()-1).min()),'sharpe':float(r.mean()/r.std()*np.sqrt(252*6.5)) if r.std()>0 else np.nan,'trades':len(log)})
    return pd.DataFrame(rows)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--data-dir',default='tech_basket_data'); ap.add_argument('--outdir',default='tech_basket_walkforward_results'); a=ap.parse_args(); Path(a.outdir).mkdir(exist_ok=True)
    all_dates=[]
    for s in BASKET: all_dates += list(load(Path(a.data_dir)/f'{s}_hourly.csv').index[[0,-1]])
    start=min(all_dates); end=max(all_dates); span=end-start; train_end=start+span*0.6; val_end=start+span*0.8
    splits={'train':(start,train_end),'validation':(train_end+pd.Timedelta(seconds=1),val_end),'test':(val_end+pd.Timedelta(seconds=1),end)}
    split_dirs={}
    for name,(lo,hi) in splits.items(): split_dirs[name]=str(Path(a.outdir)/name); slice_dir(a.data_dir,split_dirs[name],lo,hi)
    train=grid(split_dirs['train']); train.to_csv(Path(a.outdir)/'train_stop_grid.csv',index=False)
    # Keep candidates with positive train return when possible; choose the validation Sharpe among them.
    candidates=train.loc[train['return']>0,'stop_atr'].tolist() or MULTIPLIERS
    val_all=grid(split_dirs['validation']); val_all.to_csv(Path(a.outdir)/'validation_stop_grid.csv',index=False)
    val=val_all[val_all.stop_atr.isin(candidates)].sort_values(['sharpe','return'],ascending=False); selected=float(val.iloc[0].stop_atr)
    test=grid(split_dirs['test']); test.to_csv(Path(a.outdir)/'test_stop_grid.csv',index=False)
    daily_r,daily_log,daily_p=run_all(a.data_dir,'daily',selected,.001,.0005); weekly_r,weekly_log,weekly_p=run_all(a.data_dir,'weekly',selected,.001,.0005)
    daily_r.to_csv(Path(a.outdir)/'full_daily_asset_metrics.csv',index=False); weekly_r.to_csv(Path(a.outdir)/'full_weekly_asset_metrics.csv',index=False); daily_log.to_csv(Path(a.outdir)/'full_daily_trade_logs.csv',index=False); weekly_log.to_csv(Path(a.outdir)/'full_weekly_trade_logs.csv',index=False)
    def summ(p,log):
        r=p.pct_change().dropna(); return {'return':float(p.iloc[-1]-1),'max_drawdown':float((p/p.cummax()-1).min()),'sharpe':float(r.mean()/r.std()*np.sqrt(252*6.5)) if r.std()>0 else np.nan,'trades':len(log)}
    out={'splits':{k:{'start':str(v[0]),'end':str(v[1])} for k,v in splits.items()},'train_grid':train.to_dict('records'),'validation_grid':val_all.to_dict('records'),'selected_stop_atr':selected,'test_grid':test.to_dict('records'),'full_period_daily':summ(daily_p,daily_log),'full_period_weekly':summ(weekly_p,weekly_log),'costs':{'commission':.001,'slippage':.0005},'research_only':True}
    json.dump(out,open(Path(a.outdir)/'walkforward_summary.json','w'),indent=2,allow_nan=False); print(json.dumps(out,indent=2))
if __name__=='__main__': main()
