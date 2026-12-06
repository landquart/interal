"""Preserve the nominal Spanish first component for two exact recipient readings."""
from pathlib import Path
import sys
from recover import Batch, I, P

src, out = map(Path, sys.argv[1:])
b = Batch(src)
component = "acción:lexical_compound"
model = "inter:es:native-compound:acción"
root = b.c.execute("SELECT b.model_id,l.word FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.id=?", (I(403),)).fetchone()
assert root == (P+model, "interacción")
thesis = "https://tesisenred.net/bitstream/handle/10803/688895/tmbrj_20230329.pdf?isAllowed=y&sequence=1#page=111"
dle = "https://dle.rae.es/interactivo"
crit = "https://digibug.ugr.es/handle/10481/62202"
source = {
  415: ("1.a. adj. Que procede por interacción.", dle,
        "M. Begoña Ramos Jiménez, Universitat de Girona thesis Perspectiva diacrónica de la prefijación locativa intermedia del español (2022), Table 3.1 and footnote 46, documents the exact Spanish reciprocal reading as interacción (1928) to interactivo (1953), thus inheriting the documented first element acción. The Anglicism study treats computer-mediated examples; its use does not override the exact 1.a. general reading."),
  416: ("interactivity", "https://dle.rae.es/interactividad",
        "Exact abstract quality noun; DLE 24 relates it to interactivo. The same diachronic corpus sequence lists interactividad in 1986 after earlier interacción and general interactivo. Both the exact definition and chronological record witness this family model; the later abstract suffix is not the first relative to inter.")
}
for scope,(gloss,publisher,reason) in source.items():
    exact=b.archive(scope)
    assert exact["gloss"].startswith(gloss) and exact["locator"]["source_record_id"]==str(scope)
    b.use(scope,model,component,dict(publisher=publisher,documentary_locators=[publisher,thesis,dle,crit],
            corpus_loci="Ramos Jiménez Table 3.1, pp. 90–91, footnote 46",reason=reason),witness=403)
b.write(out,2)
