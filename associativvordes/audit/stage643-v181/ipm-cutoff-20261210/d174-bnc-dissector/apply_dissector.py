"""Apply one proven native spelling upper and replay the recorded SEC roster."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from apply_bounds import J,need,recalc,sha,RANKS,logical_hash,documented

LEX="et11:lexeme:10401"
MEM="et11:membership:10401"
WIN="et11:lexeme:10393"
MODEL="stage643:model:sec:en:prefix:apart:dis"
CHILD="stage643:model:sec:en:latin-pivot:dissectio"
SOURCE="en/bnc-clean2.lemmatized_spacy_ipm6.json"
SOURCE_HASH="2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f"
PROOF="1d72648ae397b01ce6f7107c1b6050d1100440669a73e866326c592ae1d76958"
PARENT_LOG="ad1089d1d0e93b56881d01b86a4ed04f6eb57c7f336f6ca1197c5dd5d1056b99"
AUTH_SHA="4bda56033ca88267447970daf9ef5b08119b691770ebad9b83d15722e3b133ba"
COMPOUND_SHA="cdb34eb8073370b62d5f9de5029896fd141675d8107527a2c65040884689c611"
CAP_HASHES=("ec3a5378df017c9d93d95adcdcb2ebaf1daa9273f660ad04978090e055aa0a2c","7f146e57517a3644f1e564b5036a3b198454e2a3269c13ccff2ce5d1cd35a850")
EXTERNAL=['external', 'microdissection\tnoun', 33.6725868540105, 33.6725868540105]
LEDGER="stage643_ipm_bnc_single_native_upper"
REV="v181-bnc-single-native-surface-envelope"

def one(c,sql,args=()):
    r=c.execute(sql,args).fetchall()
    need(len(r)==1,f"not one exact row: {sql} {args}")
    return r[0]

def guarded(c,sql,args,pin=None):
    v,=one(c,sql,args)
    need(not pin or sha256(v.encode()).hexdigest()==pin,"proof row SHA changed")
    return json.loads(v)

def run(base,parent,proof,out,receipt):
    need(not out.exists() and sha(proof)==PROOF,"output or native proof pin")
    p=json.loads(proof.read_text())
    par=json.loads(parent.read_text())
    base_sha=sha(base)
    need(par["output_sha256"]==base_sha and par["logical_delta_sha256"]==PARENT_LOG,"D166 parent lock")
    need(p["lexeme"]==LEX and p["membership"]==MEM and p["sense"]=="et11:sense:10401" and
         p["approved_sha256"]==SOURCE_HASH and p["conservative_upper_count"]==388 and
         p["outward_upper_ipm"]=="4.050269" and not p["source_point_or_sense_frequency_established"],"native upper proof scope")
    work=out.resolve().parent
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        target=Path(tmp)/"index.sqlite"
        shutil.copyfile(base,target)
        c=sqlite3.connect(target.resolve().as_uri(),uri=True)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("ATTACH DATABASE ? AS orig",(base.resolve().as_uri()+"?mode=ro&immutable=1",))
        need(one(c,"SELECT sha256 FROM ipm_source WHERE id=?",(SOURCE,))==(SOURCE_HASH,),"locked source")
        bind=one(c,"SELECT m.lexeme_id,m.sense_id,m.language,m.payload,b.model_id FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.id=?",(MEM,))
        need(bind[:3]==(LEX,"et11:sense:10401","en") and bind[-1]==MODEL,"identity scope")
        arch=json.loads(bind[3])
        need(arch["word"]=="dissector" and arch["gloss"]==p["target_gloss"] and arch["authority"]=="exact_confirmed_archive_scope","sense and authority")
        need(c.execute("SELECT id FROM membership WHERE lexeme_id=?",(LEX,)).fetchall()==[(MEM,)],"unreviewed duplicate scope")
        need(c.execute("SELECT id FROM lexical_identity WHERE language='en' AND lower(word)='dissector'").fetchall()==[(LEX,)],"unreviewed duplicate head")
        need(not c.execute("SELECT id FROM residual WHERE id=?",(MEM,)).fetchall(),"open residual not overwriteable")
        hist=guarded(c,"SELECT payload FROM stage643_owner_postroot_batch_model_split_history WHERE revision=130 AND legacy_model=?",(MODEL,),AUTH_SHA)
        need(hist["exact_scope_routing"]=={MEM:MODEL,"et11:membership:10393":MODEL,"et11:membership:10394":CHILD},"wrong owner route")
        comp=guarded(c,"SELECT payload FROM stage643_v34_verified_national_scoped_compound_readings WHERE model=? AND reference=? AND reading=?",(MODEL,EXTERNAL[1],"en-microdissection-en-noun-gfTyY30p"),COMPOUND_SHA)
        need(comp["current_pool_record"]==EXTERNAL and comp["confirmed_same_scope_parent"]["scope"]=="et11:membership:10394","compound chain")
        for t,h in zip(RANKS,CAP_HASHES,strict=True):
            oldpool=guarded(c,"SELECT payload FROM stage643_original_cap_model_disposition WHERE rank_table=? AND model=?",(t,MODEL),h)
            need(oldpool["recorded_competitors"]==[EXTERNAL],"archival residual changed")
            child=guarded(c,"SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?",(t,CHILD))
            live=guarded(c,"SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?",(t,MODEL))
            need(child["recorded_competitors"]==[EXTERNAL] and not live["recorded_competitors"],"unsettled transfer")
        lo,hi,pt,state,ev=one(c,"SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?",(LEX,SOURCE))
        nee=json.loads(ev)
        need((lo,hi,pt,state)==(0,None,None,"unknown_upper") and not nee.get("conflicts"),"old source state")
        high=float(p["outward_upper_ipm"])
        patch=dict(source=SOURCE,member=MEM,lexeme=LEX,scope=MODEL,proof_sha256=PROOF,
                   old_ipm=[lo,hi],new_ipm=[lo,high],point=False,sense=False,global_certified=False,
                   route_revision=130,external_scope_transferred=EXTERNAL,child=CHILD)
        nee.setdefault("proofs",[]).append(patch)
        nee.update(IPM=[lo,high],frequency_revision=REV)
        c.execute("UPDATE ipm_lexeme_source SET ipm_upper=?,evidence=?,state=? WHERE lexeme_id=? AND source_id=?",(high,J(nee),REV,LEX,SOURCE))
        c.execute("UPDATE stage643_membership_ipm SET ipm_upper=?,state=? WHERE lexeme_id=? AND source_id=?",(high,REV,LEX,SOURCE))
        cfg={s:{"category":cat} for s,cat in c.execute("SELECT id,category FROM ipm_source WHERE language='en'")}
        source={s:[a,b] for s,a,b in c.execute("SELECT source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source WHERE lexeme_id=?",(LEX,))}
        F,categories=recalc(cfg,source)
        oldF=one(c,"SELECT F_lower,F_upper FROM ipm_lexeme WHERE id=?",(LEX,))
        need(oldF[0]==F[0] and F[1]<oldF[1],"interval did not narrow safely")
        for table,key in (("ipm_lexeme","id"),("stage643_frequency_replay","lexeme_id")):
            j=guarded(c,f"SELECT payload FROM {table} WHERE {key}=?",(LEX,))
            j.update(F=F,source_F=F,IPM=source,categories=categories,
                     source_bounds_complete=all(x[1] is not None for x in source.values()),frequency_revision=REV)
            c.execute(f"UPDATE {table} SET payload=? WHERE {key}=?",(J(j),LEX))
        c.execute("UPDATE ipm_lexeme SET F_lower=?,F_upper=? WHERE id=?",(*F,LEX))
        c.execute("UPDATE binding SET F_lower=?,F_upper=? WHERE membership_id=?",(*F,MEM))
        need(not c.execute("SELECT scope FROM direct_preferred_model WHERE lexeme_id=?",(LEX,)).fetchall(),"unreplayed dependent preferred scope")
        tabcount={}
        for t in RANKS:
            r=guarded(c,f"SELECT payload FROM {t} WHERE model=?",(MODEL,))
            q=guarded(c,"SELECT payload FROM stage643_current_recorded_pool WHERE rank_table=? AND model=?",(t,MODEL))
            need(r["documented_representative"] is None and r["new_or_changed_model_competitor_coverage_requires_recheck"]
                 and {x["lexeme"] for x in r["documented_candidates"]}=={LEX,WIN} and not q["recorded_competitors"],"rank prep drift")
            for x in r["documented_candidates"]:
                if x["lexeme"]==LEX:
                    x["F"]=F
            bridge={x["lexeme"]:x["F"] for x in r["documented_candidates"]}
            bounds,poss,win=documented(bridge)
            need(win==WIN and F[1]<bounds[0],"strict inequality")
            status="unique_in_documented_and_current_recorded_pool"
            r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=bounds,
                     global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=False,
                     strict_representative_within_documented_and_recorded_residual_pool=win,current_recorded_pool_status=status)
            q.update(documented_representative=win,possible_documented_representatives=poss,representative_F_lower=bounds[0],
                     strict_recorded_representative=win,status=status,unbounded_or_overlapping_recorded_competitors=[],
                     coverage_complete=False,global_certified=False)
            c.execute(f"UPDATE {t} SET payload=? WHERE model=?",(J(r),MODEL))
            c.execute("UPDATE stage643_current_recorded_pool SET payload=? WHERE rank_table=? AND model=?",(J(q),t,MODEL))
            tabcount[t]=sum(json.loads(v).get("strict_representative_within_documented_and_recorded_residual_pool") is not None for v, in c.execute(f"SELECT payload FROM {t}"))
        need(set(tabcount.values())=={1773},"global narrow roster census")
        c.execute(f"CREATE TABLE {LEDGER}(lexeme text primary key,model text not null,payload text not null) WITHOUT ROWID")
        c.execute(f"INSERT INTO {LEDGER} VALUES(?,?,?)",(LEX,MODEL,J(patch)))
        c.commit()
        need(one(c,"PRAGMA integrity_check")==("ok",) and not c.execute("PRAGMA foreign_key_check").fetchall(),"SQLite validation failure")
        audit={"ipm_lexeme_source":1,"stage643_membership_ipm":1,"ipm_lexeme":1,"stage643_frequency_replay":1,
               "binding":1,"stage643_current_recorded_pool":2,**{t:1 for t in RANKS}}
        for t, in c.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"):
            expect=audit.get(t,0)
            for a,b in (("main","orig"),("orig","main")):
                if not expect:
                    need(c.execute(f'SELECT 1 FROM (SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}") LIMIT 1').fetchone() is None,f"unrelated change in {t}")
                else:
                    count,=one(c,f'SELECT count(*) FROM (SELECT * FROM {a}."{t}" EXCEPT SELECT * FROM {b}."{t}")')
                    need(expect==count,f"change count {t} {count}")
        log=logical_hash(c,set(audit)|{LEDGER})
        c.close()
        os.replace(target,out)
    result=dict(sha256_logical=log,sha256_physical=sha(out),source_new_IPM=[lo,high],old_F=oldF,new_F=F,
                winner=WIN,representative_F_lower=bounds[0],model=MODEL,scoped_winner_totals=tabcount,
                retained_external_in_child=EXTERNAL,frequency_pairs_changed=1,bind_identifiers_changed=0,
                rank_rows_changed=2,global_certified=False,production_changed=False,complete=False)
    need(sha(base)==base_sha,"base integrity")
    receipt.write_text(J(result)+"\n")
    print(J(result))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","parent","proof","out","receipt"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    run(a.base,a.parent,a.proof,a.out,a.receipt)
