"""Bind reviewed ordinary lexical heads to their actual reconciled corpus POS rows.

A dictionary sense in the same lexical article is not a separate corpus count.
These are affirmative dictionary-reviewed identities, not automatic POS-to-word
allocation. The scope's lexical frequency can still be an interval.
"""
from argparse import ArgumentParser
from collections import defaultdict,Counter
import gzip,json
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from review_frequency_model_frontier import recalc
from recover_dlex_tagged_lemma_frequency import SID

FR={
 "10227":("santé","NOUN","NOM","One ordinary noun; exact lowercase scope rather than a proper name."),
 "11718":("temporaire","ADJ","ADJ","The adjective is separate from noun uses in the tagged source."),
 "11722":("temporairement","ADV","ADV","The single ordinary manner adverb derives from temporaire; no unrelated adverb head."),
 "3157":("crédible","ADJ","ADJ","The single ordinary adjective is independent of the nominalized grammatical category."),
 "3360":("curiosité","NOUN","NOM","The feeling and its object are different senses of one documentary noun, not treated as independently counted."),
 "4238":("finalité","NOUN","NOM","Purpose and the technical philosophical extension are one noun."),
 "928":("mortalité","NOUN","NOM","Mortality and its quantified expression occupy one dictionary noun."),
 "929":("immortalité","NOUN","NOM","The ordinary noun for the quality of not being subject to death."),
 "9573":("pugnacité","NOUN","NOM","The whole ordinary noun, not only its physical-combat or figurative reading."),
}
ES={
 "10233":("sanidad","N","The ordinary noun from sanitas, with its meanings left inside the lexical article."),
 "695":("audición","N","The action, faculty or auditory occurrence of hearing in one ordinary noun."),
 "704":("auditoría","N","The noun of audit and the institutional uses documented under that head."),
 "9576":("pugnaz","AJ","The ordinary adjective, including evaluative uses."),
 "12713":("vocal","AJ","Count the documented adjective only; noun uses are not allocated to it."),
 "12714":("vocalizar","V","The ordinary verb linked to the vowel/voice family."),
 "12391":("valorizar","V","The ordinary verb with variants of financial and figurative usage."),
}
DE={
 "10224":("Sanität","Sanitaet","noun","Common noun in its separately tagged spelling."),
 "11712":("temporär","temporaer","adj","The temporary adjective in the independently verified tagged bin."),
 "674":("Audienz","Audienz","noun","An exact common noun, not an unrelated personal or place name."),
 "3348":("kurios","kurios","adj","One ordinary adjective with related lexical senses."),
 "7926":("Natur","Natur","noun","The exact common noun, with no individual lexical sense assigned a separate corpus total."),
}
def dat(work,name):
    return list(map(json.loads,gzip.decompress((work/name).read_bytes()).splitlines()))

