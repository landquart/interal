#!/usr/bin/env python3
"""Source-native graph query expansion. No membership or correspondence proof by traversal."""
import argparse,csv,hashlib,json,sqlite3,time,resource,unicodedata
from collections import defaultdict,deque,Counter
from pathlib import Path
from functools import lru_cache
from native_anchors import PINS,LANGS,rows
# Only modern lowercase Russian subset of the original EtymDB rawtranslitterate:
# clefourrier/EtymDB@878e5a55627048c6ed414a7b23739fe2385bd723/extraction_scripts/Translitterate.pm
# Git blob 502b2eade50199d63925231035227d57b8170125.
RU=dict(zip('абвгдежзийклмнопрстуфхцчшыэ','abvgdežzijklmnoprstufxcčšyè'))
RU.update({'ё':'jo','щ':'šč','ю':'ju','я':'ja','ь':'ĭ','ъ':'ŭ'})
assert len(RU)==33
def project(w):
    w=unicodedata.normalize("NFC",w)
    if not w or not all(c in RU or c in '- ' for c in w):return None
    return ''.join(RU.get(c,c) for c in w)
def norm(w):return unicodedata.normalize("NFC",w).lower()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(root,anchor_db,queries_path,out):
    start=time.monotonic();out.mkdir(parents=True,exist_ok=True)
    for name,pin in PINS.items():
        if digest(root/name)!=pin:raise ValueError(name)
    if digest(anchor_db)!="f1b58c4d74561eadf8128a7f86b9a4dbf09ff110ab334724c16bb633e0b0b104":raise ValueError("anchor DB hash")
    queries=json.loads(queries_path.read_text())['forms'];assert len(queries)==len(set(queries))==75
    prefixes={q[:i] for q in queries for i in range(1,len(q)+1)};qset=set(queries)
    @lru_cache(maxsize=300000)
    def hits(w):
        s=norm(w);found=set()
        for i in range(len(s)):
            for j in range(i+1,len(s)+1):
                p=s[i:j]
                if p not in prefixes:break
                if p in qset:found.add(p)
        return tuple(sorted(found))
    native={};seeds=defaultdict(list)
    for ln,row in enumerate(rows(root/"etymdb_values.csv"),1):
        if len(row)<4:raise ValueError(ln)
        i,l,d,w,*gl=row
        if i in native:raise ValueError(i)
        native[i]=(l,w,"\t".join(gl),ln)
        for q in hits(w):seeds[q].append(i)
    groups={row[0]:row[1:] for row in rows(root/"etymdb_links_index.csv")}
    children=defaultdict(list);parents=defaultdict(list)
    for ln,row in enumerate(rows(root/"etymdb_links_info.csv"),1):
        kind,c,p=row
        for a in groups.get(p,[p]):
            assert c in native and a in native
            children[a].append((c,ln,kind,p));parents[c].append(a)
    relevant={i for i,v in native.items() if v[0] in LANGS};queue=deque(relevant)
    while queue:
        for a in parents.get(queue.popleft(),()):
            if a not in relevant:relevant.add(a);queue.append(a)
    target=out/'graph.sqlite';assert not target.exists()
    d=sqlite3.connect(target)
    d.executescript('''CREATE TABLE seed(query TEXT,native_id TEXT,PRIMARY KEY(query,native_id)) WITHOUT ROWID;
    CREATE TABLE candidate(query TEXT,native_id TEXT,language TEXT,form TEXT,gloss TEXT,source_line INTEGER,PRIMARY KEY(query,native_id)) WITHOUT ROWID;
    CREATE TABLE evidence(query TEXT,line INTEGER,parent TEXT,child TEXT,kind TEXT,raw_parent TEXT,PRIMARY KEY(query,line,parent)) WITHOUT ROWID;
    CREATE TABLE vasmer_article(number INTEGER PRIMARY KEY,line_end INTEGER,word TEXT,payload TEXT);
    CREATE TABLE vasmer_link(anchor TEXT,native_id TEXT,article INTEGER,channel TEXT,PRIMARY KEY(anchor,native_id,article,channel)) WITHOUT ROWID;
    CREATE TABLE query_completed(query TEXT PRIMARY KEY);''')
    for q in sorted(queries):
        ids=sorted(i for i in seeds[q] if i in relevant);seen=set(ids);todo=deque(ids);edges=[]
        while todo:
            p=todo.popleft()
            for c,ln,kind,raw_p in children.get(p,()):
                if c not in relevant:continue
                edges.append((q,ln,p,c,kind,raw_p))
                if c not in seen:seen.add(c);todo.append(c)
        with d:
            d.executemany("INSERT INTO seed VALUES(?,?)",((q,i) for i in ids))
            d.executemany("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?,?)",edges)
            d.executemany("INSERT INTO candidate VALUES(?,?,?,?,?,?)",((q,i,*native[i]) for i in sorted(seen) if native[i][0] in LANGS))
            d.execute("INSERT INTO query_completed VALUES(?)",(q,))
    # Source-specific Vasmer article retrieval on the selected native EtymDB candidates.
    base=sqlite3.connect(f"file:{anchor_db}?mode=ro",uri=True)
    lookup=defaultdict(list)
    for a,i,w in base.execute("SELECT anchor,native_id,form FROM candidate WHERE language='ru'"):lookup[unicodedata.normalize('NFC',w)].append((a,i))
    count=0
    with (root/'articles.csv').open(encoding='utf-8',newline='') as f:
        reader=csv.DictReader(f,delimiter='\t')
        assert {'word','forms','general','origin','trubachev','editorial','pages'}<=set(reader.fieldnames)
        for number,r in enumerate(reader,2):
            assert None not in r and all(v is not None for v in r.values());count+=1
            w=unicodedata.normalize('NFC',r['word']);links=[(a,i,number,'exact') for a,i in lookup.get(w,())]
            p=project(w)
            if p is not None:links.extend((a,i,number,'etymdb_source_transliteration') for a,i in lookup.get(p,()))
            if links:
                d.execute("INSERT INTO vasmer_article VALUES(?,?,?,?)",(number,reader.line_num,w,json.dumps(r,ensure_ascii=False,sort_keys=True)))
                d.executemany("INSERT OR IGNORE INTO vasmer_link VALUES(?,?,?,?)",links)
    d.commit();assert count==18279;assert d.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    report={'scope':'EtymDB full source query carrier and published-edge expansion; Vasmer source-native proposal lookup; no semantic adjudication','queries':len(queries),'native_values':len(native),'selected_seeds':d.execute('SELECT count(*) FROM seed').fetchone()[0],'candidate_rows':d.execute('SELECT count(*) FROM candidate').fetchone()[0],'by_language':dict(d.execute('SELECT language,count(*) FROM candidate GROUP BY language')),'evidence_rows':d.execute('SELECT count(*) FROM evidence').fetchone()[0],'vasmer_records_scanned':count,'vasmer_articles_retained':d.execute('SELECT count(*) FROM vasmer_article').fetchone()[0],'vasmer_links':d.execute('SELECT count(*) FROM vasmer_link').fetchone()[0],'vasmer_native_candidates_with_proposal':d.execute('SELECT count(*) FROM (SELECT DISTINCT anchor,native_id FROM vasmer_link)').fetchone()[0],'new_membership_claims':0,'seconds':time.monotonic()-start,'maxrss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'source_pins':PINS}
    d.close();report['database_sha256']=digest(target);report['database_bytes']=target.stat().st_size;(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sources',type=Path);p.add_argument('anchors',type=Path);p.add_argument('queries',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.sources,a.anchors,a.queries,a.out)
