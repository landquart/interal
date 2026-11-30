"""Reproduce the local source-byte receipt; no access to held-out data."""
import gzip, hashlib, json, pathlib, sys, unicodedata
here = pathlib.Path(__file__).parent
manifest = json.loads((here / "native-verification.json").read_text())
selection = []
for line in (here / "native-selection.tsv").read_text().splitlines():
    i, lang, lemma, edition, n, slot, h = line.split("\t")
    selection.append((i, lang, lemma, edition, int(n), int(slot), h))
assert len(selection) == manifest["selectedReadings"]
records = {}
receipts = []
for a, file in zip(manifest["archives"], sys.argv[1:3], strict=True):
    edition = a["edition"]
    with open(file, "rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == a["archiveSHA256"]
    wanted = {n:h for _,_,_,ed,n,_,h in selection if ed == edition}
    with gzip.open(file, "rb") as f:
        for n,b in enumerate(f, 1):
            if n in wanted:
                assert hashlib.sha256(b.rstrip(b"\r\n")).hexdigest() == wanted[n]
                records[edition,n] = json.loads(b)
    assert n == a["physicalLines"] and len(wanted) == a["checkedRecords"]
    assert all((edition,n) in records for n in wanted)
    receipts.append(dict(edition=edition,archiveSHA256=a["archiveSHA256"],physicalLines=n,checkedRecords=len(wanted)))
rows = []
for i,lang,w,e,n,s,h in selection:
    r=records[e,n]
    assert r.get("lang_code")==lang and unicodedata.normalize("NFC",r["word"])==w
    sense=r["senses"][s]
    assert sense.get("glosses") and not sense.get("form_of") and "form-of" not in sense.get("tags",[])
    rows.append(dict(id=i,language=lang,lemma=w,edition=e,line=n,slot=s,rawSHA256=h,pos=r.get("pos"),gloss=sense["glosses"],etymology=r.get("etymology_texts",r.get("etymology_text")),exampleCount=len(sense.get("examples",[]))))
data=(json.dumps(dict(schema="stage46-native-reading-receipt/1",archives=receipts,rows=rows),ensure_ascii=False,indent=2)+"\n").encode()
assert hashlib.sha256(data).hexdigest()==manifest["receiptSHA256"]
with open(sys.argv[3],"xb") as f:f.write(data)
print("Native source receipt verified:", len(rows), manifest["receiptSHA256"])
