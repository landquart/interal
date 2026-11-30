#!/usr/bin/env python3
"""Lossless reference projection of locked V5 records. No linguistic identity inference."""
import argparse, gzip, hashlib, json, os, sqlite3, subprocess, tempfile
from collections import Counter
from pathlib import Path
PREFIX="associativvordes/family-index-v5/"
LANGS=("de","en","es","fr","it","ru")
SOURCE="e924caed1e6944ef286ecb15d41b916214033267"
def canon(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args])
def locked_inventory(repo):
    entries={}
    for line in git(repo,"ls-tree","-r","-z",SOURCE,"--",PREFIX).split(b"\0"):
        if not line: continue
        meta,path=line.split(b"\t",1)
        mode,kind,sha=meta.decode().split()
        if kind!="blob": raise ValueError("unexpected tree entry")
        entries[path.decode()[len(PREFIX):]]=sha
    expected={f"{kind}/{n:02x}.json.gz" for kind in ("families","aliases",*("members/"+l for l in LANGS)) for n in range(256)}
    if {p for p in entries if p.endswith(".json.gz")}!=expected: raise ValueError("incomplete shard inventory")
    return entries
def load(repo,name,entries):
    raw=(repo/PREFIX/name).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=entries[name]: raise ValueError("source blob mismatch "+name)
    return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)
def key(x,label):
    if not isinstance(x,str) or not x: raise ValueError("invalid "+label)
    return x
def update(h,row):
    h.update(canon(row)+b"\n")
