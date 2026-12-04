import json,gzip,hashlib,sqlite3,collections,pathlib,re
import argparse
parser=argparse.ArgumentParser(description='Rebuild the membership-only packet from pinned research files.')
for flag in ('models','journals','base','groups','ced','out'): parser.add_argument('--'+flag, required=True,type=pathlib.Path)
args=parser.parse_args()
P=args.models; J=args.journals; O=args.out; O.mkdir(parents=True,exist_ok=True)
B=args.base; Q=P/'stage643-development-registry-extension-rebind-queue.jsonl.gz'; G=args.groups
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x):return sha(canon(x).encode())
def load(p):return json.load(open(p))
def rows(p):return [json.loads(l) for l in gzip.open(p,'rt')]
def filehash(p):return sha(p.read_bytes())
def family(s):return 'et11:family:'+s.split(':')[-1] if s else None
def write(name,x): (O/name).write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def writegz(name,x): (O/name).write_bytes(gzip.compress((''.join(canon(r)+'\n' for r in x)).encode(),mtime=0))
D=sqlite3.connect('file:'+str(B)+'?mode=ro',uri=True);D.row_factory=sqlite3.Row
archives=[dict(r) for r in D.execute("select * from archival_diagnostic where split='development'")]; A={r['id']:r for r in archives}; E=collections.defaultdict(list)
for r in archives:
 m=json.loads(r['payload']);f=r['family'] or m.get('family_label_id');E[(f,r['language'],r['word'].casefold())].append(r['id'])
for r in D.execute('select id,family,language,word,status,working_membership from effective_decision'):
 E[(r['family'],r['language'],r['word'].casefold())].append(r['id'])
queue=rows(Q); group={x['old_model']:x for x in rows(G) if x['first_actual_blocker']=='no_current_admissibility_proof'}
assert len(group)==973 and sum(x['counts']['total_retained'] for x in group.values())==1896
assert len(queue)==281 and len({x['archive_group'] for x in queue})==123
assert all(x['archived_scope'] in A and A[x['archived_scope']]['model_id']==x['archive_group'] for x in queue)
manual=load(P/'membership-manual-decisions-20261203.json'); owner_words={(family(r.get('family')),r['language'],w.casefold()) for r in manual if r['verdict']=='exclude' for w in r['words']}; owner_exact={r['archive_member_id']:r for r in rows(J/'owner-boundary-response-642.jsonl.gz')}
proofs=[]; pins={}; exact=[]; src=[]; binding=[]
def ingest(p,rs,kind):
 name='ced.json' if kind=='ced' else p.name
 pins[name]=filehash(p)
 for ix,r in enumerate(rs,1):
  f=family(r.get('family') or r.get('query') or r.get('archive_label') or r.get('family_label')); l=r.get('language'); w=r.get('word') or r.get('lemma'); status=r.get('evidence_status') or r.get('disposition') or r.get('documentary_result') or r.get('documentary_verdict') or r.get('experimental_membership_research_status') or r.get('review_status') or r.get('status')
  if kind=='prompt':status='confirmed_documentary' if r.get('etymological_link_supported') and r.get('unchanged_root') else 'insufficient_evidence'
  if kind=='binding': status=r['status']
  ref={'file':name,'file_sha256':pins[name],'row':ix,'row_sha256':digest(r)}; x={'family':f,'language':l,'word':w,'original_status':status,'ref':ref,'record':r,'kind':kind};x['id']='s642:evidence:'+digest(ref);proofs.append(x)
  if kind in ('archive','boundary','owner'):
   x['archive_id']=r.get('id') or r.get('archive_member') or r.get('archive_member_id'); exact.append(x); continue
  s=r.get('source_reading') or (r.get('source') if isinstance(r.get('source'),dict) else None) or r.get('locator') or r
  if not isinstance(s,dict):continue
  ed=s.get('archive_sha256') or s.get('native_archive_sha256') or s.get('native_edition_sha256'); line=s.get('line',s.get('native_line')); slot=s.get('slot',s.get('native_slot')); raw=s.get('raw_sha256') or s.get('native_raw_sha256') or s.get('native_sha256'); pos=s.get('pos') or r.get('part_of_speech') or r.get('POS') or r.get('pos') or r.get('evidence_route',{}).get('source',{}).get('pos')
  if not ed and kind=='links' and l=='es' and w in {'formulario','infocracia','crecida'}:ed='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
  if f and l and w and isinstance(line,int) and isinstance(slot,int) and ed and raw and re.fullmatch('[0-9a-f]{64}',ed) and re.fullmatch('[0-9a-f]{64}',raw):
   x['locus']=[l,ed,line,raw,slot];x['pos']=pos; x['gloss']=s.get('glosses') or r.get('native_exact_glosses') or r.get('reading') or r.get('exact_reading')
   src.append(x)
  if kind=='binding':binding.append(x)
