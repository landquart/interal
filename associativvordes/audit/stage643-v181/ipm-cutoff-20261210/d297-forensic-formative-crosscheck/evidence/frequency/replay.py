import json,re,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);inp=Path(__file__).with_name('source.json')
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from apply_bounds import sha,recalc
import locked_de_replay
ns=vars(locked_de_replay)
assert sha(inp)=='25e439f6327391abea78c7ac74d9015244749fcfa3c536a224ab04df124ead42'
D='immutable_parent_with_source_ledger_and_rank_locks'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
q=json.loads(inp.read_bytes())
for k,v in {'web_sha256':ns['WEB_ORIG'],'web_body_sha256':ns['WEB_BODY'],'subtitle_sha256':ns['SUB_ORIG'],'lookup_sha256':ns['LOOKUP'],'approved':ns['APP'],'total_raw_web_rows':14793403,'total_raw_subtitle_rows':1157685,'subtitle_output_sha256':'55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2'}.items():assert q[k]==v
cfg={s:{'category':cat} for s,cat,dig in c.execute("SELECT id,category,sha256 FROM ipm_source WHERE language='de' AND available=1") if s not in ns['APP'] or dig==ns['APP'][s]}
assert len(cfg)==4 and cfg[ns['WEB']]['category']=='web' and cfg[ns['SUB']]['category']=='subtitles'
out={}
spec={
'bistabil':('st:de:latin-pivot:stabilis',r'bistabil',('bistabil\tadj',),59.13374173377808,66.66666666666667,30659,'24001ee307d74733d4a3c13b3e7f0ec02c7965d10c5fd8ea1d8faa3a113b546a',[0]),
'Action':('ag:de:latin-pivot:actio',r'^action(?:s|en)?$',('Action\tnoun','action'),70.83341235857802,40.9896126488582,684476,'6f6b88636421be2cda75df828dc13bd2995d402c4b3ec10119ea5d5320b79b6b',[0,1])}
assert set(q['targets'])=={k.lower() for k in spec}
for head,(model,pattern,aliases,floor,old,line,key,slots) in spec.items():
 model='stage643:model:'+model
 t=q['targets'][head.lower()];assert t['stable_pattern']==pattern
 normal=ns['normal']
 assert all(re.search(pattern,normal(x[1])) for x in t['web']);
 assert all(any(re.search(pattern,normal(s)) for s in x[1:3]) for x in t['subtitle'])
 assert all(re.search(pattern,normal(x[1])) for v in t['cleaned'].values() for x in v)
 for v in (t['web'],t['subtitle'],*t['cleaned'].values()):assert len({x[0] for x in v})==len(v) and all(x[0]>0 and x[-1]>0 for x in v)
 cap=ns['derive_upper'](t['web'],t['subtitle'],t['cleaned']);assert cap==t['upper']
 intervals={s:[0,cap.get(s)] for s in cfg}
 f,cats=recalc(cfg,intervals);assert f[0]==0 and f[1]<floor and cats['normative']['mean_IPM']==[0,None]
 r,=c.execute('select payload from stage643_v181_reconciled_census where id=?',(key,)).fetchone()
 readings=json.loads(r)['slots']; frozen=[readings[j]['source'] for j in slots]
 assert [p[1:3] for p in frozen]==[[line,j] for j in slots]
 overlay=[json.loads(p) for p, in c.execute("select payload from stage643_v295_national_formation_scope_overlay where json_extract(payload,'$.census_id')=?",(key,))]
 assert len(overlay)==len(slots) and all(j['production'] is False if 'production' in j else j['development_only'] for j in overlay)
 pr={}; historic_D193={}
 for rank in ns['RANKS']:
  x,=c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,rank)).fetchone();x=json.loads(x)
  compare=[a for a in x['recorded_competitors'] if a[1] in aliases]
  assert x['representative_F_lower']==floor and {a[1] for a in compare}==set(aliases) and all(a[3]==old for a in compare) and not x['global_certified']
  pr[rank]=compare
  if head=='bistabil':
   d0,=c.execute('select payload from stage643_exact_de_recorded_native_batch_d193 where model=? and rank_table=?',(model,rank)).fetchone();d0=json.loads(d0)
   assert d0['candidate_native_uppers']['bistabil\tadj']==33.85463992146533 and d0['F'][0]==floor
   assert compare[0] in d0['original_competitors'] and abs(f[1]-33.85463992146533)<1e-10
   historic_D193[rank]=d0['candidate_native_uppers']['bistabil\tadj']
 out[head]=dict(model=model,registered_native_readings=frozen,old_recorded_reference_rows=pr,cap_F=f[1],strict_margin=floor-f[1],category_envelope=cats,
   component_IPM_intervals=intervals,raw_rows={k:len(t[k]) for k in ('web','subtitle')},native_lemma_or_sense_point=False,historical_D193_exact=historic_D193,
   scope='All original case, diacritic and in-token punctuation folded. Action includes all whole head homographs and plausible singular/permitted stem-plus-s/en spelling, not distinct lexeme Aktion. The two exact source readings remain separate and have no inferred point. No global proof.')

print(json.dumps(dict(schema='interal-d296-two-de-native-frequency-impact/1',source_SHA=sha(inp),db_SHA=D,compiler_SHA=sha(Path(locked_de_replay.__file__)),cases=out,no_lexeme_frequency_writes=True),ensure_ascii=False,sort_keys=True,indent=2))
