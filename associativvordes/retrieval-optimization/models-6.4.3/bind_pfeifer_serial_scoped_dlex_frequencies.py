"""Join exact modern German heads to original dlexDB case and grammar observations."""
from argparse import ArgumentParser
from hashlib import sha256
from collections import Counter,defaultdict
from pathlib import Path
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load
from review_frequency_model_frontier import recalc
import gzip,json

PIN="e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520"
SOURCE="de/dlexdb.lemma.cleaned_ipm6.json"
DOC_URL="https://zenodo.org/records/15264903"

def go(w,base,repo,native,shared=False):
    if (digest(base),digest(native))!=(BASE_LOCK,PIN):raise ValueError("frozen archive or modern source drift")
    label="verified-shared-classical-model-paths" if shared else "pfeifer-section-attested-serial-models"
    output="german-shared-classical-original-lexical-frequencies" if shared else "german-pfeifer-serial-dlex-scoped-frequencies"
    cases=[x for x in load(w,label,"output_sha256") if x["language"]=="de"]
    q={r["archive_id"].split(":")[-1]:r for r in cases}
    tag_root=w/"dlex-v2"
    dlex=gzip.decompress((tag_root/"dlex-tagged-lemma-pos-scopes.jsonl.gz").read_bytes())
    pin=json.loads((tag_root/"dlex-tagged-lemma-pos-receipt.json").read_text())
    if sha256(dlex).hexdigest()!=pin["sha256"]:raise ValueError("original tagged source drift")
    tag={r["archive_id"]:r for r in map(json.loads,dlex.splitlines()) if r["archive_id"] in q}
    allowed={"noun":"noun","adjective":"adj","verb":"verb","adverb":"adv","adj":"adj","adv":"adv"}
    want={(x["word"],allowed[x["requested_pos"]]) for x in tag.values()}
    loc=defaultdict(list);states=Counter()
    with gzip.open(native,"rb") as f:
      for n,b in enumerate(f,1):
        x=json.loads(b);k=x.get("word"),x.get("pos")
        if x.get("lang_code")!="de" or k not in want:continue
        senses=[i for i,s in enumerate(x.get("senses",())) if s.get("glosses") and not s.get("alt_of") and not s.get("form_of")]
        if senses:loc[k].append([n,sha256(b).hexdigest(),x.get("etymology_number"),senses])
    if n!=371793:raise ValueError("incomplete independent lexical view")
    cfg={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/SOURCE)!=cfg[SOURCE]["sha256"]:raise ValueError("approved source drift")
    out=[]; held=[]
    with sql(base) as db:
      for i,r in sorted(q.items()):
        z=tag.get(i);word=r["word"]
        if not z or z["condition"] not in ("verified_exact_case_lemma_all_counts_in_requested_pos","verified_exact_case_with_narrower_requested_pos"):
            states["exact_original_positive_pos_frequency_unavailable"]+=1;continue
        if (z["word"],z["family"],z["lexeme_id"],z["sense_id"])!=(word,r["family"],r["lexeme"],r["sense"]):
            raise ValueError("German tagged result crosses archived reading")
        h=loc[word,allowed[z["requested_pos"]]]
        if len(h)!=1:
            states["multiple_or_missing_current_matching_lexical_heads"]+=1;continue
        value=float(z["raw_selected_pos_ipm"])
        old=db.execute("SELECT payload FROM spelling_frequency WHERE language='de' AND word=? AND mode='exact'",(word,)).fetchone()
        if old is None:states["approved_spelling_profile_missing"]+=1;continue
        obs=[];mismatch=False
        for x in json.loads(old[0])["observations"]:
            s=x["source"];hi=x["upper_IPM"] if not any(a["match"]!="exact" for a in x["hits"]) else None
            if s==SOURCE:
                kept=[a["ipm"] for a in x["hits"] if a["spelling"].lower()==word.lower()]
                if len(kept)!=1 or abs(kept[0]-z["published_spellings_only_ipm"])>5.01e-7 or kept[0]+5.01e-7<value:
                    held.append([word,i,value,kept])
                    mismatch=True;break
                hi=value
            obs.append(dict(source=s,ipm=[value if s==SOURCE else 0,hi]))
        if mismatch:states["original_case_POS_not_contained_in_approved_spelling"]+=1;continue
        f,ipm=recalc(obs,cfg)
        out.append(dict(scope=r["archive_id"],language="de",family=r["family"],word=word,lexeme=r["lexeme"],sense=r["sense"],
                        first_component=r["first_component"],model=r["stable_model"],reference=[r["reference"][0],DOC_URL],
                        F=f,weighted_ipm=ipm,ipm_by_source=obs,raw_exact_case_POS_loci=z["source_locators"],modern_lexical_head_locus=h[0],
                        individual_sense_frequency=False,representative=None,production_changed=False))
        states["archival_word_class_frequency_join_confirmed"]+=1
    receipt=dict(bounded_German_scopes=len(out),original_case_and_POS_method=True,review_states=dict(states),
                 complete_current_dictionary_rows=n,source_weights_changed=False,explicit_held_counts_outside_locked_scope=held,
                 output_sha256=dump(w/(output+".jsonl.gz"),out),production_changed=False)
    (w/(output+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","repo","native"):p.add_argument("--"+s,type=Path,required=True)
    p.add_argument("--shared",action="store_true")
    a=p.parse_args();go(a.work,a.base,a.repo,a.native,a.shared)
