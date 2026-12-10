import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='45c26961e37ba0a2232f918e2571dd8ba1b8739b099c2e56c56978d4a97a258d'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
refs={
'Präteritumperfekt':('d791ced7afdffd54fda70eddc78058e25e8165b38ac3034af2f5f02c794375bf',427742,[0],'fac:de:prefix:completion:per'),
'Superperfekt':('df54de4635e598a804f0c0400d0a14d3467afff3b0cff1a5e8ad74e262486294',489517,[0],'fac:de:prefix:completion:per'),
'Einschreibung':('2fbc133b9a2e3b0dcbe471038d9641ff346a9d6192dbf1f0e1e1b6fe64da483e',888307,[0,1],'scrib:de:native-prefix:ein'),
'Abschrift':('03bd0a98f3e8ca81d4a839f87b189bd0566f21f13df09b396b72007e3340abf7',94377,[],'scrib:de:german-pivot:schrift')}
N=json.loads(native.read_bytes())
def anchor(i,m):
 d,s=p('membership','id=?',(i,))
 assert c.execute('select model_id from binding where membership_id=?',(i,)).fetchone()==(M+m,)
 return {'scope':i,'sense':d['sense'],'name':d['word'],'authority':d['authority'],'gloss':d['gloss'],'SHA':s}
PER=anchor('et11:membership:1217','fac:de:prefix:completion:per'); PERFIO=anchor('et11:membership:1218','fac:de:latin-pivot:perfectio')
EIN=anchor('s642:membership:7295f5e777f93a708e66af78886ae9437b9c3e0f99f84701b8ffaffebe918fb2','scrib:de:native-prefix:ein')
orders={}
for w,(cid,line,slots,m) in refs.items():
 ref=w+'\tnoun'; m=M+m
 z,zh=p(T,'id=?',(cid,)); n=N[str(line)]
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 assert n[1:3]==[w,'noun']
 assert len(n[-1])==len(z['slots'])
 for j,x in enumerate(z['slots']):
  assert x['source']==[S,line,j,n[0],None] and x['glosses']==n[-1][j] and x['status']=='undecided' and not x.get('model')
 matches={}
 for t in ('membership','intake_identity','residual','owner_model_resolution'):
  r=[a[0] for a in c.execute("select substr(payload,1,1) from "+t+" where lower(json_extract(payload,'$.word'))=lower(?) or instr(lower(payload),?)>0",(w,'"'+w.casefold()+'"'))]
  assert not r,(w,t,len(r));matches[t]=0
 out=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in slots],formed_slots=slots,unmodified_slots=sorted(set(range(len(z['slots'])))-set(slots)),target_model=m if slots else None,compared_model=m,exact_admissions_by_name=matches,frozen_article_etymology=n[3],canonically_admitted=False)
 if slots:
  q,=z['all_prior_source_roles'];d,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and not d['membership_admitted']
  out['prior_accepted_source_role']=q
  out['source_links']=[u if isinstance(u,str) else u['url'] for u in d['sources']]
  a={}
  for r in R:
   pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
   a[r]=dict(pool_SHA=ph,physical_entries=[f for f in pool['recorded_competitors'] if f[1] in (ref,w.lower())])
   assert a[r]['physical_entries']
  out['preserve_rank_records']=a
  if w=='Einschreibung':
   assert d['frozen_exact_heads'][0]['raw_sha']==n[0]
   assert d['active_exact_first_formative_anchors'][0]['membership_payload_sha256']==EIN['SHA']
   assert 'Postsendung' in N['118211'][-1][0][0]
   out.update(model_anchor_not_semantic_parent=EIN,actual_base='einschreiben in the registration sense, then -ung',postal_homonym_excluded=True)
  else:
   x=d['verified_frozen_grammar_reading'];assert (x['line'],x['slot'],x['sha256'])==(line,0,n[0])
   h,hh=p('model','id=?',(m,)); pi,_=p('model','id=?',(M+'fac:de:latin-pivot:perfectio',))
   assert h['first_postroot_formative'] is None and pi['first_postroot_formative']=='action:-tion / latin-pivot:perfectio'
   out.update(retained_model_SHA=hh,model_anchor_not_semantic_parent=PER,contrast_excluded=PERFIO,actual_base='grammatical Perfekt from the Latin tempus perfectum phrase; no new earlier formative in the cited German compounding/prefixing')
 else:
  assert not z['all_prior_source_roles'] and n[3]==['mittelhochdeutsch abeschrift']
  assert not c.execute("select id from model where language='de' and family='et11:family:scrib' and id like '%:ab'").fetchall()
  out.update(hold='Frozen older abeschrift establishes continuity of whole noun, not chronology of first formative: native ab- verbal route vs older Schrift compound. No existing admitted native ab model; existing Schrift model does not resolve direction.',
    source_links=['https://www.duden.de/rechtschreibung/Abschrift','https://www.duden.de/rechtschreibung/abschreiben','https://lautwandel.de/lemma/abschrift/dwb','https://lautwandel.de/lemma/abschrift/pfeifer_etym?hop=1'])
 orders[w]=out
print(json.dumps(dict(schema='interal-d284-de-exact-four-formation-scopes/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=4,cases=orders,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
