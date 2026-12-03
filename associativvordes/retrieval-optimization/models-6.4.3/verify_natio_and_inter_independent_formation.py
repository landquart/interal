"""Separate an independently introduced inter- from later suffixes on nation."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,unicodedata
from inventory_model_frequency_scopes import dump
from reopen_classical_model_chains import LS_URL
from verify_english_gcide_first_models import load

M="https://www.merriam-webster.com/dictionary/"
R="https://dle.rae.es/"
D="https://www.duden.de/rechtschreibung/"
F="https://www.cnrtl.fr/"
T="https://www.treccani.it/vocabolario/"
# A None native marker means the earlier authoritative publisher identifies
# the borrowing or formation explicitly; a modern re-segmentation is not used.
N=[
 ("7903","en","national","имеющий отношение","adj","Middle French national",M+"national"),
 ("7908","en","nationality","Legal membership","noun","national + -ity",M+"nationality"),
 ("7909","en","nationalism","Nationalisme","noun","Borrowed from French nationalisme",M+"nationalism"),
 ("7910","en","nationalist","relating to nationalism","adj","national + -ist",M+"nationalist"),
 ("7916","en","nationally","the whole nation","adv","national + -ly",M+"national"),
 ("7931","de","Nationalismus","politische Ideologie","noun",None,D+"Nationalismus"),
 ("7938","de","nationalistisch","nationalist, nationalistic","adj","national + -ist- + -isch",D+"nationalistisch"),
 ("7968","es","nación","народ, племя","noun",None,R+"naci%C3%B3n"),
 ("7969","es","nacional","relating to a nation","adj","nación + -al",R+"nacional"),
 ("7974","es","nacionalidad","nationality","noun","nacional + -idad",R+"nacionalidad"),
 ("7975","es","nacionalismo","nationalism","noun","nacional + -ismo",R+"nacionalismo"),
 ("7976","es","nacionalista","nationalist","noun","nacional + -ista",R+"nacionalista"),
 ("7993","it","nazionalità","cittadinanza etnica","noun",None,T+"nazionalita/"),
 ("7994","it","nazionalismo","superiore alle altre nazioni","noun",None,T+"nazionalismo/"),
 ("8010","ru","национальность","Nationalité","noun",None,"https://gramota.ru/poisk?mode=slovari&query=%D0%BD%D0%B0%D1%86%D0%B8%D0%BE%D0%BD%D0%B0%D0%BB%D1%8C%D0%BD%D0%BE%D1%81%D1%82%D1%8C"),
]
I=[
 ("7917","en","international","International.","adj","inter- + national",M+"international"),
 ("7918","en","internationalism","cooperation between nations","noun","international + -ism",M+"internationalism"),
 ("7919","en","internationalize","To make something international","verb","international + -ize",M+"internationalize"),
 ("7936","de","international","entre plusieurs nations","adj",None,D+"international"),
 ("7959","fr","international","международный","adjectif","inter- + national",F+"definition/international"),
 ("7960","fr","internationalisme","Caractère, état","nom","international + -isme",F+"definition/internationalisme"),
 ("7981","es","internacional","international","adj",None,R+"internacional"),
 ("7982","es","internacionalismo","Condición o carácter de internacional","noun","internacional + -ismo",R+"internacionalismo"),
 ("8000","it","internazionale","entre plusieurs nations","adj",None,T+"internazionale/"),
 ("8001","it","internazionalismo","internationalism","noun",None,T+"internazionalismo/"),
]
def run(w):
    ar={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    book=gzip.decompress((w/"archive-model-article-options.jsonl.gz").read_bytes())
    if sha256(book).hexdigest()!=json.loads((w/"archive-model-article-receipt.json").read_text())["uncompressed_sha256"]:
        raise ValueError("the current pinned lexical and historical scope inputs changed")
    source={a["archive_id"]:a["article_options"] for a in map(json.loads,book.splitlines())}
    pos={a["scope"].split(":")[-1]:a["documented_model"] for a in ar.values()}
    if pos["7902"]!="stage643:model:nasc:en:latin-pivot:natio" or pos["7946"]!="stage643:model:nasc:fr:latin-pivot:natio":
        raise ValueError("expected independent earlier nation model missing")
    records=[]
    for group in (N,I):
        for i,l,v,g,p,mark,url in group:
            k="et11:membership:"+i;a=ar[k];sub="latin-pivot:natio" if group is N else "prefix:between:inter"
            m=f"stage643:model:nasc:{l}:{sub}"
            if (a["word"],a["language"],a["family"],a["authority"])!=(v,l,"et11:family:nasc","exact_confirmed_archive_scope") or g not in a["gloss"] or a["documented_model"] not in (None,m):
                raise ValueError(("archival reading/version drift",i,v,g,a["gloss"]))
            loc=[]
            if mark:
                for c in source.get(k,[]):
                    q=c.get("etymology_text") or ""
                    txt=" ".join(q) if isinstance(q,list) else q
                    if c["pos"]=={"nom":"noun","adjectif":"adj"}.get(p,p) and mark in unicodedata.normalize("NFC",txt):
                        loc.append([c["pin"],c["line"],c["raw_sha256"]])
                if not loc:raise ValueError(("literal chosen donor or prefix clause not found",i,mark))
            elif i=="8010":
                for c in source.get(k,[]):
                    q=c.get("etymology_text") or ""
                    if c["pos"]=="noun" and "национа́льный" in str(q) and "-ость" in str(q):
                        loc.append([c["pin"],c["line"],c["raw_sha256"]])
                if not loc:raise ValueError("exact Russian later suffix not corroborated")
            explanation=(
               "Source gives the noun nation or a still later named derivative of the same earlier Latin natio formation; the later local suffix is not separate."
               if group is N else "A source explicitly names independent inter- between nations, or a later derivative on that already proven formation. Do not merge the productive prefix into the unprefixed model.")
            records.append(dict(archive_id=k,word=v,language=l,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
                exact_archive_POS=p,first_component="-tio" if group is N else "inter-",stable_model=m,
                reference=[url,[LS_URL,"natio"],["pinned_native_article_loci",loc]],
                decision_reason=explanation,membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rec=dict(scoped_unprefixed_natio_lineage=len(N),scoped_independent_between_nations_lineage=len(I),
      existing_archival_models_not_replaced=True,production_changed=False,output_sha256=dump(w/"natio-and-inter-exact-scope-models.jsonl.gz",records))
    (w/"natio-and-inter-exact-scope-models-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)
