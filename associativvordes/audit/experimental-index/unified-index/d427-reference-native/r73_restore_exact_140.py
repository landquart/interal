"""Reproduce the owner's exact working 140. Inputs R72, D423, original source180 DOCX, source140 DOCX, ET11 ZIP and a new output sqlite. Source documents are owner Library materials; raw texts are not republished."""
import collections,csv,gzip,hashlib,io,json,pathlib,shutil,sqlite3,sys,zipfile
from r73_reference_sources import get_sources,sha
src,ref,d180,d140,etzip,dst=sys.argv[1:];assert not pathlib.Path(dst).exists()
assert sha(src)=='37e8b5c84606b2a0175fd1f550949ab63090fe0bb2ffc577d6ec3fe18343168c' and sha(ref)=='1df6d03c782303455a531fc36cc3baf27cb9a743efb2301fe78a51e832501925'
old,upd,rem,sm,head,excluded=get_sources(d180,d140)
assert sha(etzip)=='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72';z=zipfile.ZipFile(etzip);load=lambda n:map(json.loads,z.open('database/'+n+'.jsonl'))
F={v['id']:v for v in load('families')};working={v['id']:v for v in load('memberships') if v['status']=='working_included'}
sr={v['membership_id']:v['raw'] for v in load('source_rows') if v['membership_id'] in working};modern={q['id']:q for q in upd};assert len(F)==140 and len(working)==len(sr)==len(modern)==8842
for i,q in working.items():
 u=modern[q['locator']['source_record_id']];assert sr[i]['word']==u['word'] and sr[i]['family']==u['family']
M={q['id']:q for q in load('models')};L={q['id']:q for q in load('lexemes')};S={q['id']:q for q in load('senses')}
shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
oldkeys={r[0]:(r[1],r[2],r[3],r[4]) for r in c.execute('select id,family,label_language,spelling,old_status from legacy180_row')};assert len(oldkeys)==12890
for u in old:assert oldkeys[u['id']]==(u['family'],u['language'],u['word'],u['current_status'])
directory=dict(c.execute('select et_id,working_status from et11_family_directory'));assert set(directory)==set(F)
controls={i for i in directory if directory[i]=='isolated_control'};assert len(controls)==28
prev={row[0]:row[1:] for row in c.execute('select id,form,target,origin from current_boundary_eligible_family')};assert len(prev)==143
native={fid:fid for fid in F};shared={'et11:family:derm':'candidate:grc:derma:PWN30:05238282-n','et11:family:pulmon':'candidate:la:pulmo:PWN30:05387544-n'};native.update(shared)
c.executescript("""create table reference140_family(source_id text primary key,native_family text unique not null,root text unique,meaning text,source_ordinal int unique,prior_scope text,baseline_origin text,prior_working_target text) without rowid;
create table original180_family_audit(label text primary key,visible_ordinal int unique,visible_spelling text,initial_meaning text,initial_n int,confirmed_n int,excluded_n int,visible_paragraph int,visible_witness_overlap int,prior_state text,working_140_id text references reference140_family,owner_disposition text,owner_evidence text) without rowid;
create table reference140_model(source_id text primary key,native_family text,lang text,source_name text) without rowid;
create table reference140_member(source_id text primary key,source_family text references reference140_family,native_family text,native_member text,lang text,word text,pos text,source_role text,source_model text,policy text,source_row int,et11_own_sense text,original_180_member int) without rowid;
create index reference140_by_family on reference140_member(native_family,lang);
create table reference140_source_proof(name text primary key,sha256 text,scope text) without rowid;
create table reference140_prior_model_alias(prior_model text primary key,canonical_model text,why text) without rowid;""")
for n,p,m in [('original180',d180,'Final corrected 180. Human-readable headings and original embedded accepted member register (not acceptance of all models/ranks).'),('current140',d140,'Working corrected authoritative 140-family roster. Forty-four author removals, four later additions; source model validation level retained.'),('ET11',etzip,'Native membership/model/lexeme keys from the exact pinned 140 document; native meanings and lexical chains unchanged.'),('D423',ref,'Later 112 development + three other owner families. Earlier split was not an instruction to delete the 28 control families.')]:c.execute('insert into reference140_source_proof values(?,?,?)',(n,sha(p),m))
for fid,v in F.items():
 form=v['source_family_id'];canon=native[fid];base='later_four_in_140' if form in sm['extension']['added_families'] else 'retained_from_original180'
 c.execute('insert into reference140_family values(?,?,?,?,?,?,?,?)',(fid,canon,form,v['meaning'],v['ordinal'],directory[fid],base,prev.get(canon,(None,None,None))[1]))
