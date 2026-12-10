"""Read-only replay of exact historical transcriptio rankings and retained held senses."""
from pathlib import Path
import gzip,math,unicodedata,hashlib,json,sys,sqlite3
from decimal import Decimal as D, ROUND_CEILING
dp,bp,wp,lp=map(Path,sys.argv[1:]);d=sqlite3.connect(dp.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def H(b):return hashlib.sha256(b).hexdigest()
def get(t,x,args):
 (s,),=d.execute(f'SELECT payload FROM {t} WHERE {x}',args);return json.loads(s),H(s.encode())
bs=J(bp); w=J(wp); L=J(lp)
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
assert w['raw_rows']==10938989 and w['raw_total']==2128165157 and w['inferred_denominator']==1774340186 and w['approved_rows']==133124
assert dict(d.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',W:'4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'}
base='stage643:model:scrib:en:'; old=base+'prefix:across:trans'; mod=base+'latin-pivot:transcriptio'
O='stage643_owner_postroot_batch_model_split'
event,eH=get(O+'_history','legacy_model=? AND revision=164',(old,));assert event['authority']=='user_direct_correction' and event['no_historical_membership_or_frequency_mutation'] and not event['comparator_arrays_copied_to_children']
assert not d.execute(f'select * from {O} where legacy_model=?',(old,)).fetchall()
assert d.execute(f'select revision from {O}_history where legacy_model=?',(old,)).fetchall()==[(164,)]
assert event['exact_scope_routing']=={'et11:membership:483':mod,'et11:membership:487':old}
for i,word,m in [(483,'transcription',mod),(487,'transcribe',old)]:
 (scope,lex,sense,model,wrd),=d.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where b.model_id=?',(m,));assert (scope,lex,sense,model,wrd)==(f'et11:membership:{i}',f'et11:lexeme:{i}',f'et11:sense:{i}',m,word)
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
assert all(n('co'+sep+'transcriptions')=='cotranscriptions' for sep in ('-','‐','‑','–','—','/',' '))
s=w['targets']['split-transcription']; assert s['filter']=='transcription' and s['raw_count']==sum(z[2] for z in s['raw_exact'])==16504 and s['approved_count']==sum(z[1] for z in s['approved_exact'])==15796
assert any(n(z[1])=='transcription' for z in s['raw_exact']) and any(n(z[1])=='transcriptions' for z in s['raw_exact'])
def ipm(n,den):return float((D(n)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
pinned={}
for word,i,k,baseargs,Bb,UKb in [('cotranscription',318292,1,['co-','transcription'],314,10),('transcriptionist',323913,2,['transcription','-ist'],5,99)]:
 ref=word+'\tnoun'; d1,ch=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:scrib' AND json_extract(payload,'$.reference')=?",(ref,))
 a,=[z for z in L if z['word']==word and z['pos']=='noun'];assert a['line']==i and len(a['senses'])==k and {z['form'] for z in a['forms']}=={word+'s'}
 assert d1['v181_whole_typed_model'] is None and d1['source_articles']==1 and not d1['supplementary_slots'] and len(d1['slots'])==k
 holds=[]
 for j,(f,t) in enumerate(zip(d1['slots'],a['senses'])):
  assert f['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',i,j,a['sha256'],t['id']] and f['glosses']==t['glosses']
  assert f['status']=='prior_exact_scope_hold' and not(f['alt_of'] or f['form_of'] or f['proofs'])
  c0=f['conditional_formation']; assert c0['semantic_identity_and_admission_open'] and c0['model']==mod and [c0['literal']['args'][v] for v in ('3','4')]==baseargs
  prev,=f['v156_exact_prior_holds'];assert prev['model']==old and prev['scope_only'] and prev['table']=='stage643_v59_exact_moderation_and_model_cohorts'
  r0,rH=get(prev['table'],'model=? AND reference=? AND reading=?',(old,ref,prev['key']));assert rH==prev['sha256']
  holds.append(dict(census_source=f['source'],glosses=f['glosses'],held_V59_evidence_SHA=rH))
 bk=bs[word]; assert bk['raw_shell_count']==0 and not bk['spellings'] and bk['cooccurrence_upper_token_count']==sum(min(z[1:]) for z in bk['cooccurrence_bins'])==Bb
 assert bk['split_constituents']==(['co','transcription'] if k==1 else ['transcription','ist'])
 u=w['targets'][word]; assert u['raw_count']==UKb==sum(z[2] for z in u['raw_exact']) and not u['approved_count']
 assert any(n(z[1])==word for z in u['raw_exact']) and all(z in s['raw_exact'] for z in u['raw_exact'])
 urows={z[0]:z for z in s['raw_exact']+u['raw_exact']}; B0=ipm(Bb,95796123); W0=ipm(sum(z[2] for z in urows.values())+s['approved_count'],1774340186)
 assert len(urows)==len(s['raw_exact'])
 pinned[ref]=dict(census_sha256=ch,scope_holds=holds,exact_plurals=a['forms'],native_joined_rows=u['raw_exact'],
   BNC_grouped_ceiling=Bb,UK_broad_original_and_approved_padding=[s['raw_count'],s['approved_count']],BNC_upper=B0,WEB_upper=W0,
   normalization_covers_dash_slash=True,no_frequency_observation_or_admission=True)
for ref in ('transcribable\tadj','transcriber\tnoun'):
 cs,ch=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:scrib' AND json_extract(payload,'$.reference')=?",(ref,))
 assert cs['v181_whole_typed_model']==old and all(s['status']=='documented_formation_admission_separate' and s['model']==old for s in cs['slots'])
 assert any(a['word']=='transcribe' and a['scope']=='et11:membership:487' for s in cs['slots'] for p in s['proofs'] for a in p.get('anchors',[]))
 pinned[ref]=dict(census_sha256=ch,retained_exact_other_branch=old,native_exact_source_slots=[x['source'] for x in cs['slots']])
cs,csh=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.reference')='transcriptional\tadj'",())
assert cs['v181_whole_typed_model'] is None and all(x['status']=='undecided' for x in cs['slots'])
R=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,pH=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,mod)); r,rH=get(t,'model=?',(mod,))
 assert p['status']=='coverage_recheck_required' and not p['recorded_competitors'] and not p['unbounded_or_overlapping_recorded_competitors'] and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not r['open_internal_competitors'] and not r['open_prior_competitors'] and not p['coverage_complete'] and not p['global_certified']
 z,=r['documented_candidates']; floor=z['F'][0];assert z['lexeme']==p['documented_representative']=='et11:lexeme:483' and z['typed_frequency'] and p['representative_F_lower']==floor==28.234666415723353
 first,firstq=map(json.loads,event['original_rank'][t]); frozen=firstq['recorded_competitors']; assert len(frozen)==5 and {x['lexeme'] for x in first['documented_candidates']}=={'et11:lexeme:483','et11:lexeme:487'}
 lo,loH=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,old));assert lo['recorded_competitors']==frozen
 A={}; oldsrc={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'
  a,h=get(tab,'rank_table=? AND model=?',(t,old));assert a['recorded_competitors']==frozen;A[tab]=h
  if k=='original_cap_model':oldsrc={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
 residual=[];edges=[]
 for e in frozen:
  ref=e[1];kind=e[0];assert kind=='external'
  if ref in ('transcribable\tadj','transcriber\tnoun'):
   edges.append(dict(edge=e,disposition='different exact terminal anchor transcribe; old edge preserved',**pinned[ref]));continue
  if ref=='transcriptional\tadj':
   v=e[-1];assert v==8.202884484966278;edges.append(dict(edge=e,disposition='archive bounded but not admitted',effective_F=v,census_sha256=csh));residual.append([ref,v]);continue
  a=pinned[ref]; src=oldsrc[ref];assert src[B]==src[W]==[0,None]; subs=[x[1] for k,x in src.items() if 'hermit_' in k]; assert len(subs)==2 and all(x is not None for x in subs)
  f=(math.log1p(a['BNC_upper'])+math.log1p(a['WEB_upper'])+math.log1p(sum(subs)/2))*100/(3*math.log(301)); assert f<floor
  edges.append(dict(edge=e,disposition='hold unchanged; whole hypothetical candidate strictly bounded',effective_F=f,prior_source_IPM=src,new_source_IPM={**src,B:[0,a['BNC_upper']],W:[0,a['WEB_upper']]},**a));residual.append([ref,f])
 assert len(edges)==5 and len(residual)==3
 R.append(dict(model=mod,rank_table=t,winner=z['lexeme'],F=z['F'],F_lower=floor,live_rank_sha256=rH,live_q_sha256=pH,predecessor_q_sha256=loH,owner_event_sha256=eH,
 archived=A,archived_full_comparator_roster=frozen,source_proofs=edges,residual_with_effective_F=residual,maximum_possible_F=max(x[1] for x in residual),old_live_edges=p['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=R,source_hashes={p.name:H(p.read_bytes()) for p in (bp,wp,lp)},no_source_observation_or_membership_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
