#!/usr/bin/env python3
"""Join source-native EtymDB candidates to all exact GLeMM endpoint observations; no identity merge."""
import argparse,hashlib,json,sqlite3,time,resource,unicodedata
from collections import defaultdict,Counter
from pathlib import Path
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
# Exact modern Russian subset of EtymDB's pinned rawtranslitterate table.
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè'))
RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
assert len(RU)==33
def key(l,w):return l,unicodedata.normalize('NFC',w)
def project(w):
 w=unicodedata.normalize('NFC',w)
 if not w or not all(c in RU or c in '- ' for c in w):return None
 return ''.join(RU.get(c,c) for c in w)
def run(native,glemm,out):
 start=time.monotonic();out.mkdir(parents=True,exist_ok=True);target=out/'cross-source.sqlite'
 if target.exists():raise ValueError('use a new output directory')
 n=sqlite3.connect(f'file:{native}?mode=ro',uri=True);g=sqlite3.connect(f'file:{glemm}?mode=ro',uri=True);d=sqlite3.connect(target)
 for c in (n,g):assert c.execute('PRAGMA quick_check').fetchone()[0]=='ok'
 d.executescript('''CREATE TABLE candidate(anchor TEXT,native_id TEXT,language TEXT,form TEXT,gloss TEXT,source_line INTEGER,PRIMARY KEY(anchor,native_id)) WITHOUT ROWID;CREATE TABLE link(anchor TEXT,native_id TEXT,source_id TEXT,line INTEGER,endpoint INTEGER,channel TEXT,PRIMARY KEY(anchor,native_id,source_id,line,endpoint,channel),FOREIGN KEY(anchor,native_id) REFERENCES candidate(anchor,native_id)) WITHOUT ROWID;CREATE TABLE glemm_observation(source_id TEXT,line INTEGER,language TEXT,lemma1 TEXT,cat1 TEXT,lemma2 TEXT,cat2 TEXT,raw BLOB,PRIMARY KEY(source_id,line)) WITHOUT ROWID;CREATE TABLE etymdb_evidence(anchor TEXT,line INTEGER,parent TEXT,child TEXT,kind TEXT,raw_parent TEXT,PRIMARY KEY(anchor,line,parent)) WITHOUT ROWID;CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);''')
 d.execute('PRAGMA foreign_keys=ON');lookup=defaultdict(list)
 for r in n.execute('SELECT * FROM candidate'):
  d.execute('INSERT INTO candidate VALUES(?,?,?,?,?,?)',r);lookup[key(r[2],r[3])].append(r[:2])
 d.executemany('INSERT INTO etymdb_evidence VALUES(?,?,?,?,?,?)',n.execute('SELECT * FROM evidence'));d.commit()
 count=0
 for row in g.execute('SELECT source_id,line,language,lemma1,cat1,lemma2,cat2,raw FROM observation'):
  sid,ln,l,w1,p1,w2,p2,raw=row;count+=1
  a=[(*x,'exact') for x in lookup.get(key(l,w1),[])] if w1 else [];b=[(*x,'exact') for x in lookup.get(key(l,w2),[])] if w2 else []
  if l=='ru':
   for w,results in ((w1,a),(w2,b)):
    p=project(w) if w else None
    if p is not None:results.extend((*x,'etymdb_source_transliteration') for x in lookup.get(key(l,p),[]))
  if not a and not b:continue
  d.execute('INSERT INTO glemm_observation VALUES(?,?,?,?,?,?,?,?)',row)
  d.executemany('INSERT INTO link VALUES(?,?,?,?,?,?)',[(a,i,sid,ln,1,c) for a,i,c in a]+[(a,i,sid,ln,2,c) for a,i,c in b])
  if count%100000==0:d.commit()
 d.commit();assert count==g.execute('SELECT sum(physical_rows) FROM source').fetchone()[0]==2802615
 assert not d.execute('PRAGMA foreign_key_check').fetchall();assert d.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 assert n.execute('SELECT count(*) FROM candidate').fetchone()==d.execute('SELECT count(*) FROM candidate').fetchone();assert n.execute('SELECT count(*) FROM evidence').fetchone()==d.execute('SELECT count(*) FROM etymdb_evidence').fetchone()
 report={'schema':'stage61-cross-source-proposal-evidence/1','scope':'exact NFC and documented Russian EtymDB source transliteration proposal only; no POS, sense, head, direction or membership equivalence inferred','transliteration_source':'https://github.com/clefourrier/EtymDB/blob/878e5a55627048c6ed414a7b23739fe2385bd723/extraction_scripts/Translitterate.pm','transliteration_source_git_blob':'502b2eade50199d63925231035227d57b8170125','link_channels':dict(d.execute('SELECT channel,count(*) FROM link GROUP BY channel')),'native_sha256':digest(native),'glemm_sha256':digest(glemm),'source_rows_scanned':count,'candidate_rows':d.execute('SELECT count(*) FROM candidate').fetchone()[0],'etymdb_evidence_rows':d.execute('SELECT count(*) FROM etymdb_evidence').fetchone()[0],'glemm_observations':d.execute('SELECT count(*) FROM glemm_observation').fetchone()[0],'candidate_observation_links':d.execute('SELECT count(*) FROM link').fetchone()[0],'by_language':{l:{'candidates':c,'with_glemm_endpoint_proposal':m} for l,c,m in d.execute('SELECT language,count(*),sum(EXISTS(SELECT 1 FROM link WHERE link.anchor=candidate.anchor AND link.native_id=candidate.native_id)) FROM candidate GROUP BY language')},'new_membership_claims':0,'seconds':time.monotonic()-start,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 d.execute('INSERT INTO metadata VALUES(?,?)',('source_pins',json.dumps({'native':report['native_sha256'],'glemm':report['glemm_sha256']},sort_keys=True)));d.commit();d.close();report['database_sha256']=digest(target);report['database_bytes']=target.stat().st_size;(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('native',type=Path);p.add_argument('glemm',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.native,a.glemm,a.output)
