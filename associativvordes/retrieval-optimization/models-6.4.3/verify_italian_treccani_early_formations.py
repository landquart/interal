"""Bind the current exact Italian reading to its first independently documented formative."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import gzip,json
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL

PLAN={
 "2522":("ced","succedere","sub-","prefix:under:sub","n46244","Treccani explicitly names sub- plus cedere before the later succession and occurrence meanings."),
 "7988":("nasc","nazionale","-tio","latin-pivot:natio","n30462","The derivative of nazione retains the earlier Latin natio lexical formation, not a new first adjective model."),
 "9220":("pon","disposizione","dis-","prefix:apart:dis","n14341","Dispositio is derived from disponere. The independent prefix precedes the later action nominalization."),
 "11819":("ten","ritenere","re-","prefix:back:re","n41493","The historical retinere is re- plus tenere, preserved in the exact Italian verb."),
 "11335":("struct","struttura","-ura","latin-pivot:structura","n45624","The documented Latin structura from struere is the root's noun formation; the juxtaposed con- model is separate."),
 "12543":("vert","divertire","dis-","prefix:away:dis","n14551","Treccani gives explicit Latin di(s)- plus vertere even though the actual turn-away sense developed further."),
 "2518":("ced","processo","pro-","prefix:forward:pro","n38435","The lexical process noun goes back to Latin processus from procedere; the prefixed root model precedes the noun."),
 "9214":("pon","proporre","pro-","prefix:forward:pro","n38930","The independent pro- + ponere is explicitly documented in the existing lexical verb."),
 "11917":("tend","intendere","in-","prefix:direction:in","n24136","Direct in- and tendere analysis, preserved across the ordinary understand/intend senses."),
 "11826":("ten","ottenere","ob-","prefix:retention:ob","n31972","Treccani explicitly documents obtinere with ob- and tenere; initial written assimilation is not another model."),
 "11817":("ten","contenere","con-","prefix:together:con","n10823","Explicit con- + tenere historical formation precedes present specialized senses."),
 "9204":("pon","posizione","-tio","latin-pivot:positio","n37175","The classical action noun positio is derived on the documented ponere/positus stem, not one of the earlier separately prefixed branches."),
 "11823":("ten","sostenere","sub-","prefix:under:sub","n47146","Treccani explicitly labels sus- as a form of sub-, distinct from con-, ob- or re-."),
 "7673":("mod","modello","-ulus","latin-pivot:modulus","n29399","Treccani documents reconstructed modellus as a later diminutive of modulus. The first substantive diminutive from modus precedes it.")
}
def run(w,base,lewis):
    if (digest(base),digest(lewis))!=(BASE_LOCK,LS_PIN):raise ValueError("historical or archival set changed")
    p=json.loads((w/"it-treccani-exact-priority-articles-receipt.json").read_text())
    a=gzip.decompress((w/"it-treccani-exact-priority-articles.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=p["output_sha256"]:raise ValueError("current publisher source snapshot drift")
    ict={x["word"]:x for x in map(json.loads,a.splitlines())}
    p=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    a=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=p["scope_sha256"]:raise ValueError("owner bound scopes changed")
    cur={x["scope"].split(":")[-1]:x for x in map(json.loads,a.splitlines())}
    latin={m[1].decode():sha256(m[0]).hexdigest() for m in E.finditer(lewis.read_bytes()) if m[1].decode() in {q[4] for q in PLAN.values()}}
    out=[]
    with sql(base) as d:
        for i,(f,word,first,key,l,why) in sorted(PLAN.items()):
            a=cur[i];q=ict[word];full=f"stage643:model:{f}:it:{key}"
            if (a["family"],a["language"],a["word"],a["authority"])!=(f"et11:family:{f}","it",word,"exact_confirmed_archive_scope") or a["documented_model"] not in (None,full) or a["role"] not in {"member","representative"}:
                raise ValueError("original lexical scope now incompatible")
            if [a["scope"],a["family"]] not in q["archive_routes"] or q["status"]!="exact_current_publisher_article" or d.execute(
                "SELECT kind FROM query_metadata WHERE id=?",(f"et11:element:{f}",)).fetchone()!=("root",):
                raise ValueError("original documentary locus not exact")
            out.append(dict(archive_id=a["scope"],family=a["family"],word=word,language="it",lexeme=a["lexeme"],sense=a["sense"],
                first_component=first,stable_model=full,reference=[q["canonical"],LS_URL],decision_reason=why,
                current_exact_Treccani_entry_sha256=q["article_sha256"],classical_etymological_locus=[l,latin[l]],
                no_normative_eligibility_change=True,model_pool_closed=False,published_representative=None,production_changed=False))
    report=dict(exact_archival_Italian_formations=len(out),distinct_model_keys=len({x["stable_model"] for x in out}),
        new_normative_memberships=0,from_current_exact_publisher_routes=True,production_changed=False,
        output_sha256=dump(w/"it-treccani-priority-early-formations.jsonl.gz",out))
    (w/"it-treccani-priority-early-formations-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.lewis)
