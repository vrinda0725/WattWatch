"""Evaluate top-K only against explicit reviewer labels, never injected truth."""
import argparse
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def evaluate_review(scored_path,review_path):
    x=pd.read_csv(scored_path); r=pd.read_csv(review_path,dtype=str).fillna('')
    needed={'timestamp','review_label','reviewer','review_note'}
    if not needed<=set(r) or r.timestamp.duplicated().any(): raise ValueError('Review CSV missing fields or duplicate timestamps')
    invalid=~r.review_label.isin(['','normal','anomaly','uncertain'])
    if invalid.any(): raise ValueError('Labels must be normal, anomaly, uncertain or blank')
    r=r[(r.reviewer.str.strip()!='')&(r.review_note.str.strip()!='')]
    for model,col in [('Baseline','baseline_score'),('Isolation Forest','if_score')]:
        g=x.nlargest(50,col).merge(r[['timestamp','review_label']],on='timestamp',how='left')
        done=g.review_label.isin(['normal','anomaly'])
        n=int(done.sum())
        print(f'{model}: {n}/{len(g)} top candidates independently marked normal/anomaly')
        if n==len(g): print(f'  reviewed Precision@{len(g)} = {(g.review_label=="anomaly").mean():.3f}')
        else: print('  Precision@K not reportable until all top candidates reviewed.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('review_csv');p.add_argument('--scored',default=ROOT/'results'/'scored_test.csv');a=p.parse_args();evaluate_review(a.scored,a.review_csv)
