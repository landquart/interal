#!/usr/bin/env python3
"""Atomically materialize the complete source-locked IPM replay in the 6.4.3 index.
Never assigns spelling totals to a particular lexeme or sense without evidence.
The input index is immutable; only a new experimental copy is written.
"""
import argparse, collections, hashlib, json, math, os, sqlite3, tempfile
from pathlib import Path

def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def read(p): return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def canon(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(p,h):
    if digest(p)!=h: raise ValueError(f'checksum mismatch: {p}')
def require(ok,msg):
    if not ok: raise ValueError(msg)
SCHEMA='''
CREATE TABLE ipm_source(id TEXT PRIMARY KEY,language TEXT NOT NULL,category TEXT NOT NULL,sha256 TEXT NOT NULL,available INTEGER NOT NULL CHECK(available IN(0,1)),payload TEXT NOT NULL);
CREATE TABLE ipm_spelling(language TEXT,word TEXT,source_id TEXT REFERENCES ipm_source(id),observed_ipm REAL,lower_ipm REAL NOT NULL,upper_ipm REAL,state TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(language,word,source_id),CHECK(observed_ipm IS NULL OR observed_ipm>=0),CHECK(lower_ipm>=0 AND (upper_ipm IS NULL OR upper_ipm>=lower_ipm))) WITHOUT ROWID;
CREATE TABLE ipm_lexeme(id TEXT PRIMARY KEY,language TEXT NOT NULL,word TEXT NOT NULL,F_lower REAL NOT NULL,F_upper REAL NOT NULL,payload TEXT NOT NULL,CHECK(F_lower>=0 AND F_upper<=100 AND F_upper>=F_lower));
CREATE TABLE ipm_lexeme_source(lexeme_id TEXT REFERENCES ipm_lexeme(id),source_id TEXT REFERENCES ipm_source(id),language TEXT NOT NULL,word TEXT NOT NULL,ipm_lower REAL NOT NULL,ipm_upper REAL,lexical_point_ipm REAL,observed_spelling_ipm REAL,state TEXT NOT NULL,evidence TEXT NOT NULL,PRIMARY KEY(lexeme_id,source_id),FOREIGN KEY(language,word,source_id) REFERENCES ipm_spelling(language,word,source_id),CHECK(ipm_lower>=0 AND (ipm_upper IS NULL OR ipm_upper>=ipm_lower)),CHECK(lexical_point_ipm IS NULL OR (ipm_upper IS NOT NULL AND lexical_point_ipm=ipm_lower AND lexical_point_ipm=ipm_upper))) WITHOUT ROWID;
CREATE TABLE ipm_scope(kind TEXT,id TEXT,lexeme_id TEXT NOT NULL REFERENCES ipm_lexeme(id),PRIMARY KEY(kind,id)) WITHOUT ROWID;
CREATE TABLE ipm_replay_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE INDEX ipm_lexeme_source_by_source ON ipm_lexeme_source(source_id,lexeme_id);
CREATE VIEW membership_ipm AS SELECT m.id AS membership_id,m.family,m.sense_id,m.lexeme_id,f.source_id,f.observed_spelling_ipm,f.ipm_lower,f.ipm_upper,f.lexical_point_ipm,f.state,f.evidence FROM membership m JOIN ipm_lexeme_source f ON f.lexeme_id=m.lexeme_id;
CREATE VIEW scope_ipm AS SELECT s.kind,s.id AS scope_id,f.* FROM ipm_scope s JOIN ipm_lexeme_source f ON f.lexeme_id=s.lexeme_id;
CREATE VIEW current_binding_frequency AS SELECT b.membership_id,b.model_id,b.F_lower AS previous_F_lower,b.F_upper AS previous_F_upper,f.F_lower AS replay_F_lower,f.F_upper AS replay_F_upper FROM binding b JOIN membership m ON m.id=b.membership_id JOIN ipm_lexeme f ON f.id=m.lexeme_id;
'''
def materialize(index,replay,receipt,receipt_sha,out):
    check(receipt,receipt_sha); r=json.loads(receipt.read_text())
    require(r['schema']=='stage643-automatic-frequency/1','unsupported replay')
    check(index,r['overlay_sha256']);check(replay,r['database_sha256'])
    require(out.resolve() not in (index.resolve(),replay.resolve()),'input overwrite forbidden')
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ipm-',dir=out.parent) as td:
        dst=Path(td)/'index-with-ipm.sqlite';a=read(index);b=read(replay);c=sqlite3.connect(dst);a.backup(c);c.execute('PRAGMA foreign_keys=ON');c.executescript(SCHEMA)
        stats=collections.Counter();sources={};spelling={};ids={}
        for i,p in b.execute('SELECT id,payload FROM source ORDER BY id'):
            x=json.loads(p);l=x['lock'];require(l['id']==i,'source identity mismatch');sources[i]=l['language'];c.execute('INSERT INTO ipm_source VALUES(?,?,?,?,?,?)',(i,l['language'],l['category'],l['sha256'],int(x['available']),p))
        for l,w,p in b.execute('SELECT language,word,payload FROM spelling ORDER BY language,word'):
            v=json.loads(p)['sources'];require(set(v)=={i for i in sources if sources[i]==l},'spelling sources incomplete')
            for i,z in sorted(v.items()):
                lo,hi=z['IPM'];raw=z['observed_exact_spelling_IPM'];spelling[l,w,i]=z;c.execute('INSERT INTO ipm_spelling VALUES(?,?,?,?,?,?,?,?)',(l,w,i,raw,lo,hi,z['state'],canon(z)));stats['spelling_observations']+=1;stats['observed_spelling_points']+=raw is not None
        for i,l,w,flo,fhi,typed,p in b.execute('SELECT id,language,word,F_lower,F_upper,typed,payload FROM lexeme ORDER BY id'):
            x=json.loads(p);require(x['language']==l and x['word']==w and x['F']==[flo,fhi],'lexeme profile mismatch');require(set(x['IPM'])=={s for s in sources if sources[s]==l},'lexical source missing');ids[i]=(l,w);c.execute('INSERT INTO ipm_lexeme VALUES(?,?,?,?,?,?)',(i,l,w,flo,fhi,p))
            for s,(lo,hi) in sorted(x['IPM'].items()):
                z=spelling[l,w,s];proof=[e for e in x['source_evidence'] if e['source']==s];conflict=bool(x['conflicts']);point=lo if hi==lo and not conflict else None
                state='conflict' if conflict else 'verified_point' if point is not None else 'bounded_interval' if hi is not None else 'unknown_upper'
                # Preserve raw observed total even when the lexical identity is ambiguous.
                c.execute('INSERT INTO ipm_lexeme_source VALUES(?,?,?,?,?,?,?,?,?,?)',(i,s,l,w,lo,hi,point,z['observed_exact_spelling_IPM'],state,canon({'proofs':proof,'conflicts':x['conflicts'],'spelling_state':z['state'],'sense_IPM_certified':False})))
                stats['lexeme_source_rows']+=1;stats['lexical_points']+=point is not None;stats['positive_lexical_points']+=point is not None and point>0;stats['positive_lower']+=lo>0;stats['finite_upper']+=hi is not None;stats['unknown_upper']+=hi is None;stats['lexeme_source_observed_spelling']+=z['observed_exact_spelling_IPM'] is not None
        c.executemany('INSERT INTO ipm_scope VALUES(?,?,?)',b.execute('SELECT kind,id,lexeme FROM scope ORDER BY kind,id'))
        for i,l,w in c.execute('SELECT id,language,word FROM lexical_identity'):
            require(ids.get(i)==(l,w),'index lexical identity not covered: '+i)
        require(stats['lexeme_source_rows']==r['lexeme_source_observation_count'],'source count mismatch');require(len(ids)==r['lexemes'] and len(sources)==r['sources'],'profile count mismatch')
        stats['lexemes']=len(ids);stats['sources']=len(sources);stats['membership_ipm_rows']=c.execute('SELECT count(*) FROM membership_ipm').fetchone()[0];stats['memberships_covered']=c.execute('SELECT count(DISTINCT membership_id) FROM membership_ipm').fetchone()[0];require(stats['memberships_covered']==c.execute('SELECT count(*) FROM membership').fetchone()[0],'membership missing IPM')
        stats['scope_links']=c.execute('SELECT count(*) FROM ipm_scope').fetchone()[0];stats['binding_rows_covered']=c.execute('SELECT count(*) FROM current_binding_frequency').fetchone()[0];require(stats['binding_rows_covered']==r['bound_memberships'],'binding coverage mismatch')
        meta={'schema':'stage643-integrated-ipm/1','input_index_sha256':r['overlay_sha256'],'replay_sha256':r['database_sha256'],'receipt_sha256':receipt_sha,'source_lock_sha256':r['source_lock_sha256'],'counts':dict(stats),'membership_changes':0,'model_binding_changes':0,'production_changed':False}
        c.executemany('INSERT INTO ipm_replay_meta VALUES(?,?)',[(k,canon(v)) for k,v in sorted(meta.items())]);c.commit()
        require(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'integrity failed');require(not c.execute('PRAGMA foreign_key_check').fetchall(),'foreign keys failed')
        # Every original table must retain all original rows, including evidence and historical decisions.
        for (n,) in a.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            q='SELECT * FROM "'+n.replace('"','""')+'" ORDER BY '+','.join(str(k+1) for k in range(len(a.execute('PRAGMA table_info("'+n+'")').fetchall())))
            import itertools
            sentinel=object()
            require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=sentinel)),'original table changed: '+n)
        a.close();b.close();c.close();meta['output_sha256']=digest(dst);(Path(td)/'receipt.json').write_text(json.dumps(meta,ensure_ascii=False,sort_keys=True,indent=2)+'\n');os.rename(td,out)
    return meta
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','replay','receipt','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--receipt-sha',required=True);a=p.parse_args();print(json.dumps(materialize(a.index,a.replay,a.receipt,a.receipt_sha,a.out),indent=2))
