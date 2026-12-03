"""Corroborate tentative BNC joins against new, disjoint, non-target controls."""
import gzip,json,lzma,re
from collections import Counter,defaultdict
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest,dump
from read_public_bnc_xml_tagged_profiles import DOC,PIN
from replay_bnc_original_document_distributions import DOC_PIN
from replay_bnc_document_control_links import ALL
from verify_english_gcide_first_models import load

# These lexical controls are separate from the earlier two function-word
# groups and from current target scopes. Nonzero agreement only counts.
IND=tuple(("both few each any every many much several same even only also very most quite rather almost later perhaps again "
   "asked said think knew know came saw got went looked heard get found made say put took "
   "where why how until since while once unless further however therefore though thus yourself themselves "
   "among despite according within upon beyond throughout along backward forward neither either").split())
IND=tuple(w for w in IND if w not in ALL)
SIG=re.compile(rb'<w\b[^>]*>\s*(?P<surface>'+b'|'.join(sorted(w.encode() for w in IND))+rb')\s*</w>',re.I)

def run(w,edition,old):
    if (digest(edition),digest(old))!=(PIN,DOC_PIN):
        raise ValueError("wrong frozen BNC versions")
    prior=load(w,"bnc-exact-independent-document-control-links","output_sha256")
    names={p["document"]:p for p in prior}
    if len(names)!=len(prior) or len({a["legacy_length_not_identity"] for a in prior})!=len(prior):
        raise ValueError("earlier link candidates not one-to-one")
    eligible={a["legacy_length_not_identity"] for a in prior}
    interest={q.encode():q for q in IND}
    paper=defaultdict(lambda:defaultdict(list))
    with lzma.open(old,"rb") as f:
        for n,raw in enumerate(f,1):
            word,num,pos=raw.split()
            if word in interest:
                paper[int(pos)][interest[word]].append((n,int(num)))
    reverse=defaultdict(set)
    for length,lane in paper.items():
        if any(len(v)>1 for v in lane.values()):continue
        for k,((_,fr),) in lane.items():reverse[k,fr].add(length)
    out=[];reason=Counter()
    with ZipFile(edition) as z:
        scope=sorted(k for k in z.namelist() if DOC.fullmatch(k))
        for name in scope:
            p=names.get(name)
            if not p:continue
            key=p["legacy_length_not_identity"]
            old_agree=sum(map(len,p["matched_controls"]))
            old_present=sum(map(len,p["controls_both_sources_nonzero_or_present"]))
            if old_agree==old_present:reason["already_complete_first_groups"]+=1;continue
            look=paper[key]
            if any(len(z)>1 for z in look.values()):reason["legacy_proxy_has_nonunique_second_control"]+=1;continue
            x=Counter(m["surface"].decode().lower() for m in SIG.finditer(z.read(name)))
            agree=Counter()
            for k,v in x.items():
                for other in reverse.get((k,v),()):agree[other]+=1
            a=agree[key];second=max((v for k,v in agree.items() if k!=key),default=0)
            total=len(x.keys()|look.keys())
            if a<20 or second>a-10 or 100*a<90*total or 100*(a+old_agree)<90*(total+old_present):
                reason["does_not_reach_new_disjoint_uniqueness_and_agreement_gates"]+=1;continue
            loci=[[k,*look[k][0]] for k in sorted(x) if len(look.get(k,()))==1 and look[k][0][1]==x[k]]
            if len(loci)!=a:raise ValueError("disjoint control total differs")
            out.append(dict(document=name,legacy_proxy=key,prior_nonzero_controls_agree=old_agree,prior_nonzero_controls_present=old_present,
                new_disjoint_controls_agree=a,new_disjoint_controls_present=total,max_nonmatching_legacy_count=second,
                matching_original_control_loci=loci,known_conflicting_control_not_allocated=True,
                target_wordform_identity_must_still_be_reproduced=True,production_changed=False))
    r=dict(prior_links=len(prior),prior_distinct_legacy_identity_candidates=len(eligible),additional_reconciled_document_links=len(out),
      guarded_exclusions=dict(reason),new_disjoint_control_words=IND,no_frequency_transferred=True,production_changed=False,
      output_sha256=dump(w/"bnc-second-disjoint-document-links.jsonl.gz",out))
    (w/"bnc-second-disjoint-document-links-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in r.items() if k!="new_disjoint_control_words"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for k in ("work","edition","legacy"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.edition,a.legacy)
