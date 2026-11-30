"""Build the complete locked MorphyNet/UDer lemma and relation inventory.
Every accepted raw row has a locator; inflections never become new lexemes.
The source claims are NOT reviewed semantic/derivational paths.
"""
import collections, json, sqlite3, sys, os
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"associativvordes/importers"))
from morphology_import import LANGUAGES, VERSION, binary_stream, checked_path, dumps, digest, parse, validate_lock, nfc
NAMES=["uder",*("morphynet-"+l for l in ("deu","eng","fra","ita","rus","spa"))]
LOCKS=ROOT/"data/morphology-evidence/sources/locks"
MANIFESTS=ROOT/"audit/associative-external-preparation/import-validation"
def build(raw_root,output):
    raw_root,output=Path(raw_root).resolve(),Path(output).resolve()
    if output.is_relative_to(ROOT): raise ValueError("output must be outside repository")
    tmp=Path(str(output)+".partial")
    if output.exists() or tmp.exists(): raise ValueError("immutable output already exists")
    db=sqlite3.connect(tmp)
    db.executescript("""PRAGMA journal_mode=OFF;PRAGMA synchronous=OFF;PRAGMA temp_store=FILE;PRAGMA cache_size=-65536;
    CREATE TABLE words(id INTEGER PRIMARY KEY,language TEXT,lemma TEXT,search_key TEXT);
    CREATE UNIQUE INDEX word_lookup ON words(language,lemma);
    CREATE TABLE occurrences(artifact TEXT,physical INTEGER,raw_sha TEXT,word_id INTEGER,role INTEGER,source_lexeme_id TEXT,native_key TEXT,pos TEXT,PRIMARY KEY(artifact,physical,role)) WITHOUT ROWID;
    CREATE TABLE relations(artifact TEXT,physical INTEGER,slot TEXT,source_native TEXT,target_native TEXT,source_word INTEGER,target_word INTEGER,type TEXT,direction TEXT,parameters TEXT);
    CREATE TABLE native(artifact TEXT,native_id TEXT,word_id INTEGER,physical INTEGER,PRIMARY KEY(artifact,native_id)) WITHOUT ROWID;
    CREATE TABLE inflections(artifact TEXT,physical INTEGER,word_id INTEGER,form TEXT,features TEXT,PRIMARY KEY(artifact,physical)) WITHOUT ROWID;
    CREATE TABLE rejected(artifact TEXT,physical INTEGER,raw_sha TEXT,reason TEXT,PRIMARY KEY(artifact,physical)) WITHOUT ROWID;
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);""")
    inventory=[]; words={}
    def word(l,w):
        k=(l,nfc(w))
        if k not in words:
            words[k]=len(words)+1; db.execute("INSERT INTO words VALUES(?,?,?,?)",(words[k],*k,k[1].lower()))
        return words[k]
    try:
        for name in NAMES:
            lock=json.loads((LOCKS/(name+".json")).read_text())
            validate_lock(lock,raw_root)
            previous={v["artifact"]:v for v in json.loads((MANIFESTS/(name+"-manifest.json")).read_text())["reports"]}
            for raw in lock["artifacts"]:
                a=dict(raw,language=LANGUAGES[raw["language"]]); aid=a["id"];lang=a["language"]
                counts=dict(read=0,accepted=0,rejected=0,claims=0,inflections=0); native_ids=set()
                with binary_stream(checked_path(raw_root,a["path"]),a) as f:
                    for line,b in enumerate(f,1):
                        if not b.strip() or (a["format"]=="derinet2" and b.lstrip().startswith(b"#")):continue
                        counts["read"]+=1;h=sha256(b).hexdigest()
                        try:
                            t=b.decode("utf-8","strict")
                            if a["format"]=="derinet2" and not t.endswith("\n"):raise ValueError("truncated DeriNet row")
                            fields,norm=parse(a,t.rstrip("\n").removesuffix("\r").split("\t"),h)
                            if a["format"]=="derinet2":
                                native=fields["id"]
                                if native in native_ids:raise ValueError("repeated native ID")
                                native_ids.add(native)
                        except (ValueError,KeyError,TypeError) as e:
                            counts["rejected"]+=1;db.execute("INSERT INTO rejected VALUES(?,?,?,?)",(aid,line,h,str(e)));continue
                        counts["accepted"]+=1;claims=norm["claims"];inf=norm.get("inflection");counts["claims"]+=len(claims);counts["inflections"]+=int(inf is not None)
                        lex=norm["lexemes"]; ids=[]
                        for i,x in enumerate(lex):
                            wid=word(lang,x["lemma"]);ids.append(wid)
                            db.execute("INSERT INTO occurrences VALUES(?,?,?,?,?,?,?,?)",(aid,line,h,wid,i,x["id"],dumps(x["native_key"]),x["native_pos"]))
                            if a["format"]=="derinet2":db.execute("INSERT INTO native VALUES(?,?,?,?)",(aid,fields["id"],wid,line))
                        if inf:
                            db.execute("INSERT INTO inflections VALUES(?,?,?,?,?)",(aid,line,ids[0],inf["form"],inf["features"]))
                        for i,c in enumerate(claims):
                            params=dumps(c.get("parameters",{}))
                            if a["format"]=="derinet2":
                                for source in c.get("sources",[]):
                                    db.execute("INSERT INTO relations VALUES(?,?,?,?,?,?,?,?,?,?)",(aid,line,str(i),source,c["target"],None,ids[0],c["type"],c["direction"],params))
                                if not c.get("sources"):
                                    db.execute("INSERT INTO relations VALUES(?,?,?,?,?,?,?,?,?,?)",(aid,line,str(i),None,c["target"],None,ids[0],c["type"],c["direction"],params))
                            else:
                                assert len(ids)==2
                                db.execute("INSERT INTO relations VALUES(?,?,?,?,?,?,?,?,?,?)",(aid,line,str(i),None,None,ids[0],ids[1],c["type"],c["direction"],params))
                assert counts=={k:previous[aid][k] for k in counts},(aid,counts,previous[aid])
                item={"id":aid,"source":a["source"],"resource":a["resource"],"revision":a["revision"],"language":lang,"sha256":a["sha256"],"license":a["license"],"status":"verified","counts":counts}
                inventory.append(item);db.commit();print(dumps(item),flush=True)
        db.executescript("""UPDATE relations SET source_word=(SELECT word_id FROM native WHERE artifact=relations.artifact AND native_id=relations.source_native) WHERE source_native IS NOT NULL;
        CREATE INDEX word_search ON words(language,search_key);CREATE INDEX occurrences_word ON occurrences(word_id);
        CREATE INDEX relation_source ON relations(source_word);CREATE INDEX relation_target ON relations(target_word);
        CREATE INDEX relation_native ON relations(artifact,source_native);
        """)
        receipt={"schema":"interal-stage45-morphology-db/1","inventory":inventory,"words":len(words),
                 "occurrences":db.execute("SELECT count(*) FROM occurrences").fetchone()[0],
                 "relationRows":db.execute("SELECT count(*) FROM relations").fetchone()[0],
                 "unresolvedSourceEndpoints":db.execute("SELECT count(*) FROM relations WHERE source_word IS NULL").fetchone()[0],
                 "inflectionRows":db.execute("SELECT count(*) FROM inflections").fetchone()[0],
                 "byLanguage":[dict(language=l,words=n) for l,n in db.execute("SELECT language,count(*) FROM words GROUP BY language ORDER BY language")],
                 "productionChanged":False,"independentTestUsed":False}
        receipt["fingerprint"]=digest(receipt)
        db.execute("INSERT INTO metadata VALUES('receipt',?)",(dumps(receipt),));db.commit()
        assert db.execute("PRAGMA quick_check").fetchone()[0]=="ok"
        db.close();tmp.rename(output)
        print("stage45 morphology inventory "+dumps(receipt),flush=True)
    except BaseException:
        db.close();tmp.unlink(missing_ok=True);raise
if __name__=="__main__":build(*sys.argv[1:])
