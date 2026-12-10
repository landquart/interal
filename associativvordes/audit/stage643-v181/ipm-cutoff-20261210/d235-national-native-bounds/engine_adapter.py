#!/usr/bin/env python3
"""Apply source-locked native lemma cutoff envelopes to V181 native-corrected snapshot.
The compact patch is an evidence-bearing delta, not a replacement source list.
No membership, model identity, historical proof or association score is altered.
"""
import argparse, collections, gzip, hashlib, json, math, os, shutil, sqlite3, tempfile
from pathlib import Path
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP, ROUND_FLOOR
from frequency_profile_contract import has_contract, profile_metadata, apply_metadata
BASE="f0fd132354796149ab260bcfb00cfd02920aa0d7c036912eb551e2ac023a041f"
WEIGHTS={"normative":.30,"subtitles":.30,"web":.30,"mixed":.10}
IT="it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
RANKS=("stage643_model_rank","stage643_working_rank")
def need(ok,msg):
    if not ok: raise ValueError(msg)
def J(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def score(v):return 100. if v is None else min(100.,100*math.log10(1+v)/math.log10(301))
def recalc(cfg,ipm):
    need(set(cfg)==set(ipm) and cfg,"source roster")
    g=collections.defaultdict(list)
    for s,(lo,hi) in sorted(ipm.items()):
        need(math.isfinite(lo) and lo>=0 and (hi is None or math.isfinite(hi) and hi>=lo),"interval")
        g[cfg[s]["category"]].append([lo,hi])
    total=math.fsum(WEIGHTS[k] for k in g)
    cats={}
    for k,vs in sorted(g.items()):
        means=[None if any(v[j] is None for v in vs) else math.fsum(v[j] for v in vs)/len(vs) for j in (0,1)]
        cats[k]={"mean_IPM":means,"F":[score(v) for v in means],"weight":WEIGHTS[k]/total}
    return [min(100.,math.fsum(x["weight"]*x["F"][j] for x in cats.values())) for j in (0,1)],cats
def quant(x,mode=ROUND_HALF_UP):return float(x.quantize(D(".000001"),rounding=mode))
def count_ipm(n,N):return D(n)*1000000/D(N)
def validate(p,old,lock,manifest):
    i,s=p["lexeme"],p["source"]
    need(old is not None and list(old[:4])==p["prior"] and tuple(old[4:6])==(p["language"],p["word"]),f"old row drift: {i} {s}")
    need(lock["sha256"]==p["approved_sha256"]==manifest[s]["adapted_sha256"] and p["original_sha256"]==manifest[s]["sha256"],"source hash")
    lo,hi,pt=p["new"];pr=p["proof"]
    need(0<=lo<=hi and (pt is None or pt==lo==hi) and not pr["sense_IPM_certified"],"invalid lexical interval")
    need(list(p["new"])!=p["prior"][:3],"unchanged patch")
    from cutoff_rules import SPECS, broad, normal, eligible
    source,receipt,den,nrows,mass,bodysha=SPECS[p["language"]]
    need(s==source and p["state"]=="native_recorded_lemma_cutoff_upper","source scope")
    need(pr["source_receipt"]==receipt and pr["body_sha256"]==bodysha and pr["denominator"]==den,"source proof")
    need(p["word"].isalpha() and eligible(p["language"],normal(p["word"])),"eligible spelling")
    rows=pr["raw_rows"]
    need(len({r[0] for r in rows})==len(rows) and all(1<=r[0]<=nrows and r[2]>0 and broad(r[1])==broad(p["word"]) for r in rows),"raw envelope")
    exact=sum(r[2] for r in rows if normal(r[1])==normal(p["word"]))
    n=max(99,sum(r[2] for r in rows))
    need(exact==pr["exact_normalized_count"]<100 and n==pr["count"],"cutoff count")
    need(lo==p["prior"][0] and p["prior"][1] is None and pt is None and hi==quant(count_ipm(n,den),ROUND_CEILING),"cutoff interval")
def documented(pool):
    lower=max((v[0] for v in pool.values()),default=0)
    upper=max((v[1] for v in pool.values()),default=0)
    possible=sorted(i for i,v in pool.items() if v[1]>=lower)
    return [lower,upper],possible,possible[0] if len(possible)==1 else None
def logical_hash(c,tables):
    h=hashlib.sha256()
    for t in sorted(tables):
        h.update((t+"\n").encode())
        columns=len(c.execute(f'PRAGMA table_info("{t}")').fetchall())
        for row in c.execute(f'SELECT * FROM "{t}" ORDER BY '+",".join(map(str,range(1,columns+1)))):
            h.update((J(row)+"\n").encode())
    return h.hexdigest()
def cutoff_audit(a,manifest,manifest_path):
    from cutoff_rules import SPECS
    models=manifest_path.parent.parent
    for l,(source,receipt,den,nrows,mass,bodysha) in SPECS.items():
        f=models/receipt; pr=json.loads(f.read_text())
        need(sha(f)==a["sources"][source]["receipt_sha256"] and pr["full_original_approved_json_byte_parity"] and pr["eligibility_complete"] and pr["approved_denominator"]==den and pr["raw_rows"]==nrows and pr["raw_total_tokens"]==mass and pr["approved_sha256"]==manifest[source]["adapted_sha256"],"historical cutoff receipt")

def cutoff_row(p,r,cfg,manifest,a,old):
    i,s=p["lexeme"],p["source"]
    validate(p,r,cfg[s],manifest)
    need(p["proof"]["receipt_sha256"]==a["sources"][s]["receipt_sha256"],"receipt lock")
    obs=json.loads(old.execute("select payload from stage643_ipm_rescan where lexeme_id=? and source_id=?",(i,s)).fetchone()[0])
    need(obs["state"]=="truncated_absent" and not obs["exact_rows"] and not obs["variant_rows"] and obs["source_sha256"]==cfg[s]["sha256"],"cutoff observation")
    need(not json.loads(r[-1]).get("conflicts"),"scope conflict")

def apply(base,patch,audit,manifest_path,output,receipt_path,parent_receipt=None,policy=None):
    if policy is None:
        policy=dict(base=BASE,parent_base="79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff",
                    parent_hash="d24ebcf313eb97d52bde2c56a949cc93bbee00e27535883ef3d94bc5e64e4333",
                    parent_table="stage643_ipm_native_correction",ledger="stage643_ipm_cutoff_correction",
                    revision="native-cutoff-envelope-v1",audit=cutoff_audit,row=cutoff_row)
    locked_base=policy["base"];ledger=policy["ledger"];revision=policy["revision"]
    need(ledger.isidentifier(),"ledger identifier")
    if sha(base)!=locked_base:
        need(parent_receipt is not None,"base lock")
        parent=json.loads(parent_receipt.read_text())
        need(parent["output_sha256"]==sha(base) and parent["base_sha256"]==policy["parent_base"],"parent byte lock")
        tables={"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model","stage643_current_recorded_pool",*RANKS,policy["parent_table"]}
        with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
            need(logical_hash(db,tables)==policy["parent_hash"],"parent logical lock")
    base_bytes=sha(base)
    need(not output.exists(),"output exists")
    a=json.loads(audit.read_text())
    need(a["base_sha256"]==locked_base and sha(patch)==a["correction_sha256"] and sha(manifest_path)==a["source_manifest_sha256"],"patch lock")
    manifest=json.loads(manifest_path.read_text())
    policy["audit"](a,manifest,manifest_path)
    old=sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    current_contract=has_contract(old)
    cfg={s:{"language":l,"category":k,"sha256":h} for s,l,k,h in old.execute("select id,language,category,sha256 from ipm_source")}
    need(len(cfg)==23 and len(manifest)==22,"source census")
    bylang={l:{s:v for s,v in cfg.items() if v["language"]==l} for l in {v["language"] for v in cfg.values()}}
    for s,v in manifest.items():need(cfg[s]["sha256"]==v["adapted_sha256"],"approved source lock")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        target=Path(tmp)/"index.sqlite"
        shutil.copyfile(base,target)
        c=sqlite3.connect(target.resolve().as_uri(),uri=True)
        c.execute("PRAGMA foreign_keys=ON")
        c.execute(f"CREATE TABLE {ledger}(lexeme_id text not null,source_id text not null,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid")
        applied=collections.defaultdict(list);langs=set();seen=set();counts=collections.Counter()
        with gzip.open(patch,"rt",encoding="utf-8") as f:
            for line in f:
                p=json.loads(line);i,s=p["lexeme"],p["source"]
                need((i,s) not in seen,"duplicate patch key");seen.add((i,s))
                r=old.execute("select ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,s)).fetchone()
                policy["row"](p,r,cfg,manifest,a,old)
                lo,hi,pt=p["new"];ev=json.loads(r[-1])
                ev.setdefault("proofs",[]).append({"evidence_id":f"{revision}:{i}:{s}","lexeme":i,"source":s,"IPM":[lo,hi],"prior_IPM":p["prior"][:2],"scope":p["state"],"source_sha256":p["approved_sha256"],"original_sha256":p["original_sha256"],"source_native_proof":p["proof"],"sense_IPM_certified":False})
                ev.update(IPM=[lo,hi],frequency_revision=p["revision"])
                c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?",(lo,hi,pt,p["state"],J(ev),i,s))
                c.execute(f"insert into {ledger} values(?,?,?)",(i,s,J(p)))
                applied[i].append(p);langs.add(p["language"]);counts[s]+=1
        need(len(seen)==a["corrections"] and counts=={s:v["changed"] for s,v in a["sources"].items() if v.get("changed")},"patch census")
        srcs=collections.defaultdict(dict)
        for i,s,lo,hi in c.execute("select lexeme_id,source_id,ipm_lower,ipm_upper from ipm_lexeme_source order by lexeme_id,source_id"):
            srcs[i][s]=[lo,hi]
        freq={};changed=set();legacy=0;priorF={};words=collections.defaultdict(list)
        for i,l,w,lo,hi,p in old.execute("select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id"):
            x=json.loads(p);F,cats=recalc(bylang[l],srcs[i])
            meta=profile_metadata(bylang[l],srcs[i]) if current_contract else None
            typed=meta["typed_frequency"] if meta is not None else bool(x["typed_frequency"] or any(z["new"][2] is not None for z in applied.get(i,[])))
            # The stored historical F ceilings are not independent source frequencies.
            priorF[i]=[lo,hi]
            meaningful=any(abs(v-u)>1e-10 for v,u in zip(F,[lo,hi]))
            if i not in applied and not meaningful:F=[lo,hi]
            if i not in applied and meaningful:legacy+=1
            if i in applied or meaningful:
                y=json.loads(old.execute("select payload from stage643_frequency_replay where lexeme_id=?",(i,)).fetchone()[0])
                for z in (x,y):
                    z.update(F=F,source_F=F,IPM=srcs[i],categories=cats,typed_frequency=typed,
                        source_bounds_complete=all(v[1] is not None for v in srcs[i].values()),frequency_revision=revision)
                    if meta is not None:apply_metadata(z,cats,meta)
                # The original evidence is retained in the base and the source-specific ledger.
                c.execute("update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?",(*F,J(x),i))
                c.execute("update stage643_frequency_replay set payload=? where lexeme_id=?",(J(y),i))
                changed.add(i)
            freq[i]=(F,typed)
            words[l,w.casefold()].append(i)
        need(len(freq)==14440,"lexeme census")
        scope={s:i for s,i in old.execute("select id,lexeme_id from membership")}
        for s,i in old.execute("select id,lexeme_id from ipm_scope order by kind,id"):
            if s in scope:need(scope[s]==i,"scope identity")
            scope[s]=i
        nbind=ndirect=0
        for mid,mo,lo,hi,t in old.execute("select membership_id,model_id,F_lower,F_upper,typed_frequency from binding"):
            i=scope[mid]
            if i in changed:
                F,typed=freq[i];c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id=?",(*F,int(typed),mid));nbind+=1
        for s,i,p in old.execute("select scope,lexeme_id,payload from direct_preferred_model"):
            if i in changed:
                F,typed=freq[i];x=json.loads(p);x.update(F=F,F_upper=F[1],updated_F_upper=F[1])
                c.execute("update direct_preferred_model set F_lower=?,F_upper=?,payload=? where scope=?",(*F,J(x),s));ndirect+=1
        c.execute(f"""update stage643_membership_ipm as m set (ipm_lower,ipm_upper,lexical_point_ipm,state)=
        (select a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state from ipm_lexeme_source a where a.lexeme_id=m.lexeme_id and a.source_id=m.source_id)
        where exists(select 1 from {ledger} a where a.lexeme_id=m.lexeme_id and a.source_id=m.source_id)""")
        nm=c.execute("select changes()").fetchone()[0]
        # All existing external competitors are kept. A cap derived with an
        # invalid Italian normalization is historical, not a current certificate.
        # For other languages the newly corrected POS intervals are scoped to
        # canonical heads; external spelling caps retain their original scope.
        # Widen rather than silently clip an exact matched scope.
        stats={}
        for tab in RANKS:
            cnt=collections.Counter()
            for model,p in old.execute(f"select model,payload from {tab} order by model"):
                r=json.loads(p);q=json.loads(old.execute("select payload from stage643_current_recorded_pool where rank_table=? and model=?",(tab,model)).fetchone()[0])
                oldwin=r["documented_representative"];oldstrict=q["strict_recorded_representative"]
                before=J([r,q])
                for x in r["documented_candidates"]:x["F"],x["typed_frequency"]=freq[x["lexeme"]]
                pool={x["lexeme"]:x["F"] for x in r["documented_candidates"]}
                bounds,poss,win=documented(pool)
                floor=bounds[0];cap_recheck=False
                for z in q["recorded_competitors"]:
                    kind,ref,original,cap=z
                    if kind=="internal" and ref in scope:
                        i=scope[ref]
                        if i in changed:z[-1]=freq[i][0][1]
                    # A strictly narrowing source update cannot widen a previously
                    # established competitor envelope. Unresolved old caps remain held.
                recheck=bool(r["new_or_changed_model_competitor_coverage_requires_recheck"] or cap_recheck)
                holds=[z for z in q["recorded_competitors"] if z[-1]>=floor]
                status=("no_confirmed_candidate" if not poss else "documented_intervals_overlap" if not win else "coverage_recheck_required" if recheck else "recorded_competitor_not_strictly_bounded" if holds else "unique_in_documented_and_current_recorded_pool")
                strict=win if status=="unique_in_documented_and_current_recorded_pool" else None
                r.update(documented_representative=win,possible_documented_representatives=poss,frequency_bounds=bounds,
                         global_certified=False,coverage_complete=False,new_or_changed_model_competitor_coverage_requires_recheck=recheck,
                         strict_representative_within_documented_and_recorded_residual_pool=strict,current_recorded_pool_status=status)
                if r.get("captured_representative_with_previous_coverage") not in (None,win) or cap_recheck:
                    r["captured_representative_with_previous_coverage"]=None
                q.update(documented_representative=win,possible_documented_representatives=poss,representative_F_lower=floor if win else None,
                         strict_recorded_representative=strict,status=status,unbounded_or_overlapping_recorded_competitors=holds,
                         coverage_complete=False,global_certified=False)
                if J([r,q])!=before:
                    cnt["updated_rank_rows"]+=1
                    c.execute(f"update {tab} set payload=? where model=?",(J(r),model))
                    c.execute("update stage643_current_recorded_pool set payload=? where rank_table=? and model=?",(J(q),tab,model))
                cnt[status]+=1;cnt["documented_winner"]+=bool(win)
                cnt["new_documented_winner"]+=bool(win and not oldwin)
                cnt["documented_winner_changed_or_lost"]+=bool(oldwin and oldwin!=win)
                cnt["prior_strict_not_reproduced"]+=bool(oldstrict and oldstrict!=strict)
                cnt["new_strict_recorded_winner"]+=bool(strict and strict!=oldstrict)
                cnt["external_or_prior_cap_recheck"]+=cap_recheck
            stats[tab]=dict(cnt)
        c.commit()
        need(c.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"integrity_check")
        need(not c.execute("PRAGMA foreign_key_check").fetchall(),"foreign keys")
        mutable={"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model","stage643_current_recorded_pool",*RANKS}
        # Verify all 291 original tables, including historical proofs and
        # national reconciliation appendices, not only row counts.
        c.execute("attach database ? as original",(base.resolve().as_uri()+"?mode=ro&immutable=1",))
        untouched=0
        for t, in old.execute("select name from sqlite_master where type='table' order by name"):
            need(c.execute(f'SELECT count(*) FROM "{t}"').fetchone()==old.execute(f'SELECT count(*) FROM "{t}"').fetchone(),f"row census {t}")
            if t not in mutable:
                for a1,a2 in (("main","original"),("original","main")):
                    need(c.execute(f'SELECT 1 FROM (SELECT * FROM {a1}."{t}" EXCEPT SELECT * FROM {a2}."{t}") LIMIT 1').fetchone() is None,f"immutable data drift: {t}")
                untouched+=1
        need(not c.execute("""select 1 from binding b join membership m on b.membership_id=m.id join ipm_lexeme l on l.id=m.lexeme_id
        where abs(b.F_lower-l.F_lower)>1e-10 or abs(b.F_upper-l.F_upper)>1e-10 limit 1""").fetchone(),"binding F consistency")
        need(not c.execute("""select 1 from stage643_membership_ipm m join ipm_lexeme_source a using(lexeme_id,source_id)
        where m.ipm_lower<>a.ipm_lower or m.ipm_upper is not a.ipm_upper or m.lexical_point_ipm is not a.lexical_point_ipm limit 1""").fetchone(),"membership IPM consistency")
        points=c.execute("select count(*) from ipm_lexeme_source where lexical_point_ipm is not null").fetchone()[0]
        unknown=c.execute("select count(*) from ipm_lexeme_source where ipm_upper is null").fetchone()[0]
        exact=c.execute("select count(*) from ipm_lexeme where F_lower=F_upper").fetchone()[0]
        receipt={"base_sha256":locked_base,"patch_sha256":sha(patch),"source_pairs":56650,"lexemes":len(freq),"corrected_pairs":len(seen),"corrected_lexemes":len(applied),"frequency_profiles_updated":len(changed),"legacy_F_recomputed_without_source_changes":legacy,
                 "binding_frequency_updates":nbind,"preferred_model_frequency_updates":ndirect,"membership_frequency_updates":nm,"source_points":points,"unknown_upper":unknown,"exact_F":exact,"rank_status":stats,"unchanged_original_tables":untouched,
                 "logical_delta_sha256":logical_hash(c,mutable|{ledger}),"integrity_check":"ok","foreign_key_check":"ok","production_changed":False,"global_certified":False,"complete":False}
        c.close();old.close()
        need(sha(base)==base_bytes,"base mutated")
        receipt["output_sha256"]=sha(target)
        os.replace(target,output)
        receipt_path.write_text(J(receipt)+"\n")
        print(J(receipt),flush=True)
    return receipt
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("base","patch","audit","manifest","output","receipt"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--parent-receipt",type=Path);a=p.parse_args();apply(a.base,a.patch,a.audit,a.manifest,a.output,a.receipt,a.parent_receipt)
