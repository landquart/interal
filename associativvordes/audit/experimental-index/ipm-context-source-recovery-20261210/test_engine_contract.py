#!/usr/bin/env python3
"""Regression tests on a copy of the exact latest experimental checkpoint.

Fixture-only source changes verify both directions of coverage changes.
Never publish the fixture DB or use its artificial values as source evidence.
"""
import argparse,collections as C,gzip,json,math,sqlite3,sys,unittest,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from frequency_profile_contract import profile_metadata,has_contract
from engine_adapter import apply,J,need,sha,recalc,RANKS
import reconcile_national as rank

def read(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def near(a,b):
    if a is None or b is None:return a is b
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
    return abs(a-b)<1e-10
class Tests(unittest.TestCase):
    def test_unknown_remains_in_average(self):
        c={'a':{'category':'subtitles'},'b':{'category':'subtitles'},'c':{'category':'web'}}
        m=profile_metadata(c,{'a':[0.,None],'b':[20.,20.],'c':[0.,0.]})
        self.assertEqual(m['weighted_IPM'],[5.,None]);self.assertFalse(m['typed_frequency'])
    def test_finite_coverage_not_point(self):
        self.assertTrue(profile_metadata({'a':{'category':'web'}},{'a':[0.,10.]})['typed_frequency'])
    def test_category_renormalization(self):
        c={'a':{'category':'normative'},'b':{'category':'mixed'}}
        self.assertEqual(profile_metadata(c,{'a':[4.,8.],'b':[8.,12.]})['weighted_IPM'],[5.,9.])
    def test_negative_rejected(self):
        with self.assertRaises(ValueError):profile_metadata({'a':{'category':'web'}},{'a':[-1.,2.]})
    def test_old_checkpoints_have_no_contract(self):
        with sqlite3.connect(':memory:') as c:
            self.assertFalse(has_contract(c))
            c.execute('CREATE TABLE stage643_ipm_profile_metadata_correction_d333(id)')
            self.assertTrue(has_contract(c))
def run(a):
    parent=read(a.parent);manifest=read(a.manifest)
    need(parent['checkpoint']=='D334' and parent['physical_sha256']==sha(a.base),'locked D334')
    a.out.mkdir(parents=True,exist_ok=False)
    with ro(a.base) as c:
        need(has_contract(c),'current contract')
        # Select a real documented candidate with exactly one unknown source
        # and a verified finite candidate in a second lexical scope.
        rs=c.execute("""
        SELECT l.id,l.language,l.word,s.source_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.state
        FROM ipm_lexeme l JOIN ipm_lexeme_source s ON s.lexeme_id=l.id
        WHERE s.ipm_upper IS NULL
          AND (SELECT count(*) FROM ipm_lexeme_source t WHERE t.lexeme_id=l.id AND t.ipm_upper IS NULL)=1
          AND EXISTS(SELECT 1 FROM stage643_model_rank r,json_each(r.payload,'$.documented_candidates') x
                     WHERE json_extract(x.value,'$.lexeme')=l.id)
        ORDER BY l.id,s.source_id
        """).fetchall()
        narrow=next(r for r in rs if r[3] in manifest)
        widen=c.execute("""
        SELECT l.id,l.language,l.word,s.source_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.state
        FROM ipm_lexeme l JOIN ipm_lexeme_source s ON s.lexeme_id=l.id
        WHERE s.ipm_upper>0 AND NOT EXISTS(SELECT 1 FROM ipm_lexeme_source t WHERE t.lexeme_id=l.id AND t.ipm_upper IS NULL)
        AND EXISTS(SELECT 1 FROM stage643_model_rank r,json_each(r.payload,'$.documented_candidates') x
                   WHERE json_extract(x.value,'$.lexeme')=l.id)
        ORDER BY l.id,s.source_id
        LIMIT 1
        """).fetchone()
        need(widen and narrow[0]!=widen[0] and widen[3] in manifest,'both fixture directions')
    checks=[]
    for mode,r in [('narrow',narrow),('widen',widen)]:
        i,l,w,s,lo,hi,pt,st=r
        new=[lo,lo+1.,None] if mode=='narrow' else [lo,None,None]
        # Isolated temporary test fixture; do not retain its patch or database.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);patch=root/'fixture.jsonl.gz'
            z=dict(lexeme=i,language=l,word=w,source=s,prior=[lo,hi,pt,st],new=new,
                   revision='fixture-only-do-not-use',state='fixture-only-do-not-use',
                   approved_sha256=manifest[s]['adapted_sha256'],original_sha256=manifest[s]['sha256'],
                   proof=dict(fixture_only=True,sense_IPM_certified=False))
            with gzip.open(patch,'wt',encoding='utf8') as f:f.write(J(z)+'\n')
            au=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(patch),corrections=1,sources={s:dict(changed=1)})
            ap=root/'audit.json';write(ap,au)
            def ac(x,m,mp):need(x==au and m==manifest,'fixture audit')
            def rc(p,old,cfg,m,a,c):need(p==z and list(old[:4])==z['prior'],'fixture exact prior')
            target=root/'fixture.sqlite';receipt=root/'receipt.json'
            out=apply(a.base,patch,ap,a.manifest,target,receipt,policy=dict(base=sha(a.base),ledger='fixture_metadata_regression',revision='fixture-only-do-not-use',audit=ac,row=rc))
            if mode=='narrow':
                rank.LEDGER='fixture_metadata_regression';rank.LANG={l}
                rank.reconcile_rank_scope(a.base,target,{i})
            with ro(target) as c:
                cfg={s:dict(category=k) for s,k in c.execute('SELECT id,category FROM ipm_source WHERE language=?',(l,))}
                vals={s:[lo,hi] for s,lo,hi in c.execute('SELECT source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source WHERE lexeme_id=?',(i,))}
                m=profile_metadata(cfg,vals);F,cats=recalc(cfg,vals)
                expected=mode=='narrow'
                need(m['typed_frequency']==expected,'coverage changed in the intended direction')
                for table,key in [('ipm_lexeme','id'),('stage643_frequency_replay','lexeme_id')]:
                    x=json.loads(c.execute(f'SELECT payload FROM {table} WHERE {key}=?',(i,)).fetchone()[0])
                    need(x['typed_frequency']==expected and x['source_bounds_complete']==expected and near(x['weighted_IPM'],m['weighted_IPM']),'current profile contract')
                    need(near(x['F'],F),'current F replay')
                    need(all(x['categories'][k]['source_count']==v for k,v in m['source_counts'].items()),'source counts')
                nc=0
                for tab in RANKS:
                    for p, in c.execute(f'SELECT payload FROM {tab}'):
                        for x in json.loads(p)['documented_candidates']:
                            if x['lexeme']==i:
                                need(x['typed_frequency']==expected and near(x['F'],F),'current candidate flags and frequency')
                                nc+=1
                need(nc>0,'tested current documented candidates')
                for sid, in c.execute('SELECT id FROM ipm_scope WHERE lexeme_id=?',(i,)):
                    for t, in c.execute('SELECT typed_frequency FROM binding WHERE membership_id=?',(sid,)):need(bool(t)==expected,'binding coverage')
                need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'fixture integrity')
            checks.append(dict(mode=mode,lexeme=i,language=l,documented_candidate_records_checked=nc,fixture_only=True,coverage_flag=expected,weighted_IPM_checked=True,rank_reconciliation_tested=mode=='narrow'))
    write(a.out/'engine-regression.json',dict(parent='D334',tests=checks,original_checkpoint_sha256=sha(a.base),fixture_database_deleted=True,production_changed=False))
    print('ENGINE_REGRESSION',J(checks),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():raise SystemExit(1)
    run(a)
