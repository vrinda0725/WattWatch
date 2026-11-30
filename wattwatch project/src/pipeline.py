"""Reproducible unsupervised hourly energy anomaly benchmark. Run from any directory."""
from pathlib import Path
import argparse, json
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
FEATURES=['pct_deviation','change_pct','rolling6_pct','rolling24_pct']
K=50

def simulate():
    rng=np.random.default_rng(2026)
    t=pd.date_range('2025-01-01','2025-09-01',freq='h',inclusive='left')
    hour=t.hour.to_numpy(); weekday=t.dayofweek.to_numpy()
    expected=24 + 27*((hour>=8)&(hour<19))*(weekday<5) + 6*np.sin(2*np.pi*(hour-7)/24)
    kwh=np.maximum(5, expected + rng.normal(0,2.2,len(t)) + 1.5*np.sin(np.arange(len(t))*2*np.pi/(24*30)))
    df=pd.DataFrame({'timestamp':t,'kwh':kwh,'event_id':'','event_type':''})
    # Faults deliberately introduced only after training and validation; independent of scores.
    events=[('2025-05-07 02:00',12,'after-hours waste',1.65),('2025-05-19 11:00',5,'demand spike',1.52),
            ('2025-06-03 09:00',12,'load drop',.54),('2025-06-16 00:00',36,'persistent waste',1.20),
            ('2025-07-02 13:00',8,'demand spike',1.70),('2025-07-15 21:00',20,'after-hours waste',1.45),
            ('2025-07-27 09:00',12,'load drop',.60),('2025-08-04 00:00',48,'persistent waste',1.18),
            ('2025-08-18 10:00',7,'demand spike',1.65),('2025-08-25 02:00',16,'after-hours waste',1.50)]
    for i,(start,duration,kind,factor) in enumerate(events,1):
        mask=(df.timestamp>=pd.Timestamp(start))&(df.timestamp<pd.Timestamp(start)+pd.Timedelta(hours=duration))
        df.loc[mask,'kwh']*=factor; df.loc[mask,'event_id']=f'E{i:02d}'; df.loc[mask,'event_type']=kind
    df.kwh=df.kwh.round(3)
    return df

def read_input(path):
    df=pd.read_csv(path)
    if not {'timestamp','kwh'}<=set(df): raise ValueError('CSV needs timestamp and kwh columns (hourly interval energy).')
    df=df[['timestamp','kwh']].copy(); df.timestamp=pd.to_datetime(df.timestamp,errors='raise')
    if df.timestamp.dt.tz is not None: raise ValueError('Convert timestamps to one consistent timezone and remove offset before import.')
    df.kwh=pd.to_numeric(df.kwh,errors='raise')
    df=df.sort_values('timestamp').reset_index(drop=True)
    if df.timestamp.duplicated().any() or df.kwh.isna().any() or not np.isfinite(df.kwh).all() or (df.kwh<0).any(): raise ValueError('Duplicate timestamps, missing, non-finite or negative readings; clean first.')
    if len(df)<24*28 or not (df.timestamp.diff().dropna()==pd.Timedelta(hours=1)).all(): raise ValueError('At least 28 consecutive days of hourly readings required; gaps must be resolved before import.')
    return df

def features(df,n_train):
    frame=df.copy()
    frame['hour']=frame.timestamp.dt.hour; frame['dow']=frame.timestamp.dt.dayofweek
    train=frame.iloc[:n_train]
    profile=train.groupby(['dow','hour']).kwh.median()
    fallback=train.groupby('hour').kwh.median()
    frame['expected']=[max(1.,profile.get((d,h),fallback.get(h,train.kwh.median()))) for d,h in zip(frame.dow,frame.hour)]
    frame['pct_deviation']=100*(frame.kwh-frame.expected)/frame.expected
    frame['change_pct']=100*(frame.kwh-frame.kwh.shift(1).fillna(frame.kwh.iloc[0]))/frame.expected
    frame['rolling6_pct']=frame.pct_deviation.rolling(6,min_periods=1).mean()
    frame['rolling24_pct']=frame.pct_deviation.rolling(24,min_periods=1).mean()
    return frame

def score(frame,n_train,n_val):
    model=IsolationForest(n_estimators=150,max_samples=256,random_state=42,n_jobs=1)
    model.fit(frame.loc[:n_train-1,FEATURES])
    frame['if_score']=-model.score_samples(frame[FEATURES])
    threshold=float(frame.if_score.iloc[n_train:n_train+n_val].quantile(.99))
    frame['baseline_score']=frame.pct_deviation.abs()
    frame['baseline_flag']=frame.baseline_score>=25
    frame['if_flag']=frame.if_score>=threshold
    def explain(r):
        if abs(r.rolling24_pct)>12: context='persistent deviation over 24 hours'
        elif abs(r.rolling6_pct)>16: context='sustained deviation over 6 hours'
        elif abs(r.change_pct)>35: context='abrupt change from previous hour'
        else: context='unusual combination of recent readings'
        return f"{r.pct_deviation:+.1f}% vs typical hour; {context}"
    frame['explanation']=frame.apply(explain,axis=1)
    return frame,threshold