def run(work,base,repo):
    if digest(base)!=BASE_LOCK:raise ValueError("different scope snapshot")
    x=gzip.decompress((work/"integrated-reviewed-bindings.jsonl.gz").read_bytes())
    core=json.loads((work/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(x).hexdigest()!=core["reviewed_bindings_sha256"]:raise ValueError("documentary join altered")
    pro={r["scope"].split(":")[-1]:r for r in map(json.loads,x.splitlines())}
    cfg={p["id"]:p for p in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    shared={(r["language"],r["archive_id"]):r for r in dat(work,"corpus-pos-observations.jsonl.gz")}
    books={r["archive_id"]:r for r in dat(work,"lexique-book-pos-scope-observations.jsonl.gz")}
    german={r["archive_id"]:r for r in dat(work,"dlex-v2/dlex-tagged-lemma-pos-scopes.jsonl.gz")}
    out=[];methods=Counter()
    for l,rows in (("fr",FR),("es",ES),("de",DE)):
        for i,v in sorted(rows.items()):
            r=pro[i];w=v[0]
            if (r["word"],r["language"],r["authority"])!=(w,l,"exact_confirmed_archive_scope") or not r["documented_model"]:
                raise ValueError("new corpus frequency lookup without same exact lexical scope")
            if l in {"fr","es"}:
                p=v[1];q=shared[l,i]
                marked=q["raw_pos_locators"]
                if q["source_status"]!="pos_rows_add_no_distinction_to_spelling_aggregate" or q["target_pos"]!=p or len(marked)!=1:
                    raise ValueError("cross-lexeme tagged allocation does not reconcile exactly")
                numeric=float(q["approved_aggregate_ipm"])
                if abs(float(marked[0][-1])-numeric)>5.01e-7:raise ValueError("printed stratum IPM differs")
                exact={q["approved_source_id"]:(numeric,marked)}
                if l=="fr":
                    b=books[i]
                    if b["status"]!="reconciled_book_lemma_pos_aggregate" or b["lemma"]!=w or b["pos"]!=v[2]:raise ValueError("different exact book stratum")
                    exact[b["book_source"]]=(float(b["pos_candidate_ipm"]),b["original_rows"])
                    primary="https://www.cnrtl.fr/definition/"+quote(w) 
                    if i=="929":primary="https://www.dictionnaire-academie.fr/article/A9I0275"
                    if i=="3157":primary="https://www.cnrtl.fr/definition/cr%C3%A9dible"
                else:primary="https://dle.rae.es/"+quote(w)
            else:
                q=german[i]
                if q["requested_pos"]!=v[2] or q["condition"]!="verified_exact_case_lemma_all_counts_in_requested_pos":
                    raise ValueError("dlex historical exact POS scope differs")
                exact={SID:(float(q["raw_selected_pos_ipm"]),q["source_locators"])}
                primary="https://www.duden.de/rechtschreibung/"+v[1]
            with sql(base) as db:
                a=db.execute("SELECT payload FROM spelling_frequency WHERE mode='exact' AND language=? AND word=?",(l,w)).fetchone()
            if not a:raise ValueError("published spelling quantity missing")
            obs=[]
            for y in json.loads(a[0])["observations"]:
                source=y["source"];alternate=any(z["match"]!="exact" for z in y["hits"])
                lo=0;hi=y["upper_IPM"] if not alternate else None
                if source in exact:
                    lo,loc=exact[source]
                    paid=[z for z in y["hits"] if z["spelling"].casefold()==w.casefold()]
                    if not paid or max(z["ipm"] for z in paid)+1.01e-6<lo:
                        raise ValueError(f"{source} raw positive cannot be mapped into approved spelling scope {w}")
                    hi=lo if not alternate or l=="de" else None
                    methods[source]+=1
                obs.append(dict(source=source,ipm=[lo,hi]))
            score,IPM=recalc(obs,cfg)
            if score[0]<=0:raise ValueError("no verified positive corpus evidence")
            out.append(dict(scope=r["scope"],family=r["family"],language=l,word=w,lexeme=r["lexeme"],sense=r["sense"],
               first_component=r["documented_first_component"],model=r["documented_model"],
               dictionary=primary,lexical_scope_reason=v[-1],scope_score_is_not_sense_frequency=True,
               F=score,weighted_ipm=IPM,ipm_by_source=obs,positive_source_rebased={s:v[0] for s,v in exact.items()},
               exact_typed_lexical_loci={s:v[1] for s,v in exact.items()},representative=None))
    r=dict(exact_corpus_lexical_profiles=len(out),individual_source_attestations=dict(methods),
      corpus_scope_by_language=dict(Counter(x["language"] for x in out)),
      output_sha256=dump(work/"reviewed-typed-exact-lexeme-frequency-profiles.jsonl.gz",out),
      includes_single_sense_ipm=False,approved_aggregate_frequencies_changed=False,production_changed=False)
    (work/"reviewed-typed-exact-lexeme-frequency-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo)
