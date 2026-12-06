"""One exact project-completion use of finaliser; two recorded routes share finalis."""
from pathlib import Path
import sys
from recover import Batch, I, P

src,out=map(Path,sys.argv[1:])
b=Batch(src)
d=b.archive(4239)
assert d['gloss']=="Terminer une tâche administrative, un projet, etc."
assert d['locator']['source_record_id']=="4239"
for n,mid in [(4230,"fin:fr:latin-pivot:finalis"),(4212,"fin:en:latin-pivot:finalis")]:
    row=b.c.execute("SELECT b.model_id,m.payload FROM binding b JOIN membership m ON m.id=b.membership_id WHERE m.id=?",(I(n),)).fetchone()
    import json
    assert row[0]==P+mid and json.loads(row[1])['documented_first_component']=='-alis'
docs=["https://usito.usherbrooke.ca/d%C3%A9finitions/finaliser",
      "https://vitrinelinguistique.oqlf.gouv.qc.ca/22682/les-emprunts-a-langlais/emprunts-morphologiques/finaliser-et-finalisation-emprunts-acceptables",
      "https://www.dictionnaire-academie.fr/article/A9F0806",
      "https://www.etymonline.com/word/finalize"]
b.use(4239,"fin:fr:latin-pivot:finalis","-alis",dict(publisher=docs[0],documentary_locators=docs,
    earliest_attested_component_converges=True,
    chain_hypotheses=["finis → finalis → final (FR) → finaliser",
                      "finis → finalis → final (EN) → finalize; phonological/morphological French adaptation"],
    reason="Exact completion of a project, not the older specialized teleological sense. Usito sense II and OQLF explicitly document the influence of English finalize for this exact use. Whether counted as French morphological adaptation or influence on a native final formation, both supply finalis from finis before -iser/ize. The approved English finalize and French final model witnesses agree; no choice of donor mechanism is promoted."),
    witness=4230)
b.write(out,1)
