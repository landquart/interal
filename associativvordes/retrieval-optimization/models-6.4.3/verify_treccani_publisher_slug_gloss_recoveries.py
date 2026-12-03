"""Verify the exact original Treccani article behind a differently encoded or numbered slug."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from lxml import html
from collections import Counter
import gzip,json
from inventory_model_frequency_scopes import dump,digest
from reopen_classical_model_chains import LS_URL,LS_PIN,E,H
from verify_english_gcide_first_models import load

CASES={
 "8859":("pendolo","pendolo2","маятник","pend","-ulus","pendulus",("pèndolo2 s. m.","[dal lat. pendŭlus","solido girevole intorno a un asse fisso"),("n34486",)),
 "11196":("stabilità","stabilita","resistere a forze","st","-bilis","stabilis",("stabilità s. f.","der. di stabĭlis","capace di resistere a forze e sollecitazioni esterne"),("n45206","n45207")),
 "12455":("verità","verita","правда, истина","ver","-itas","ueritas",("verità s. f.","lat. vērĭtas","Carattere di ciò che è vero"),("n50557",)),
 "10941":("sonorità","sonorita","звучность, сила","son","-or","sonor",("sonorità s. f.","der. di sonorus","Qualità di ciò che è sonoro"),("n44724","n44727")),
}
def run(w,cache,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("classical head edition changed")
    ls={}
    for m in E.finditer(lewis.read_bytes()):
        i=m[1].decode()
        if i in {x for c in CASES.values() for x in c[-1]}:ls[i]=[m[0],sha256(m[0]).hexdigest(),H.search(m[0])[1].decode()]
    for i,marker in (("n34486",b"<etym>pendeo</etym>"),("n45207",b"<etym>stabilis</etym>"),("n50557",b"<etym>verus</etym>"),("n44727",b"<etym>sonor</etym>")):
        if marker not in ls[i][0]:raise ValueError("exact earlier intermediate is not documented")
    a={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    raw=gzip.decompress((w/"archive-model-article-options.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=json.loads((w/"archive-model-article-receipt.json").read_text())["uncompressed_sha256"]:raise ValueError("exact original head archive changed")
    article={q["archive_id"]:q for q in map(json.loads,raw.splitlines())}
    rows=[]
    for i,(word,slug,gl,f,c,pivot,expected,lewis_ids) in CASES.items():
        k="et11:membership:"+i;r=a[k];m=f"stage643:model:{f}:it:latin-pivot:{pivot}"
        if (r["word"],r["family"],r["language"],r["authority"])!=(word,f"et11:family:{f}","it","exact_confirmed_archive_scope") or gl not in r["gloss"] or r["documented_model"] not in (None,m):
            raise ValueError(("archival lexical identity changed",i))
        native=article[k]["article_options"];native=[x for x in native if x["pos"]=="noun"]
        if len(native)!=1:raise ValueError(("not a uniquely pinned member part-of-speech X primary lexical head",i))
        url="https://www.treccani.it/vocabolario/"+slug+"/"
        body=(cache/(slug+".html")).read_bytes();d=html.fromstring(body)
        for n in d.xpath("//style|//script|//noscript"):n.drop_tree()
        text=" ".join(d.text_content().split())
        if d.xpath('//link[@rel="canonical"]/@href')!=[url] or not all(t in text for t in expected):
            raise ValueError(("original recognized Italian dictionary article or meaning changed",i))
        reference=[[url,sha256(body).hexdigest(),sha256(text.encode()).hexdigest()],
                   [LS_URL,[[j,*ls[j][1:]] for j in lewis_ids]],[native[0]["pin"],native[0]["line"],native[0]["raw_sha256"]]]
        rows.append(dict(archive_id=k,word=word,language="it",family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
          exact_archive_POS="noun",first_component=c,stable_model=m,reference=reference,
          decision_reason="Numbered or ASCII/transliterated true publisher URL supports the precise original archival meaning and the separately attested formative ancestor.",
          production_changed=False,membership_unchanged=True,frequency_transferred=False))
    n="treccani-primary-canonical-slug-branches"
    z=dict(new_word_histories=len(rows),by_language=dict(Counter(x["language"] for x in rows)),production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),rows))
    (w/(n+"-receipt.json")).write_text(json.dumps(z,sort_keys=True,indent=2)+"\n");print(z)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","cache","lewis"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache,a.lewis)
