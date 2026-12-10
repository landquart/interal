import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='bca228b38c89c92279a332cc45f3d2f01b2cf1988d285275470172b50e55c67a'
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
assert sha(src)==D
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
rows={}
ts=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
witness={
 'Abschrift':{'line':94377,'slots':[0],'prefix':'ab','base':'abschreiben','branch':'Historical a(be)schrift and a(be)schriben are independently attested; lexical copy sense alone does not distinguish nominal formation and direction, nor license assigning bare Schrift.','sources':['https://fwb-online.de/lemma/abschrift.s.0f','https://drw.hadw-bw.de/drw-cgi/zeige?term=abschrift']},
 'Mitschrift':{'line':502260,'slots':[0],'prefix':'mit','base':'mitschreiben','branch':'Near-exact process/product linkage independently established in original study of classroom interaction (analysis specifically calls the produced words Mitschrift and the action Mitschreiben). This does not show historical direction or rule out mit + Schrift.','sources':['https://noah.nrw/ubbihs/download/pdf/5121430#page=180','https://fis.uni-bamberg.de/server/api/core/bitstreams/7a0039f2-2dbf-4698-b3be-82ea7ad0edb0/content#page=5','https://www.duden.de/rechtschreibung/mitschreiben']},
 'Niederschrift':{'line':405853,'slots':[0,1],'prefix':'nieder','base':'niederschreiben','branch':'Independent historical dictionary explicitly gives action of writing down and the resulting written text, as distinct exact scopes. Frozen wording names the verb; if derivation through it is used, do not erase nieder-.','sources':['https://www.duden.de/rechtschreibung/Niederschrift','https://lautwandel.de/lemma/niederschrift/ldwb2']}
}
fam='et11:family:scrib'
models={i:H(p) for i,p in c.execute('select id,payload from model where language=? and family=? order by id',('de',fam))}
bound={w:[i,H(p),m] for i,p,m,w in c.execute("select a.id,a.payload,b.model_id,json_extract(a.payload,'$.word') from membership a join binding b on a.id=b.membership_id where a.id in ('et11:membership:498','et11:membership:500','et11:membership:501')")}
assert len(models)==10 and set(bound)=={'Schrift','aufschreiben','verschreiben'}
for head,w in witness.items():
 lemma=w['base']; clip=w['prefix']
 assert not any(i.endswith(':'+clip) for i in models)
 assert not c.execute("select id from membership where language='de' and family=? and lower(json_extract(payload,'$.word')) in (?,?)",(fam,lemma,head.lower())).fetchall()
 ci,x=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.reference') like ?",(head+'%',)).fetchone()
 z=json.loads(x);a=raw['articles'][str(w['line'])]
 assert a['word']==head and a['pos']=='noun' and z['family']==fam and z['whole_typed_model'] is None
 s=[]
 for j in w['slots']:
  q=z['slots'][j];r,=[r for r in a['targets'] if r['census']==ci and r['census_source_slot']==j]
  assert q['source']==r['source_key']==[S,w['line'],j,a['source_sha256'],None]
  assert q['glosses']==r['raw_glosses'] and not q['holds'] and q['status']=='undecided'
  assert not any(c.execute('select 1 from '+t+' where census_id=? and source_slot=?',(ci,j)).fetchone() for t in ts)
  s.append(q)
 rows[head]={'census':ci,'census_SHA':H(x),'slots':s,'source_etymology':a['etymology'],**w}
print(json.dumps(dict(schema='interal-d315-de-scrib-nominal-identity-gates/1',parent_logical_SHA=D,native_archive_SHA=S,native_receipt_SHA=sha(native),active_models=models,base_controls=bound,registry_route_policy='No active native ab-, mit-, or nieder- SCRIB or approved corresponding exact German parent in this checkpoint. Historical correspondence or eventual owner-verified child does not itself assign a member or preserve a winner. Evidentiary gap and registry gap must be addressed separately; no global exclusions.',rows=rows,new_applicable_slots=0,shared_writes=0,rank_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
