import json,re,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]);inp=Path(__file__).with_name('source.json')
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from apply_bounds import sha,recalc
import locked_de_replay
ns=vars(locked_de_replay)
assert sha(inp)=='4c8ec264c27ab2957f5601c672aced7c13121525c34edc944fa06b20c367c0bc'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
q=json.loads(inp.read_bytes())
for k,v in {'web_sha256':ns['WEB_ORIG'],'web_body_sha256':ns['WEB_BODY'],'subtitle_sha256':ns['SUB_ORIG'],'lookup_sha256':ns['LOOKUP'],'approved':ns['APP'],'total_raw_web_rows':14793403,'total_raw_subtitle_rows':1157685,'subtitle_output_sha256':'55abda4905e1f1de43ca5e7abf02265684044c0a4e6045c0adc14f90a22bd6d2'}.items():assert q[k]==v
cfg={s:{'category':cat} for s,cat,dig in c.execute("SELECT id,category,sha256 FROM ipm_source WHERE language='de' AND available=1") if s not in ns['APP'] or dig==ns['APP'][s]}
assert len(cfg)==4 and cfg[ns['WEB']]['category']=='web' and cfg[ns['SUB']]['category']=='subtitles'
out={}
spec={
'Messstation':('st:de:latin-pivot:statio',r'me(?:ss|s)station',('Messstation\tnoun','messstation'),63.240650188640316,34.505965193303645,402844,'66ca3fc4cb8ca644c42bb9e1eca98651904f0488a874fe3f1b6a332fee117ee8'),
'Regionalbahn':('reg:de:latin-pivot:regio',r'regionalbahn',('Regionalbahn\tnoun',),69.17240718181095,8.80580270119968,921329,'e3fac09bb3c359b2b61a512d33b54dd68a725cf44ed081cad726218bc8826fd0')}
assert set(q['targets'])=={k.lower() for k in spec}
for head,(model,pattern,aliases,floor,old,line,key) in spec.items():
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
 slot,=json.loads(r)['slots']; assert slot['source'][1:3]==[line,0]
 pr={}
 for rank in ns['RANKS']:
  x,=c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,rank)).fetchone();x=json.loads(x)
  compare=[a for a in x['recorded_competitors'] if a[1] in aliases]
  assert x['representative_F_lower']==floor and {a[1] for a in compare}==set(aliases) and all(a[3]==old for a in compare) and not x['global_certified']
  pr[rank]=compare
 out[head]=dict(model=model,registered_native_reading=slot['source'],old_recorded_reference_rows=pr,cap_F=f[1],strict_margin=floor-f[1],category_envelope=cats,
   component_IPM_intervals=intervals,raw_rows={k:len(t[k]) for k in ('web','subtitle')},native_lemma_or_sense_point=False,
   scope='All joined wordforms matching bounded normal form including inflection, casing, in-token hyphen/punctuation, and German ß. Bare record remains separate, assigned mathematically same enlarged comparison cap where present. No claim about genuinely separately tokenized phrases absent from indexed lexical aliases; no global coverage closure.')
print(json.dumps(dict(schema='interal-d292-two-de-native-frequency-impact/1',source_SHA=sha(inp),db_identity='verified_immutable_parent_with_locked_scope_and_rank',compiler_SHA=sha(Path(locked_de_replay.__file__)),cases=out,no_lexeme_frequency_writes=True),ensure_ascii=False,sort_keys=True,indent=2))
