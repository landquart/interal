"""Rebind exact French régiment 'regiment', separate from Older French regimen branch."""
from pathlib import Path
import sys
import json

from recover import Batch, I, source

NATIVE_SHA="33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c"
NATIVE_ROW="2041c8b1f36210be6fbc9adac25d438c11aef1f35ea5f1986846a04e5308d16e"
NATIVE_LINE=308239
LINKS={
 "target_sense_separated_from_older_french_descendants":"https://www.cnrtl.fr/etymologie/r%C3%A9giment",
 "independent_exact_french_recipient":"https://www.dictionnaire-academie.fr/article/A9R1318",
 "exact_current_donor_and_older_loan":"https://www.duden.de/rechtschreibung/Regiment",
 "primary_latin_formation_vol_XI_2_column_736":"https://publikationen.badw.de/en/040453075/040453075%5BCC%20BY-NC-ND%5D%7BThLL%20vol.%2011%2C2%2C5%20col.%200657%E2%80%930784%20%28refodio%E2%80%93regnum%29%7D.pdf#page=40",
}
def run(root,native,out):
    b=Batch(root)
    d=b.archive(12945)
    assert (d["word"],d["gloss"],d["sense_id"])==("régiment","полк","et11:sense:12945")
    r,sha,trim=source(native,{NATIVE_LINE},NATIVE_SHA)[NATIVE_LINE]
    assert (r["lang_code"],r["pos"],r["word"],sha)==("fr","noun","régiment",NATIVE_ROW)
    assert r["senses"][0]["glosses"]==["Corps de troupe composé de plusieurs bataillons ou escadrons, et dont le chef est un colonel."]
    assert not r["senses"][0].get("form_of") and not r["senses"][0].get("alt_of")
    w,=b.c.execute("select m.payload from membership m join binding z on m.id=z.membership_id where m.id=?",(I(12930),)).fetchone()
    w=json.loads(w)
    assert (w["documented_model"],w["word"],w["gloss"],w["documented_first_component"])==(
        "stage643:model:reg:de:latin-pivot:regimentum","Regiment","полк","-mentum")
    records=dict(lemma=r["word"],original_line=NATIVE_LINE,source_edition_sha256=NATIVE_SHA,
        raw_sha256=sha,trimmed_raw_sha256=trim,sense_slots={0:r["senses"][0]["glosses"]},source_pos="noun",
        publisher=LINKS["target_sense_separated_from_older_french_descendants"],
        documentary_locators=list(LINKS.values()),primary_sources=LINKS,
        reason=("The exact fixed French military noun is the separate TLFi II borrowing from documented German Regiment, also named as the donor by the Académie. The pinned historical German witness is the same military reading and its own current lexicography traces it to Late Latin regimentum. In ThLL XI.2 col.736 the Latin word is explicitly from regere, with regimen cited as a comparison, not as the listed base (and regimen itself is separately derived from regere). Accordingly the first lexical formative of the German-transmitted exact noun is -mentum. TLFi's account through regimen applies to its separate older French branch I and cannot overwrite the independently documented German-mediated branch. Figurative and historical abstract readings retain their prior distinct treatment."))
    b.use(12945,"reg:fr:latin-pivot:regimentum","-mentum",records,witness=12930)
    b.write(out,1)
if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
