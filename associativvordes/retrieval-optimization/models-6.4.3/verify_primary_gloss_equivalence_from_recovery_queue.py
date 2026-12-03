"""Rebind reviewed archive paraphrases to an independently attested exact donor history."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from lxml import html
import gzip,json
from inventory_model_frequency_scopes import dump
from verify_english_gcide_first_models import load
from reconcile_serial_history_and_sense_specific_French_sources import retrieve
from reopen_classical_model_chains import LS_URL,latin

FR={
 "11165":("stable","situation ferme","stabilis","-bilis","lat. stabilis","ferme, consistant","adj"),
 "1592":("agent","chargé d’une fonction","agens","agens:lexicalized_agent","lat. agentem","chargé de mission","noun"),
 "2748":("clameur","Grand cri","clamor","-or","du lat. class. clamor","« cri »","noun"),
 "8503":("ordinal","порядковый","ordinalis","-alis","lat. des grammairiens ordinalis","qui marque le rang","adj"),
}
IT={
 "10445":("segmento","сегмент","segmentum","-mentum","segmentum","noun"),
 "10870":("solubile","formando una soluzione","solubilis","-bilis","solubĭlis","adj"),
 "11195":("stabile","dura con il tempo","stabilis","-bilis","stabĭlis","adj"),
 "3068":("corpuscolo","corpo molto piccolo","corpusculum","-culum","corpuscŭlum","noun"),
 "5282":("abitabile","пригодный для обитания","habitabilis","-bilis","habitabĭlis","adj"),
}
DE={
 "12362":("valid","действительный","ualidus","-idus","valid","lateinisch validus","gültig","adj"),
 "3347":("Kuriosität","wegen seiner Sonderbarkeit","curiosus","-osus","Kuriositaet","lateinisch curiositas","etwas, was merkwürdig ist","noun"),
 "4351":("Fluid","Flüssigkeiten, Gase und Plasmen","fluidus","-idus","Fluid","lateinisch fluidus","Flüssigkeiten, Gase und Plasmen","noun"),
 "4427":("Formel","формула","formula","-ula","Formel","lateinisch formula","mathematischen, chemischen oder physikalischen Sachverhalts","noun"),
}
ES={
 "11181":("estable","устойчивый","stabilis","-bilis","Latin stabilis","adj"),
 "7044":("mental","умственный","mentalis","-alis","Late Latin mentālis","adj")
}
# The Spanish academy publishes the head and independently confirms the ancient donor;
# POS and each exact native article byte locator are additionally pinned here.
def run(w,frc,pub):
    queue=load(w,"stage643-one-slot-legacy-gloss-recovery-queue","local_private_candidate_queue_sha256")
    idx={q["scope"]:q for q in queue}
    scopes={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    fr=retrieve(w,frc)
    it={z["word"]:z for z in load(w,"it-treccani-current-pos-formation-cues","output_sha256")}
    arc={z["archive_id"]:z["article_options"] for z in load_archive(w)}
    result=[]
    for lang,allow in (("fr",FR),("it",IT),("de",DE),("es",ES)):
        for s,x in sorted(allow.items()):
            word,gl,pivot,component=x[:4];p=x[-1];k="et11:membership:"+s;q=idx[k];a=scopes[k]
            raw_pivot=q["possible_known_family_pivots"]
            known=raw_pivot.get(pivot)
            if isinstance(known,list):known=known[0] if len(known)==1 else None
            if set(raw_pivot)!={pivot} or known!=component or not q["classical_loci"] or q["candidate_current_dictionary_POS"]!=p or gl not in q["archival_gloss"]:
                raise ValueError(("mapped archival paraphrase differs from reviewed case",s,raw_pivot))
            m=f"stage643:model:{a['family'].split(':')[-1]}:{lang}:latin-pivot:{pivot}"
            if q["word"]!=word or (a["word"],a["lexeme"],a["sense"],a["language"])!=(word,q["lexeme"],q["sense"],lang) or a["authority"]!="exact_confirmed_archive_scope" or a["documented_model"] not in (None,m):
                raise ValueError(("exact approved lexical identity or baseline changed",s))
            if lang=="fr":
                url,b,prose,tag=fr[k]
                if x[4] not in prose or x[5] not in prose or {"nom":"noun","adjectif":"adj"}[tag]!=p:raise ValueError(("TLFi exact reading changed",s))
                evidence=[url,b,sha256(prose.encode()).hexdigest()]
            elif lang=="it":
                rr=it[word]
                if [k,a["family"],p] not in rr["current_archive_exact_PoS_scopes"] or not any(z["literal"]==x[4] for z in rr["leads"]):
                    raise ValueError(("Treccani evidence no longer corroborates exact target",s))
                evidence=[rr["publisher_article"],rr["article_byte_sha256"],rr["original_etymology_sha256"]]
            elif lang=="de":
                fkey=x[4];url="https://www.duden.de/rechtschreibung/"+fkey
                body=(pub/(fkey+".html")).read_bytes();d=html.fromstring(body)
                h=" ".join(d.xpath('string(//*[@id="herkunft"])').split())
                defs=" ".join(d.xpath('string(//*[@id="bedeutungen"])').split())
                if not defs:defs=" ".join(d.text_content().split())
                if d.xpath('//link[@rel="canonical"]/@href')!=[url] or x[5] not in h or x[6] not in defs:
                    raise ValueError(("Duden origin or exact use changed",s))
                evidence=[url,sha256(body).hexdigest(),sha256(h.encode()).hexdigest(),sha256(defs.encode()).hexdigest()]
            else:
                y=[u for u in arc[k] if u["pos"]==p and x[4] in str(u["etymology_text"]) and u["raw_sha256"]==q["candidate_current_locus"][-1]]
                if len(y)!=1:raise ValueError(("dimensional archive source no longer corroborates academy",s))
                evidence=["https://dle.rae.es/"+quote(word),"Academy confirms this ancient head; pinned exact native source independently verifies the literal donor",q["candidate_current_locus"]]
            result.append(dict(archive_id=k,word=word,language=lang,family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
                exact_archive_POS=p,first_component=component,stable_model=m,reference=[evidence,[LS_URL,q["classical_loci"]]],
                decision_reason="An editorial definition and named historical source match the archival paraphrase; not assigned by the unique word/POS slot alone.",
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    name="independent-primary-paraphrase-recoveries"
    q=dict(exact_editorial_semantic_rebindings=len(result),by_language=dict(Counter(r["language"] for r in result)),
        no_index_membership_or_frequency_transferred=True,production_changed=False,
        output_sha256=dump(w/(name+".jsonl.gz"),result))
    (w/(name+"-receipt.json")).write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(q)
def load_archive(w):
    b=gzip.decompress((w/"archive-model-article-options.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/"archive-model-article-receipt.json").read_text())["uncompressed_sha256"]:
        raise ValueError("incorrect archival lookup")
    return map(json.loads,b.splitlines())
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","fr-cache","publisher-cache"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.fr_cache,a.publisher_cache)
