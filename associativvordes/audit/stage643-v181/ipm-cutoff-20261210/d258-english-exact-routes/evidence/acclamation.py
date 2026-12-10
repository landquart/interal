"""Read-only replay of EN documentary contrast against full D257 archived rosters."""
import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
src,rr=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='4b52414736fe2d6a19a171d322e2fd1591aca3d586a8e7acbd68669072a8cf81'
S='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
raw=gzip.decompress(rr.read_bytes())
assert hashlib.sha256(raw).hexdigest()=='949252ec5333749e1b8abdfb324aeda08f432f8dcf8de41bcaf5239461d845e1'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,q,params):
 x,=c.execute('select payload from '+t+' where '+q,params).fetchone()
 return json.loads(x),H(x)
A=['stage643_'+j+'_disposition' for j in ('original_cap_model','shared_head','extended_POS','archive_POS','archive_head','locator_POS')]
O='stage643_owner_postroot_batch_model_split_history'
V='stage643_v181_reconciled_census'
Q='stage643_current_recorded_pool'
M='stage643:model:'
R=('stage643_model_rank','stage643_working_rank')
rows=json.loads(raw)
settings={
'clam': ('acclamatio',2718,2724,128,5.161740599137098,{
'acclaimer\tnoun':(12568,2,'From acclaim + -er.', '8f36a0e42a5212710119ef11d128a854d6663dbabfe1efe7c7f75ef349615a15'),
'acclaiming\tadj':(96669,1,'From acclaim + -ing.', '9e434dca48a80cfe76dcd1b0abd560a5b84dbe4cfcc484bb995ee5f1000f2b8b'),
'acclamatory\tadj':(12569,1,'From acclaim + -atory.', '5c8a3dfca8f5084de6e0dabb82145dc1010afa91eb7904424676346773f1afc6')}),
'tribu': ('attributio',12231,12232,127,15.386313999122097,{
'attributer\tnoun':(675502,1,'From attribute + -er.', '231a746b526ee60f682ab99a2a0500a50f70e85befc73b625094eb30f52703aa'),
'attributable\tadj':(133176,2,'From attribute + -able.', '389375364a6bc933558eb4f8b3113b7b071f4d80db6695741ddc40a2649aa178'),
'attributively\tadv':(40298,1,'From attributive + -ly.', '5aa5a459c54b923e2b5ba5bb5a1fe8519b2c20548dae04026a2c62c87f375b45'),
'misattribute\tverb':(259445,1,'From mis- + attribute.', 'b54d7848542b4905e7ead21b75e72c34dfc0b2067c016e5519a38d5483c2fc57'),
'attributiveness\tnoun':(183512,1,'From attributive + -ness.', 'c3b9610c479c85f5eead2d057a84b85d21f8f35ceefb0e4f14a5d6f4f281b2ea'),
'attributeness\tnoun':(268033,1,'From attribute + -ness.', 'cfdc47036598c87953fc93d0d729debe3d7bd11f4fb9b678b2c002b834217c26')})}
def binding(i):
 k=f'et11:membership:{i}'
 ls,sn,ml,rrm=c.execute('SELECT m.lexeme_id,m.sense_id,b.model_id,m.payload FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.id=?',(k,)).fetchone()
 j=json.loads(rrm)
 return dict(scope=k,lexeme=ls,sense=sn,model=ml,record_sha256=H(rrm),word=j['word'],gloss=j['gloss'])
result={}
for fam,(child,i,j,rev,F,competitors) in settings.items():
 model=M+fam+':en:latin-pivot:'+child
 old=M+fam+':en:prefix:direction:ad'
 e,eh=p(O,'legacy_model=? AND revision=?',(old,rev))
 assert e['authority']=='user_direct_correction' and not e['predecessor_owner_events'] and not e['comparator_arrays_copied_to_children'] and e['no_historical_membership_or_frequency_mutation']
 assert len(e['exact_owner_rows'])==1 and e['exact_owner_rows'][f'et11:membership:{j}']['new_model']==model
 owner={i:binding(i),j:binding(j)}
 if fam=='tribu':owner[12242]=binding(12242);assert owner[12242]['model'].endswith(':-ive')
 assert owner[i]['model']==(old if fam=='clam' else M+'tribu:en:latin-pivot:attributum') and owner[j]['model']==model
 corpus={}
 for k,(n,s,t,v) in competitors.items():
  word,pos=k.split('\t');head,=[a for a in rows if a['word']==word and a['pos']==pos]
  assert head['line']==n and len(head['senses'])==s and t in head['etymology_text']
  x,xh=p(V,'id=?',(v,));assert x['reference']==k and x['source_articles']==1 and x['language']=='en' and len(x['slots'])==s and not x['supplementary_slots']
  for ix,(p0,read) in enumerate(zip(x['slots'],head['senses'])):
   assert p0['source']==[S,n,ix,head['sha256'],read['id']] and p0['glosses']==read['glosses']
  corpus[k]=dict(census_key=v,census_sha256=xh,original_source_SHA=S,head=head,slots=x['slots'],whole_typed_model=x['whole_typed_model'])
 projections={}
 for rank in R:
  live,lh=p(Q,'rank_table=? AND model=?',(rank,model));r,rh=p(rank,'model=?',(model,))
  assert live['status']=='coverage_recheck_required' and live['representative_F_lower']==F and not live['coverage_complete'] and not live['global_certified'] and not live['recorded_competitors']
  assert not r['open_prior_competitors'] and not r['open_internal_competitors'] and not r['open_external_competitors']
  dc,=r['documented_candidates'];assert dc['F']==[F,F] and r['documented_representative']==f'et11:lexeme:{j}'
  oo,op=e['original_rank'][rank];opx=json.loads(op)
  expected=opx['recorded_competitors'];assert set(a[1] for a in expected)==set(competitors) and len(expected)==len(competitors) and all(a[0]=='external' and a[3]>F for a in expected)
  if fam=='clam':lp,lph=p(Q,'rank_table=? AND model=?',(rank,old))
  else:assert c.execute('select count(*) from '+Q+' where rank_table=? and model=?',(rank,old)).fetchone()==(0,);lph=None
  if fam=='clam':assert lp['recorded_competitors']==expected
  ar={}
  for table in A:
   a,h=p(table,'rank_table=? AND model=?',(rank,old));assert a['recorded_competitors']==expected;ar[table]=h
  projections[rank]=dict(live_rank_SHA=rh,live_pool_SHA=lh,predecessor_current_SHA=lph,old_rank_SHA=H(oo),old_pool_SHA=H(op),old_archives=ar,all_old_edges=expected)
 result[model]=dict(owner_revision=rev,owner_event_SHA=eh,current_bindings=owner,projections=projections,exact_dictionary_contrasts=corpus)
