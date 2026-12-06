"""Nonbinding Italian PUR donor variants, preserving English and French decisions."""
from pathlib import Path
import tempfile
import gzip
import json
import sys
import audit_es_asimil_compound_history_sensitivity as engine

root, ext, owner, freq, pack, outfile = map(lambda x:Path(x).resolve(),sys.argv[1:])
engine.ROWS={
 "et11:membership:12966":("puritano","et11:lexeme:12966","et11:sense:12966"),
 "et11:membership:12967":("puritanesimo","et11:lexeme:12967","et11:sense:12967"),
}
engine.FAMILY="et11:family:pur"
engine.LANG="it"
engine.PATHS={
 "Latin puritas first, documented Italian-authority route regardless of immediate English or French borrowing":"counterfactual:it:pur:latin-pivot:puritas",
 "Direct English transmission preserving donor 12908 assigned first -itan":"counterfactual:it:pur:english-pivot:puritan",
}
db=engine.read(root/"index.sqlite")
assert db.execute("select model_id from binding where membership_id='et11:membership:12908'").fetchone()==("stage643:model:pur:en:english-pivot:puritan",)
assert db.execute("select model_id from binding where membership_id='et11:membership:12937'").fetchone()==("stage643:model:pur:fr:latin-pivot:puritas",)
with tempfile.TemporaryDirectory() as t:
  stage=Path(t)
  for n in ("rank","index.sqlite","remaining.jsonl.gz"):
    (stage/n).symlink_to(root/n)
  for n in ("extended-outside.jsonl.gz","extended-ceilings.jsonl.gz","documentary-outside.jsonl.gz"):
    (stage/n).symlink_to(ext/n)
  d=engine.run(stage,owner,freq,pack)
d["historical_primary_references"]={
 "italian_exact_adherent_via_english_and_latin_puritas":"https://www.treccani.it/vocabolario/puritano/",
 "italian_exact_adherent_via_french_probably_english_and_latin_puritas":"https://dizionario.internazionale.it/parola/puritano",
 "italian_exact_doctrine_from_adherent":"https://www.treccani.it/vocabolario/puritanesimo/",
 "direct_english_lexicography_latin_puritas_before_an":["https://ahdictionary.com/word/search.html?q=puritan","https://www.oxfordlearnersdictionaries.co.uk/definition/english/puritan_2"],
 "english_citation_in_prior_binding_rechecked_probably_purity":["https://www.etymonline.com/word/Puritan"],
 "swedish_historical_lexicography_explicit_english_donor_alternative_purus_or_puritas":"https://svenska.se/?activeTab=saob&id=9495344&q=puritan",
 "french_lexicography_puritas":"https://www.cnrtl.fr/etymologie/puritain",
}
d["verified_recipient_scopes"]=[
 {"scope":"et11:membership:12966","noun":"puritano","meaning":"Historical religious adherent, De Mauro 1b; not colloquial rigid moralist."},
 {"scope":"et11:membership:12967","noun":"puritanesimo","meaning":"Historical religious doctrine or movement, Treccani 1; derives from puritano (English puritanism can serve as comparator), not generic strictness."},
]
d["claim"]="Italian recipient references expressly derive the exact donor through puritas, as do the donor-language AHD and Oxford; this is not an inference from the word's religious meaning. Etymonline, cited in the legacy EN route, now reports probable derivation from purity and connects purity to puritas. However exact EN donor 12908 is already bound to -itan in this build and actual French 12937 to -itas; direct English borrowing cannot inherit conflicting first formative consistently by fiat. SAOB's historical etymology explicitly reports two alternatives from Latin purus or puritas for the English-corresponding naming history. Keep two model partitions conditional, without changing either actual donor route. No actual model, membership, association or protected decision is changed."
d["database_writes"]=0
outfile.write_bytes(gzip.compress((json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
