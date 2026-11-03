import argparse
import pandas as pd
import numpy as np


def analyze(path):
    df = pd.read_csv(path)
    required = {'symbol','pnl','mae_r','mfe_r'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    for c in ['pnl','mae_r','mfe_r']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df = df.dropna(subset=['symbol','pnl','mae_r','mfe_r']).copy()
    rows=[]
    for symbol, g in df.groupby('symbol', sort=True):
        wins=g.loc[g.pnl>0,'pnl']; losses=g.loc[g.pnl<=0,'pnl']; gross_loss=abs(losses.sum())
        rows.append({'symbol':symbol,'trades':len(g),'win_rate':float((g.pnl>0).mean()),'profit_factor':float(wins.sum()/gross_loss) if gross_loss else np.inf,'avg_pnl':float(g.pnl.mean()),'avg_mae_r':float(g.mae_r.mean()),'avg_mfe_r':float(g.mfe_r.mean()),'median_mae_r':float(g.mae_r.median()),'median_mfe_r':float(g.mfe_r.median())})
    return pd.DataFrame(rows)

if __name__ == '__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('trade_log'); ap.add_argument('--output',default='per_asset_trade_metrics.csv'); a=ap.parse_args(); out=analyze(a.trade_log); out.to_csv(a.output,index=False); print(out.to_string(index=False))
