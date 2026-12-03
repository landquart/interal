"""Separate attested grammatical Italian wordforms from lexical challenger roles."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re,tarfile
from inventory_model_frequency_scopes import digest,dump
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN
from screen_italian_clitic_forms_before_models import CLITICS,ftype
from verify_english_gcide_first_models import load

GRAMMAR="https://www.treccani.it/vocabolario/enclisi/"
def run(w,ed,morph):
    if digest(morph)!=ARCHIVE_PIN:raise ValueError("Morph-it edition drift")
    bname="expanded-outside-model-neighbor-spelling-bounds"
    bref=json.loads((w/(bname+"-receipt.json")).read_text())["output_sha256"]
    branches=load(w,bname,"output_sha256")
    targets=defaultdict(list)
    for a in branches:
        if a["language"]=="it" and a["pos"]=="verb":targets[a["word"]].append(a)
    with tarfile.open(morph,"r:gz") as f:tokens=f.extractfile("current_version/morph-it_048.txt").read()
    if sha256(tokens).hexdigest()!=MORPH_PIN:raise ValueError("Morph-it edition body mismatch")
    annotated=defaultdict(list)
    for n,row in enumerate(tokens.decode("latin1").splitlines(),1):
        x=row.split("\t")
        if len(x)==3 and x[0] in targets:annotated[x[0]].append([n,*x])
    pin=next(a.split("\t")[3] for a in (ed/"sources.tsv").read_text().splitlines() if a.startswith("it\t"))
    path=ed/"it.gz"
    if digest(path)!=pin:raise ValueError("Italian dictionary changed")
    pat=re.compile(rb'"word"\s*:\s*"(?:'+b"|".join(sorted(re.escape(w.encode()) for w in targets))+rb')"')
    native=defaultdict(list);n=0
    with gzip.open(path,"rb") as f:
        for n,b in enumerate(f,1):
            if not pat.search(b):continue
            d=json.loads(b);h=d.get("word")
            if d.get("lang_code")!="it" or h not in targets or d.get("pos")!="verb":continue
            heads=d.get("head_templates",[])
            listed_form=bool(heads and all(q["name"]=="head" and q["args"].get("2")=="verb form" for q in heads))
            v=[q.get("args",{}) for q in d.get("etymology_templates",[]) if q.get("name") in {"af","affix"}]
            matched={(a.get("2",""),a.get("3","").lstrip("-")) for a in v if a.get("1")=="it"}
            valid={(stem,cl) for stem,cl in matched if stem.endswith(("are","ere","ire")) and cl in CLITICS and h==stem[:-1]+cl}
            scopes=[s for s in d.get("senses",[]) if s.get("glosses")]
            only_clitic=bool(scopes and len(valid)==1 and listed_form)
            if only_clitic:
                (lemma,cl),=valid
                for s in scopes:
                    clue={"the infinitive "+lemma+" with "+cl}
                    forms={a.get("word") for a in s.get("compound_of",[])}
                    if "compound-of" not in s.get("tags",[]) or forms!=clue:only_clitic=False
            native[h].append([n,sha256(b).hexdigest(),list(valid),only_clitic])
    if n!=624122:raise ValueError("complete dictionary scope not available")
    stats=Counter();results=[]
    for word,a in sorted(targets.items()):
        o=native[word]
        if not o or not all(x[3] for x in o):stats["unclassified_or_distinct_lexical_verb_reading"]+=len(a);continue
        g={tuple(z) for _,_,x,_ in o for z in x}
        if len(g)!=1:stats["competing_clitic_analyses"]+=len(a);continue
        base,cl=g.pop()
        m=annotated[word]
        if m and not all(t[2]==base and ftype(t[3]) and cl in t[3].split("+") for t in m):
            stats["conflicting_Morph_it_analysis_held"]+=len(a);continue
        stats["form_only_with_Morph_it_and_exact_dictionary" if m else "form_only_with_exact_dictionary_and_general_grammar"]+=len(a)
        for z in a:results.append(dict(word=word,POS="verb",language="it",model=z["model"],exact_base_verb=base,
            pronoun=cl,native_form_loci=o,independent_morph_it_rows=m,independent_grammar=GRAMMAR,
            incoming_verb_candidate_is_a_grammatical_form_not_a_lexical_derivative=True,
            other_POS_reading_not_excluded=True,no_archive_member_removed=True,no_frequency_reassigned=True,production_changed=False))
    r=dict(linked_outside_spelling_scope_sha256=bref,outside_verb_model_routes_checked=sum(map(len,targets.values())),form_only_routes=len(results),
        states=dict(stats),output_sha256=dump(w/"italian-outside-clitic-forms-not-models.jsonl.gz",results),production_changed=False)
    (w/"italian-outside-clitic-forms-not-models-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","ed","morph"):p.add_argument("--"+a,type=Path,required=True)
    r=p.parse_args();run(r.work,r.ed,r.morph)
