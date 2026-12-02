"""Independent dictionary review of the previous nine open archive boundaries."""
from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from intake_stage642 import dump

RULES={
"injizieren":("documentary_non_deformation_supported","jiz-",
  ["https://www.duden.de/rechtschreibung/injizieren","https://www.duden.de/rechtschreibung/Injektion"],
  "Duden independently attests medical injizieren from Latin inicere and explicitly ties iniectio/Injektion to the same verb. German jiz- preserves j and the palatal/affricate z reflex of Latin c before the i ending; the jekt- nominal carrier is separate, not mechanically substituted."),
"objeción":("documentary_non_deformation_supported","jec-",
  ["https://dle.rae.es/objeci%C3%B3n","https://dle.rae.es/objeto","https://dle.rae.es/proyecci%C3%B3n"],
  "RAE verifies the precise objection reading and Latin obiectio. Spanish retains jec- as a recognizable stem before the action-noun ending -ión, alongside the recognized objet- and yecc- branches. No application to all outcomes of Latin -ct-."),
"naître":("unresolved_national_boundary","naiss-",
  ["https://www.cnrtl.fr/definition/na%C3%AEtre"],
  "TLFi identifies nascere and the historical as well as present naiss- paradigm. Open scope is whether the inherited -sc- to -ss- branch retains sufficient current national material under the methodology, not the etymology or the existence of naiss-."),
"restreindre":("unresolved_national_boundary","streign-",
  ["https://www.cnrtl.fr/definition/restreindre"],
  "TLFi supplies Latin restringere and genuine present restreignons, with streign- distinct from streind-. The question is whether this current palatal/nasal inherited branch of strig- is admissible, independent of the related strict- loan."),
"constrain":("unresolved_national_boundary","strain-",
  ["https://ahdictionary.com/word/search.html?q=constrain"],
  "American Heritage establishes the confinement reading and the passage from Latin constringere through French constraign-. It does not establish that English strain- qualifies as a present national carrier of strig-."),
"constraint":("unresolved_national_boundary","straint-",
  ["https://ahdictionary.com/word/search.html?q=constraint","https://www.etymonline.com/word/constraint"],
  "The exact restriction noun comes through French constreinte, not by assuming a modern English formation. Retention of the inherited nasal carrier falls under the same question as constrain, with a distinct participial path."),
"strain":("unresolved_national_boundary","strain-",
  ["https://ahdictionary.com/word/search.html?q=strain"],
  "American Heritage separates the tightly clasping/binding verb descended through French estreindre from other homonyms. Preservation of English strain- as a valid current national shape is the remaining question."),
"murrain":("unresolved_national_boundary","murr-",
  ["https://ahdictionary.com/word/search.html?q=murrain"],
  "American Heritage verifies animal disease and the chain moreine to morine to Medieval Latin morina to mori. The only remaining issue is whether the exact isolated murr- is recognizable as a current national mor- without looking up the etymology."),
"pert":("non_deformation_refuted_proposed",None,
  ["https://www.oxfordlearnersdictionaries.com/definition/english/pert"],
  "Oxford documents the historical manifest/apert branch and later aspert reinforcement. Exact archaic open/evident pertains to the first chain, but initial loss of a- and current indivisible pert leave no separate aper-/apert- carrier in the English form. This proposed negative is restricted to the cited old reading and does not deny historical ancestry."),
}
def run(work):
    raw=gzip.decompress((work/"finite-archive-boundary-decisions.jsonl.gz").read_bytes())
    pin=json.loads((work/"finite-archive-boundary-decisions-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["output_uncompressed_sha256"]:raise ValueError("older findings changed")
    results=[]
    for r in map(json.loads,raw.splitlines()):
        if r["documentary_result"]!="insufficient_exact_non_deformation_evidence":continue
        w=r["word"]; result,carrier,refs,reason=RULES[w]
        results.append({"archive_member":r["id"],"family_label":r["archive_label"],
          "language":r["language"],"word":w,"lexeme_id":r["lexeme_id"],"sense_id":r["sense_id"],
          "exact_reading":r["exact_reading"],"carrier":carrier,"documentary_result":result,
          "refs":refs,"reason":reason,"earlier_record_preserved":True,
          "authoritative_resolution_changed":False,"effective_membership_changed":False})
    if len(results)!=9:raise ValueError("wrong archived cohort")
    receipt={"records":len(results),"result_counts":dict(Counter(x["documentary_result"] for x in results)),
      "sha256":dump(work/"archive-boundary-addendum-9.jsonl.gz",results),"production_changed":False}
    (work/"archive-boundary-addendum-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True)
    run(p.parse_args().work)
