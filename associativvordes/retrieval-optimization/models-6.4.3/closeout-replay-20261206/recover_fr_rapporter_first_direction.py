"""One exact restoration sense of French rapporter with the attested prior ad- step."""
from pathlib import Path
import sys
from recover import Batch

src,out=map(Path,sys.argv[1:])
b=Batch(src)
row=b.archive(9271)
assert row['gloss']=="Apporter une chose, la remettre au lieu où elle était."
assert row['locator']['source_record_id']=="9271"
docs=["https://www.dictionnaire-academie.fr/article/A9R0500","https://www.cnrtl.fr/etymologie/rapporter",
      "https://www.cnrtl.fr/etymologie/apporter","https://www.treccani.it/vocabolario/apportare/"]
b.use(9271,"port:fr:prefix:direction:ad","ad-",dict(publisher=docs[0],documentary_locators=docs,
    chain="Latin portare → ad- + portare / apportare → Old French apporter → re- + apporter / rapporter",
    reason="Exact physical bringing back to its original place equals Académie I.2. Académie derives rapporter from apporter; TLFi confirms re- + apporter and attests the exact physical French trajectory from Latin apportare. Treccani explicitly decomposes the Latin etymon as directional ad- plus portare. Re- is later, and neither the borrowed report branch nor unrelated figurative senses are assigned."))
b.write(out,1)
