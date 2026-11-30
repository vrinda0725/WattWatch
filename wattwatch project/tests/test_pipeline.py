import sys, unittest, tempfile, json
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from pipeline import simulate,features,score,read_input,evaluate,FEATURES
class TestPipeline(unittest.TestCase):
    def test_reproducible_and_labels(self):
        a=simulate(); b=simulate()
        pd.testing.assert_frame_equal(a,b)
        self.assertEqual(len(a),5832); self.assertEqual(a.event_id.ne('').sum(),176)
        self.assertNotIn('event_id',FEATURES)
    def test_causality(self):
        a=simulate(); b=a.copy(); b.loc[4000:,'kwh']+=100
        pd.testing.assert_frame_equal(features(a,2160).iloc[:4000],features(b,2160).iloc[:4000])
    def test_metrics(self):
        f,t=score(features(simulate(),2160),2160,720)
        test=f.iloc[2880:]
        r=evaluate(test,'if_score','if_flag')
        self.assertEqual(sum(r[k] for k in ('tp','fp','fn','tn')),2952)
        self.assertEqual(r['events_total'],10)
        saved=json.loads((ROOT/'results'/'metrics.json').read_text())
        if saved['data_kind'].startswith('SIMULATED'):
            self.assertAlmostEqual(r['precision_at_k'],saved['models']['Isolation Forest']['precision_at_k'])
    def test_import(self):
        x=simulate().iloc[:24*30][['timestamp','kwh']]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.csv';x.to_csv(p,index=False)
            self.assertEqual(len(read_input(p)),720)
            x.iloc[1:].drop(index=2).to_csv(p,index=False)
            with self.assertRaises(ValueError): read_input(p)
if __name__=='__main__': unittest.main()
