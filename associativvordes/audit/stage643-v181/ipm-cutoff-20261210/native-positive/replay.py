#!/usr/bin/env python3
"""Replay remaining positive native lemma/POS envelopes, never infer zeros.

Require a documented canonical POS, an exact positive native lemma/POS row,
an existing rescan with no unreviewed variant, and the complete original scan.
This is a recorded head envelope, not contextual sense attribution.
"""
import argparse,collections,decimal,gzip,json,sys,sqlite3
from pathlib import Path
C=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(C))
sys.path.insert(0,str(C.parent/"ipm-correction-20261210"))
from apply_bounds import J,need,sha,apply,logical_hash,RANKS
from build_correction import collect_heads,TAGS,pub_amount,ce,HIST_N,DLEX
D=decimal.Decimal
LEDGER="stage643_ipm_native_positive_remaining"
REV="native-positive-recorded-head-envelope-v1"
PARENT="e7f7430f5e8b96960d22bc865ab263b585eb172a683fcc242e1ee759c7326d99"
SOURCES=set(TAGS)|{DLEX}
def ro(p):
    return sqlite3.connect(p.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)

def amount(s,r,report):
    if s==DLEX:
        need(report["totals"]["count_mass"]==122322977,"DlexDB count denominator")
        return D(r[4]["count"])*1000000/D(122322977)
    if r[3]=="publisher_ipm":
        # Printed native precision: round outwards by one full display unit.
        v=D(r[2])
        return v+D(1).scaleb(min(0,v.as_tuple().exponent))
    return pub_amount(s,r,report)

def proof(s,w,prior,head,report,obs,ev):
    if ev.get("conflicts") or not w.isalpha() or not head or not head["scopes"]:
        return None,"unresolved_identity_or_conflict"
    if obs.get("variant_rows"):
        return None,"unreviewed_approved_variant"
    rs=report["heads"].get(w,[])
    if not rs:
        return None,"no_positive_exact_native_row"
    if s!=DLEX:
        tag=TAGS[s].get(head["pos"])
        if not tag or not any(r[1]==tag and D(r[2])>0 for r in rs):
            return None,"no_positive_native_POS"
    elif not head["unique_prior_head_proofs"]:
        return None,"unverified_DlexDB_head"
    # Both RNC and ruWaC use the first native count column. RNC is
    # document-frequency filtered, so never infer a cap from its omission.
    # Require positive same-POS rows and exact approved aggregate reconciliation.
    if s in HIST_N:
        if len(obs.get("exact_rows",[]))!=1:
            return None,"no_reconciled_approved_Russian_bucket"
        vals=sum((pub_amount(s,x,report) for x in rs if x[1] in (set("navmprsciq") if "/ruwac." in s else set("abcinpsv"))),D(0))
        v=obs.get("observed_exact_spelling_IPM")
        if v is None or abs(float(vals)-v)>1.1e-6:
            return None,"Russian_approved_bucket_mismatch"
    # Complete casefold scan of the native source, all matching POS records.
    rows=[[q,r] for q,rr in sorted(report["heads"].items()) if q.casefold()==w.casefold() for r in rr]
    if not rows or any(D(r[2])<0 for q,r in rows):
        return None,"invalid_native_rows"
    hi=ce(sum((amount(s,r,report) for q,r in rows),D(0)))
    if prior[0]>hi:
        return None,"prior_lower_exceeds_native_upper"
    return dict(new=[prior[0],hi,None],proof=dict(native_rows=rows,head=head,scope="exact canonical POS head, complete recorded casefold lemma envelope across POS; no other spelling or sense assigned",sense_IPM_certified=False)),None

