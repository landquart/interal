"""Read-only exact recorded comparison for the English devolution child."""
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING
import gzip,hashlib,math,sqlite3,sys,json,unicodedata
C,L,Bp,Wp,BE,WE=map(Path,sys.argv[1:]);c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def H(x):return hashlib.sha256(x).hexdigest()
def get(t,x,args):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',args);return json.loads(s),H(s.encode())
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
lex,b0,w0,b1,w1=map(J,(L,Bp,Wp,BE,WE)); w=w0['targets']
assert w0['raw_rows']==w1['rows']==10938989 and w0['raw_total']==w1['raw_mass']==2128165157 and w0['inferred_denominator']==w1['denominator']==1774340186 and w0['approved_rows']==133124
assert w1['archive_sha']=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4' and w1['approved_sha']=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',W:w1['approved_sha']}
m='stage643:model:volu:en:latin-pivot:devolutio'; legacy='stage643:model:volu:en:prefix:away:de'
O='stage643_owner_postroot_batch_model_split'
event,eh=get(O+'_history','legacy_model=? AND revision=130',(legacy,));assert event['authority']=='user_direct_correction' and event['no_historical_membership_or_frequency_mutation'] and not event['comparator_arrays_copied_to_children']
assert c.execute(f'select revision from {O}_history where legacy_model=?',(legacy,)).fetchall()==[(130,)] and not c.execute(f'select * from {O} where legacy_model=?',(legacy,)).fetchall()
assert event['exact_scope_routing']=={'et11:membership:12816':legacy,'et11:membership:12817':m}
for i,q,v in [(12816,'devolve',legacy),(12817,'devolution',m)]:
 z,=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where b.model_id=?',(v,))
 assert z==(f'et11:membership:{i}',f'et11:lexeme:{i}',f'et11:sense:{i}',v,q)
natives={v['word']:v for v in lex}; assert len(natives)==len(lex) and {v['lang_code'] for v in lex}=={'en'}
inter=natives['devolved'];s,=inter['senses']
assert inter['pos']=='verb' and s['form_of']==[{'word':'devolve'}] and s['glosses']==['simple past and past participle of devolve'] and inter['line']==193245
falls={
 'devolvement\tnoun':('From devolve + -ment.',473119,'https://cag.gov.in/uploads/download_audit_report/2016/Chapter_5_Public_Debt_Management_Performance_Audit.pdf#page=2'),
 'devolver\tnoun':('From devolve + -er.',190403,None),
 'undevolved\tadj':('From un- + devolved.',555717,'https://publications.parliament.uk/pa/cm201213/cmselect/cmwelaf/c816-i/c81601.htm'),
 'devolutionary\tadj':('From devolution + -ary.',292406,None),
}
safe={'devolvable\tadj','devolvee\tnoun','redevolve\tverb'}
proof={}
for ref in sorted(set(falls)|safe):
 a,ah=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:volu' AND json_extract(payload,'$.reference')=?",(ref,))
 if ref in safe:
  assert a['v181_whole_typed_model']==legacy and all(s['status']=='documented_formation_admission_separate' and s['model']==legacy for s in a['slots'])
  assert any(q.get('scope')=='et11:membership:12816' for s in a['slots'] for p in s['proofs'] for q in p.get('anchors',[]))
  proof[ref]=dict(census_sha256=ah,source_slots=[x['source'] for x in a['slots']],rank_only_other_terminal='devolve',same_old_model=legacy);continue
 assert a['v181_whole_typed_model'] is None and a['source_articles']==1 and not a['supplementary_slots']
 wkey,pos=ref.split('\t'); k=natives[wkey]; literal,line,src=falls[ref]
 assert k['pos']==pos and k['line']==line and k['etymology_text'].endswith(literal) and len(k['senses'])==len(a['slots'])
 held=[]
 for i,(old,s) in enumerate(zip(a['slots'],k['senses'])):
  assert old['status']=='prior_exact_scope_hold' and old['source']==['4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',line,i,k['sha_without_newline'],s['id']] and old['glosses']==s['glosses'] and not(s['alt_of'] or s['form_of'])
  h,=old['holds'] or old['v156_exact_prior_holds']; assert h['model']==legacy
  q,h0=get(h['table'],'model=? AND reference=? AND reading=?',(legacy,ref,h['key']));assert h0==h['sha256']
  held.append(dict(native_source=old['source'],glosses=old['glosses'],held_source_sha256=h0))
 proof[ref]=dict(census_sha256=ah,held_status_preserved=True,held_slots=held,literal_word_formation=literal,forms=k['forms'],quoted_primary_attestation=src)
 if wkey=='undevolved':proof[ref].update(intermediate_devolved_form_of=inter)
 if wkey=='devolutionary':assert {f['form'] for f in k['forms']}=={'more devolutionary','most devolutionary'}
 else:proof[ref]['rank_only_other_terminal']='devolve'
