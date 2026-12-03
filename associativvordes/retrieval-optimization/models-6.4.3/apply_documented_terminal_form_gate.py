"""Join exact form-only evidence to new candidate rows before model assignment."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import dump

def read(work,name,p):
    z=gzip.decompress((work/name).read_bytes())
    if sha256(z).hexdigest()!=p["output_sha256"]:raise ValueError("registry source drift")
    return list(map(json.loads,z.splitlines()))
def run(work):
    source=json.loads((work/"new-exact-base-route-frequency-triage-receipt.json").read_text())
    a=read(work,"new-exact-base-route-frequency-triage.jsonl.gz",source)
    clitic=json.loads((work/"verified-italian-clitic-model-exclusions-receipt.json").read_text())
    fs={}
    for x in read(work,"verified-italian-clitic-model-exclusions.jsonl.gz",clitic):
        k=x["language"],x["family"],x["candidate_word"],x["lexical_base"]
        fs[k]=x
    out=[];c=Counter()
    for x in a:
        candidate=x["language"],x["family"],x["word"]
        options=[fs[candidate+(y[-1],)] for y in x["archive_base_scopes"] if candidate+(y[-1],) in fs]
        if options and (len(x["archive_base_scopes"])!=1 or len(options)!=1 or x["pos"]!="verb"):
            raise ValueError("must not block other potentially separate words")
        best=x["status"]
        if options:best="proven_terminal_clitic_of_archive_base_not_lexical_derivative"
        c[best]+=1
        out.append({**x,"post_lexical_scope_gate":best,"proven_form_only":bool(options),
              "original_approved_counts_preserved":True,"verified_terminal_route":options,
              "normative_membership_changed":False,"active_model_promoted":False})
    h=dict(all_candidates_recovered=len(out),considered_status_counts_after_form_gate=dict(c),
       actual_archival_memberships_removed=0,production_changed=False,
       output_sha256=dump(work/"new-base-routes-after-terminal-form-screen.jsonl.gz",out))
    (work/"new-base-routes-after-terminal-form-screen-receipt.json").write_text(json.dumps(h,indent=2,sort_keys=True)+"\n")
    print(h,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