for name,kind in [('first-batch-evidence-45','archive'),('finite-archive-boundary-decisions','boundary'),('archive-boundary-addendum-9','boundary'),('owner-boundary-response-642','owner'),('native-confirmed-branch-readings','native'),('native-extra-es-readings','native'),('english-affix-reading-decisions','native'),('remaining-native-batch-decisions-240','native'),('reviewed-current-forms-59','native'),('finite-glemm-reading-decisions-19','native'),('nested-terminal-boundary-results','native'),('exact-methodology-exclusion-controls','negative'),('documented-full-loans-4','loan')]:
 p=J/(name+'.jsonl.gz');ingest(p,rows(p),kind)
for p in sorted(P.glob('stage643-prompt1*membership*.json')):
 a=load(p);assert a['intake']=={'checked':1322,'held':423,'provisionally_fresh':899};ingest(p,a['records'],'prompt')
for name,kind in [('membership-documentary-links-20261203','links'),('stage643-native-membership-final-pass-20261203','final'),('native-membership-binding-resolution-20261203','binding')]:
 p=P/(name+'.json');a=load(p);ingest(p,a['records'] if isinstance(a,dict) else a,kind)
p=args.ced;ingest(p,load(p)['records'],'ced')
# Preserve original source journals, explicit owner decisions and every reviewed scope.
p=P/'membership-manual-decisions-20261203.json';pins[p.name]=filehash(p)
accepted=[]; decisions=[]; keys=set(); archive_applied=set();
def add_dec(x,status,reason,**kw):
 d={'evidence_ids':sorted(set(x if isinstance(x,list) else [x])),'status':status,'reason':reason,**kw};d['id']='s642:decision:'+digest(d);decisions.append(d);return d

def admit(f,l,w,pos,gloss,ev,mid,lid,sid,head,canonical_id=None,source_loci=(),archive_group=None):
 assert mid not in keys;keys.add(mid)
 d=add_dec(ev,'admitted_experimental','Previously reviewed exact etymological connection and national correspondence; no frequency or model assignment.',family=f,language=l,word=w,membership_id=mid)
 accepted.append(dict(id=mid,family=f,language=l,word=w,pos=pos,gloss=gloss,lexeme_id=lid,sense_id=sid,lexical_head_id=head,canonical_id=canonical_id,source_loci=list(source_loci),archive_group=archive_group,decision_id=d['id'],evidence_ids=d['evidence_ids'],frequency_state='unassessed',model_state='unassessed',production=False))
