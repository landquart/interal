#!/usr/bin/env python3
"""Complete source-carrier inventory. Retrieval only, not membership.
Raw records remain in locked archives. Exact locators and hashes are retained.
Reference/test rows do not control which articles are indexed.
"""
import gzip, hashlib, json, os, resource, sqlite3, time, unicodedata
from pathlib import Path
R=Path(__file__).resolve().parent; O=R/'result'
LANGS={'en','de','fr','es','it','ru'}
PINS={'ru':('ru/ru-original.gz','98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da',2737018),'de':('de/german-original.gz','3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',1344153)}
ETYM='cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(b,m):
    if not b:raise ValueError(m)
def norm(x):return unicodedata.normalize('NFC',x)
def classify(a,s):
    tags=set(a.get('tags',[]))|set(s.get('tags',[]))
    if a.get('form_of') or s.get('form_of') or 'form-of' in tags:return 'inflection_recorded'
    if a.get('alt_of') or s.get('alt_of') or 'alt-of' in tags:return 'alternative_recorded'
    if 'no-gloss' in tags or not any(isinstance(g,str) and g.strip() for g in s.get('glosses',[])):return 'gloss_missing'
    return 'unmarked_reading'
def save(p,x):
    tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n');os.replace(tmp,p)
def main():
    t=time.monotonic();target=O/'full-carriers.sqlite';tmp=target.with_suffix('.partial');report=O/'full-carriers-receipt.json'
    if target.exists():
        r=json.loads(report.read_text());check(sha(target)==r['sha256'],'completed file differs');print(canon(r));return
    for ed,(p,h,_) in PINS.items():check(sha(R/p)==h,'dictionary pin '+ed)
    check(sha(R/'sources/etymdb_values.csv')==ETYM,'etymdb pin')
    lock=canon({'dictionary':PINS,'etymdb':ETYM,'code':sha(Path(__file__))})
    d=sqlite3.connect(tmp);d.execute('pragma cache_size=-32768');d.execute('pragma temp_store=FILE');d.execute('pragma synchronous=FULL');d.execute('pragma foreign_keys=ON')
    d.executescript('''create table if not exists meta(k text primary key,v text);
    create table if not exists article(edition text,line integer,language text,word text,search_fold text,pos text,offset integer,length integer,raw_sha256 blob,sense_count integer,primary key(edition,line)) without rowid;
    create table if not exists reading(edition text,line integer,slot integer,status text,primary key(edition,line,slot),foreign key(edition,line) references article(edition,line)) without rowid;
    create table if not exists etymdb(id text primary key,language text,word text,search_fold text,line integer,offset integer,length integer) without rowid;
    create table if not exists checkpoint(source text primary key,line integer,offset integer,done integer) without rowid;''')
    prev=d.execute("select v from meta where k='lock'").fetchone();check(prev is None or prev==(lock,),'resume lock')
    with d:d.execute("insert or ignore into meta values ('lock',?)",(lock,))
    for ed,(p,h,nexpected) in sorted(PINS.items()):
        start=time.monotonic();n,offset,done=d.execute('select line,offset,done from checkpoint where source=?',(ed,)).fetchone() or (0,0,0)
        if done:continue
        with gzip.open(R/p,'rb') as f:
            f.seek(offset)
            for raw in f:
                n+=1;pos=offset;offset+=len(raw);a=json.loads(raw);lang=a.get('lang_code');word=a.get('word')
                if lang in LANGS and isinstance(word,str) and word:
                    w=norm(word);ss=a.get('senses',[]);d.execute('insert into article values (?,?,?,?,?,?,?,?,?,?)',(ed,n,lang,w,w.lower(),a.get('pos'),pos,len(raw),hashlib.sha256(raw).digest(),len(ss)))
                    d.executemany('insert into reading values (?,?,?,?)',((ed,n,s,classify(a,x)) for s,x in enumerate(ss)))
                if n%50000==0:
                    d.execute('insert or replace into checkpoint values (?,?,?,0)',(ed,n,offset));d.commit()
                if n%500000==0:print(ed,n,round(time.monotonic()-start,2),flush=True)
        check(n==nexpected,'dictionary row count')
        with d:d.execute('insert or replace into checkpoint values (?,?,?,1)',(ed,n,offset))
    n,offset,done=d.execute("select line,offset,done from checkpoint where source='etymdb'").fetchone() or (0,0,0)
    if not done:
        with (R/'sources/etymdb_values.csv').open('rb') as f:
            f.seek(offset)
            for raw in f:
                n+=1;pos=offset;offset+=len(raw);x=raw.rstrip(b'\r\n').decode('utf-8').split('\t');check(len(x)>=4,'native row')
                if x[1] in LANGS:
                    w=norm(x[3]);d.execute('insert into etymdb values (?,?,?,?,?,?,?)',(x[0],x[1],w,w.lower(),n,pos,len(raw)))
                if n%50000==0:
                    d.execute("insert or replace into checkpoint values ('etymdb',?,?,0)",(n,offset));d.commit()
        check(n==1885106,'etymdb row count')
        with d:d.execute("insert or replace into checkpoint values ('etymdb',?,?,1)",(n,offset))
    d.executescript('''create index if not exists article_exact on article(language,word);create index if not exists article_fold on article(language,search_fold);create index if not exists etymdb_exact on etymdb(language,word);create index if not exists etymdb_fold on etymdb(language,search_fold);''')
    d.execute('attach database ? as prior',((O/'experimental-index.sqlite').resolve().as_uri()+'?mode=ro',))
    check(not d.execute("select edition,line,language,word,pos,raw_sha256 from prior.source_article where language in ('en','de','fr','es','it','ru') except select edition,line,language,word,pos,lower(hex(raw_sha256)) from article").fetchone(),'prior article lost')
    check(not d.execute("select edition,line,slot,reading_status from prior.source_reading join prior.source_article using(edition,line) where language in ('en','de','fr','es','it','ru') except select edition,line,slot,status from reading").fetchone(),'prior reading lost')
    check(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'integrity')
    stats={'schema':'stage64-full-source-carrier-index/1','policy':'retrieval only; no automatic identity alignment or membership','sources':{ed:{'sha256':h,'rows':n} for ed,(_,h,n) in PINS.items()},'etymdb_sha256':ETYM,'source_checkpoints':[list(x) for x in d.execute('select * from checkpoint order by source')], 'dictionary_articles':d.execute('select count(*) from article').fetchone()[0],'dictionary_readings':d.execute('select count(*) from reading').fetchone()[0],'dictionary_by_edition_language':[list(x) for x in d.execute('select edition,language,count(*),sum(sense_count) from article group by edition,language')],'reading_status':dict(d.execute('select status,count(*) from reading group by status')),'etymdb_control_rows':d.execute('select count(*) from etymdb').fetchone()[0],'etymdb_by_language':dict(d.execute('select language,count(*) from etymdb group by language')),'prior_article_and_reading_subset':True,'elapsed_seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    d.close();os.replace(tmp,target);stats['sha256']=sha(target);stats['bytes']=target.stat().st_size;save(report,stats);print(canon(stats),flush=True)
if __name__=='__main__':main()
