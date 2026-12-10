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
p0=e/'en'; en=json.loads(subprocess.check_output([sys.executable,str(p0/'replay.py'),str(base)]))
need(not any(en[k] for k in ('membership_changes','rank_changes','source_interval_changes','global_certified')))
for j in en['formation_only_rows']:
 cid=j['census_id']; ref=j['reference'];m=j['exact_formation_model']; x,xh=get(T,'id=?',(cid,)); k=j['source_slot'];h=x['slots'][k]
 need(xh==j['census_sha256'] and x['reference']==ref and x['language']=='en' and j['not_membership_admission'] and j['old_comparators_untouched'])
 need(j['source_tuple']==h['source'] and j['glosses']==h['glosses'])
 l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]
 an=j['active_model_anchor']
 l.append(lock('membership','id=?',(an['scope'],)));need(l[-1][3]==an['membership_SHA'] and l[1][3]==an['model_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,k))
need(len(R)==4)
dd=e/'de';de=json.loads(subprocess.check_output([sys.executable,str(dd/'replay.py'),str(base),str(dd/'native-slice.json')]))
need(not any(de[k] for k in ('admission_changes','frequency_changes','shared_db_writes')))
for w,j in sorted(de['cases'].items()):
 if not j['new_full_formation_slots']:continue
 cid=j['census'];ref=j['reference'];m=j['proposed_model'];x,xh=get(T,'id=?',(cid,));h,=x['slots']
 need(xh==j['census_SHA'] and h['source']==j['source_reading'] and h['glosses']==j['source_gloss'] and not j['canonically_admitted'])
 z=j['existing_model_anchor'];l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,)),lock('membership','id=?',(z['scope'],))]
 need(l[-1][3]==z['SHA'] and l[1][3]==j['compared_model_SHA'])
 R.append(row(cid,x,xh,h,m,j,l,0))
need(len(R)==6)
n=json.loads((e/'ungratefully.json').read_bytes())['203736'];target,=n['targets'];cid=target['census']
x,xh=get(T,'id=?',(cid,));h,=x['slots'];m='stage643:model:grat:en:native-suffix:quality:-ful'
need(x['reference']=='ungratefully\tadv' and n['word']=='ungratefully' and n['pos']=='adv' and h['source']==target['source_key'] and h['glosses']==target['raw_glosses'])
need(n['etymology']=='From ungrateful + -ly or un- + gratefully.')
ids=['et11:membership:5198','et11:membership:5187']
why=['Ungrateful and grateful are both active -ful members. Original Webster records ungratefully explicitly in the gratitude sense and lists it under ungrateful; historical gratefully independently contains -ful.',
 'Both direct native alternative outer derivations preserve -ful before -ly and after the family stem; negative un- is not made the first formative. Do not copy exact F to any scope.']
for i in ids:
 a,=c.execute('SELECT model_id FROM binding WHERE membership_id=?',(i,)).fetchone();need(a==m)
 b,_=get('membership','id=?',(i,));need(b['documented_first_component']=='-ful')
l=[lock(T,'id=?',(cid,)),lock('model','id=?',(m,))]+[lock('membership','id=?',(i,)) for i in ids]
j=dict(documentary_basis=why,frozen_outer_derivation=n['etymology'],primary_locators=['https://1828.mshaffer.com/d/word/ungratefully','https://1828.mshaffer.com/d/word/ungrateful','https://wesleyscholar.com/wp-content/uploads/2021/05/Johnson-English-Dictionary-1828.pdf#page=171'],prior_exact_same_line_source=target,exact_scope_membership_unchanged=True)
R.append(row(cid,x,xh,h,m,j,l,0))
need(len(R)==7)
print(json.dumps(dict(scope_overlays=sorted(R,key=lambda v:(v['census_id'],v['view_slot'])),canonical_changes=False,
 additional_documentary_holds=dict(en=en['held'],de={z:w for z,w in de['cases'].items() if not w['new_full_formation_slots']})),sort_keys=True,ensure_ascii=False,indent=2))
