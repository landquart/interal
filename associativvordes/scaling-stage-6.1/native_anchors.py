#!/usr/bin/env python3
"""Stage 6.1: complete source-native EtymDB anchor workload, NOT accepted families."""
import argparse, csv, hashlib, json, sqlite3, time, resource
from collections import defaultdict, deque, Counter
from pathlib import Path
LANGS=("en","de","fr","es","it","ru")
PINS={"etymdb_values.csv":"cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54",
"etymdb_links_index.csv":"eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d",
"etymdb_links_info.csv":"d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10",
"articles.csv":"1ed5e4c0232d2370597a793cd6f763acd50846d132aecc3058349ba460f127e7"}
def rows(p):
    with p.open(encoding="utf-8",newline="") as f:
        yield from csv.reader(f,delimiter="\t",quoting=csv.QUOTE_NONE)
def run(root,out,fraction=1):
    start=time.monotonic()
    for name,pin in PINS.items():
        with (root/name).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=pin: raise ValueError(name)
    out.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(out/"anchors.sqlite")
    db.executescript("""PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS anchor(id TEXT PRIMARY KEY,language TEXT,form TEXT,gloss TEXT,priority TEXT,selected INTEGER);
    CREATE TABLE IF NOT EXISTS candidate(anchor TEXT,native_id TEXT,language TEXT,form TEXT,gloss TEXT,source_line INTEGER,PRIMARY KEY(anchor,native_id)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS evidence(anchor TEXT,line INTEGER,parent TEXT,child TEXT,kind TEXT,raw_parent TEXT,PRIMARY KEY(anchor,line,parent)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS completed(anchor TEXT PRIMARY KEY);
    """)
    lock=json.dumps({"pins":PINS,"fraction":fraction,"algorithm":"native-anchor-v1"},sort_keys=True)
    prior=db.execute("SELECT v FROM meta WHERE k='lock'").fetchone()
    if prior and prior[0]!=lock: raise ValueError("checkpoint input mismatch")
    db.execute("INSERT OR IGNORE INTO meta VALUES('lock',?)",(lock,));db.commit()
    native={}
    for line,row in enumerate(rows(root/"etymdb_values.csv"),1):
        if len(row)<4: raise ValueError(("malformed value",line))
        i,l,d,w,*g=row
        if i in native: raise ValueError(("duplicate native id",i))
        native[i]=(l,w,"\t".join(g),line)
    groups={}
    for row in rows(root/"etymdb_links_index.csv"):
        if not row or row[0] in groups: raise ValueError("invalid parent group")
        groups[row[0]]=row[1:]
    children=defaultdict(list); parents=defaultdict(list); missing=Counter(); kinds=Counter()
    for line,row in enumerate(rows(root/"etymdb_links_info.csv"),1):
        if len(row)!=3: raise ValueError(("malformed relation",line))
        kind,c,p=row;kinds[kind]+=1
        for a in groups.get(p,[p]):
            if a not in native or c not in native:
                missing["unresolved_native_endpoints"]+=1;continue
            children[a].append((c,line,kind,p));parents[c].append(a)
    counts=Counter(x[0] for x in native.values())
    # Reverse reachability; graph cycles do not imply linguistic equivalence.
    relevant=set(i for i,v in native.items() if v[0] in LANGS)
    queue=deque(relevant)
    while queue:
        for a in parents.get(queue.popleft(),()):
            if a not in relevant: relevant.add(a);queue.append(a)
    anchors=sorted((a for a in children if a in relevant),key=lambda a:(hashlib.sha256(("interal-61-native-v1:"+a).encode()).hexdigest(),a))
    n=max(1,(len(anchors)*fraction+99)//100);selected=anchors[:n]
    db.executemany("INSERT OR IGNORE INTO anchor VALUES(?,?,?,?,?,?)",((a,*native[a][:3],hashlib.sha256(("interal-61-native-v1:"+a).encode()).hexdigest(),int(i<n)) for i,a in enumerate(anchors)));db.commit()
    loaded=time.monotonic()-start
    # All descendants along published native edges, without depth/member limits.
    # This is proposal retrieval; never infer derivation or meaning from reachability.
    done={x[0] for x in db.execute("SELECT anchor FROM completed")}
    for a in selected:
        if a in done: continue
        seen={a};q=deque([a]);edges=[]
        while q:
            p=q.popleft()
            for c,line,kind,raw_p in children.get(p,()):
                if c not in relevant: continue
                edges.append((a,line,p,c,kind,raw_p))
                if c not in seen:seen.add(c);q.append(c)
        with db:
            db.executemany("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?,?)",edges)
            db.executemany("INSERT INTO candidate VALUES(?,?,?,?,?,?)",((a,i,*native[i]) for i in sorted(seen) if native[i][0] in LANGS))
            db.execute("INSERT INTO completed VALUES(?)",(a,))
    assert db.execute("SELECT count(*) FROM completed").fetchone()[0]==n
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    # Count Vasmer without interpreting articles or silently mixing sources.
    with (root/"articles.csv").open(encoding="utf-8-sig",newline="") as f:
        vr=csv.DictReader(f);vasmer_count=sum(1 for _ in vr)
    result={"scope":"EtymDB source-native anchor proposal space; not global normative family space","source_pins":PINS,"native_values":len(native),"parent_groups":len(groups),"native_relations":sum(kinds.values()),"relation_types":dict(kinds),"unresolved":dict(missing),"source_control_values":{l:counts[l] for l in LANGS},"vasmer_articles_counted_not_indexed":vasmer_count,"anchor_denominator":len(anchors),"selected_anchors":n,"fraction":n/len(anchors),"seed":"interal-61-native-v1","candidate_rows":db.execute("SELECT count(*) FROM candidate").fetchone()[0],"evidence_rows":db.execute("SELECT count(*) FROM evidence").fetchone()[0],"candidate_languages":dict(db.execute("SELECT language,count(*) FROM candidate GROUP BY language")),"selected_anchor_sha256":hashlib.sha256("\n".join(selected).encode()).hexdigest(),"completed":n,"load_seconds":loaded,"seconds":time.monotonic()-start,"maxrss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"confirmed_memberships":0,"quality_metrics":None,"normative_acceptance":"not_assessed","independent_labels_used":False}
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)");db.close()
    result["database_bytes"]=(out/"anchors.sqlite").stat().st_size
    (out/"report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("sources",type=Path);p.add_argument("output",type=Path);p.add_argument("--percent",type=int,choices=(1,5,25,100),default=1);a=p.parse_args();run(a.sources,a.output,a.percent)