C=result[M+'clam:en:latin-pivot:acclamatio'];T=result[M+'tribu:en:latin-pivot:attributio']
x=C['exact_dictionary_contrasts']['acclaimer\tnoun'];h=x['slots'][1]['holds'][0];assert x['slots'][1]['status']=='prior_exact_scope_hold'
adj,adjh=p(h['table'],'model=? AND reference=? AND reading=?',(h['model'],'acclaimer\tnoun',h['key']))
assert adjh==h['sha256'] and not adj['membership_admitted'] and all(not v['whole_comparator_exclusion'] and v['source_slot']==1 for v in adj['projection_refs'])
C['preserved_hold']=dict(previous_SHA=adjh,prior=adj,new_status='Positive separate cited Scots verbal parent contrast only; no membership admission or removal of the prior hold.')
C['status']='exact_recorded_scope_alternate_routes_only'
C['routes']={'acclaimer\tnoun':{'scope_0':'Frozen acclaim + -er; Webster/M-W corroborates the exact praise agent noun. Owner keeps verb acclaim 2718 separate from nominal acclamatio 2724.',
'scope_1':'Frozen acclaim + -er has a Scots claim reading and contemporary Scots quotations. DOST documents that independently identified Scots verb acclame/acclaim meaning lay claim to from medieval Latin acclāmāre, not nominal acclāmātiō; exact scope hold stays and no transfer to owner 2718 is implied.'},
'acclaiming\tadj':'Distinct documented acclaim + -ing (owner retained verb branch), not nominal acclamatio.',
'acclamatory\tadj':'Distinct documented acclaim + -atory (owner retained verb branch), notwithstanding the noun in the gloss.'}
T['status']='precise_holds_preserved_no_closure'
T['routes']={'attributively\tadv':'Attributive + -ly from separately documented owner -ive base 12242, not nominal attributio.',
'attributiveness\tnoun':'Attributive + -ness from separately documented owner -ive base 12242, not nominal attributio.',
'attributable\tadj':'Positive verbal attribute + -able for both frozen slots, but second held reading and no exact active verb counterpart; do not extend owner noun.',
'attributer\tnoun':'Explicit agentive attribute + -er; prior exact documentary grammar proof is route evidence only, not current typed admission.',
'misattribute\tverb':'Explicit mis- + verbal attribute; no exact active verbal counterpart, do not transfer to owned noun.',
'attributeness\tnoun':'Exact grammatical-contrast hold [268033,0]. Noun-based attribute + -ness suggested by definition and recorded formative, but no exact protected/admissible noun equivalence or overlap bound; preserve hold.'}
assert T['exact_dictionary_contrasts']['attributeness\tnoun']['slots'][0]['status']=='prior_exact_scope_hold'
pubfiles={
'dost-acclame.html':('https://dsl.ac.uk/entry/dost/acclame_v','To claim, lay claim to.'),
'webster-a.html':('https://www.gutenberg.org/cache/epub/247/pg247-images.html','One who acclaims.'),
}
publisher={}
evidence={
 'dost-acclame.html':('ab9244853fd7c19809fef46eb6f7fae5bef52b4aa6823d056aa247aabe558c89','8135b10fc2129ec75680afbebd44a99806b4a754c89680cb85e5842ea0eed34c'),
 'webster-a.html':('21f82c35e1e93f8c83f9147936e7c989a68bc35149ff4afbcd3878bf6e1a2ccf','71e1370bb34289ba1bc88fb0d819a58106ded5e0dd2359977ce6e0615f1eeba8')}
for fn,(url,marker) in pubfiles.items():
 q=rr.parent/(fn.split('.')[0]+'.excerpt.txt');data=q.read_bytes();original,excerpt=evidence[fn]
 assert marker in data.decode() and hashlib.sha256(data).hexdigest()==excerpt
 publisher[fn]=dict(url=url,sha256=original)
print(json.dumps(dict(schema='interal-d257-en-acclamatio-attributio-exact-archive-proof/1',reference_SQLite=D,publisher_snapshots=publisher,models=result,DB_writes=0,proposed_rank_changes=0,global_certified=False,coverage_complete=False),sort_keys=True,ensure_ascii=False,indent=2))
