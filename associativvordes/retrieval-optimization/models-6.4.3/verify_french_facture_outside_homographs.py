"""Confirm billing derivatives separately from the craft/manufacture homograph."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load
from verify_manufactura_recipient_cohort import editorial
from verify_factura_recipient_cohort import FR0,FR1
from verify_french_independent_prefix_outside_competitors import FR_PIN

NAME="french-facture-outside-exact-commercial-homographs"
MODEL="stage643:model:fac:fr:latin-pivot:factura"
N={
 "facturation":(140130,"noun","invoicing, billing","facturer","d7b5541b30fcc47b50069fa72e732043adedd73bb1efe3e5b306b436153cbcc8","https://www.dictionnaire-academie.fr/article/A9F0063",("Dérivé de facturer","d’établir une ou plusieurs factures")),
 "facturette":(247026,"noun","credit card slip (for old-style credit cards that require a signature)","facture","72e336f80a348604d97866347a825b9c247a61c77b61e5fb898ea9070f293044","https://www.larousse.fr/dictionnaires/francais/facturette/32629",("carte de crédit","reçu remis par le commerçant au client")),
 "facturier":(247027,"noun","invoice clerk","facture","6746a69c996023b5a97d9c0895fcde3fbede94c2c2081e4dbd3d6675e35655bb","https://www.dictionnaire-academie.fr/article/A9F0067",("Dérivé de facture II","Personne chargée d’établir les factures")),
 "surfacturation":(279515,"noun","overbilling","facturation","90196a2f08cf79c6bf833c2eb2072460b4ce7fb0c86df285c2fd7a19f65515ff","https://www.larousse.fr/dictionnaires/francais/surfacturation/75700",("Facturation d'un bien ou d'un service","plus élevée que son coût réel")),
 "facturer":(246996,"verb","to charge, invoice, bill","facture","89e4d0ffd3114961db7ad116f5176a1ea1753cb9d8395d365203e02d7419fad2","https://www.cnrtl.fr/etymologie/facturer",("1616 « fabriquer, faire »","Dérivé de facture II")),
}

def run(w,fr,editors,parents):
    if digest(fr)!=FR_PIN:raise ValueError("fixed native edition differs")
    controls=[editorial(*c,parents) for c in (FR0,FR1)]
    rx=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(t.encode() for t in N)+rb')"')
    rows=defaultdict(list)
    with gzip.open(fr,"rb") as f:
        for i,line in enumerate(f,1):
            if not rx.search(line):continue
            d=json.loads(line);word=d.get("word")
            if word in N and d.get("lang_code")=="fr" and d.get("pos")==N[word][1]:
                senses=[(j,s.get("glosses")) for j,s in enumerate(d.get("senses",[])) if s.get("glosses") and not (s.get("form_of") or s.get("alt_of"))]
                if senses:rows[word].append((i,sha256(line).hexdigest(),senses,d))
    if i!=404127:raise ValueError("exact head census must scan complete source")
    observed={(a["word"],a["pos"]):a for a in load(w,"expanded-documentary-model-search","output_sha256") if a["model"]==MODEL}
    if set(observed)!={(word,z[1]) for word,z in N.items()}:
        raise ValueError("the candidate set no longer matches the five exact observed roles")
    proof=[]
    for word,(line,pos,gloss,parent,pin,url,cues) in N.items():
        witnesses=rows[word]
        if len(witnesses)!=1:raise ValueError("native homograph cannot be discarded: "+word)
        i,h,senses,d=witnesses[0]
        if (i,senses)!=(line,[(0,[gloss])]) or parent not in d.get("etymology_text",""):
            raise ValueError("exact native serving or (sense, POS) identity drift: "+word)
        route=observed[word,pos]
        if route.get("source_pin") not in (None,FR_PIN) or not any(a["pinned_line"]==i and a["raw_sha256"]==h and a["available_ordinary_reading_slots"]==[0] and a["normalized_parent"]==["fr",parent] for a in route.get("transitive_documentary_loci",[])):
            raise ValueError("candidate route must have same source and exact reading: "+word)
        publisher=editorial(word+".html",pin,url,cues,editors)
        # Facturer is documented for making in 1616, despite the modern
        # commercial-only native record. Do not remove the whole verb route.
        only=word!="facturer"
        proof.append(dict(model=MODEL,word=word,POS=pos,native_pin=FR_PIN,pinned_line=i,native_line_sha256=h,exact_slots=[0],expected_normalized_parent=["fr",parent],
            commercial_head="Académie facture II, from commercial facteur",
            documentary_use=gloss,publisher=[publisher,*controls],
            exclude_only_observed_exact_native_POS_from_this_model=only,
            retained_historical_creation_homograph=not only,
            no_membership_or_frequency_granted=True,production_changed=False))
    rec=dict(exact_observed_commercial_or_mixed=len(proof),exact_observed_commercial_nouns_outside_creation_model=sum(q["exclude_only_observed_exact_native_POS_from_this_model"] for q in proof),
        retained_historical_verb_routes=1,not_a_census_or_final_closure=True,production_changed=False,output_sha256=dump(w/(NAME+".jsonl.gz"),proof))
    (w/(NAME+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","fr","editors","parents"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.fr,a.editors,a.parents)