assert set(sm['roots'].values())=={v['source_family_id'] for v in F.values()}
oldby=collections.defaultdict(list)
for u in old:oldby[u['family']].append(u)
priorstate=dict(c.execute('select label,status from d426_public_historic_family'))
roster=[]
for oldname,group in oldby.items():
 ord,shown,sense,pn,overlap=head[oldname];fid=None;target=sm['roots'].get(oldname);reason='';counts=collections.Counter(q['current_status'] for q in group)
 if target:
  fid='et11:family:'+target;reason='Решение источника: '+oldname+' → '+target+'; '+('выборка контрольной проверки, не исключение' if fid in controls else 'рабочий раздел');st='original_retained_active'
 else:
  assert oldname in sm['excluded_roots'];reason='; '.join(sorted(excluded[oldname]));assert 'автор' in reason;st='author_excluded_archive_only'
 c.execute('insert into original180_family_audit values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(oldname,ord,shown,sense,len(group),counts['confirmed'],counts['excluded'],pn,overlap,priorstate[oldname],fid,st,reason))
 roster.append([ord,shown,oldname,sense,len(group),target,reason])
# Original future changes stay gated. Only the exact 140 family and the exact source model/member IDs listed here may be restored.
def patch_trigger(name,condition):
 s=c.execute('select sql from sqlite_master where name=?',(name,)).fetchone()[0];assert ' begin ' in s.lower();j=s.lower().index(' begin ');c.execute('drop trigger '+name);c.execute(s[:j]+' and not exists('+condition+')'+s[j:])
patch_trigger('require_boundary_before_family','select 1 from reference140_family r where r.native_family=new.id and r.root=new.form and r.meaning=new.target')
patch_trigger('require_primary_check_before_new_national_model','select 1 from reference140_model r where r.source_id=new.id and r.native_family=new.family and r.lang=new.language')
patch_trigger('require_primary_check_before_new_derivative','select 1 from reference140_member r where r.source_id=new.id and r.native_member=new.id and r.source_model=new.model and r.source_role in ("member","representative")')
v='current_boundary_eligible_family';s=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute('drop view '+v);q='exists(select 1 from r28_reference_family r where r.id=f.id)';assert q in s;c.execute(s.replace(q,'('+q+' or exists(select 1 from reference140_family sr where sr.native_family=f.id))'))
for fid in sorted(controls):
 v=F[fid];i=native[fid]
 if i in prev:
  assert fid in shared;c.execute("update family set target=?,origin=? where id=?",(v['meaning'],'restored_140_control_also_independently_researched',i))
 else:c.execute('insert into family values(?,?,?,?)',(i,v['source_family_id'],v['meaning'],'restored_140_control'))
# Root/owner-authored basis is not a blanket exception for new studies.
assert c.execute("select count(*) from current_boundary_eligible_family").fetchone()==(169,)
pre_lookup={}
for fid,i in shared.items():
 pre_lookup[fid]={(l,w.casefold()):(k,kind) for k,l,w,kind in c.execute("select id,language,word,kind from membership_register where family=? and active=1",(i,))}
overlap_ids={'et11:membership:'+str(n) for n in (3586,3607,3618,3629,13162,13168,13171,13187,13188)} # add remaining source primary IDs by exact anatomic identity, not just spelling.
manual_organs={('es','pulmón'),('it','polmone')}
for i,r in working.items():
 if r['family_id']=='et11:family:pulmon' and r['role']=='base':
  lx=L[r['lexeme_id']]
  if (lx['language'],lx['original_spelling'].casefold()) in manual_organs:overlap_ids.add(i)
assert len(overlap_ids)==11
hist={q[0]:(q[1],q[2]) for q in c.execute('select id,role,disposition from history')};bind={q[0] for q in c.execute('select id from entry')}
oldids={u['id'] for u in old};policies=collections.Counter();modelset=set()
for i,r in working.items():
 fid=r['family_id'];canon=native[fid];lx=L[r['lexeme_id']];role=r['role'];l,w=lx['language'],lx['original_spelling'];legacy=r['locator']['source_record_id'];mid=i
 if fid not in controls:assert i in hist;policy='D423_preserved:'+str(hist[i][1])
 elif i in overlap_ids:
  mid,kind=pre_lookup[fid][l,w.casefold()]
  assert (role=='base' and kind=='primary') or (role in ('member','representative') and kind=='binding')
  policy='same_existing_verified_member_keep_two_source_receipts'
 else:
  assert (l,w.casefold()) not in pre_lookup.get(fid,{}) and i not in hist and i not in bind;policy='restored_from_140'
 policies[policy]+=1
 c.execute('insert into reference140_member values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(i,fid,canon,mid,l,w,lx['pos'],role,r['model_id'],policy,int(legacy),r['sense_id'],int(legacy in oldids)))
 if fid in controls and role in ('member','representative'):
  assert r['model_id'] and M[r['model_id']]['family_id']==fid and M[r['model_id']]['language']==l;modelset.add(r['model_id'])
for model in sorted(modelset):
 r=M[model];canon=native[r['family_id']];c.execute('insert into reference140_model values(?,?,?,?)',(model,canon,r['language'],r['source_model_id']));c.execute('insert into model values(?,?,?)',(model,canon,r['language']))
nnew=collections.Counter()
for i,r in sorted(working.items()):
 fid=r['family_id']
 if fid not in controls:continue
 canon=native[fid];lx=L[r['lexeme_id']];se=S[r['sense_id']];u=sr[i];l,w=lx['language'],lx['original_spelling'];role=r['role'];md=r['model_id'];legacy=r['locator']['source_record_id']
 if i in overlap_ids:
  if role in ('member','representative'):
   mid=pre_lookup[fid][l,w.casefold()][0];prior=c.execute('select model from entry where id=?',(mid,)).fetchone()[0]
   assert prior!=md;c.execute('update entry set model=? where id=?',(md,mid));already=c.execute('select canonical_model from reference140_prior_model_alias where prior_model=?',(prior,)).fetchone()
   if already:assert already==(md,)
   else:c.execute('insert into reference140_prior_model_alias values(?,?,?)',(prior,md,'Original source groups members by its model; corroborating newer receipt retained.'))
  continue
 c.execute('insert into history values(?,?,?,?,?,?,?,?,?,?,?,?)',(i,canon,l,r['lexeme_id'],w,lx['pos'],r['sense_id'],se['gloss'],role,md,'reference140_restored_'+role,int(legacy)));nnew[role]+=1
 if role in ('member','representative'):
  oldmdl=M[md]['source_model_id'];chain=u.get('formal_chain') or '';c.execute('insert into entry values(?,?,?,?,?,?,?,?,?,?)',(i,md,r['lexeme_id'],r['sense_id'],w,se['gloss'],'owner_140_source_registry',oldmdl,oldmdl.rsplit(':',1)[-1],json.dumps([chain] if chain else [],ensure_ascii=False)))
# Default active-family and model views now reflect the restoration. No orphaned research-only model is counted twice.
v='current_boundary_model';s=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute('drop view '+v);c.execute(s+' and not exists(select 1 from reference140_prior_model_alias ax where ax.prior_model=m.id)')
v='catalogue';s=c.execute('select sql from sqlite_master where name=?',(v,)).fetchone()[0];c.execute('drop view '+v);c.execute(s+" union all select h.family,h.language,null,h.word,h.lexeme,h.sense,h.id,h.gloss,'reference_unassigned' from history h where h.role='unassigned' and h.disposition='reference140_restored_unassigned'")
c.executescript("""create view unified_index_family_catalog as select f.id,f.form,f.target,case when r.source_id is not null then 'owner_reference_140' when q.family is not null then 'later_D423_owner' else 'additional_research' end family_scope,r.source_id as reference140_id,r.prior_scope,r.baseline_origin from current_boundary_eligible_family f left join reference140_family r on r.native_family=f.id left join d426_public_family_reference q on q.family=f.id;
create view unified_index_reference140_members as select r.*,h.id as registered_id,case when q.state='full_primary_skip' and r.source_role in ('member','representative') then 'reference_member_not_current_associative_chain' else 'retain_source_role_and_current_decision' end chain_display from reference140_member r left join history h on h.id=r.native_member left join national_derivative_gate q on q.family_id=r.native_family and q.lang=r.lang;
create view unified_index_reference140_frequency as select r.source_id,r.native_family,r.lang,r.word,l.source,l.ipm,l.state from reference140_member r join lexical_ipm l on l.lang=r.lang and l.word=r.word;""")
# Rechecked each family/member, not only total cardinalities.
assert c.execute("select count(*) from original180_family_audit").fetchone()==(180,)
assert c.execute("select count(*) from original180_family_audit where owner_disposition='original_retained_active'").fetchone()==(136,)
assert c.execute("select count(*) from reference140_family").fetchone()==(140,) and c.execute("select count(*) from unified_index_reference140_members").fetchone()==(8842,)
assert not c.execute("select r.source_id from reference140_member r left join family f on f.id=r.native_family where f.id is null limit 1").fetchone()
assert not c.execute("select source_id from unified_index_reference140_members where registered_id is null and not exists(select 1 from entry e where e.id=native_member) limit 1").fetchone()
assert dict(c.execute('select family_scope,count(*) from unified_index_family_catalog group by 1'))=={'owner_reference_140':140,'later_D423_owner':3,'additional_research':26}
assert not c.execute("select a.label from original180_family_audit a join unified_index_family_catalog f on f.form=a.label where owner_disposition='author_excluded_archive_only' limit 1").fetchone()
assert c.execute("select count(*) from reference140_member r join reference140_family f on f.source_id=r.source_family where f.prior_scope='isolated_control'").fetchone()==(1736,)
assert sum(nnew.values())==1725 and not c.execute("select native_member,count(*) from reference140_member group by native_member having count(*)>1 limit 1").fetchone()
for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
assert c.execute('select count(*) from r28_reference_family').fetchone()==(115,)
assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
report=['# Исходные 180 → действующий эталон 140','', 'Подлинный исходный DOCX: 180 семей, 12 890 записей (12 876 подтверждено и 14 исключено на уровне отдельных записей). В следующей авторской редакции сохранены 136 семей, исключены поимённо 44, добавлены 4. Все 140 активны; контрольная роль не означает исключение.','', '| № | Заголовок в исходном DOCX | Метка встроенного реестра | Значение | Строк | В эталоне 140 | Основание |','|---:|---|---|---|---:|---|---|']
for order,shown,oldname,sense,n,t,why in sorted(roster):
 report.append('| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in (order,shown,oldname,sense,n,t or 'нет',why))+' |')
report+=['','## Четыре добавления к исходным 136','',', '.join(sm['extension']['added_families'])+'.','', '## 28 восстановленных контрольных семей','',', '.join(sorted(F[i]['source_family_id'] for i in controls))+'.','', 'У каждой исходной строки сохранены её роль и принадлежность в едином каталоге. Базовое слово в источнике не приравнено к проверенному первичному слову; отсутствие модели не заменено выдуманной моделью.']
pathlib.Path('r73-source-180-by-family.md').write_text('\n'.join(report)+'\n')
summary=dict(original180=len(roster),excluded=44,retained=136,added_reference=4,reference=140,control=28,control_members=1736,restored_rows=sum(nnew.values()),same_member=11,restored_models=len(modelset),native_additional=26,owner_other=3,unified_family_count=169,by_role=dict(nnew),source_members=8842,enriched_source_members_without_positive_or_missing_state=sum(1 for _ in c.execute("select r.source_id from reference140_member r where not exists(select 1 from lexical_ipm l where l.lang=r.lang and l.word=r.word)")),current_eligible_model=c.execute('select count(*) from current_boundary_model').fetchone()[0],current_eligible_entry=c.execute('select count(*) from current_boundary_entry').fetchone()[0],original140_per_source_status=dict(policies))
pathlib.Path('r73-verification-summary.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,indent=2)+'\n');c.commit();c.close();print(summary);print('SHA256',sha(dst))