def project(repo,output):
    repo=repo.resolve();output=output.resolve()
    if output.is_relative_to(repo) or output.exists(): raise ValueError("immutable output outside checkout required")
    entries=locked_inventory(repo)
    output.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".v5-identity-",suffix=".sqlite",dir=output.parent);os.close(fd)
    db=sqlite3.connect(tmp)
    hashes={k:hashlib.sha256() for k in ("families","aliases","memberships")}
    counts=Counter();lang_counts=Counter();findings=Counter()
    try:
        db.executescript("""
        PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=FILE; PRAGMA cache_size=-65536;
        CREATE TABLE source_files(path TEXT PRIMARY KEY,git_blob TEXT NOT NULL);
        CREATE TABLE families(seq INTEGER PRIMARY KEY, family_id TEXT NOT NULL, shard TEXT NOT NULL, raw_key TEXT NOT NULL);
        CREATE TABLE aliases(seq INTEGER PRIMARY KEY, alias TEXT NOT NULL, shard TEXT NOT NULL, slot INTEGER NOT NULL, target TEXT);
        CREATE TABLE memberships(seq INTEGER PRIMARY KEY,language TEXT NOT NULL,lemma_id TEXT,word TEXT,normalized TEXT,family_id TEXT NOT NULL,shard TEXT NOT NULL,slot INTEGER NOT NULL);
        CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        """)
        db.executemany("INSERT INTO source_files VALUES(?,?)",sorted(entries.items()))
        # Non-shard files are pinned too; all original policy/provenance remains in immutable Git.
        for name in sorted(p for p in entries if not p.endswith(".json.gz")): load(repo,name,entries)
        for i in range(256):
            shard=f"families/{i:02x}.json.gz"
            values=load(repo,shard,entries);batch=[]
            for fid,raw in values.items():
                key(fid,"family ID")
                if not isinstance(raw,dict): raise ValueError("bad family record")
                counts["families"]+=1
                row=(counts["families"],fid,shard,fid);batch.append(row);update(hashes["families"],row)
            db.executemany("INSERT INTO families VALUES(?,?,?,?)",batch);db.commit()
        db.execute("CREATE UNIQUE INDEX family_id ON families(family_id)")
        for i in range(256):
            shard=f"aliases/{i:02x}.json.gz";values=load(repo,shard,entries);batch=[]
            for alias,targets in values.items():
                key(alias,"alias");counts["aliasKeys"]+=1
                if not isinstance(targets,list): raise ValueError("bad alias record")
                # Empty target lists, if any, get a null sentinel so the original key is recoverable.
                for slot,target in enumerate(targets or [None]):
                    if target is not None: key(target,"alias target");counts["aliasTargets"]+=1
                    else: findings["emptyAliasKeys"]+=1
                    counts["aliasRows"]+=1
                    row=(counts["aliasRows"],alias,shard,slot,target);batch.append(row);update(hashes["aliases"],row)
            db.executemany("INSERT INTO aliases VALUES(?,?,?,?,?)",batch);db.commit()
        for lang in LANGS:
            for i in range(256):
                shard=f"members/{lang}/{i:02x}.json.gz";values=load(repo,shard,entries);batch=[]
                for fid,rows in values.items():
                    key(fid,"member family ID")
                    if not isinstance(rows,list): raise ValueError("bad member group")
                    if not rows: findings["emptyMembershipGroups"]+=1
                    seen=set()
                    for slot,r in enumerate(rows):
                        lid=r.get("lemma_id");word=r.get("word");norm=r.get("normalized")
                        if lid is None: findings["missingLemmaId"]+=1
                        else: key(lid,"lemma ID")
                        if lid in seen: findings["duplicateLemmaInsideFamily"]+=1
                        seen.add(lid)
                        counts["memberships"]+=1;lang_counts[lang]+=1
                        row=(counts["memberships"],lang,lid,word,norm,fid,shard,slot);batch.append(row);update(hashes["memberships"],row)
                        if len(batch)>=20000:
                            db.executemany("INSERT INTO memberships VALUES(?,?,?,?,?,?,?,?)",batch);batch.clear()
                if batch: db.executemany("INSERT INTO memberships VALUES(?,?,?,?,?,?,?,?)",batch)
                db.commit()
            print("PROJECTED",lang,lang_counts[lang],flush=True)
        db.executescript("CREATE INDEX member_lemma ON memberships(language,lemma_id);CREATE INDEX member_family ON memberships(family_id);CREATE INDEX alias_target ON aliases(target);")
        findings["orphanMembershipRows"]=db.execute("SELECT count(*) FROM memberships m LEFT JOIN families f ON f.family_id=m.family_id WHERE f.family_id IS NULL").fetchone()[0]
        findings["orphanAliasTargets"]=db.execute("SELECT count(*) FROM aliases a LEFT JOIN families f ON f.family_id=a.target WHERE a.target IS NOT NULL AND f.family_id IS NULL").fetchone()[0]
        bylang={}
        for lang in LANGS:
            bylang[lang]={"membershipRows":lang_counts[lang],
                "distinctLegacyLemmaIds":db.execute("SELECT count(DISTINCT lemma_id) FROM memberships WHERE language=?",(lang,)).fetchone()[0],
                "idsWithDifferentStoredSpellings":db.execute("SELECT count(*) FROM (SELECT lemma_id FROM memberships WHERE language=? AND lemma_id IS NOT NULL GROUP BY lemma_id HAVING min(word)<>max(word))",(lang,)).fetchone()[0]}
        # A second pass over projected references verifies exact ordering, counts and literal IDs.
        receipts={}
        for table,count in (("families",counts["families"]),("aliases",counts["aliasRows"]),("memberships",counts["memberships"])):
            h=hashlib.sha256();n=0
            for row in db.execute("SELECT * FROM "+table+" ORDER BY seq"):
                n+=1;update(h,row)
            if n!=count or h.hexdigest()!=hashes[table].hexdigest(): raise ValueError("projection mismatch "+table)
            receipts[table]={"input":hashes[table].hexdigest(),"output":h.hexdigest(),"rows":n}
        if db.execute("PRAGMA quick_check").fetchone()[0]!="ok": raise ValueError("integrity check failed")
        report={"schema":"stage42-v5-reference-projection/1","sourceCommit":SOURCE,"sourceFiles":len(entries),"sourceInventorySHA256":hashlib.sha256(canon(entries)).hexdigest(),"counts":dict(counts),"byLanguage":bylang,"findings":dict(findings),"referenceDigests":receipts,"sourceIDsChanged":0,"confirmedNewAlignments":0,"productionChanged":False,"independentTest":False,"scope":"all materialized V5 reference rows; full original content accessible at immutable source shard and slot; no new lexical identity or membership"}
        db.execute("INSERT INTO metadata VALUES('receipt',?)",(canon(report).decode(),));db.commit();db.close()
        os.replace(tmp,output);return report
    except BaseException:
        db.close();Path(tmp).unlink(missing_ok=True);raise
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    print(json.dumps(project(a.repo,a.output),ensure_ascii=False,indent=2,sort_keys=True))
