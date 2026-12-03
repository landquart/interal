"""Bind exact approved original CORPES part-of-speech rows only to uniquely located current lexical heads."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load
from recover_corpes_original_lemma_pos import SID,URL
from review_frequency_model_frontier import recalc

PIN="b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427"
PLAIN={"N":"noun","V":"verb","ADJ":"adj"}
CODE={"N":"N","V":"V","ADJ":"A"}

def run(w,base,repo,native):
    if (digest(base),digest(native))!=(BASE_LOCK,PIN):raise ValueError("archive or independent modern edition drift")
    h=load(w,"spanish-dicca-attested-first-models","output_sha256")
    key={(r["word"],PLAIN[r["archive_POS"]]):r["archive_id"] for r in h}
    out=[];states=Counter();loci=defaultdict(list)
    with gzip.open(native,"rb") as f:
      for n,b in enumerate(f,1):
        # Most records have a canonical head within their first line; Python
        # JSON reads once and only retains evidence for the exact lexical keys.
        a=json.loads(b); k=(a.get("word"),a.get("pos"))
        if a.get("lang_code")!="es" or k not in key:continue
        sens=[i for i,s in enumerate(a.get("senses",())) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
        if sens:
            loci[k].append([n,sha256(b).hexdigest(),a.get("etymology_number"),sens])
    if n!=814137:raise ValueError("incomplete modern source")
    x=gzip.decompress((w/"corpes-original-lemma-pos-scopes.jsonl.gz").read_bytes())
    r=json.loads((w/"corpes-original-lemma-pos-receipt.json").read_text())
    if sha256(x).hexdigest()!=r["pos_scope_sha256"]:raise ValueError("official frozen tagged CORPES data changed")
    direct={z["archive_id"]:z for z in map(json.loads,x.splitlines())}
    cfg={a["id"]:a for a in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    if digest(repo/"frequency lists"/SID)!=cfg[SID]["sha256"]:raise ValueError("approved listing changed")
    with sql(base) as d:
      for q in h:
        word=q["word"]; pos=q["archive_POS"]
        latest=loci[word,PLAIN[pos]]
        if len(latest)!=1:
            states["unresolved_competing_current_heads" if latest else "no_independent_current_lexical_head"]+=1;continue
        z=direct.get(q["archive_id"].split(":")[-1])
        if not z or z["source_status"]!="reconciled_labeled_lemma_POS" or z["grammatical_code"]!=CODE[pos]:
            states["source_pos_not_available"]+=1;continue
        if (z["word"],z["family"],z["lexeme_id"],z["sense_id"])!=(word,q["family"],q["lexeme"],q["sense"]):
            raise ValueError("independent current original category crossed lexical scopes")
        fr=float(z["positive_lemma_POS_ipm"])
        old=d.execute("SELECT payload FROM spelling_frequency WHERE language='es' AND word=? AND mode='exact'",(word,)).fetchone()
        if not old:states["unavailable_approved_spelling_envelope"]+=1;continue
        obs=[]
        for a in json.loads(old[0])["observations"]:
            s=a["source"];closed=not any(t["match"]!="exact" for t in a["hits"]);hi=a["upper_IPM"] if closed else None
            if s==SID:
                visible=[x["ipm"] for x in a["hits"] if x["spelling"]==word and x["match"]=="exact"]
                if not visible or max(visible)+1e-7<fr:
                    raise ValueError("raw tagged count not in its approved spelling aggregate")
                hi=fr
            obs.append(dict(source=s,ipm=[fr if s==SID else 0,hi]))
        f,ipm=recalc(obs,cfg)
        out.append(dict(scope=q["archive_id"],family=q["family"],language="es",word=word,lexeme=q["lexeme"],sense=q["sense"],
            first_component=q["first_component"],model=q["stable_model"],reference=[q["reference"][1],URL],
            F=f,weighted_ipm=ipm,ipm_by_source=obs,independent_current_dictionary_locus=latest[0],
            POS_scoped_original_corpus_loci=z["exact_POS_loci"],official_lemma_POS_IPM=fr,
            frequency_is_sense_specific=False,representative=None,production_changed=False))
        states["exact_unique_lemma_POS_corpus_lane"]+=1
    p=dict(scoped_CORPES_profiles=len(out),diagnostics=dict(states),all_current_dictionary_records_seen=n,
           fixed_current_published_source_PIN=PIN,source_frequency_weights_changed=False,
           output_sha256=dump(w/"spanish-dicca-corpus-lexeme-frequencies.jsonl.gz",out),production_changed=False)
    (w/"spanish-dicca-corpus-lexeme-frequencies-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","repo","native"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo,a.native)
