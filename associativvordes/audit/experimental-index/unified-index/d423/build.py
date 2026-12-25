import argparse,base64,collections,csv,hashlib,io,json,lzma,os,pathlib,re,shutil,sqlite3,subprocess,unicodedata,zipfile
from xml.etree import ElementTree as E
P=pathlib.Path
a=argparse.ArgumentParser()
for k in ['parent','registry','et','frequency','config','tree','d415','output']:a.add_argument('--'+k,required=True,type=P)
o=a.parse_args();p=o.output;p.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(o.parent.read_bytes())=='fcaa3b100bf8ea9a56a00fa7a669dac4290cb50022a5b0169de2ceb38ee7b9a2'
def norm(s):return unicodedata.normalize('NFC',s.strip().lower())
def tsv(x):return list(csv.DictReader(io.StringIO(x.decode('utf-8-sig')),delimiter='\t'))
def hrow(x):return sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
z=zipfile.ZipFile(o.registry);regxml=E.fromstring(z.read('customXml/item2.xml'))
def embed(n):
 e=next(e for e in regxml if e.get('name')==n);b=lzma.decompress(base64.b64decode(e.text));assert sha(b)==e.get('sha256');return b
reg=tsv(embed('registry_final.tsv'));oldfreq=tsv(embed('frequency_sources.tsv'));oldipm=tsv(embed('ipm_per_source.tsv'));regby={v['id']:v for v in reg};assert len(reg)==len(regby)==12890 and sum(v['current_status']=='excluded' for v in reg)==14
et=zipfile.ZipFile(o.et);pins=json.loads(et.read('database/SHA256SUMS.json'))
def etrows(n):
 n+='.jsonl';b=et.read('database/'+n);assert sha(b)==pins[n];return [json.loads(s) for s in b.splitlines()]
source=etrows('source_rows');families=etrows('families');arch=etrows('archived_family_labels')
out=p/'interal.sqlite';assert not out.exists();shutil.copyfile(o.parent,out);c=sqlite3.connect(out);c.execute('pragma foreign_keys=on')
c.executescript("""
create table legacy180_family(label text primary key) without rowid;
create table legacy180_row(id text primary key, family text not null references legacy180_family,label_language text not null, spelling text not null,pos text,old_status text,old_role text,old_model text,scope_hash text) without rowid;
create table et11_bridge(original_id text primary key,family text,prior_family text,language text,spelling text,et_membership text unique,correction text,et_status text,et_model text,old_model text,scope_hash text) without rowid;
create table et11_family_directory(family text primary key,et_id text unique,working_status text) without rowid;
create table et11_archived_names(label text primary key,mapped_family text) without rowid;
create table source30(id text primary key,language text,category text,file text,git_blob text,sha256 text,phase text,missing_policy text) without rowid;
create table freq_keys(lang text,word text,primary key(lang,word)) without rowid;
create table lexical_ipm(lang text,word text,source text references source30,ipm real,observed_key text,state text not null,primary key(lang,word,source),foreign key(lang,word) references freq_keys) without rowid;
create table snapshot_key(layer text,record_id text,lang text,word text,primary key(layer,record_id),foreign key(lang,word) references freq_keys) without rowid;
create table previous_lexical_evidence(lexeme_id text,source_id text,language text,word text,ipm_lower real,ipm_upper real,lexical_point_ipm real,observed_spelling_ipm real,state text,evidence_sha256 text);
create table original18_evidence(record_id text,source_file text,lookup_form text,ipm_min text,ipm_max text,ipm text,status text,scope text,source_blob text);
""")
c.executemany('insert into legacy180_family values(?)',[(s,) for s in sorted({r['family'] for r in reg})])
keys=collections.defaultdict(set)
def key(layer,id,l,w):
 w=unicodedata.normalize('NFC',w.strip())
 if not w:return
 keys[l].add(w);c.execute('insert or ignore into freq_keys values(?,?)',(l,w));c.execute('insert into snapshot_key values(?,?,?,?)',(layer,id,l,w))
for r in reg:
 c.execute('insert into legacy180_row values(?,?,?,?,?,?,?,?,?)',tuple(r[k] for k in ('id','family','language','word','pos','current_status','archived_role','archived_model'))+(hrow(r),));key('stage02',r['id'],r['language'],r['word'])