def evaluate(test,score_col,flag_col):
    truth=test.event_id.ne('')
    pred=test[flag_col].astype(bool)
    top=test.nlargest(min(K,len(test)),score_col)
    tn,fp,fn,tp=confusion_matrix(truth,pred,labels=[False,True]).ravel()
    months=len(test)/(24*30.4375)
    details=[]
    for event_id,g in test[truth].groupby('event_id'):
        onset=g.timestamp.iloc[0]; detected=g[g[flag_col]]
        delay=None if detected.empty else float((detected.timestamp.iloc[0]-onset)/pd.Timedelta(hours=1))
        details.append({'event_id':event_id,'kind':g.event_type.iloc[0],'onset':str(onset),'delay_hours':delay,'lead_24h_hours':None if delay is None else 24-delay})
    delays=[x['delay_hours'] for x in details if x['delay_hours'] is not None]
    return {'precision_at_k':float(top.event_id.ne('').mean()),'k':len(top),'flag_precision':float(tp/max(tp+fp,1)),
        'recall':float(tp/max(tp+fn,1)),'false_alarms_per_month':float(fp/months),'tp':int(tp),'fp':int(fp),'fn':int(fn),'tn':int(tn),
        'event_detection_rate':len(delays)/len(details),'events_detected':len(delays),'events_total':len(details),
        'mean_delay_hours':float(np.mean(delays)) if delays else None,'mean_lead_vs_24h_review_hours':float(24-np.mean(delays)) if delays else None,'events':details}

def charts(frame,test,metrics,out):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.22})
    fig,ax=plt.subplots(figsize=(9,3)); ax.plot(frame.timestamp,frame.kwh,lw=.45,color='#256d85');ax.axvline(test.timestamp.iloc[0],ls='--',color='#ef8b23',label='test begins');ax.set(ylabel='Energy (kWh)',title='Hourly energy series');ax.legend();fig.tight_layout();fig.savefig(out/'fig_series.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,3)); profile=frame.iloc[:metrics['train_rows']].groupby(['dow','hour']).kwh.median().unstack(0);ax.plot(profile[[0,5]],lw=2);ax.legend(['Monday','Saturday']);ax.set(xlabel='Hour of day',ylabel='Median kWh',title='Training-only seasonal reference');fig.tight_layout();fig.savefig(out/'fig_profile.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,3));ax.hist(frame.pct_deviation.iloc[:metrics['train_rows']],bins=45,alpha=.65,label='Training'); ax.hist(test.pct_deviation,bins=45,alpha=.6,label='Test');ax.set(xlabel='Deviation from profile (%)',ylabel='Hours',title='Deviation distribution');ax.legend();fig.tight_layout();fig.savefig(out/'fig_distribution.png',dpi=160);plt.close(fig)
    g=test.iloc[:24*12];fig,ax=plt.subplots(figsize=(9,3));ax.plot(g.timestamp,g.kwh,label='Observed',color='#256d85');ax.plot(g.timestamp,g.expected,label='Expected',ls='--',color='#64748b');f=g[g.if_flag];ax.scatter(f.timestamp,f.kwh,c='#d25236',label='AI alert',s=14);ax.set(ylabel='kWh',title='First 12 test days: AI flags');ax.legend(ncol=3);fig.autofmt_xdate();fig.tight_layout();fig.savefig(out/'fig_alerts.png',dpi=160);plt.close(fig)

def run(path=None):
    synthetic=path is None
    df=simulate() if synthetic else read_input(path)
    out=ROOT/'results';out.mkdir(exist_ok=True)
    if synthetic:
        df.to_csv(ROOT/'data'/'simulated_hourly_energy.csv',index=False)
        n_train=int((df.timestamp<pd.Timestamp('2025-04-01')).sum()); n_val=int((df.timestamp<pd.Timestamp('2025-05-01')).sum())-n_train
    else:
        n_train=int(len(df)*.5); n_val=int(len(df)*.2)
    frame,threshold=score(features(df,n_train),n_train,n_val)
    test=frame.iloc[n_train+n_val:].copy()
    metrics={'data_kind':'SIMULATED benchmark' if synthetic else 'User-provided CSV (unverified)','rows':len(frame),'train_rows':n_train,'validation_rows':n_val,'test_rows':len(test),'threshold':threshold,'baseline_threshold_pct':25,'test_start':str(test.timestamp.iloc[0]),'test_end':str(test.timestamp.iloc[-1]),'manual_review_status':'Not performed; export candidates for independent human review.'}
    if synthetic:
        metrics['injected_anomaly_hours']=int(test.event_id.ne('').sum())
        metrics['models']={'Baseline':evaluate(test,'baseline_score','baseline_flag'),'Isolation Forest':evaluate(test,'if_score','if_flag')}
    # Candidate queue union of top 50 scores plus both flagged sets; truth deliberately omitted.
    candidates=test.loc[test.index.isin(test.nlargest(K,'if_score').index)|test.index.isin(test.nlargest(K,'baseline_score').index)|test.if_flag|test.baseline_flag,['timestamp','kwh','expected','explanation']].copy()
    candidates['review_label']='';candidates['reviewer']='';candidates['review_note']=''; candidatos=candidates.sort_values('timestamp')
    candidatos.to_csv(out/'review_candidates.csv',index=False)
    test.to_csv(out/'scored_test.csv',index=False)
    (out/'metrics.json').write_text(json.dumps(metrics,indent=2))
    charts(frame,test,metrics,out)
    # Portable dashboard: data embedded (no server/CDN required).
    cols=['timestamp','kwh','expected','pct_deviation','baseline_score','if_score','baseline_flag','if_flag','explanation']
    dashboard=test[cols].copy(); dashboard.timestamp=dashboard.timestamp.astype(str)
    payload={'metrics':metrics,'rows':json.loads(dashboard.to_json(orient='records',double_precision=15))}
    template=(ROOT/'app'/'template.html').read_text()
    (ROOT/'app'/'dashboard.html').write_text(template.replace('__PAYLOAD__',json.dumps(payload).replace('</','<\\/')))
    print(json.dumps({k:v for k,v in metrics.items() if k!='models'},indent=2))
    return metrics

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--csv',help='Use own hourly timestamp,kwh CSV instead of simulated benchmark');args=p.parse_args();run(args.csv)
