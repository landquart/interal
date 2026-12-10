#!/usr/bin/env python3
"""Export the exact D180 unresolved source scopes, with identity and evidence."""
import collections,gzip,json,sys,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,logical_hash,RANKS
PIN="789352855aa64f4173826f9040cc51bb00163d9b76711843bdc2308337c8a6de"
TABLES={"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model","stage643_current_recorded_pool",*RANKS,"stage643_ipm_hermit_ru_stems_d180"}
def run(base,parent,out):
    p=json.loads(parent.read_text())
    need(p["output_sha256"]==sha(base) and p["logical_delta_sha256"]==PIN,"parent receipt")
    out.mkdir(parents=True,exist_ok=False)
    db=sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    need(logical_hash(db,TABLES)==PIN,"D180 logical identity")
    need(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)] and not db.execute("PRAGMA foreign_key_check").fetchall(),"database integrity")
    bylang=collections.Counter(); bysource=collections.Counter()
    ids=set()
    with (out/"residual.jsonl.gz").open("wb") as stream,gzip.GzipFile(fileobj=stream,mode="wb",filename="",mtime=0) as f:
        for i,s,l,w,lo,hi,pt,st,ev,ob in db.execute("""SELECT a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state,a.evidence,b.payload
          FROM ipm_lexeme_source a LEFT JOIN stage643_ipm_rescan b USING(lexeme_id,source_id) WHERE a.ipm_upper IS NULL ORDER BY a.lexeme_id,a.source_id"""):
            ids.add(i);bylang[l]+=1;bysource[s]+=1
            r=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],evidence=json.loads(ev),observation=json.loads(ob) if ob else None)
            f.write((J(r)+"\n").encode())
    with (out/"identity.jsonl.gz").open("wb") as stream,gzip.GzipFile(fileobj=stream,mode="wb",filename="",mtime=0) as f:
        for i in sorted(ids):
            lex=db.execute("SELECT id,language,word,payload FROM ipm_lexeme WHERE id=?",(i,)).fetchall()
            need(len(lex)==1,"one frequency profile")
            members=[dict(id=s,sense_id=se,payload=json.loads(m),model=mo) for s,se,m,mo in db.execute("SELECT m.id,m.sense_id,m.payload,b.model_id FROM membership m LEFT JOIN binding b ON m.id=b.membership_id WHERE m.lexeme_id=? ORDER BY m.id",(i,))]
            profiles=[dict(source=s,lower=lo,upper=hi,point=pt,state=st) for s,lo,hi,pt,st in db.execute("SELECT source_id,ipm_lower,ipm_upper,lexical_point_ipm,state FROM ipm_lexeme_source WHERE lexeme_id=? ORDER BY source_id",(i,))]
            scopes=[list(x) for x in db.execute("SELECT id,kind FROM ipm_scope WHERE lexeme_id=? ORDER BY id",(i,))]
            f.write((J(dict(id=i,language=lex[0][1],word=lex[0][2],profile=json.loads(lex[0][3]),members=members,scopes=scopes,sources=profiles))+"\n").encode())
    need(sum(bylang.values())==3122,"residual census")
    receipt=dict(base_sha256=sha(base),logical_sha256=PIN,unknown_upper=sum(bylang.values()),lexemes_with_unknown=len(ids),by_language=dict(bylang),by_source=dict(bysource),residual_sha256=sha(out/"residual.jsonl.gz"),identities_sha256=sha(out/"identity.jsonl.gz"))
    (out/"checkpoint.json").write_text(J(receipt)+"\n")
    print(J(receipt),flush=True)
if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
