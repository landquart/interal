"""Nonbinding HERED morphologies for the two exact Italian scopes, no database writes."""
from pathlib import Path
import tempfile
import gzip
import json
import sys
import audit_es_asimil_compound_history_sensitivity as engine

root, ext, owner, freq, pack, outfile = map(lambda x:Path(x).resolve(),sys.argv[1:])
engine.ROWS={
 "et11:membership:5313":("ereditare","et11:lexeme:5313","et11:sense:5313"),
 "et11:membership:5316":("ereditabile","et11:lexeme:5316","et11:sense:5316"),
}
engine.FAMILY="et11:family:hered"
engine.LANG="it"
engine.PATHS={
 "ThLL via hereditas, first -itas":"stage643:model:hered:it:latin-pivot:hereditas",
 "Direct heres through hereditare, first verbal formation":"counterfactual:it:hered:latin-pivot:hereditare",
}
with tempfile.TemporaryDirectory() as t:
  stage=Path(t)
  for n in ("rank","index.sqlite","remaining.jsonl.gz"):
    (stage/n).symlink_to(root/n)
  for n in ("extended-outside.jsonl.gz","extended-ceilings.jsonl.gz","documentary-outside.jsonl.gz"):
    (stage/n).symlink_to(ext/n)
  d=engine.run(stage,owner,freq,pack)
d["historical_primary_references"]={
 "italian_exact_inherit_verb":"https://www.treccani.it/vocabolario/ereditare/",
 "italian_exact_inheritable_adjective":"https://www.treccani.it/vocabolario/ereditabile/",
 "first_path_published_ThLL_col_2643_lines_52_55":"https://publikationen.badw.de/en/000924312/000924312%5BCC%20BY-NC-ND%5D%7BThLL%20vol.%2006%2C3%20col.%202389%E2%80%932780%20%28h%E2%80%93hieranthemis%29%7D.pdf#page=131",
 "first_path_new_Lenardt_Vienna_2019_section_14_page_100":"https://services.phaidra.univie.ac.at/api/object/o%3A1351212/download#page=100",
 "second_path_new_Nortes_Falls_AFA_XXIV_XXV_191_item_303_note_72":"https://ifc.dpz.es/recursos/publicaciones/04/28/02nortes.pdf#page=177",
 "second_path_prior_Gaffiot_dictionary":"https://fr.wikisource.org/wiki/Page:Gaffiot_-_Dictionnaire_illustr%C3%A9_Latin-Fran%C3%A7ais.djvu/750",
}
d["verified_recipient_scopes"]=[
 {"scope":"et11:membership:5313","word":"ereditare","meaning":"avere in eredità, legal receive by inheritance; not dependent on the later genetics use"},
 {"scope":"et11:membership:5316","word":"ereditabile","meaning":"inheritable; Treccani ‘Che può essere ereditato, che può passare in eredità’, transparently ereditare + -abile. The adjective takes the same older family branch in both cases."},
]
d["claim"]="New independently digitized primary publications support opposed historical derivational branches. Nortes Falls item 303 explicitly traces the same legal hereditāre 'heredar' to noun hērēs and confirms exact Salvian 5th-century 'heredar de' plus legal diploma uses in 1060 and 1098 (n.72). Lenardt §14 explicitly calls *hereditare derived from HEREDITAS while reconstructing Ibero-Romance nominal progeny; this supports the published ThLL genealogy but is not Italian transmission proof by itself. Neither source refutes the other's derivational analysis. Mandatory early first component remains open; unrelated French heritage case is unchanged."
d["database_writes"]=0
outfile.write_bytes(gzip.compress((json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode(),mtime=0))