# Explicit archived identity, never use protected splits or extend an owner exclusion.
for x in exact:
 r=x['record'];i=x['archive_id'];a=A.get(i);f=x['family'];l=x['language'];w=x['word'];status=x['original_status'];base=dict(family=f,language=l,word=w,archive_id=i)
 if not a:add_dec(x['id'],'held_outside_development','Exact scope not in development; no protected record accessed.',**base);continue
 m=json.loads(a['payload']);af=a['family'] or m.get('family_label_id')
 if (a['language'],a['word'],a['lexeme_id'],a['sense_id'])!=(l,w,r.get('lexeme_id'),r.get('sense_id')) or (af!=f and not (x['kind']=='owner' and a['family'] is None)):
  add_dec(x['id'],'held_identity_conflict','Archived identity or family differs; no automatic transfer.',**base);continue
 if i in owner_exact and owner_exact[i]['experimental_membership_research_status']=='owner_excluded_exact_national_correspondence':
  add_dec(x['id'],'excluded_exact_owner','Exact owner decision retained.',**base);continue
 if (f,l,w.casefold()) in owner_words:
  add_dec(x['id'],'held_owner_reading_check','Check exact owner scope; not a spelling-wide exclusion.',**base);continue
 if x['kind']=='archive' and status=='confirmed' or x['kind']=='owner' and status=='owner_accepted_exact_national_correspondence':
  if i not in archive_applied:
   # Existing archive identities retained; former role and frequency state separate.
   admit(f,l,w,r.get('pos') or m.get('pos') or ('verb' if x['kind']=='owner' and w=='restreindre' else None),m.get('gloss') or r.get('exact_reading'),[x['id']],i,a['lexeme_id'],a['sense_id'],'archive:'+a['lexeme_id'],None,archive_group=a['model_id']);archive_applied.add(i)
  else:add_dec(x['id'],'linked_existing_experimental','Same exact archived membership already applied.',**base)
 else:
  add_dec(x['id'],'held_boundary_review' if status=='documentary_non_deformation_supported' else 'held_unresolved','Preserved prior boundary analysis; no negative inferred from insufficient evidence or proposed refutation.',**base)
# Joint exact source-locus clustering; never merge different editions by spelling.
clusters=collections.defaultdict(list)
for x in src:clusters[(x['family'],*x['locus'])].append(x)
positives={'confirmed_documentary','confirmed_documentary_current_correspondence','support'}
negatives={'exclude','exact_methodology_exclusion_by_article_slot','documented_deformation_exact_agricultural_reading'}
for k,xs in sorted(clusters.items()):
 f,l,ed,line,raw,slot=k; words={x['word'] for x in xs};w=sorted(words)[0];ev=[x['id'] for x in xs];base=dict(family=f,language=l,word=w,source_locus=[l,ed,line,raw,slot]); statuses={x['original_status'] for x in xs}; pos={x['pos'] for x in xs if x.get('pos')}; pp=[x for x in xs if x['original_status'] in positives]
 if statuses & negatives:
  add_dec(ev,'excluded_exact_source_reading' if not pp else 'held_conflicting_evidence','Exact negative retained; conflicting positive never overrides it.',**base);continue
 if any(x['kind']=='binding' for x in xs):
  add_dec(ev,'source_binding_retained','Existing technical correction or head linkage retained; no automatic new membership.',**base);continue
 if 'link_existing' in statuses:
  add_dec(ev,'held_existing_head_link','Previously documented alias; exact canonical head link requires resolution.',**base);continue
 if not pp:
  add_dec(ev,'held_unresolved','No confirmed documentary membership decision for exact reading.',**base);continue
 if len(words)!=1 or len(pos)!=1:
  add_dec(ev,'held_source_identity','Missing or conflicting POS/head identity.',**base);continue
 if (f,l,w.casefold()) in owner_words:
  add_dec(ev,'held_owner_reading_check','Review exact owner reading before admission.',**base);continue
 if E.get((f,l,w.casefold())):
  add_dec(ev,'held_existing_identity','Existing same-family spelling requires a sense-level crosswalk.',existing_ids=sorted(set(E[(f,l,w.casefold())])),**base);continue
 # Multiple source editions for same family, spelling and POS may be duplicate readings; hold them for crosswalk.
 other=[z for z in clusters if z[0]==f and z[1]==l and z!=k and any(t['word'].casefold()==w.casefold() and t.get('pos') in pos and t['original_status'] in positives for t in clusters[z]) and z[2:5]!=k[2:5]]
 if other:
  add_dec(ev,'held_cross_edition_identity','Potential duplicate reading in another article; no automatic merge.',**base);continue
 p=next(iter(pos));head='s642:head:'+digest([l,ed,line,raw,p]);sid='s642:sense:'+digest([head,slot]);lid='s642:lexeme:'+digest([head,w]);mid='s642:membership:'+digest([f,lid,sid]);gloss=next((x['gloss'] for x in pp if x.get('gloss')),None)
 if not gloss:
  gloss={'exact_source_slot':slot,'note':'Sense identity fixed by reviewed source slot; text not duplicated in journal.'}
 admit(f,l,w,p,gloss,ev,mid,lid,sid,head,source_loci=[list(k[1:])])
