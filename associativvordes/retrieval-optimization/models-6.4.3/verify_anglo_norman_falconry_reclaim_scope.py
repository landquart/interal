"""Fence the published Anglo-Norman falconry noun from the English verb homograph."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from lxml import html
import json,re,sqlite3,zlib
from audit_georges_1913_exact_absent_donors import PIN as GEO,PUB as UZH,literal_key,exact_article_slices
from audit_med_index_documentary_candidates import PIN as MAPPIN,PUB as MED
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin

PIN="7a61959030bc00485ab9101fb557025e2dc796802f1ab6c1953144e911f88b63"
SOURCE="https://anglo-norman.net/entry/recleim"
SCOPE="et11:membership:2723"
STABLE="stage643:model:clam:en:prefix:back:re"
def run(w,entry,georges,med,lewis):
    if (digest(entry),digest(georges),digest(med),digest(lewis))!=(PIN,GEO,MAPPIN,LS_PIN):
        raise ValueError("input publisher source bytes changed")
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")[SCOPE]
    x=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")[SCOPE]
    if (x["word"],x["family"],x["language"],h["archived_pos"],h["native_locus"][1],h["latin_mention_sequence"][0]["key"])!=("reclaim","et11:family:clam","en","noun",102063,"reclamo") or x["documented_model"] not in (None,STABLE) or x["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or x.get("owner_derivative_rank_exclusion"):
        raise ValueError("archive has a different exact lexical scope or existing model")
    if x["gloss"]!="The calling back of a hawk.":raise ValueError("expected the exact falconry action noun")
    document=html.fromstring(entry.read_bytes())
    rows=document.xpath('//*[@id="entryTitle"]')
    label=document.xpath('//*[@id="id2"][@class="trans"]')
    if len(rows)!=1 or not rows[0].text_content().startswith("reclaim ") or len(label)!=1 or label[0].text!="(act of) recalling a hawk":
        raise ValueError("independent original edition doesn't confirm the exact historical action meaning")
    anc=[a.text for a in document.xpath('//a[contains(@class,"sig|FEW")]') if a.text=="reclamare"]
    if len(anc)!=1 or len(document.xpath('//a[contains(@class,"sig|MED target|36175 loc|")]'))!=1:
        raise ValueError("no independently linked noun or ancestor")
    ally=next((i for i,s in enumerate(med.read_text().splitlines(),1) if s=="[MED36175] reclaim(e, n. --> reclaim"),None)
    if ally is None or document.xpath('//a[contains(@class,"sig|MED target|36176 loc|")]'):
        raise ValueError("link does not exclusively match the historical noun")
    with sqlite3.connect(georges.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as c:
        data=c.execute("select word from words where word_id=42606").fetchone()
        if not data or literal_key(data[0])!="reclamo":raise ValueError("historical verb not independently printed")
        art=exact_article_slices(c,{42606},54743)[42606][-1]
    clamo,=[m[0] for m in E.finditer(lewis.read_bytes()) if m[1]==b"n8478"]
    if latin(H.search(clamo)[1].decode())!="clamo":raise ValueError("our exact earlier root locator changed")
    row=dict(archive_id=SCOPE,word="reclaim",language="en",family=x["family"],lexeme=x["lexeme"],sense=x["sense"],
      exact_archive_POS="noun",first_component="re-",stable_model=STABLE,membership_unchanged=True,frequency_transferred=False,
      other_noun_and_verb_readings_not_modified=True,production_changed=False,
      reference=[[SOURCE,"falconry action noun","id2",PIN],[MED,"MED36175",ally,MAPPIN],[UZH,42606,art],
                 [LS_URL,"n8478",sha256(clamo).hexdigest()],["pinned_exact_native_scope",h["native_locus"]]],
      decision_reason="The exact Anglo-Norman action noun independently links the historical noun in Middle English and the Latin reclamare root. The returning action supports the back-reading of re- here only, not the present-day protest verb or the separately lexicalized bait.")
    s="anglo-norman-falconry-exact-branches"
    receipt=dict(exact_scopes=1,excluded_homographic_verb=True,unit_frequency_inferred=False,production_changed=False,
                 output_sha256=dump(w/(s+".jsonl.gz"),[row]))
    (w/(s+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","entry","georges","med","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.entry,a.georges,a.med,a.lewis)
