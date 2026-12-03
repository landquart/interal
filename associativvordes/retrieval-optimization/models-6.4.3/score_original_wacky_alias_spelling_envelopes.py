"""Evaluate prospective WaCky envelope bounds over documented form inventories."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_CEILING
from pathlib import Path
from hashlib import sha256
import json
from inventory_model_frequency_scopes import digest,dump
from recover_public_wac_unigrams import SOURCES,SOURCE
from read_public_7z import member_bytes
from replay_raw_ipm_sources import broad
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

def scan(raw, wanted, expected_lines, expected_total, expected_body):
    rest=b""; n=t=0; h=sha256();out=defaultdict(list)
    # Only unusual groups are recorded; no other words are re-exported.
    for b in member_bytes(raw):
        h.update(b); chunks=(rest+b).split(b"\n");rest=chunks.pop()
        for row in chunks:
            n+=1;value,tab,tail=row.removesuffix(b"\r").partition(b"\t")
            if not tab or not value.isdigit():raise ValueError("malformed original token count")
            k=int(value);t+=k
            form=tail.decode("latin1")
            if form.lower() in wanted:
                out[form.lower()].append([n,form,k])
    if rest.strip() or (n,t,h.hexdigest())!=(expected_lines,expected_total,expected_body):
        raise ValueError("corpus drift")
    return out

def run(w,repo,raw):
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    aliases=load(w,"wacky-modern-candidate-exact-form-alias-audit","output_sha256")
    current=load(w,"expanded-outside-model-neighbor-spelling-bounds","output_sha256")
    idx={(a["model"],a["word"],a["pos"]):a for a in current}
    journals=json.loads((w/"wacky-public-source-receipt.json").read_text())["sources"]
    records=[]; stats=Counter()
    for l in ("fr","it"):
        k,pin,body,den,_,n,t=SOURCES[l];orig=raw/(k+".7z");cid=journals[l]["approved_source"]
        if digest(orig)!=pin or digest(repo/"frequency lists"/cid)!=cfg[cid]["sha256"]:raise ValueError("corpus evidence differs")
        wds=defaultdict(set); eligible=[]
        for z in aliases:
            if z["language"]!=l or z["number_of_PoS_heads_seen"]!=1:continue
            word=z["word"]; forms=wds[word,z["POS"]]
            forms.add(word)
            for a,_,docs in z["head_and_form_inventory"]:
                forms.add(a.lower());forms.update(q[0].lower() for q in docs)
            forms.update(a[0].lower() for a in z["reverse_explicit_form_or_alias_loci"])
            eligible.append(z)
        wanted={v for a in wds.values() for v in a}
        counts=scan(orig,wanted,n,t,body)
        for a in eligible:
            w0=a["word"]; selected=sorted(wds[w0,a["POS"]])
            num=[x for v in selected for x in counts[v]]
            if not counts[w0]:
                stats[l,"no_literal_positive_bucket_remains_unknown"]+=1;continue
            total=sum(x[2] for x in num)
            cap=float((Decimal(total)*1_000_000/den).quantize(Decimal(".000001"),rounding=ROUND_CEILING))
            for m,u,p in a["spelling_leads"]:
                if p!=a["POS"] or (m,u,p) not in idx:continue
                c=idx[m,u,p]
                ov=[dict(source=x["source"],ipm=[0,cap if x["source"]==cid else x["upper_spelling_ipm"]])
                    for x in c["approved_source_spelling_lanes"]]
                F=recalc(ov,cfg)[0][1]
                just=F<c["model_floor"]
                stats[l,"conditional_strict_noncompetition" if just else "more_proof_or_competitor_overlap"]+=1
                records.append(dict(word=u,language=l,POS=p,model=m,source=cid,original_loci=num,
                    candidate_attested_external_spellings=selected,maximum_count_in_observed_attested_preimages=total,
                    conditional_IPM_upper=cap,conditional_F_upper=F,current_archived_F_lower=c["model_floor"],
                    would_be_strictly_lower_if_preimage_complete=just,candidate_or_representative_not_removed=True,
                    unseen_orthographical_aliases_or_original_lemmatization_remain_open=True,production_changed=False))
    p=dict(candidate_spelling_preimage_diagnostics=len(records),states=[[l,a,n] for (l,a),n in sorted(stats.items())],
        no_frequency_admission_or_model_closure=True,publisher=SOURCE,production_changed=False,
        output_sha256=dump(w/"wacky-open-attested-preimage-conditional-floors.jsonl.gz",records))
    (w/"wacky-open-attested-preimage-conditional-floors-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","repo","raw"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo,a.raw)
