"""Reconcile three disjoint, source-pinned recorded comparison proofs."""
import argparse,decimal,gzip,hashlib,json,math,sqlite3
from pathlib import Path
D=decimal.Decimal; CEIL=decimal.ROUND_CEILING
RANKS=('stage643_model_rank','stage643_working_rank')
O='stage643_owner_postroot_batch_model_split'
POOL='stage643_current_recorded_pool'
ARCH='stage643_original_cap_model_disposition'
CENSUS='stage643_v181_reconciled_census'
BNC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
WEB='de/sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
E=Path(__file__).resolve().parent/'evidence'
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def bsha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def J(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def run(path,approved,old_de,old_en):
 c=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 e=load(E/'erupt.json');st=load(E/'st-web.json');x=load(E/'bnc-counts.json');dicts=load(E/'dict.json')
 need=lambda v,msg:None if v else (_ for _ in ()).throw(ValueError(msg))
 def runread(t,where,args):
  s,=c.execute(f'SELECT payload FROM {t} WHERE {where}',args).fetchone()
  return json.loads(s),H(s)
 def rlock(t,where,args):
  z,h=runread(t,where,args)
  return z,[t,where,list(args),h]
 def latest(t,m,w):
  r,rp=runread(t,'model=?',(m,));q,qp=runread(POOL,'rank_table=? AND model=?',(t,m))
  d,=(x for x in r['documented_candidates'] if x['lexeme']==w)
  need(r['documented_representative']==q['documented_representative']==w and d['typed_frequency'] and q['representative_F_lower']==d['F'][0],'unchanged typed incumbent')
  need(q['status']=='coverage_recheck_required' and not q['global_certified'] and not q['coverage_complete'],'no global scope')
  return dict(rank_table=t,model=m,winner=w,F=d['F'],live_rank_sha256=rp,live_q_sha256=qp,live_edges=q['recorded_competitors'],
    recorded_only=True,coverage_complete=False,global_certified=False)
 score=lambda v:100.0 if v is None else min(100.,100.*math.log1p(v)/math.log(301))
 out=[]
 # Erupt: exact owner archived positive recorded disposition; eruption moved to an authoritatively distinct model.
 for p in e['proposed_rank_only_rows']:
  t=p['rank_table'];m=p['model'];w=p['representative'];a=latest(t,m,w)
  need(a['live_rank_sha256']==p['current_rank_sha256'] and a['live_q_sha256']==p['current_pool_sha256'],'erupt active candidate and exact roster')
  ev,lk=rlock(O,'legacy_model=?',(m,))
  need(lk[-1]==e['owner_event_sha256'] and ev['authority']=='user_direct_correction','erupt owner scope route')
  rr,qq=map(json.loads,ev['original_rank'][t]);need(qq['strict_recorded_representative']==w and not qq['recorded_competitors'],'positive owner source roster')
  hist=[rlock(k,'rank_table=? AND model=?',(t,m))[1] for k in sorted(e['archive_dispositions'])]
  need(all(y[-1]==e['archive_dispositions'][y[0]][t]['payload_sha256'] for y in hist),'erupt archive layers')
  maxother=max(x['F'][1] for x in rr['documented_candidates'] if x['lexeme']!=w)
  need(maxother<p['F_lower'],'eruption sibling still strictly below prior floor')
  out.append({**a,'maximum_possible_F':maxother,'archive_locks':[lk]+hist,'proof_source':'erupt.json',
              'prior_comparators':qq['recorded_competitors'],'previous_documented':rr['documented_candidates']})
 # Substanz: all three shared-shell heads get a conservative bound from the exact published deWaC native envelope, not approved lexical IPM.
 dp,gp=map(lambda p:json.loads(gzip.decompress(p.read_bytes())),(old_de,old_en))
 drows=[v for v in dp if v['model']=='stage643:model:st:de:latin-pivot:substans']
 need(len(drows)==2 and st['approved_inverse_exact_rows'] and st['not_lexical_or_sense_allocation'] and not st['source_bridge_validated_full'],'only preserved D191 rank-only original-source scope')
 need(st['raw_matching_token_mass']==3097 and st['matching_approved_rows']==[['25351','substantiv','1.881691'],['203023','substantivs','0.090726']],'positive original and approved controls')
 need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(WEB,)).fetchone()==(st['approved_sha256'],),'German corpus current approved source bytes')
 orig='stage643:model:st:de:prefix:under:sub'
 for z in drows:
  t=z['rank_table'];m=z['model'];w=z['winner'];a=latest(t,m,w)
  need(a['live_rank_sha256']==z['live_rank_sha256'] and a['live_q_sha256']==z['live_q_sha256'],'Substanz live scope')
  cur,cl=rlock(ARCH,'rank_table=? AND model=?',(t,orig))
  e0,el=rlock(O+'_history','revision=? AND legacy_model=?',(z['owner_revision'],orig));need(el[-1]==z['owner_history_sha256'],'Substanz archived owner scope')
  cands=[v for v in st['competitor_effect'] if v['rank_table']==t]
  by={v['recorded_edge']['candidate']:v for v in cands};need(set(by)=={'substantivieren','substantivierung','verbalsubstantiv'},'all and only three original high candidates')
  rec={h['candidate']:h for h in cur['external_blocker_source_intervals']}
  new={}
  for n,b in by.items():
   r=rec[n];need(r==b['recorded_edge'] and cl[-1]==b['legacy_roster'] and a['live_q_sha256']==b['locked_roster'],'Substantiv exact frozen original comparison links')
   v=r['nonpoint_sources'];need(v[WEB]==[0,None] and all(x[0]==0 for x in v.values()),'no original source value overwritten')
   up=(100+score(float(st['conditional_web_IPM_upper'])))/3
   need(abs(up-b['conditional_F_upper'])<1e-10,'independent conservative F upper recalculation')
   new[n]=up
  old=z['old_comparison_roster']
  v=[new.get(o[1],o[-1]) for o in old if o[0]=='external' or o[0].startswith('prior')]
  live,_=runread(t,'model=?',(m,))
  v += [q['F'][1] for q in live['documented_candidates'] if q['lexeme']!=w]
  v += [rm['F'][1] for rm in z['routes'].values() if rm['model']!=m]
  need(len(v)>=len(old) and max(v)<a['F'][0],'all exact recorded and sibling candidates bounded')
  out.append({**a,'maximum_possible_F':max(v),'archive_locks':[cl,el], 'prior_comparators':old,'narrowed_recorded_caps':new,
    'scope':'native web complete spelling envelope, not approved point, conservative class arithmetic under prior D191'})
 # Attraction: two explicitly different positive wordformation routes and one conservative BNC spelling envelope.
 cm,=[v for v in gp['models'] if v['model']=='stage643:model:trah:en:latin-pivot:attractio']
 expect={'attractable\tadj':('stage643:model:trah:en:prefix:direction:ad','From attract + -able.'),
         'attractivity\tnoun':('stage643:model:trah:en:latin-pivot:attractivus','From attractive + -ity.'),
         'chemoattraction\tnoun':(None,'From chemo- + attraction.')}
 canon=[];locks=[]
 for ref,(model,edge) in expect.items():
  rr=c.execute(f"SELECT id,payload FROM {CENSUS} WHERE json_extract(payload,'$.reference')=?",(ref,)).fetchall()
  (i,p),=rr;d=json.loads(p);need(d['v181_whole_typed_model']==model and len(d['slots'])==1 and not d['supplementary_slots'],'literal model routing')
  s=d['slots'][0];w=ref.split('\t')[0];h,=[v for v in dicts if v['word']==w and v['line']==s['source'][1]]
  need(h['sha256']==s['source'][3] and edge in h['etymology_text'],'direct first formative, no ancestor shortcut')
  if model is not None:need(model!=cm['model'] and s['status']=='documented_formation_admission_separate','preserve existing alternative formation')
  else:
   forms=[w]+[v['form'] for v in h.get('forms') or []]
   need(all('chemoattract' in v.casefold().replace('-','') for v in forms),'source envelope covers every documented form')
  locks.append([CENSUS,'id=?',[i],H(p)])
  canon.append(dict(reference=ref,model=model,route=edge,proof=s['source']))
 r=x['chemoattract'];need(r.get('chemoattraction')==1 and sum(r.values())==30,'full native positive corpus enclosure')
 need(bsha(approved)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f','approved BNC preimage')
 ap=load(approved);hits=[(i,w,v) for i,a in ap.items() for w,v in a.items() if 'chemoattract' in w.casefold().replace('-','')]
 N=(D(sum(r.values()))*D(1000000)/D(95796123)+sum(D(str(x[2])) for x in hits)).quantize(D('.000001'),rounding=CEIL)
 up=(100+score(float(N)))/3
 for z in cm['projection_rows']:
  t=z['rank_table'];m=z['model'];w=z['representative'];a=latest(t,m,w)
  need(a['live_rank_sha256']==z['rank_sha256'] and a['live_q_sha256']==z['pool_sha256'],'Attraction exact active roster')
  eh=[rlock(k,'rank_table=? AND model=?',(t,cm['predecessor']))[1] for k in cm['archived_layers']]
  need(set(v[1] for v in cm['all_exact_archive_edges'])==set(expect) and not a['live_edges'],'all exact old edges and no additional recorded')
  need(up<a['F'][0],'strict source envelope')
  out.append({**a,'maximum_possible_F':up,'archive_locks':eh+locks,'prior_comparators':cm['all_exact_archive_edges'],
              'documented_other_routes_and_bound':canon,'positive_bnc_exact_wordform_count':1,'bnc_ipm_upper':float(N),'all_original_envelope_wordforms':r,'approved_envelope':hits})
 need(len(out)==6,'three exact recorded models in both projections')
 return dict(records=sorted(out,key=lambda a:(a['rank_table'],a['model'])),global_certified=False,scope='recorded only')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','approved','old_de','old_en'):p.add_argument(k,type=Path)
 a=p.parse_args();print(J(run(a.base,a.approved,a.old_de,a.old_en)))
