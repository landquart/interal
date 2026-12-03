"""Inspect pinned frWaC spelling buckets, never a lexical or sense assignment."""
from argparse import ArgumentParser
from decimal import Decimal
import json
from pathlib import Path

from inventory_model_frequency_scopes import digest,dump
from recover_public_wac_unigrams import SOURCES, SOURCE, FETCH, read_totals, norm_ipm

FORMATIONS = {
    "constricteur": ("constricteur","constricteurs","constrictrice","constrictrices"),
    "constrictif": ("constrictif","constrictifs","constrictive","constrictives"),
    "constrictor": ("constrictor","constrictors"),
    "vasoconstricteur": ("vasoconstricteur","vasoconstricteurs","vasoconstrictrice","vasoconstrictrices",
                         "vaso-constricteur","vaso-constricteurs","vaso-constrictrice","vaso-constrictrices"),
    "sécurité": ("sécurité","sécurités"),
    "sûr": ("sûr","sûrs","sûre","sûres"),
    "assurer": ("assurer",),
}
def run(w,repo,raw):
    k,pin,body,den,controls,lines,total = SOURCES["fr"]
    source = "fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
    approved = repo/"frequency lists"/source
    cfg, = (x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if x["id"]==source)
    if digest(approved)!=cfg["sha256"] or digest(raw)!=pin:
        raise ValueError("FR source release drift")
    published = {x:f for group in json.loads(approved.read_text(),parse_float=Decimal).values() for x,f in group.items()}
    wanted = set().union(*FORMATIONS.values())
    n,c,h,t,r = read_totals(raw,set(published)|wanted,wanted)
    if (n,c,h)!=(lines,total,body) or sum(norm_ipm(t[f],den)==v for f,v in published.items())!=controls:
        raise ValueError("FR archive/readout disagreement")
    out = []
    for name, probes in FORMATIONS.items():
        exact = r[name]
        out.append(dict(head=name,bucket_source=source,check_spelling_probes_not_proof_of_identity=probes,
            literal_raw_count_if_present=t[name] if exact else None,
            literal_raw_bucket_ipm_if_present=str(norm_ipm(t[name],den)) if exact else None,
            original_case_preserved_row_locators={f:r[f] for f in probes if r[f]},
            absent_exact_probe_is_not_a_lexical_zero=True,orthography_and_POS_scope_not_closed=True,
            no_rank_membership_or_production_changes=True))
    name="stage643-french-frwac-observed-competition-bucket-census"
    receipt=dict(source=SOURCE,archive=[FETCH+"sorted."+k+".lemma.unigrams.7z",pin],
        original_body_sha256=body,source_rows=n,locked_controls=controls,title_scopes=len(out),
        positive_literal_buckets=sum(x["literal_raw_count_if_present"] is not None for x in out),
        lexical_frequency_or_ranking_change=False,output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser()
    for field in ("work","repo","raw"):
        p.add_argument("--"+field,type=Path,required=True)
    args=p.parse_args()
    run(args.work,args.repo,args.raw)
