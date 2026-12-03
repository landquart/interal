"""Fuse exact independent Pfeifer paragraphs with classical parent anchors, without shape autoassignment."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import LS_URL,latin

# Historical analysis is supplied only after review of the exact paragraph.
# Use the attested first model, which can be earlier than the immediate donor.
CASES={
"4220":("fin","Finale","-alis","latin-pivot:finalis","finalis","The competing routes through Italian finale or direct late Latin share the already documented finalis lineage; no choice between those local routes is needed."),
"7924":("nasc","Nation","-tio","latin-pivot:natio","natio","The independently lexicalized Latin birth/group noun from nascor is the first nominal formation; national continues it."),
"10543":("sequ","Konsequenz","con-","prefix:continuous_following:con","consequentia","Latin consequentia is based on the participle of consequi. The independent prefix is earlier than the nominalization."),
"1218":("fac","Perfektion","per-","prefix:completion:per","perfectio","Latin perfectio and the already proved perfectus adjective preserve perficere; French reinforcement cannot split the historical branch."),
"4417":("form","formal","-alis","latin-pivot:formalis","formalis","The current adjective follows Latin formalis from forma, not the independent con- model with superficially similar output."),
"10904":("son","sonor","-or","latin-pivot:sonor","sonor","French sonore continues the Latin adjective sonorus, already based on the earlier lexical noun sonor."),
"11289":("struct","Struktur","-ura","latin-pivot:structura","structura","The structural noun continues Latin structura from struere, not a subsequent French-looking ending or the separate con- line."),
"11157":("st","Station","-tio","latin-pivot:statio","statio","The action/place noun continues the Latin statio derivation from stare without an earlier independent prefix."),
"10131":("sal","Saline","-in-","latin-pivot:salinae","salinae","The German salt works noun came from the established Latin plural salinae; salinus is comparative, not a newly asserted immediate German donor."),
"10409":("sec","Segment","-men","latin-pivot:segmen","segmen","Pfeifer explicitly identifies segmentum as a development of the lexical first derivative segmen; the final -tum layer is not the initial model."),
"12307":("vac","Vakuum","-uus","latin-pivot:vacuus","vacuus","The technical lexical noun is a substantivization of neuter vacuus, from vacare. The lexical adjective is an earlier substantive stage."),
"4420":("form","konform","con-","prefix:agreement:con","conformis","The first Latin form pairs the independent agreement prefix with forma, rather than the separate formalis suffix.")
}
def run(w,base):
    if digest(base)!=BASE_LOCK:raise ValueError("base archive changed")
    receipt=json.loads((w/"pfeifer-expanded-exact-editorial-paragraph-leads-receipt.json").read_text())
    r=gzip.decompress((w/"pfeifer-expanded-exact-editorial-paragraph-leads.jsonl.gz").read_bytes())
    if sha256(r).hexdigest()!=receipt["output_sha256"]:raise ValueError("exact original descriptor drift")
    leads={x["word"]:x for x in map(json.loads,r.splitlines())}
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    if sha256(a).hexdigest()!=p["scope_sha256"]:raise ValueError("archive semantic scope drift")
    scopes={x["scope"].split(":")[-1]:x for x in map(json.loads,a.splitlines())}
    out=[]
    with sql(base) as d:
        for k,(fam,word,first,key,latin_anchor,why) in sorted(CASES.items()):
            q=scopes[k]; e=leads[word]; model=f"stage643:model:{fam}:de:{key}"
            route=[x for x in e["historical_cues"] if x["kind"]=="latin_prior_lexical_term" and latin(x["spelling"])==latin(latin_anchor)
                   and "classical_prior_locus" in x and not x["comparative_only"] and not x["ambiguous_wording"]]
            if not route or [q["scope"],q["family"]] not in e["scope_ids"] or q["documented_model"] not in (None,model):
                raise ValueError(("no exact selected classical route",word))
            if (q["family"],q["language"],q["word"],q["authority"])!=(f"et11:family:{fam}","de",word,"exact_confirmed_archive_scope") or d.execute(
                "SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{fam}",)).fetchone()!=("root",):
                raise ValueError("non-admitted or cross-family source projection")
            out.append(dict(archive_id=q["scope"],family=q["family"],language="de",word=word,lexeme=q["lexeme"],sense=q["sense"],
              first_component=first,stable_model=model,reference=[e["url"],LS_URL],decision_reason=why,
              classical_source_anchor=route[0]["classical_prior_locus"],publisher_paragraph_digest=e["paragraph_digest"],
              normative_membership_changed=False,sense_frequency_assigned=False,model_pool_closed=False,production_changed=False))
    result=dict(exact_scopes=len(out),distinct_models=len({x["stable_model"] for x in out}),new_normative_memberships=0,
        output_sha256=dump(w/"pfeifer-section-attested-serial-models.jsonl.gz",out),production_changed=False)
    (w/"pfeifer-section-attested-serial-models-receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base)
