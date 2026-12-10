"""Audit top-five readiness without inventing association or global coverage.

F replay is not a substitute for paired, target-specific association evidence.
The method is P=F*A/100; absent verified A is [0,100], not A=0.
"""
import collections,json,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import RANKS,logical_hash,need,sha,J
TIP="5229b6ff9edfe2e6e13d3a8d3cf0080f278d7d2c1132a4eed06301fd6ce87b69"
POOL="stage643_current_recorded_pool"
LEDGER="stage643_exact_routed_predecessor_child_roster_d183"
STRICT="strict_representative_within_documented_and_recorded_residual_pool"
FLAGS=("association_score","final_score","A","P","Di","association_interval","P_range")
METHOD_PDF="bf4536afb1c5cbd58298fae3d67ab73a8eca251df63a93557e8192c22945df8a"

def scan(c,t):
    g=collections.defaultdict(list)
    for m,p in c.execute(f"SELECT model,payload FROM {t} ORDER BY model"):
        z=json.loads(p)
        if z["language"] not in {"en","de","ru"}:continue
        docs=z["documented_candidates"]
        need(not any(k in a and a[k] is not None for a in [z,*docs] for k in FLAGS),
             "association-like evidence is present and must be reconciled, not discarded")
        item=json.loads(c.execute(f"SELECT payload FROM {POOL} WHERE rank_table=? AND model=?",(t,m)).fetchone()[0])
        f0,f1=z["frequency_bounds"]
        need(0<=f0<=f1<=100,"frequency interval outside scale")
        cap=max([f1]+[a[-1] for a in item["recorded_competitors"]])
        need(cap<=100,"recorded outside upper outside scale")
        need(not z["global_certified"] and not item["global_certified"],"global claim cannot be silently overlaid")
        if z[STRICT]:
            rs=[d["F"] for d in docs if d["lexeme"]==z[STRICT]]
            need(len(rs)==1 and z[STRICT]==item["strict_recorded_representative"],"strict frequency mirror")
            cap=rs[0][1]
        g[z["family"],z["language"]].append(dict(model=m,recorded_F_upper=cap,
            recorded_P_interval_without_A=[0,cap],frequency_scope_status=z["current_recorded_pool_status"],
            strict_recorded_lexeme=z[STRICT]))
    out=[]
    for key,rs in sorted(g.items()):
        n=len(rs)
        # All lower P bounds are zero under unknown A. No nominal ranking may
        # prune a candidate on a tie, regardless of frequency upper or order.
        out.append(dict(family=key[0],language=key[1],registered_model_rows=n,
            confirmed_recorded_frequency_choices=sum(bool(x["strict_recorded_lexeme"]) for x in rs),
            association_evidence_in_rank_rows=False,threshold_P_lower=0 if n>=5 else None,
            strictly_pruned_by_P=0,
            requires_order_among_registered_models=n>5,global_inventory_claim=False,
            candidate_models=sorted(rs,key=lambda z:(-z["recorded_F_upper"],z["model"]))))
    census=dict(family_language_groups=len(out),national_models=sum(len(z) for z in g.values()),
                strict_recorded_frequency_representatives=sum(z["confirmed_recorded_frequency_choices"] for z in out),
                groups_more_than_five=sum(z["registered_model_rows"]>5 for z in out),
                groups_exactly_five=sum(z["registered_model_rows"]==5 for z in out),
                groups_fewer_than_five=sum(z["registered_model_rows"]<5 for z in out),
                strict_P_exclusions_proven_from_frequency_only=0, global_P_sets_certified=0)
    return dict(census=census,rows=out)

def run(base,parent,output):
    r=json.loads(parent.read_text())
    need(r["physical_sha256"]==sha(base) and r["logical_sha256"]==TIP,"parent receipt lock")
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        need(logical_hash(db,{POOL,*RANKS,LEDGER})==TIP,"rank evidence digest")
        d={t:scan(db,t) for t in RANKS}
    data={t:x["rows"] for t,x in d.items()}
    for t,rows in data.items():
        (output/(t+".jsonl")).write_text("".join(J(z)+"\n" for z in rows),encoding="utf-8")
    receipt=dict(method_pdf_sha256=METHOD_PDF,method="P=F*A/100; without verified A use [0,100]; strict inequality",
             method_pages=[27,29],input_logical_sha256=TIP,projections={
              t:dict(**z["census"],sha256=sha(output/(t+".jsonl"))) for t,z in d.items()},
             complete=False,frequency_changed=False,membership_changed=False)
    (output/"integration-receipt.json").write_text(J(receipt)+"\n")
    print(J(receipt))

if __name__=="__main__":
    b,p,o=map(Path,sys.argv[1:]);o.mkdir(parents=True,exist_ok=True);run(b,p,o)
