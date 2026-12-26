from pathlib import Path
import json,collections,sqlite3,shutil,hashlib,zipfile,itertools
A=Path('/workspace/library-files/primary_restore')
base=Path('/tmp/d424-verified-r26.sqlite');old=sqlite3.connect(base.as_uri()+'?mode=ro',uri=True);pp=Path('/tmp/d424-path-r27.sqlite');assert not pp.exists();shutil.copyfile(base,pp);q=sqlite3.connect(pp)
rows=json.load(open('/tmp/r27-confirmed-private.json'));terms={x[10] for x in rows};other=collections.defaultdict(set)
for b in open('/tmp/r27-en.tsv'):
 v=b.rstrip('\r\n').split('\t')
 if len(v)==4 and v[1] in terms:other[v[1]].add(v[0])
controls={'red':'04962784-n','king':'10231515-n','ring':'03533972-n','wing':'02151625-n','sing':'01729431-v'}
q.executescript('create table inflection_geometry_r27(shard text references v5_evidence_shard(path),ordinal integer,component_ordinal integer,evidence_ordinal integer,also_component_inflection integer,standalone_head_attested integer,semcor_pos_lemma_token integer,primary key(shard,ordinal,component_ordinal,evidence_ordinal));create table scoped_false_friend_r27(shard text,ordinal integer,component_ordinal integer,evidence_ordinal integer,independent_reference_sense text,interpretation text,primary key(shard,ordinal,component_ordinal,evidence_ordinal),foreign key(shard,ordinal,component_ordinal,evidence_ordinal) references inflection_geometry_r27(shard,ordinal,component_ordinal,evidence_ordinal));create table inflection_probe_r27(stage text primary key,summary_json text);')
st=collections.Counter();ens=collections.Counter()
for sh,j,fid,lid,ci,ei,start,end,p,w,sf,suf,was,standalone,semcor,by in rows:
 if was:continue
 assert start<len(p)<end and w==p+suf and w[start:end]==sf and sf not in p
 assert not old.execute('select 1 from weak_inflection_witness where language=? and surface_family_id=? and lemma_id=?',('en',fid,lid)).fetchone()
 alt=sf.endswith(suf) and sf[:-len(suf)] in other[sf]
 q.execute('insert into inflection_geometry_r27 values(?,?,?,?,?,?,?)',(sh,j,ci,ei,int(alt),int(standalone),int(semcor)))
 st['parallel_inflection_recorded']+=alt
 if sf in controls and sf.endswith(suf) and len(sf[:-len(suf)])==1 and not alt:
  q.execute('insert into scoped_false_friend_r27 values(?,?,?,?,?,?)',(sh,j,ci,ei,controls[sf],'this literal candidate_index match on the verified inflected reading alone cannot witness the named lexical root; no family or other reading rejected'))
  ens[sf]+=1
for stage in ('pilot','remainder','corroboration'):
 stats=json.load(open('/tmp/r27-'+stage+'-stats.json'));q.execute('insert into inflection_probe_r27 values(?,?)',(stage,json.dumps(stats)))
q.execute('insert into inflection_probe_r27 values(?,?)',('safeguard',json.dumps({'parallel_component_inflection':st['parallel_inflection_recorded'],'named_scope_counts':ens})));q.commit()
print('guard',st,ens)
for sql in ['select count(*),sum(semcor_pos_lemma_token),sum(standalone_head_attested) from inflection_geometry_r27','select count(*),sum(g.semcor_pos_lemma_token) from scoped_false_friend_r27 h join inflection_geometry_r27 g using(shard,ordinal,component_ordinal,evidence_ordinal)']:print(q.execute(sql).fetchone())
assert not q.execute('pragma foreign_key_check').fetchall() and q.execute('pragma integrity_check').fetchone()==('ok',)
N=0;T=0
for n, in old.execute("select name from sqlite_master where type='table'"):
 T+=1
 for x,y in itertools.zip_longest(old.execute(f'select * from "{n}"'),q.execute(f'select * from "{n}"')):assert x==y;N+=1
print('unchanged',T,N);q.close();out=Path('/tmp/d424-path-r27.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(pp,'d424-index.sqlite')
print(out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