def run(a):
    sys.path.insert(0,str(a.models/"ipm-reconstruction"))
    from scan_sources import scan
    from prepare_inputs import read_heads
    manifest=json.loads(a.manifest.read_text())
    parent=json.loads(a.parent.read_text())
    need(parent["logical_delta_sha256"]==PARENT and parent["output_sha256"]==sha(a.base),"ruWaC parent lock")
    a.out.mkdir(parents=True,exist_ok=True)
    repdir=a.out/"native";repdir.mkdir()
    with ro(a.base) as db:
        need(logical_hash(db,{"ipm_lexeme","ipm_lexeme_source","binding","stage643_frequency_replay","stage643_membership_ipm","direct_preferred_model","stage643_current_recorded_pool",*RANKS,"stage643_ipm_ruwac_native_envelope"})==PARENT,"parent logical lock")
        wanted=collections.defaultdict(set)
        for l,w in db.execute("SELECT language,word FROM ipm_lexeme"):
            wanted[l].add(w)
        wanted["es"].add("signar")
        dh,df,dl=read_heads(a.artifacts,wanted)
        heads=collect_heads(db,{"heads":[[l,w,x] for (l,w),x in dh.items()],"competing_forms":[[l,w,sorted(x)] for (l,w),x in df.items()]},[(i,s,json.loads(ev)) for i,s,ev in db.execute("SELECT lexeme_id,source_id,evidence FROM ipm_lexeme_source")])
        query="""SELECT a.lexeme_id,a.source_id,a.language,a.word,a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,a.state,a.evidence,b.payload
        FROM ipm_lexeme_source a LEFT JOIN stage643_ipm_rescan b USING(lexeme_id,source_id)
        WHERE a.ipm_upper IS NULL ORDER BY a.lexeme_id,a.source_id"""
        residual=list(db.execute(query))
    need(len(residual)==3126,"parent unknown census")
    reports={}
    stats=collections.defaultdict(collections.Counter)
    for s in sorted(SOURCES):
        spec=manifest[s]
        targets=sorted({w for i,ss,l,w,*_ in residual if ss==s})
        if not targets:continue
        reports[s]=scan(s,spec,{spec["language"]:targets},a.artifacts,repdir)
    patch=[]
    for i,s,l,w,lo,hi,pt,st,ev,ob in residual:
        stats[s]["prior_unknown"]+=1
        if s not in reports:
            stats[s]["source_requires_other_method"]+=1
            continue
        if pt is not None or ob is None:
            stats[s]["unreviewed_point_or_missing_rescan"]+=1
            continue
        ob=json.loads(ob);ev=json.loads(ev)
        need(ob.get("source_sha256")==manifest[s]["adapted_sha256"],"rescan/source lock")
        p,why=proof(s,w,[lo,hi,pt,st],heads.get(i),reports[s],ob,ev)
        if p is None:
            stats[s][why]+=1;continue
        p.update(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],state=REV,revision=REV,approved_sha256=manifest[s]["adapted_sha256"],original_sha256=manifest[s]["sha256"])
        patch.append(p);stats[s]["changed"]+=1
    p=a.out/"bounds.jsonl.gz"
    with p.open("wb") as f,gzip.GzipFile(fileobj=f,mode="wb",mtime=0,filename="") as g:
        for x in patch:g.write((J(x)+"\n").encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(p),corrections=len(patch),
        sources={s:dict(x) for s,x in sorted(stats.items())},source_reports={s:sha(repdir/(s.replace("/","__")+".json")) for s in reports},
        dictionaries=dl,prior_unknown=len(residual),complete=False)
    ap=a.out/"source-audit.json";ap.write_text(J(audit)+"\n")
    print(J(audit),flush=True)
    need(all(x["prior_unknown"]==sum(n for k,n in x.items() if k!="prior_unknown") for x in stats.values()),"unaccounted residual")
    if patch:
        expected={(x["lexeme"],x["source"]):x for x in patch}
        def auditcheck(x,m,mp):
            need(x==audit and all(reports[s]["source"]==m[s] for s in reports),"source scan lock")
        def rowcheck(x,r,cfg,m,au,db):
            i,s=x["lexeme"],x["source"]
            need(x==expected[i,s] and r is not None and list(r[:4])==x["prior"] and tuple(r[4:6])==(x["language"],x["word"]) and cfg[s]["sha256"]==m[s]["adapted_sha256"],"exact row identity")
            ob=json.loads(db.execute("SELECT payload FROM stage643_ipm_rescan WHERE lexeme_id=? AND source_id=?",(i,s)).fetchone()[0])
            p,why=proof(s,x["word"],x["prior"],heads.get(i),reports[s],ob,json.loads(r[-1]))
            need(p and p["new"]==x["new"] and p["proof"]==x["proof"],"native proof replay")
        out=a.out/"corrected.sqlite"
        result=apply(a.base,p,ap,a.manifest,out,a.out/"integration-receipt.json",policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck))
        need(result["unknown_upper"]==len(residual)-len(patch) and all(v["prior_strict_not_reproduced"]==0 and v["documented_winner_changed_or_lost"]==0 for v in result["rank_status"].values()),"narrowing regression")
    else:
        out=a.base
        (a.out/"integration-receipt.json").write_text(J(dict(corrected_pairs=0,unknown_upper=len(residual),complete=False,parent_logical_sha256=PARENT))+"\n")
    with ro(out) as db,gzip.open(a.out/"remaining.jsonl.gz","wt",encoding="utf-8") as f:
        for i,s,l,w,lo,hi,pt,st,ev,ob in db.execute(query):
            o=json.loads(ob) if ob else {}
            f.write(J(dict(lexeme=i,source=s,language=l,word=w,lower=lo,state=st,observation=o.get("state"),exact_rows=o.get("exact_rows"),variant_rows=o.get("variant_rows"),conflict=bool(json.loads(ev).get("conflicts"))))+"\n")
    if patch:out.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("base","parent","manifest","models","artifacts","out"):p.add_argument("--"+k,type=Path,required=True)
    run(p.parse_args())