# Retain evidence which cannot currently bind to exact source or archive.
covered={i for d in decisions for i in d['evidence_ids']}
for x in proofs:
 if x['id'] not in covered:add_dec(x['id'],'held_missing_source_locator','Exact source sense/head crosswalk absent.',family=x['family'],language=x['language'],word=x['word'])
# Owner manual decisions and binding payload remain exact, not broad exclusions.
queueout=[]
bygroup=collections.defaultdict(list)
for q in queue:
 i=q['archived_scope'];z={**q,'status':'admitted_experimental' if i in archive_applied else 'pending_current_admissibility','missing_evidence':None if i in archive_applied else ('exact source reading to archived sense mapping plus historical carrier verification' if q['normalized_native_locators'] else 'independent exact article and historical carrier verification')};queueout.append(z);bygroup[q['archive_group']].append(z)
groupsout=[{'old_model':g,'total_retained':len(rs),'admitted':sum(r['status']=='admitted_experimental' for r in rs),'unresolved':sum(r['status']!='admitted_experimental' for r in rs),'next_blocker':'first_model_and_frequency_review' if all(r['status']=='admitted_experimental' for r in rs) else 'membership_review_remaining'} for g,rs in sorted(bygroup.items())]
assert len(proofs)==len({r['id'] for r in proofs}) and {x['id'] for x in proofs}=={i for d in decisions for i in d['evidence_ids']}
writegz('stage642-membership-evidence-ledger.jsonl.gz',proofs);writegz('stage642-membership-decisions.jsonl.gz',decisions);writegz('stage642-experimental-memberships.jsonl.gz',accepted);writegz('stage642-development-membership-queue.jsonl.gz',queueout);write('stage642-archive-group-transitions.json',groupsout)
write('stage642-membership-owner-and-bindings.json',{'manual_decisions':manual,'binding_resolution':load(P/'native-membership-binding-resolution-20261203.json'),'source_file_pins':pins})
receipt={'schema':'stage642-experimental-integration/1','integration_sha':'22f6ca9f42f0aa767d9aa996abe39d841bfc007f','parent_sha':'105547ecdcb2106d0b53d4431d5d358942d21cbf','base_sha256':filehash(B),'queue_sha256':filehash(Q),'group_source_sha256':filehash(G),'source_pins':pins,'intake_receipts':{'wave_count':9,'checked':1322,'held':423,'provisionally_fresh':899,'full_row_replay':False},'source_evidence_rows':len(proofs),'decision_counts':dict(collections.Counter(d['status'] for d in decisions)),'experimental_memberships':len(accepted),'existing_archive_ids_applied':len(archive_applied),'new_source_scoped_ids':len(accepted)-len(archive_applied),'accepted_by_language':dict(collections.Counter(x['language'] for x in accepted)),'target_queue_groups':973,'target_queue_scopes':1896,'development_queue_groups':123,'development_queue_scopes':281,'protected_groups':850,'protected_scopes':1615,'development_queue_applied':sum(r['status']=='admitted_experimental' for r in queueout),'development_queue_unresolved':sum(r['status']!='admitted_experimental' for r in queueout),'groups_membership_fully_resolved':sum(r['unresolved']==0 for r in groupsout),'groups_partially_resolved':sum(r['unresolved']>0 and r['admitted']>0 for r in groupsout),'protected_labels_accessed':False,'frequency_or_models_assigned':False,'production_changed':False,'complete':False,'registry_files':{p.name:filehash(p) for p in O.glob('stage642-*') if p.name!='stage642-membership-integration-receipt.json'}}
write('stage642-membership-integration-receipt.json',receipt);print(json.dumps(receipt,ensure_ascii=False,indent=2))
