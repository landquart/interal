"""Both archived challengers must have a strict rounded bound in each projection."""
import hashlib,json,math,sqlite3,sys,unicodedata,decimal
from pathlib import Path
D=decimal.Decimal; P=Path(__file__).resolve().parent
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'
U='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
C='stage643_v181_reconciled_census'; Q='stage643_current_recorded_pool'
R=('stage643_model_rank','stage643_working_rank')
p0,pb,pu=map(Path,sys.argv[1:]);db=sqlite3.connect(p0.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(p):return json.loads(p.read_bytes())
def h(s):return hashlib.sha256(s).hexdigest()
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
def payload(t,w,a):
 x,=db.execute(f'SELECT payload FROM {t} WHERE {w}',a).fetchone()
 return json.loads(x),[t,w,list(a),h(x.encode())]
b=pb.read_bytes();u=pu.read_bytes()
assert h(b)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
assert h(u)=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
for nm,v in ((S,b),(U,u)):assert db.execute('select sha256 from ipm_source where id=?',(nm,)).fetchone()==(h(v),)
e=J(P/'evidence/source-union.json'); H=J(P/'evidence/typed-heads.json'); B=J(P/'evidence/broadened-bnc.json')
cases={
 'strig:en:latin-pivot:stringens-lexicalized-adjective':(('overstringent','adj',1302484),('understringent','adj',1302488)),
 'numer:en:native-suffix:relational:-ique':(('alphanumerical','adj',137412),('alphanumerical','noun',137413),('nonnumerical','adj',227695),('numericalness','noun',321469))
}
assert e['bnc_archive_sha256']=='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
assert e['uk_archive_sha256']=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4'
assert e['uk_publisher_body_sha256']=='fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb'
assert e['bnc_lookup_sha256']=='8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'
AA=[{(rank,key):v for rank,row in json.loads(x).items() for key,v in row.items()} for x in (b,u)]
def cap(count,den,values):return (D(count)*1_000_000/den+sum(D(str(x)) for x in values)).quantize(D('.000001'),rounding=decimal.ROUND_CEILING)
def f(v):return min(100.,100.*math.log1p(v)/math.log(301))
out=[]
for m0,refs in sorted(cases.items()):
 m='stage643:model:'+m0; data={}; L=[]
 for w,pos,rowno in refs:
  key=w+'\t'+pos
  cid,=db.execute(f"SELECT id FROM {C} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')=?",(key,)).fetchone()
  d,l=payload(C,'id=?',(cid,));L.append(l)
  h0,=(v for v in H if v['word']==w and v['pos']==pos)
  assert h0['line']==rowno and len(d['slots'])==len(h0['senses'])
  assert d['v181_whole_typed_model']==m and d['source_articles']==1 and not d['supplementary_slots']
  for ix,(z,sl) in enumerate(zip(d['slots'],h0['senses'],strict=True)):
   assert z['source'][1:]==[rowno,ix,h0['raw_sha'],sl['id']] and z['glosses']==sl['glosses']
   assert z['status']=='documented_formation_admission_separate' and not z.get('holds') and not z.get('v156_exact_prior_holds')
  x=e['records'][w]; forms=set(x['spellings'])
  assert x['not_a_frequency_assignment'] and [w,pos,rowno,h0['raw_sha']] in x['native_head_rows']
  assert all(n(t['form']) in forms for t in h0['forms'] if t.get('form'))
  seen={w}
  while True:
   another=[z2 for z2 in H if z2['word'] not in seen and any(v['word'].casefold() in seen for _,v in z2['incoming'])]
   if not another:break
   for v in another:
    assert n(v['word']) in forms and all(n(t['form']) in forms for t in v['forms'] if t.get('form'))
    seen.add(v['word'])
  assert x['bnc_split_grouped']==[None,[]]
  assert len({z[0] for z in x['uk_raw']})==len(x['uk_raw'])
  approved=[]
  for ix,k in enumerate(('bnc_approved','uk_approved')):
   aa=AA[ix];xx=x[k];expected={(r,w0):v for (r,w0),v in aa.items() if any(q in n(w0) for q in forms)}
   assert len(expected)==len(xx) and expected=={(r,w0):v for r,w0,v in xx}
   approved.append([v for _,_,v in xx])
  if w in ('overstringent','understringent'):
   prefix='over' if w=='overstringent' else 'under'
   pooled=J(P/'evidence/bnc-stringent-parts.json')[prefix]
   assert pooled['left']==[prefix] and pooled['right']==['stringent'] and pooled['source_sha256']==e['bnc_archive_sha256']
   assert pooled['lookup_sha256']==e['bnc_lookup_sha256'] and pooled['source_rows']==13183627
   split=pooled['aggregated_min_upper']
   assert split==sum(min(z[1:]) for z in pooled['grouped_receipt'])
   br=x['bnc_raw'];ad=list(approved[0])
  else:
   br=B[w]['spellings']; stem=B[w]['maximum_character_shell_only']
   assert all(stem in y for y in forms) and sum(br.values())==B[w]['raw_shell_count']
   assert all(br.get(k)==v for k,v in x['bnc_raw'].items())
   assert sum(min(z[1:]) for z in B[w]['cooccurrence_bins'])==B[w]['cooccurrence_upper_token_count']
   split=B[w]['cooccurrence_upper_token_count']
   ad=[v for (_,w0),v in AA[0].items() if stem in n(w0)]
  approved_bnc_identity={}
  if w=='numericalness':
   observed={w0:v for (_,w0),v in AA[0].items() if 'numerical' in n(w0)}
   expected={'numerical':708,'numerically':191}
   assert set(observed)==set(expected) and all(br[k]==v for k,v in expected.items())
   for grouping_term,total in expected.items():
    exact_ipm=(D(total)*1000000/95796123).quantize(D('.000001'),rounding=decimal.ROUND_HALF_UP)
    assert exact_ipm==D(str(observed[grouping_term]))
   # Do not use the single "numerical&nbsp" markup row as literal lexical evidence.
   assert not x['uk_raw']
   approved_bnc_identity=expected
   ad=[]
  count=sum(br.values())+split; assert count>0
  srcUK=J(P/'evidence/broadened-uk.json')
  if w in srcUK:
   uk0=srcUK[w];pat=uk0['filter'];assert all(pat in y for y in forms)
   rc={z[0]:z for z in uk0['raw_exact']}; assert len(rc)==len(uk0['raw_exact']) and sum(z[2] for z in rc.values())==uk0['raw_count']>0
   uu=[v for (_,w0),v in AA[1].items() if pat in n(w0)]
  else:
   rc={z[0]:z for z in x['uk_raw']}
   uu=list(approved[1])
  forced={'overstringent':'stringent','understringent':'stringent','alphanumerical':'numerical','nonnumerical':'numerical','numericalness':'numerical'}.get(w)
  duplicate_receipt={}
  offset=0
  if forced:
   a=J(P/'evidence/uk-component-overlap.json')[forced]
   raw=a['literal_normalized_rows']; assert len(raw)==len({z[0] for z in raw})
   group=[z for z in raw if z[1].strip().casefold().strip('".')==forced]
   approved_ipm,=[v for (_,w0),v in AA[1].items() if w0==forced]
   overlap=sum(z[2] for z in group)
   assert (D(overlap)*1000000/1774340186).quantize(D('.000001'),rounding=decimal.ROUND_HALF_UP)==D(str(approved_ipm))
   offset=a['extra_compatible_bound_without_reallocation']
   assert offset in (0,1) and all(n(z[1])==forced for z in raw)
   duplicate_receipt={'term':forced,'exact_approved_physical_overlap':overlap,'full_literal_original_bucket':sum(z[2] for z in raw)+offset,
   'literal_transform':'trim Unicode whitespace, casefold, strip ASCII quotes and periods at both ends','same_approved_IPM_not_added_again':True}
   for z in raw:
    assert rc.get(z[0],z)==z
    rc[z[0]]=z
  assert sum(y[2] for y in rc.values())>0
  bp=cap(count,95796123,ad);up=cap(sum(y[2] for y in rc.values())+offset,1774340186,uu)
  data[key]=(bp,up,{'positive_compatible_BNC_tokens':count,'BNC_counted_split_upper':split,'UK_raw_complete_spelling_loci':[rc[j] for j in sorted(rc)],'UK_same_source_overlap_readout':duplicate_receipt,'BNC_same_source_exact_overlap':approved_bnc_identity,'spelling_inventory':x['spellings']})

 for t in R:
  r,rl=payload(t,'model=?',(m,));q,ql=payload(Q,'rank_table=? AND model=?',(t,m,))
  assert q['status']=='recorded_competitor_not_strictly_bounded' and not r['open_internal_competitors'] and not r['open_prior_competitors']
  assert not r['new_or_changed_model_competitor_coverage_requires_recheck']
  w0=q['documented_representative'];dd,=(v for v in r['documented_candidates'] if v['lexeme']==w0)
  assert dd['typed_frequency'] and dd['F'][0]==q['representative_F_lower']
  ar,al=payload('stage643_original_cap_model_disposition','rank_table=? AND model=?',(t,m));locks=[*L,al]
  assert ar['recorded_competitors']==q['recorded_competitors']
  held=q['unbounded_or_overlapping_recorded_competitors']
  assert len(held)==len(refs) and {z[1] for z in held}==set(data) and all(z[0]=='external' for z in held)
  scores={};proof={}
  for edge in held:
   key=edge[1]
   v,=(y for y in ar['external_blocker_source_intervals'] if y['candidate']==key)
   pr=v['nonpoint_sources']; assert v['F_upper']==edge[-1] and [k for k,y in pr.items() if y==[0,None]]==[S,U]
   subs=[a[1] for s,a in pr.items() if 'hermit_' in s];assert len(subs)==2 and len(pr)==4
   bp,up,src=data[key]
   sc=math.fsum([f(float(bp)),f(float(up)),f(math.fsum(subs)/2)])/3
   scores[key]=sc;proof[key]={**src,'finite_token_envelopes':{'BNC':float(bp),'UKWaC':float(up)},'prior_source_IPM':pr}
  edges=[y if y[1] not in scores else y[:3]+[scores[y[1]]] for y in q['recorded_competitors']]
  mxx=max([y[-1] for y in edges]+[v['F'][1] for v in r['documented_candidates'] if v['lexeme']!=w0]);assert mxx<dd['F'][0]
  out.append(dict(rank_table=t,model=m,winner=w0,F=dd['F'],live_rank_sha256=rl[-1],live_q_sha256=ql[-1],
   live_edges=q['recorded_competitors'],held_edges=held,new_edges=edges,maximum_possible_F=mxx,archive_locks=locks,
   recorded_only=True,coverage_complete=False,global_certified=False,proof={'exact_competitors':proof,'all_other_recorded_and_documented_candidates_included':True,'source_points_written':False}))
print(json.dumps({'records':sorted(out,key=lambda a:(a['rank_table'],a['model'])),'recorded_only':True},ensure_ascii=False,sort_keys=True,indent=2))
