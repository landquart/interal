"""Conservative bound for a single counted competitor; preserve its pending admission."""
from pathlib import Path
import argparse,decimal,hashlib,json,math,sqlite3
D=decimal.Decimal; P=Path(__file__).resolve().parent
def h(s):return hashlib.sha256(s).hexdigest()
M='stage643:model:dent:en:native-prefix:in'
KEY='nanoindentation\tnoun'
RANK=('stage643_model_rank','stage643_working_rank')
POOL='stage643_current_recorded_pool'
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'
def run(base,approved):
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def p(t,w,a):
  data,=db.execute(f'SELECT payload FROM {t} WHERE {w}',a).fetchone()
  return json.loads(data),[t,w,list(a),h(data.encode())]
 e=json.loads((P/'evidence/nano.json').read_text())
 assert e['archive_sha256']=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
 assert e['lookup_sha256']=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
 assert e['rows']==13183627 and e['denominator']==95796123
 d,pl=sorted(e['dictionary'],key=lambda x:x['line'])
 assert (d['word'],d['pos'],d['line'],pl['word'],pl['pos'],pl['line'])==('nanoindentation','noun',293218,'nanoindentations','noun',293219)
 assert d['etymology_text'].endswith('From nano- + indentation.') and len(d['slots'])==len(pl['slots'])==1
 assert pl['slots'][0]['form_of'][0]['word']=='nanoindentation'
 t='stage643_v181_reconciled_census'
 cid,=db.execute(f"select id from {t} where json_extract(payload,'$.language')='en' and json_extract(payload,'$.reference')=?",(KEY,)).fetchone()
 cs,cl=p(t,'id=?',(cid,)); z,=cs['slots']
 assert cs['source_articles']==1 and not cs['supplementary_slots'] and cs['v181_whole_typed_model'] is None
 assert z['source'][1:]==[d['line'],0,d['sha256'],d['slots'][0]['id']]
 assert z['glosses']==d['slots'][0]['glosses'] and z['status']=='prior_exact_scope_hold'
 assert z['conditional_formation']['semantic_identity_and_admission_open'] and z['conditional_formation']['model']==M
 f,=z['v156_exact_prior_holds']; history,hl=p(f['table'],'model=? AND reference=? AND reading=?',(M,KEY,f['key']))
 assert hl[-1]==f['sha256'] and not history['membership_admitted']
 assert sum(min(z[1:]) for z in e['length_overlap'])==e['grouped_extra_upper']==5
 # Deliberately use the weaker total eligible nano-prefix token cap (129),
 # rather than needing simultaneous occurrence, punctuation adjacency or document identity.
 assert e['part_totals']==[129,92] and not e['direct']
 raw=approved.read_bytes()
 assert h(raw)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
 assert db.execute('select sha256 from ipm_source where id=?',(S,)).fetchone()==(h(raw),)
 n=lambda w:''.join(ch for ch in w.casefold() if ch.isalpha())
 extra=[(i,w,v) for i,a in json.loads(raw).items() for w,v in a.items() if n(w).startswith('nanoindent')]
 bnc=(D(e['part_totals'][0])*1000000/e['denominator']+sum(D(str(x[2])) for x in extra)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING)
 def f(v):return min(100.,100.*math.log1p(v)/math.log(301))
 rows=[]
 for t in RANK:
  r,rl=p(t,'model=?',(M,)); q,ql=p(POOL,'rank_table=? AND model=?',(t,M))
  w=q['documented_representative']; d0,=(x for x in r['documented_candidates'] if x['lexeme']==w)
  assert d0['typed_frequency'] and d0['F'][0]==q['representative_F_lower']==10.903927889741551
  assert q['status']=='recorded_competitor_not_strictly_bounded' and not r['new_or_changed_model_competitor_coverage_requires_recheck']
  ar,al=p('stage643_original_cap_model_disposition','rank_table=? AND model=?',(t,M))
  hit,=ar['external_blocker_source_intervals']; orig,=q['recorded_competitors']
  assert ar['recorded_competitors']==q['recorded_competitors']==q['unbounded_or_overlapping_recorded_competitors']
  assert orig[0:2]==['external',KEY] and hit['candidate']==KEY and hit['F_upper']==orig[-1]
  assert hit['nonpoint_sources']=={S:[0,None],'en/hermit_2016_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':[0,0.0],
    'en/hermit_2018_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json':[0,0.0],
    'en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json':[0,0.064249]}
  v=math.fsum([f(float(bnc)),f(0),f(.064249)])/3
  assert v<d0['F'][0]
  rows.append(dict(rank_table=t,model=M,winner=w,F=d0['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
   live_edges=q['recorded_competitors'],held_edge=orig,new_edges=[orig[:3]+[v]],maximum_possible_F=v,archive_locks=[cl,hl,al],
   recorded_only=True,coverage_complete=False,global_certified=False,proof={'BNC_conservative_token_count':129,'BNC_IPM_upper':float(bnc),
   'BNC_extra_approved_orthographic_matches':extra,'original_other_IPM_envelopes':hit['nonpoint_sources'],'exact_lexical_hold_unchanged':True}))
 return {'records':rows,'global_certified':False,'scope':'recorded only'}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','approved'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args()
 print(json.dumps(run(a.base,a.approved),ensure_ascii=False,sort_keys=True,indent=2))
