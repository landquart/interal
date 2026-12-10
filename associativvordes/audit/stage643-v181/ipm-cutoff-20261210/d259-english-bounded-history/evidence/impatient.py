"""Read-only English impatiens exact historical ranking, not a member admission."""
import gzip,hashlib,json,math,sqlite3,sys,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C,L,Bp,Wp,Bs,Ws=map(Path,sys.argv[1:]);c=sqlite3.connect(C.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def J(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix==".gz" else p.read_bytes())
def H(x):return hashlib.sha256(x).hexdigest()
def get(t,x,args):
 (s,),=c.execute(f'SELECT payload FROM {t} WHERE {x}',args);return json.loads(s),H(s.encode())
def n(w):return ''.join(ch for ch in unicodedata.normalize('NFKD',w.casefold()) if 'a'<=ch<='z')
B='en/bnc-clean2.lemmatized_spacy_ipm6.json';W='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
lex,br,wr0,bs0,ws=map(J,(L,Bp,Wp,Bs,Ws));wr=wr0['targets'];bs=bs0['rows']
assert wr0['raw_rows']==ws['rows']==10938989 and wr0['raw_total']==ws['raw_mass']==2128165157 and wr0['inferred_denominator']==ws['denominator']==1774340186 and wr0['approved_rows']==133124
assert ws['archive_sha']=='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4' and ws['approved_sha']=='4535e7a9050a8dfa9e858b3c101cef994fecd0d57ab5d66984fea71de3d1da5b'
assert bs0['source_pins']==['c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040','8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'] and bs0['row_count']==13183627
assert dict(c.execute('select id,sha256 from ipm_source where id in (?,?)',(B,W)))=={B:'2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',W:ws['approved_sha']}
m='stage643:model:pat:en:latin-pivot:impatiens'; p='stage643:model:pat:en:prefix:negative:in'
O='stage643_owner_postroot_batch_model_split'
event,eh=get(O+'_history','legacy_model=? AND revision=127',(p,));assert event['authority']=='user_direct_correction' and event['no_historical_membership_or_frequency_mutation'] and not event['comparator_arrays_copied_to_children']
assert c.execute(f'select revision from {O}_history where legacy_model=?',(p,)).fetchall()==[(127,)]
assert not c.execute(f'select * from {O} where legacy_model=?',(p,)).fetchall()
assert event['exact_scope_routing']=={f'et11:membership:{k}':m for k in (8592,8593)}
ms=c.execute('select m.id,m.lexeme_id,m.sense_id,b.model_id,l.word from membership m join binding b on m.id=b.membership_id join lexical_identity l on l.id=m.lexeme_id where b.model_id=? order by m.id',(m,)).fetchall()
assert ms==[(f'et11:membership:{i}',f'et11:lexeme:{i}',f'et11:sense:{i}',m,w) for i,w in [(8592,'impatient'),(8593,'impatience')]]
assert not c.execute('SELECT id FROM model WHERE id=?',(p,)).fetchall()
for z in bs.values():
 assert z['grouped_pair_upper']==sum(min(q[1:]) for q in z['shared_document_length_bins'])
tot={k:sum(z[2] for z in v) for k,v in ws['raw'].items()}
def wc(*targets):
 raw={};adj={}
 for name in targets:
  a=wr[name];assert a['raw_count']==sum(z[2] for z in a['raw_exact']) and a['approved_count']==sum(z[1] for z in a['approved_exact'])
  for z in a['raw_exact']:
   assert z[0] not in raw or raw[z[0]]==z;raw[z[0]]=z
  for k,v in a['approved_exact']:
   assert k not in adj or adj[k]==v;adj[k]=v
 return sum(z[2] for z in raw.values()),sum(adj.values())
uarr={}
for w,i in [('impatiency',488678),('impatiens',320180)]:
 a,=[z for z in lex if z['word']==w and z['pos']=='noun'];x,=a['senses']
 assert a['line']==i and not(x.get('form_of') or x.get('alt_of'))
 # Historical refs are bare: there is no census admission to infer or overwrite.
 assert not c.execute("select id from stage643_v181_reconciled_census where json_extract(payload,'$.language')='en' and json_extract(payload,'$.family')='et11:family:pat' and (json_extract(payload,'$.reference')=? OR json_extract(payload,'$.reference') LIKE ?)",(w,w+'\t%')).fetchall()
 if w=='impatiency':
  assert a['etymology_text']=='From Latin impatientia + -ency.' and x['glosses']==['Impatience.']
  assert br['impatience-shell']['raw_shell_count']==425 and br['impatience-shell']['spellings']=={'impatience':425}
  assert not any(br[z]['raw_shell_count'] or br[z]['cooccurrence_upper_token_count'] for z in ('impaciency-shell','impacyency-shell','impatiency-compound'))
  assert wr['impatiency-compound']['raw_count']==6 and any(n(z[1])==w for z in wr['impatiency-compound']['raw_exact'])
  b=425+sum(bs[z]['grouped_pair_upper'] for z in ('impatiency-im','impatiency-latin','impatiency-french'))
  r,ap=wc('impatien','impaciency-shell','impacyency-shell')
  assert r==7489 and ap==7401
  # The broad host contains impatientia/impatience. Extra historical root pieces, if present,
  # are independently charged as well; only the rarer side of any possible pair is needed.
  sep=sum(tot.get(k,0) for k in ('patiency','paciency','pacyency','impacien','impacy'))
  sci='https://www.colonialsociety.org/node/911'
 else:
  assert a['etymology_text']=='From translingual Impatiens, from Latin impatiēns.' and x['glosses']==['Any of various ornamental plants of the genus Impatiens.']
  assert a['forms']==[{'form':'impatiens','tags':['plural']}]
  assert br['impatiens']['raw_shell_count']==18 and br['impatiens']['spellings']=={'impatiens':18}
  b=18+bs['impatiens']['grouped_pair_upper']
  r,ap=wc('impatiens');assert r==274 and ap==271
  sep=min(tot.get('impa',0),tot.get('tiens',0))
  assert {z[1] for z in wr['impatiens']['raw_exact']} >= {'Impatiens','impatiens'}
  sci='https://www.kahaku.go.jp/research/db/botany/wild_p100/summer/08_turifunesou.html'
 uarr[w]=dict(full_bare_archive_scope_preserved=True,no_typed_admission_or_sense_transfer=True,frozen_word={'line':a['line'],'raw_hash':a['sha256'],'senses':[(x['id'],x['glosses'])],'forms':a['forms']},
              BNC_count=b,UK_padded_counts=[r,ap,sep],additional_historical_spelling_context=sci)
def up(x,den):return float((D(x)*1000000/den).quantize(D('.000001'),rounding=ROUND_CEILING))
R=[]
for t in ('stage643_model_rank','stage643_working_rank'):
 p0,pH=get('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m)); r,rH=get(t,'model=?',(m,))
 assert p0['status']=='coverage_recheck_required' and not p0['unbounded_or_overlapping_recorded_competitors'] and not p0['coverage_complete'] and not p0['global_certified'] and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not r['open_internal_competitors'] and not r['open_prior_competitors']
 f,z=r['documented_candidates']; floor=f['F'][0];assert f['lexeme']==p0['documented_representative']=='et11:lexeme:8592' and z['lexeme']=='et11:lexeme:8593' and f['typed_frequency'] and p0['representative_F_lower']==floor==29.456109169092002 and z['F'][1]<floor
 fr0,fp0=map(json.loads,event['original_rank'][t]); old=fp0['recorded_competitors'];assert len(old)==3 and {z['lexeme'] for z in fr0['documented_candidates']}=={'et11:lexeme:8592','et11:lexeme:8593'}
 A={}; oldsrc={}
 for k in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS'):
  tab='stage643_'+k+'_disposition'
  a,h=get(tab,'rank_table=? AND model=?',(t,p));assert a['recorded_competitors']==old;A[tab]=h
  if k=='original_cap_model':oldsrc={x['candidate']:x['nonpoint_sources'] for x in a['external_blocker_source_intervals']}
 residual=[];proofs=[]
 for ed in old:
  _,ref,ori,prev=ed
  if ref=='impatiently\tadv':
   assert ed in p0['recorded_competitors'] and prev==15.81397784353146
   live,lh=get('stage643_v181_reconciled_census',"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:pat' AND json_extract(payload,'$.reference')=?",(ref,))
   assert live['v181_whole_typed_model']==m
   proofs.append(dict(edge=ed,recorded_unchanged=True,source_census_sha256=lh));residual.append([ref,prev]);continue
  info=uarr[ref]; src=oldsrc[ref]; assert src[B]==[0,None];subs=[x[1] for k,x in src.items() if 'hermit_' in k]; assert len(subs)==2 and all(u is not None for u in subs)
  B0=up(info['BNC_count'],95796123); W0=up(sum(info['UK_padded_counts']),1774340186)
  cmp=(math.log1p(B0)+math.log1p(W0)+math.log1p(sum(subs)/2))*100/(3*math.log(301));assert cmp<floor
  proofs.append(dict(edge=ed,effective_F=cmp,original_IPM_unchanged=src,rank_only_compatible_IPM={**src,B:[0,B0],W:[0,W0]},**info));residual.append([ref,cmp])
 assert len(proofs)==3 and len(p0['recorded_competitors'])==1
 R.append(dict(model=m,rank_table=t,winner=f['lexeme'],F=f['F'],F_lower=floor,live_rank_sha256=rH,live_q_sha256=pH,owner_event_sha256=eh,
 archived=A,archived_full_comparator_roster=old,residual_with_effective_F=residual,source_proofs=proofs,documented_alt_cap=z['F'][1],
 maximum_possible_F=max(z['F'][1],*(a[1] for a in residual)),old_live_edges=p0['recorded_competitors'],recorded_only=True,coverage_complete=False,global_certified=False))
print(json.dumps(dict(rows=R,source_hashes={p.name:H(p.read_bytes()) for p in (L,Bp,Wp,Bs,Ws)},uk_exact_split_counts=tot,no_source_observation_or_membership_mutation=True),sort_keys=True,ensure_ascii=False,indent=2))