def up(x,den):return float((D(x)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
def bc(z):
 assert z['cooccurrence_upper_token_count']==sum(min(j[1:]) for j in z['cooccurrence_bins']) and z['raw_shell_count']==sum(z['spellings'].values())
 return z['cooccurrence_upper_token_count']+z['raw_shell_count']
def wr(z):
 assert z['raw_count']==sum(q[2] for q in z['raw_exact']) and z['approved_count']==sum(q[1] for q in z['approved_exact'])
 return z['raw_exact'],z['approved_exact']
v=b0['devolutionary']; assert v['spellings']=={'devolutionary':2} and v['split_constituents']==['devolution','ary']
q=b1['volutionary-host']; assert q['split_constituents']==['de','volutionary']
# Only one additional split envelope for de + volutionary; its standalone physical tail controls.
bcap=bc(v)+sum(min(k[1:]) for k in q['cooccurrence_bins'])
assert q['cooccurrence_upper_token_count']==sum(min(k[1:]) for k in q['cooccurrence_bins'])
r0,a0=wr(w['devolutionary']);r1,a1=wr(w['split-devolution'])
assert any(n(z[1])=='devolutionary' for z in r0)
r2=[z for z in w1['raw'].get('volutionary',[]) if n(z[1])=='volutionary']
rr={z[0]:z for z in r0+r1+r2};assert all(rr[z[0]]==z for z in r0+r1+r2)
ap={z[0]:z[1] for z in a0+a1}
for j,ww,val in w1['approved'].get('volutionary',[]):
 if n(ww)=='volutionary':
  num=int((D(val)*1774340186/1000000).quantize(D('1')));assert ww not in ap or ap[ww]==num;ap[ww]=num
Wcap=sum(z[2] for z in rr.values())+sum(ap.values()); B0=up(bcap,95796123); W0=up(Wcap,1774340186)
R=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p,pH=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m));r,rH=get(t,'model=?',(m,))
 assert p['status']=='coverage_recheck_required' and not p['recorded_competitors'] and not p['coverage_complete'] and not p['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
 z,=r['documented_candidates'];floor=z['F'][0];assert z['lexeme']==p['documented_representative']=='et11:lexeme:12817' and z['typed_frequency'] and p['representative_F_lower']==floor==22.136172932310167
 rr0,rp0=map(json.loads,event['original_rank'][t]); old=rp0['recorded_competitors'];assert len(old)==7 and {x['lexeme'] for x in rr0['documented_candidates']}=={'et11:lexeme:12816','et11:lexeme:12817'}
 ll,lh=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,legacy));assert ll['recorded_competitors']==old
 arc={};src={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'
  a,h=get(tab,'rank_table=? AND model=?',(t,legacy));assert a['recorded_competitors']==old;arc[tab]=h
  if k=='original_cap_model':src={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
 D0=[]
 for e in old:
  _,ref,_,___=e;info=proof[ref]
  if ref!='devolutionary\tadj':
   assert info['rank_only_other_terminal']=='devolve';D0.append(dict(edge=e,disposition='different terminal English verb donor; parent comparator and all prior holds retained',**info));continue
  oldipm=src[ref];assert oldipm[B]==oldipm[W]==[0,None];subs=[v[1] for k,v in oldipm.items() if 'hermit_' in k]; assert subs==[0.,.001447]
  f=(math.log1p(B0)+math.log1p(W0)+math.log1p(sum(subs)/2))*100/(3*math.log(301)); assert f<floor
  D0.append(dict(edge=e,effective_F=f,disposition='hold not resolved or rewritten; rank-only compatible envelope strictly below floor',
    prior_source_IPM=oldipm,new_source_IPM={**oldipm,B:[0,B0],W:[0,W0]},BNC_full_shell_and_split_count=bcap,UK_padded_counts=[sum(z[2] for z in rr.values()),sum(ap.values())],native_UK_compatible_exact_token_rows=r0,native_UK_extra_split_tail_rows=r2,**info))
 R.append(dict(model=m,rank_table=t,winner=z['lexeme'],F=z['F'],F_lower=floor,live_rank_sha256=rH,live_q_sha256=pH,predecessor_q_sha256=lh,owner_event_sha256=eh,
 archived=arc,archived_full_comparator_roster=old,residual_with_effective_F=[['devolutionary\tadj',f]],source_proofs=D0,maximum_possible_F=f,old_live_edges=p['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=R,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,BE,WE)},no_source_observation_or_membership_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