for s in source:
 r=s['raw'];c.execute('insert into et11_bridge values(?,?,?,?,?,?,?,?,?,?,?)',tuple(r[k] for k in ('id','family','old_family','language','word'))+(s['membership_id'],)+tuple(r[k] for k in ('correction_status','current_status','current_model','archived_model'))+(hrow(r),))
for f in families:
 fid=f['id'];active=c.execute('select origin from family where id=?',(fid,)).fetchone();c.execute('insert into et11_family_directory values(?,?,?)',(f['source_family_id'],fid,active[0] if active else 'isolated_control'))
for v in arch:c.execute('insert into et11_archived_names values(?,?)',(v['source_family_id'],v['mapped_current_family_id']))
for id,l,w in c.execute('select id,language,word from membership_register order by id').fetchall():key('d422',id,l,w)
c.executemany('insert into original18_evidence values(?,?,?,?,?,?,?,?,?)',[(x['id'],x['corpus_file'],x['lookup_form'],x['ipm_min'],x['ipm_max'],x['ipm'],x['status'],x['scope'],x['blob_sha']) for x in oldipm])
d=sqlite3.connect('file:'+str(o.d415)+'?mode=ro',uri=True);d415src={x[0] for x in d.execute('select distinct source_id from dev_ipm')};assert len(d415src)==23
c.executemany('insert into previous_lexical_evidence values(?,?,?,?,?,?,?,?,?,?)',[tuple(x[:-1])+(sha((x[-1] or '').encode()),) for x in d.execute('select lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,observed_spelling_ipm,state,evidence from dev_ipm')])
conf=json.loads(subprocess.check_output(['node','--input-type=module','-e',"import {LANGUAGE_SOURCES as S} from "+json.dumps(o.config.resolve().as_uri())+";console.log(JSON.stringify(S))"]))
tree={v['path']:v['sha'] for v in json.loads(o.tree.read_text())['tree']};old={x['file']:x for x in oldfreq};nnew=0
for l,cats in conf.items():
 for cat,desc in cats.items():
  for s in desc:
   n=s['file'] if isinstance(s,dict) else s;sid=l+'/'+n;b=(o.frequency/l/n).read_bytes();g=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert tree['associativvordes/frequency lists/'+sid]==g
   phase='stage02' if n in old else 'additional_before_30' if sid in d415src else 'new7';nnew+=phase=='new7';pol=old.get(n,{}).get('missing_policy','not observed; no exact zero inferred');c.execute('insert into source30 values(?,?,?,?,?,?,?,?)',(sid,l,cat,n,g,sha(b),phase,pol))
   wanted=collections.defaultdict(set)
   for w in keys[l]:wanted[norm(w)].add(w)
   matches=collections.defaultdict(dict);j=json.loads(b)
   def put(w,v):
    if isinstance(w,str) and norm(w) in wanted and isinstance(v,(float,int)) and v>0:matches[norm(w)][unicodedata.normalize('NFC',w)]=v
   for rank,obj in (j.items() if isinstance(j,dict) else enumerate(j)):
    if isinstance(obj,(int,float)):put(rank,obj);continue
    if not isinstance(obj,dict):continue
    if any(k in obj for k in ['ipm','frequency','IPM','freq']):
     put(next((obj[k] for k in ['word','lemma','form'] if k in obj),rank),next(obj[k] for k in ['ipm','frequency','IPM','freq'] if k in obj));continue
    for w,v in obj.items():put(w,v if isinstance(v,(float,int)) else (v.get('ipm') if isinstance(v,dict) else None))
   def make(w):
    m=matches.get(norm(w),{})
    if w in m:return (l,w,sid,m[w],w,'exact_spelling')
    if len(m)==1:
     k,v=next(iter(m.items()));return(l,w,sid,v,k,'unique_normalized_spelling')
    return(l,w,sid,None,None,'ambiguous_case_keys' if m else 'not_observed')
   c.executemany('insert into lexical_ipm values(?,?,?,?,?,?)',(make(w) for w in sorted(keys[l])))
