"""Verify documentary handoffs on known development scopes; do not mutate the registry."""
from collections import defaultdict
from pathlib import Path
import gzip, hashlib, json, sqlite3
from reopen_classical_model_chains import E,H

W=Path(__file__).resolve().parent
HEAD="22f6ca9f42f0aa767d9aa996abe39d841bfc007f"
PINS={
"en":("../interal641/kaikki/en.gz","4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"),
"its":("../interal641/kaikki/it.gz","edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63"),
"it":("../review-inputs/stage641-native-sources/it-native.gz","075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80"),
"es":("../review-inputs/stage641-native-sources/es-native.gz","206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"),
}
# Scope, family, exact modern word, POS, edition, line, slot, raw line SHA, first component, Latin node, publisher.
CASES=[
(9133,"pon","component","noun","en",21658,0,"d663c1108c5e617afccccc993c23c3f816923cb0c9643ae309cff110768eba38","con-","n9647","https://www.ahdictionary.com/word/search.html?q=component"),
(9134,"pon","compose","verb","en",16790,7,"8287099fad13bf723e2dcf4f0359b6eec53114f96f06ad025a3b54d55c4b071d","con-","n9647","https://www.ahdictionary.com/word/search.html?q=compose"),
(9136,"pon","deposit","noun","en",9770,2,"4058670d779add9171d36ea29454b6f92e2e38309b71d38dd601e1d533c3f8d8","de-","n13201","https://www.ahdictionary.com/word/search.html?q=deposit"),
(9137,"pon","expose","verb","en",12662,0,"9110b70a87e5d334863073341d9e474f2930e40b4003e99d569aa47ce86006b8","ex-","n17092","https://www.ahdictionary.com/word/search.html?q=expose"),
(9139,"pon","impose","verb","en",8566,0,"5b91b1e654c5444a7f8c8f875180a6d49222d98be439fa8dde009a835e4703f9","in- (spatial)","n21980","https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=37"),
(9142,"pon","propose","verb","en",46798,0,"a6f53307269358753a9032b916f6e9cc14c37e922b4118412f8f353891434ba2","pro-","n38930","https://ahdictionary.com/word/search.html?id=P5652100"),
(9149,"pon","opponent","noun","en",189712,0,"308d217beb57ffd4db9d67b367aac145a002f5d53d04c1d1f5e786e06cd53e85","ob-","n32806","https://ahdictionary.com/word/search.html?q=opponent"),
(2570,"cert","certezza","noun","its",21434,0,"76596a8b16b73a42f3fe2532663efd18a741a8efd2078de1bf4b9aa449d47d73","-ezza",None,"https://www.treccani.it/vocabolario/certezza/"),
(7731,"mon","ammonire","verb","it",111292,0,"3930dd5f6493d9a1c18b0700562d2584c24ff8273810f8abba465b91a1d838dd","ad-","n913","https://www.treccani.it/vocabolario/ammonire/"),
(7737,"mon","ammonimento","noun","its",214128,1,"001bd70b2f3182b692b88bcdd8443ef45f8e02e545bfbb5fb565ec3e4b11f54b","ad-","n913","https://www.treccani.it/vocabolario/ammonimento/"),
(2707,"civ","civilizzare","verb","its",202249,0,"0f4b0fce526d2feab69622df5c5a8e4d0aa64015649048e14b3ed043b81a588c","civilis (-ilis)","n8460","https://www.treccani.it/vocabolario/civilizzare/"),
(2706,"civ","civilizzazione","noun","it",414620,0,"40a20fc9525e3bc4ba3b3b5e2e0e91a4bc11231914d03da889f812d1fa7679e9","civilis (-ilis)","n8460","https://www.treccani.it/vocabolario/civilizzazione/"),
(10565,"sequ","secuela","noun","es",36875,0,"4261bdb0f84dfeccf0adcd8fbcf1ce407467712b7d39cff5ba79e53c57650544","sequela (-ela)","n43811","https://dle.rae.es/secuela"),
]

def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

if __name__=="__main__":
    base=(W/"../interal641/snapshot/base.sqlite").resolve()
    assert digest(base)=="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
    db=sqlite3.connect(base.as_uri()+"?mode=ro",uri=True)
    by=defaultdict(dict)
    for row in CASES:
        by[row[4]][row[5]]=row
    records=defaultdict(list)
    latin=(W/"../review-inputs/stage641-native-sources/lewis-short.xml").read_bytes()
    assert hashlib.sha256(latin).hexdigest()=="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
    nodes={n[1].decode():(H.search(n[0])[1].decode(),hashlib.sha256(n[0]).hexdigest()) for n in E.finditer(latin)
           if n[1].decode() in {r[9] for r in CASES}}
    for edition, rows in by.items():
        path,pin=PINS[edition]
        assert digest(W/path)==pin
        with gzip.open(W/path,"rb") as f:
            for no,raw in enumerate(f,1):
                if no not in rows:
                    continue
                i,family,word,pos,_,_,slot,h,first,anc,url=rows[no]
                o=json.loads(raw)
                assert hashlib.sha256(raw).hexdigest()==h and (o["word"],o["pos"])==(word,pos)
                scope=f"et11:membership:{i}"
                archive=db.execute("select family,language,word,lexeme_id,sense_id,status,payload from archival_diagnostic where id=? and split='development'",(scope,)).fetchone()
                lang="it" if edition=="its" else edition
                assert archive[:3]==(f"et11:family:{family}",lang,word) and archive[5]=="derivative_working_only"
                gloss=json.loads(archive[6])["gloss"]
                native=o["senses"][slot]["glosses"]
                records[2 if edition=="en" else 4].append(dict(scope=scope,family=archive[0],language=lang,word=word,POS=pos,
                   lexeme=archive[3],sense=archive[4],archived_gloss=gloss,native_gloss=native,
                   independent_dictionary=url,native_locus=[pin,no,slot,h],first_component_lead=first,
                   classical_locus=[anc,*nodes[anc]] if anc else None,development_only=True))
                if no==max(rows):
                    break
    assert (len(records[2]),len(records[4]))==(7,6)
    for stream,p in records.items():
        (W/f"eight-stream-{stream}-source-pinned-model-packet.json").write_text(json.dumps(dict(parent_sha=HEAD,
          records=sorted(p,key=lambda r:r["scope"]),registry_integration_pending=True,production_changed=False,
          wording_note="Specific scope, slot and source verified; component notation in this handoff is not a canonical model key."),
          sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print({k:len(v) for k,v in records.items()})
