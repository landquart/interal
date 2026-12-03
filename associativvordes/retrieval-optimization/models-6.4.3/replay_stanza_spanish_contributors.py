"""Reconstruct the original single-word Stanza mapping, preserving each contributor.

The prior user project used tokenize,pos,lemma with singleton pretokenized
sentences and summed already rounded word-form IPMs. This replay is evidence
only if compared against the locked pre/post tables, not just model syntax.
"""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from decimal import Decimal
from hashlib import sha256
import json,os
from pathlib import Path
import re
from inventory_model_frequency_scopes import digest,dump
from audit_stanza_spanish_wordform_mass import MIN,SOURCE,read

def run(work,repo,filtered,models,full,label="",emit_all=False):
    import stanza
    import torch
    torch.set_num_threads(min(4,len(os.sched_getaffinity(0))))
    if digest(filtered)!=MIN:raise ValueError("wrong source wordforms")
    cfg={a["id"]:a for a in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    approved=repo/"frequency lists"/SOURCE
    if digest(approved)!=cfg[SOURCE]["sha256"]:raise ValueError("different approved source checksum")
    raw=read(filtered); official=read(approved)
    names={"valor","valorar","audición","audicionar","auditoría","auditorio","evaluación","evaluar"}
    if full:rows=sorted(raw.items(),key=lambda z:z[1][0])
    else:rows=[(w,t) for w,t in sorted(raw.items(),key=lambda z:z[1][0]) if re.match(r"^(val[oó]r|audici[oó]n|auditor|evalu)",w)]
    p=stanza.Pipeline("es",processors="tokenize,pos,lemma", tokenize_pretokenized=True, use_gpu=False,
                dir=str(models),download_method=stanza.DownloadMethod.NONE,verbose=False)
    tot=defaultdict(float);lines=[]; contribution=defaultdict(list); every=[]
    for st in range(0,len(rows),500):
        x=rows[st:st+500]
        res=p([[w] for w,_ in x]).sentences
        if len(res)!=len(x):raise ValueError("Stanza dropped a singleton")
        for (w,(rank,xv)),s in zip(x,res,strict=True):
            if len(s.words)!=1:raise ValueError("Stanza resegmented a singleton")
            y=s.words[0];lemma=(y.lemma or w).strip().lower()
            pos=y.upos
            tot[lemma]+=float(xv)
            # A predicted tag on an isolated spelling is not an observed corpus POS.
            if emit_all:
                every.append(dict(rank=rank,word=w,lemma=lemma,isolated_predicted_POS=pos,wordform_ipm=str(xv)))
            if lemma in names or w in names:
                l=dict(surface=w,lemma=lemma,singleton_predicted_POS=pos,wordform_ipm=str(xv),wordform_rank=rank,
                    lexical_frequency_automatically_allocated=False)
                lines.append(l);contribution[lemma].append(l)
        if st%5000==0:print("Stanza processed",st+len(x),"/",len(rows),flush=True)
    same=sum(Decimal(str(round(t,6)))==Decimal(official[w][1]) for w,t in tot.items() if w in official)
    suffix=("-"+label) if label else ""
    basename="stanza-es-contributors-"+("full" if full else "focused")+suffix
    reconstructed={str(i):{lemma:round(ipm,6)} for i,(lemma,ipm) in
                   enumerate(sorted(tot.items(),key=lambda v:(-v[1],v[0])),1)}
    output_bytes=(json.dumps(reconstructed,ensure_ascii=False,indent=2)+"\n").encode("utf8")
    orip=digest(approved)
    metadata=dict(recomputed_approved_file_sha256=sha256(output_bytes).hexdigest(),
         locked_approved_file_sha256=orip,byte_identical_to_locked_approved_file=sha256(output_bytes).hexdigest()==orip,
         all_wordform_contributor_rows=len(every),
         all_wordform_contributor_sha256=dump(work/(basename+"-all-wordforms.jsonl.gz"),every) if emit_all else None,
         stanza_version=stanza.__version__,pytorch_version=str(torch.__version__),model_files={
         str(q.relative_to(models)):digest(q) for q in sorted(models.rglob("*.pt"))},wordform_rows_processed=len(rows),
         complete_input_replayed=full,approved_spelling_lemma_rows_replayed_exactly=same,
         approved_total_lemma_rows=len(official),result_lemma_rows=len(tot),
         true_occurrence_pos_inferred=False,production_changed=False,
         wordform_map_sha256=dump(work/(basename+".jsonl.gz"),lines),
         reviewed_heads={w:{"focused_or_full_replay_ipm":round(tot[w],6),"approved_ipm":str(official[w][1]) if w in official else None,
                     "tracked_contributions":len(contribution[w])} for w in sorted(names)})
    fn=basename+"-receipt.json"
    (work/fn).write_text(json.dumps(metadata,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(metadata,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for arg in ("work","repo","filtered","models"):p.add_argument("--"+arg,type=Path,required=True)
    p.add_argument("--full",action="store_true")
    p.add_argument("--label",default="")
    p.add_argument("--emit-all",action="store_true")
    a=p.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9-]*",a.label):raise ValueError("invalid output label")
    run(a.work,a.repo,a.filtered,a.models,a.full,a.label,a.emit_all)
