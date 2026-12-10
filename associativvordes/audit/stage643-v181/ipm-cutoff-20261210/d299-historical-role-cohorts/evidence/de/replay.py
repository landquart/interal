import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='immutable_exact_row_hashes_and_parent_workflow'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
refs={
'Simulant':(931940,'simil:de:latin-pivot:simulo',10721,'noun','Partizip Präsens simulans',[0],'Exact feigner, especially of illness. Direct Latin simulans from simulare in frozen source+Duden. No invented recent German -ant derivative.',['https://www.duden.de/rechtschreibung/Simulant']),
'zivilrechtlich':(23212,'civ:de:latin-pivot:civilis',2682,'adj',None,[0],'Exact adjective pertaining to civil law. Duden reciprocal head identity plus exact admitted Zivilrecht justify structural derivative Zivilrecht + -lich, not general civilian, procedural or criminal law. No historical coinage date claimed.',['https://www.duden.de/rechtschreibung/zivilrechtlich','https://www.duden.de/rechtschreibung/Zivilrecht']),
'Desinformation':(640499,'form:de:latin-pivot:informatio',4425,'noun','zu Information',[0],'Frozen explicitly des- plus already formed Information and Duden exact deliberately false informational sense. No exclusive claim about German independent coinage; retains first informatio carrier.',['https://www.duden.de/rechtschreibung/Desinformation','https://www.duden.de/rechtschreibung/Information']),
'Bausektor':(1220185,'sec:de:latin-pivot:sector',10405,'noun',None,[0],'Exact structural Bau + Sektor in the economic construction sector sense. UBA original Branchenstudie Bausektor explicitly identifies the economic sector Bau- und Ausbaugewerbe. Existing Sektor bound to sector model, physical region gloss not identical to abstract economic sense; exact construction use independently attested.', ['https://www.umweltbundesamt.de/system/files/medien/11850/publikationen/141_2024_texte_branchenstudie_bausektor.pdf#page=25','https://www.duden.de/rechtschreibung/Sektor'])}
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
def anchor(scope,model):
 a,ah=p('membership','id=?',(scope,))
 assert a['documented_model']==model and c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone()==(model,)
 return a,{'scope':scope,'sense':a['sense'],'name':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah}
out={}
layers=[t for t, in c.execute("select name from sqlite_master where type='table' and name like '%formation_scope_overlay' order by name")]
for w,(line,mi,aid,pos,lit,slots,why,links) in refs.items():
 m=M+mi; ref=w+'\t'+pos; d=raw['articles'][str(line)]
 assert d['word']==w and d['pos']==pos and (any(lit in txt for txt in d['etymology']) if lit else not d['etymology'])
 relevant=[i for i in d['targets'] if i['reference']==ref];cid,={x['census'] for x in relevant}
 z,zh=p(T,'id=?',(cid,))
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None
 for j,x in enumerate(z['slots']):
  t,=[t for t in relevant if t['census_source_slot']==j]
  assert x['source']==t['source_key']==[S,line,j,d['source_sha256'],None] and x['glosses']==t['raw_glosses'] and x['status']=='undecided' and not x['holds']
 for t in layers:
  assert not c.execute("select 1 from "+t+" where json_extract(payload,'$.census_id')=?",(cid,)).fetchall(),(w,t)
 mdl,mh=p('model','id=?',(m,));_,a=anchor(f'et11:membership:{aid}',m)
 for q in z['all_prior_source_roles']:
  dd,dh=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert dh==q['sha256'] and q['scope_only'] and 'hold' not in q['classification']
  if w=='passivisch':
   ff,=dd['frozen_source_proofs']; assert ff['line']==line and ff['raw_sha256']==d['source_sha256'] and dd['base_proof']['scope']==a['scope']
   links+= [x['url'] for x in dd['source_proofs']]
  else:
   ff,=dd['frozen_readings']; assert ff['frozen_head_line']==line and ff['raw_sha256']==d['source_sha256'] and ff['slot']==0
   links+=dd['shared_base_sources']
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 out[w]=dict(reference=ref,census=cid,census_SHA=zh,source_readings=[z['slots'][j]['source'] for j in slots],source_glosses=[z['slots'][j]['glosses'] for j in slots],
    source_compounding=d['etymology'],new_full_formation_slots=slots,unmodified_slots=sorted(set(range(len(z['slots'])))-set(slots)),decision=why,
    proposed_model=m,model_SHA=mh,existing_model_anchor=a,source_links=list(dict.fromkeys(links)),prior_roles=z['all_prior_source_roles'],prior_overlay_match_count=0,
    whole_frozen_article_formative_supported=len(slots)==len(z['slots']),whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank,untouched_supplemental_slots=z['supplementary_slots'])
# Preserve a positive competing Subkontinent analysis, but not a migration from stale V69.
ref='Subkontinent\tnoun'; ci='1cc39261fb1e17646a8cc4e5c8ccb109e18ecf5b4629173fed6e9c89acbb1dc0'
d,dh=p(T,'id=?',(ci,)); q,=d['all_prior_source_roles']; x,=d['slots']; nat=raw['articles']['247227']; target,=nat['targets']
assert x['status']=='undecided' and not x['holds'] and x['source']==target['source_key']==[S,247227,0,nat['source_sha256'],None]
old=M+'ten:de:prefix:together:con';new=M+'ten:de:latin-pivot:continens'
h,hh=p(q['table'],'model=? AND reference=? AND reading=?',(old,ref,q['key']))
assert hh==q['sha256'] and not h['membership_admitted']
g=h['underlying_source']['active_exact_model_scope']; s0='et11:membership:11774'
assert g['scope']==s0 and g['model']==old
g0,g1=anchor(s0,new)
assert not c.execute('select id from model where id=?',(old,)).fetchall()
p0,ph=p('model','id=?',(new,))
extra=dict(reference=ref,census=ci,census_SHA=dh,source_reading=x['source'],documentary_legacy_role=q,
 currently_active_anchored_branch=new,branch_SHA=ph,anchor=g1,source_statement=nat['etymology'],
 decision='Native sub + geographic Kontinent, which Duden derives via continens/continere, makes current continens branch a positive developmental contender. The formerly archived V69 bare con role is now stale; the migrated exact donor anchor is the physiological adjective, not the geographic noun. Preserve absence of exact owner authorization to migrate recorded role. Not counted.',
 sources=[x['url'] for x in h['underlying_source']['sources']],counts_as_resolved=False,rank_changes=0)
print(json.dumps(dict(schema='interal-d297-de-four-native-scopes-and-stale-subkontinent-gate/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(x['new_full_formation_slots']) for x in out.values()),cases=out,comparison_draft=extra,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