assert nnew==7
c.executescript("""
create view stage02_route as
select a.*,b.et_membership,b.family et_family,b.correction,b.et_status,b.et_model,
f.working_status et_family_scope,p.id current_id,p.family current_family,p.disposition current_disposition,p.active current_active
from legacy180_row a left join et11_bridge b on b.original_id=a.id
left join et11_family_directory f on f.family=b.family
left join record_path p on p.archive_id=b.et_membership;
create view family180_crosswalk as select family,et_family,correction,et_status,et_family_scope,current_family,current_disposition,current_active,count(distinct id) as original_rows from stage02_route group by 1,2,3,4,5,6,7,8;
create view corpus_observations as select k.layer,k.record_id,k.lang,k.word,f.source,s.category,s.phase,f.ipm,f.observed_key,f.state from snapshot_key k join lexical_ipm f on f.lang=k.lang and f.word=k.word join source30 s on s.id=f.source;
create view current_corpus_observations as select c.id,c.family,c.language,c.lexeme,c.sense,c.model,c.word,o.source,o.category,o.phase,o.ipm as spelling_ipm,o.state from catalogue c join corpus_observations o on o.layer='d422' and o.record_id=c.id;
""")
c.commit();assert c.execute('pragma integrity_check').fetchone()[0]=='ok' and not c.execute('pragma foreign_key_check').fetchone()
report={}
for x in ['catalogue','decision_path','transfers','nonadmitted','scope_review','model','family','legacy180_family','legacy180_row','et11_bridge','source30','lexical_ipm','previous_lexical_evidence','original18_evidence','freq_keys','current_corpus_observations']:report[x]=c.execute('select count(*) from '+x).fetchone()[0]
assert [report[k] for k in ['catalogue','decision_path','transfers','nonadmitted','model','family','legacy180_family','legacy180_row','source30']]==[8584,103,5,21,4007,115,180,12890,30]
assert c.execute('select count(distinct id) from stage02_route').fetchone()[0]==12890 and c.execute('select count(*) from legacy180_row a left join et11_bridge b on a.id=b.original_id where b.original_id is null').fetchone()[0]==0
report['source_phase_observations']=c.execute('select phase,state,count(*) from lexical_ipm join source30 on source=id group by 1,2').fetchall()
report['legacy_to_current_distinct']=c.execute('select count(distinct id) from stage02_route where current_active=1').fetchone()[0]
report['new7_active']=c.execute("select state,count(*) from current_corpus_observations where phase='new7' group by state").fetchall()
report['legacy_label_direct_active']=c.execute("select count(*) from legacy180_family a join family b on b.id='et11:family:'||a.label").fetchone()[0]
report['protected_parent_check']={}
parent=sqlite3.connect('file:'+str(o.parent)+'?mode=ro',uri=True)
for name, in parent.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
 def sig(db):
  h=hashlib.sha256()
  for row in db.execute('select * from "'+name+'"'):h.update((json.dumps(row,ensure_ascii=False,separators=(',',':'),default=str)+'\n').encode())
  return h.hexdigest()
 a,b=sig(parent),sig(c);assert a==b;report['protected_parent_check'][name]=a
with (p/'crosswalk180.tsv').open('w') as f:
 cursor=c.execute('select * from family180_crosswalk order by family,et_family,current_family');wr=csv.writer(f,delimiter='\t');wr.writerow([v[0] for v in cursor.description]);wr.writerows(cursor)
report['scope_results']=c.execute('select kind,count(*) from scope_review group by kind').fetchall()
report['sha256']=sha(out.read_bytes());report['source_registry_sha256']=sha(o.registry.read_bytes());report['source_et_archive_sha256']=sha(o.et.read_bytes());report['d415_dev_sha256']=sha(o.d415.read_bytes());report['parent_d422_sha256']=sha(o.parent.read_bytes())
(p/'receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
with zipfile.ZipFile(p/'interal.zip','w',compression=zipfile.ZIP_LZMA) as zz:zz.write(out,'interal.sqlite')
print(json.dumps({k:v for k,v in report.items() if k!='protected_parent_check'},ensure_ascii=False),flush=True)
