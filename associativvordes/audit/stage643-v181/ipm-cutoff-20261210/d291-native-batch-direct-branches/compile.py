"""Rejoin exact German native formation routes without changing alternate editions."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
base=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'; d=e/'de'
c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def get(t,selector,args):
 a,=c.execute('select payload from '+t+' where '+selector,args).fetchone()
 return json.loads(a),hashlib.sha256(a.encode()).hexdigest()
def lock(t,q,args):
 obj,hs=get(t,q,args);return [t,q,list(args),hs]
def need(v):
 if not v:raise ValueError('exact documentary receipt or stable owner/model evidence missing')
T='stage643_v181_reconciled_census'
def row(cid,x,xh,h,m,proof,l,view_slot):
 need(not h['holds'] and h['status']=='undecided' and not h.get('model'))
 return dict(census_id=cid,census_sha256=xh,source=h['source'],view_slot=view_slot,raw_glosses=h['glosses'],family=x['family'],language=x['language'],reference=x['reference'],
             proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=proof,locks=l,
             membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
R=[]
ag=e/'agent'
eng=json.loads(subprocess.check_output([sys.executable,str(ag/'replay.py'),str(base)]))
need(not any(eng.get(k,False) for k in ('membership_changes','rank_changes','source_interval_changes','global_certified')))
def to_scope(j):
 cid=j['census_id']; ref=j['reference'];m=j['exact_formation_model']; x,xh=get(T,'id=?',(cid,)); k=j['source_slot'];h=x['slots'][k]
 need(xh==j['census_sha256'] and x['reference']==ref and x['language']=='en' and j['not_membership_admission'] and j['old_comparators_untouched'])
 need(j['source_tuple']==h['source'] and j['glosses']==h['glosses'])
 l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 an=j['active_model_anchor']
 l.append(lock('membership','id=?',(an['scope'],)));need(l[-1][3]==an['membership_SHA'] and l[1][3]==an['model_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,k))
for j in eng['formation_only_rows']:to_scope(j)
need(len(R)==5)
g=json.loads((e/'batch'/'native-slice.json').read_bytes())
M='stage643:model:'
orig={
 894:('ced:en:prefix:direction:ad','accessible',2461,[0],{
   'https://wehd.com/1/Accessibility.html':'Murray NED: native accessible plus -ity, approachability and figurative receptiveness; does not support a different software sense through the same token.',
   'https://www.cnrtl.fr/etymologie/accessible':'TLFi: French adjective historically borrowed from Latin accessibilis.',
   'https://www.cnrtl.fr/definition/accessibilit%C3%A9s':'TLFi: distinguishes later adjective-based noun and early Latin accessibility parallel. Neither route proves a distinct English base in this generic sense.'},
   'The reachable or receptive quality belongs to the explicit accessible derivative; the French/learned alternative does not establish a different prior carrier. Keep software usage separate.'),
 35782:('simil:en:latin-pivot:simulo','resemble',10714,[0,1,2],{
   'https://anglo-norman.net/entry/resemblance':'AND original quotations: likeness/form, state of similarity, and metaphorical comparison construction, distinctly from probability.',
   'https://www.cnrtl.fr/etymologie/ressemblance':'TLFi derives the noun from the present participle of ressembler plus -ance.',
   'https://www.cnrtl.fr/etymologie/ressembler':'TLFi explicitly derives ressembler from sembler with re-.',
   'https://www.cnrtl.fr/etymologie/semblent':'TLFi documents French sembler from late Latin similare, in the similarity sense.'},
   'The Anglo-Norman transmission retains the direct French familial verb base of the admitted resemble. Scope two is a bounded comparison/simile construction only; the archaic probability reading remains open.'),
 36273:('mod:en:latin-pivot:modestus','modest',7621,[0,1,2],{
   'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n29368/':'Lewis–Short explicitly derives modestia from modestus, with moderation and unassuming behaviour.',
   'https://www.cnrtl.fr/etymologie/modestie':'TLFi historical French quotations distinguish self-deprecation, reserve and propriety; derives the French noun from Latin modestia.',
   'https://www.merriam-webster.com/dictionary/modesty':'English directly attests the quality of not overstating one’s abilities and propriety of dress, speech or conduct.'},
   'The noun preserves the modestus formative through Latin modestia and Middle French modestie, independently of any later English interpretation as modest plus -y. Record the three separately documented meanings.')}
for n,(mode,donor,uid,slots,sources,why) in orig.items():
 j=g[str(n)]; iid=f'et11:membership:{uid}';md=M+mode
 m,=c.execute('SELECT model_id FROM binding WHERE membership_id=?',(iid,)).fetchone();need(md==m)
 b,bh=get('membership','id=?',(iid,));need(b['word']==donor and donor in j['normalized_native_template_bases'])
 for q in j['targets']:
  k=q['census_source_slot']
  if k not in slots:continue
  cid=q['census'];x,xh=get(T,'id=?',(cid,));h=x['slots'][k]
  need(h['source']==q['source_key'] and h['glosses']==q['raw_glosses'] and x['source_articles']==1 and x['reference']==q['reference'])
  ls=[lock(T,'id=?',(cid,)),lock('membership','id=?',(iid,)),lock('model','id=?',(md,))]
  proof=dict(archived_exact_donor=iid,archived_exact_donor_gloss=b['gloss'],original_native_exact_source=q['source_key'],
             frozen_native_formation=j['etymology'],primary_locators=sources,reviewed_historical_and_scope_basis=why,
             no_prefix_spelling_or_lemma_transferred_exclusively=True)
  z=row(cid,x,xh,h,md,proof,ls,k)
  if n==35782 and k==2:z['disposition']='bounded_formation_subreading_only'
  R.append(z)
need(len(R)==12)
dd=e/'de'
g=json.loads(subprocess.check_output([sys.executable,str(dd/'replay.py'),str(base),str(dd/'native-slice.json')]))
need(not any(g[k] for k in ('admission_changes','frequency_changes','shared_db_writes')))
for w,j in sorted(g['cases'].items()):
 if not j['new_full_formation_slots']:continue
 cid=j['census'];ref=j['reference'];m=j['proposed_model'];x,xh=get(T,'id=?',(cid,));h,=x['slots']
 need(xh==j['census_SHA'] and h['source']==j['source_reading'] and h['glosses']==j['source_gloss'] and not j['canonically_admitted'])
 z=j['existing_model_anchor'];l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(z['scope'],))]
 need(l[-1][3]==z['SHA'] and l[1][3]==j['compared_model_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,0))
need(len(R)==16 and g['cases']['Intensivstation']['do_not_duplicate'])
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False,
 existing_cross_branch_duplicate_preserved=g['cases']['Intensivstation'],unintegrated_scope_notes={'circumvention':'Learned Latin circumventio donor; active old circum- verb alone does not resolve a possibly distinct post-root nominal model.',
                           'backdate noun':'Native structural donor lead; independent exact noun evidence not yet established.'}),sort_keys=True,ensure_ascii=False,indent=2))
