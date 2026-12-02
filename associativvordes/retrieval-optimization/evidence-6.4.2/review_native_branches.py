"""Finite case decisions for six documented branches of the native-edition queue."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata as U
from intake_stage642 import dump

LS_URL="https://github.com/PerseusDL/lexica/blob/1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng2.xml"
LS_PIN="933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32"
BRANCHES={
 "ag":("de","aktiv","1563","act","n620","The identified modern carrier aktiv comes from Latin activus of ago. The target's own article documents its exact component or derivation; Aktiva in the accounting gloss does not provide a separate scope."),
 "da":("de","Tradition","3417","dat","n48667 n48671","Tradition is linked to Latin traditio, from trado (also transdo); its complete stem is preserved in each scoped German derivation. Linking -s is external to the carrier."),
 "scrib":("de","Schrift","498","scrib","n43107","Schrift has the inherited Germanic carrier from Latin scriptum of scribo. The target's exact compound definition binds its independent Schrift component, without extending the decision to other spellings."),
 "dent":("es","diente","3563","dent","n13100","The source explicitly connects each word to diente, ultimately Latin dens/dentis. DLE additionally links dentón to diente and attests dentudo; the native article and an attested oral usage document the exact sense of dientero."),
 "manu":("es","mano","80","manu","n27977","Each selected reading is connected by the source to mano, from Latin manus. Only readings with explicit physical hand or hand-sized quantity evidence were selected; the other senses in an article are not inherited automatically."),
 "mer":("ru","мензурка","7022","mensur","n28711","The article explicitly derives this relational adjective from the measuring-vessel noun; the archive links that exact source reading to Latin mensura of metior. The derivative retains мензур-, with к in the diminutive noun outside the carrier."),
}
# word, native article line, exact local meaning slots, explicit national carrier
TARGETS={
 "ag":[("Aktivkohle",50946,(0,),"Aktiv"),("Aktivprozess",1160795,(0,),"Aktiv"),("Aktivseite",1160777,(0,),"Aktiv"),
       ("Aktivstoff",1160766,(0,),"Aktiv"),("Aktivurlaub",1160762,(0,),"Aktiv"),("hypoaktiv",1102920,(0,),"aktiv")],
 "da":[("Traditionself",1187907,(0,),"Tradition"),("Traditionsklub",872371,(0,),"Tradition"),
       ("Traditionsunternehmen",746315,(0,),"Tradition"),("Traditionsverein",389956,(0,),"Tradition"),
       ("traditionell",50402,(0,),"tradition"),("traditionsbewusst",218703,(0,),"tradition"),
       ("traditionsreich",216680,(0,),"tradition")],
 "scrib":[("Schriftblindheit",249677,(0,),"Schrift"),("Schriftdeutsch",245673,(0,),"Schrift"),
          ("Schriftstück",102113,(0,),"Schrift"),("Schrifttype",156067,(0,),"Schrift"),("Schriftzeichen",25088,(0,),"Schrift")],
 "dent":[("dentudo",963138,(0,),"dent"),("dentón",963137,(0,),"dent"),("dientero",1010211,(0,),"dient")],
 "manu":[("manazas",885911,(0,),"man"),("manosear",856981,(0,),"man"),
         ("manotada",994700,(0,1),"man")],
 "mer":[("мензурочный",285831,(0,),"мензур")],
}

BRANCHES.update({
 "ced":("de","Prozess","2470","ced","n38450","The source binds Prozess as a retained component in the analytical compound, under the exact technical reading. The prior chain is Latin processus; Lewis & Short names procedo."),
 "civ":("de","zivil","2677","civ","n8460","For the selected civil-service and civic-registry uses, the source explicitly retains zivil as an independent component; the approved base is connected via French civil to Latin civilis from civis."),
 "corp":("de","Körper","3036","corpor","n11268","The source defines communication by the body and explicitly segments Körper. Carry the proven German form, not a rule for every string Körpers."),
 "cred":("de","Kredit","3149","cred","n11524","Both definitions name bank credit and the dictionary states the compound component. The prefix un in the second component does not affect the retained carrier Kredit."),
 "loc":("de","lokal","6137","loc","n26878 n26903","Both compound entries explicitly use lokal. In one it identifies local anesthesia and in the other the local area under study. The approved national base follows localis from locus."),
 "mov":("de","Möbel","762","mov","n29348","Both definitions bind the furniture component and the source explicitly segments Möbel. The approved German carrier preserves the French meuble branch from Latin mobilis/moveo."),
 "tag":("de","Kontakt","11446","tang","n10722","Each exact definition uses Kontakt or physical touching, and the article independently supplies the same compound component. Its approved path is contactus/contingo from tangere."),
 "tag.takt":("de","Takt","11448","tang","n47375","The exact gloss is social tact; it matches the approved figurative carrying sense, not musical meter. The compound keeps Takt and the historical assessment remains the documented French tact branch of Latin tactus/tango."),
})
TARGETS.update({
 "ced":[("Prozessanalyse",2463,(0,),"Prozess")],
 "civ":[("Zivildiener",959719,(0,),"Zivil"),("Zivilmatrik",1089497,(0,),"Zivil"),("Zivilstand",1141074,(0,1),"Zivil")],
 "corp":[("Körpersprache",21185,(0,),"Körper")],
 "cred":[("kreditunwürdig",983575,(0,),"kredit"),("kreditwürdig",239156,(0,),"kredit")],
 "loc":[("Lokalanästhetikum",840037,(0,),"Lokal"),("Lokalhistoriker",1179216,(0,),"Lokal")],
 "mov":[("Möbelpacker",476353,(0,),"Möbel"),("Möbelstück",64543,(0,),"Möbel")],
 "tag":[("Kontaktabbruch",397623,(0,),"Kontakt"),("Kontaktanzeige",210352,(0,),"Kontakt"),("Kontaktjonglage",769472,(0,),"Kontakt"),
        ("Kontaktsprache",118679,(0,),"Kontakt"),("Kontakttext",72009,(0,),"Kontakt"),("kontaktscheu",247219,(0,),"kontakt")],
 "tag.takt":[("Taktgefühl",433958,(0,),"Takt")],
})

SUPPLEMENT={
 "dentón":"https://dle.rae.es/dent%C3%B3n","dentudo":"https://dle.rae.es/dentudo",
 "dientero":"https://www.laprensani.com/2017/03/19/suplemento/la-prensa-domingo/2200346-diego-aguirre-estuve-punto-morir-durante-la-insurreccion","manazas":"https://dle.rae.es/manazas",
 "manosear":"https://dle.rae.es/manosear","manotada":"https://www.asale.org/damer/manotada",
}

def read_ls(path):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=LS_PIN:raise ValueError("unrecognized historical dictionary")
    wanted={x for _,_,_,_,keys,_ in BRANCHES.values() for x in keys.split()}
    rows={}
    for x in re.finditer(rb'<entryFree\b[^>]*\bid="([^"]+)"[^>]*>.*?</entryFree>',raw,re.S):
        k=x[1].decode()
        if k not in wanted:continue
        first=re.search(rb'\bkey="([^"]+)"',x[0])
        rows[k]={"entry_id":k,"editorial_key":first[1].decode(),"sha256":sha256(x[0]).hexdigest(),"source":LS_URL}
    if set(rows)!=wanted:raise ValueError("historical source locator missing")
    return rows

def run(root,diag,accepted,ls,output="native-confirmed-branch"):
    sys.path.insert(0,str(diag))
    from reconcile_archives import stage02_records
    authority,table=stage02_records(accepted)
    hist=read_ls(ls)
    data=gzip.decompress((root/"native-open-readings-220.jsonl.gz").read_bytes())
    proof=json.loads((root/"native-open-readings-receipt.json").read_text())
    if sha256(data).hexdigest()!=proof["output_uncompressed_sha256"]:raise ValueError("source reading layer changed")
    by={(r["language"],r["query"],r["word"]):r for r in map(json.loads,data.splitlines())}
    result=[]
    taken=set()
    for branch,targets in TARGETS.items():
        family=branch.split(".",1)[0]
        lang,stem,source_id,prior_label,keys,note=BRANCHES[branch]
        record,iloc=authority[source_id]
        if (record["language"],record["word"],record["family"],record["current_status"])!=(lang,stem,prior_label,"confirmed"):
            raise ValueError("existing anchor authority changed")
        if not record["sources"] or not record["formal_chain"]:raise ValueError("missing anchor proof")
        q="et11:element:"+family
        source={"approved_id":source_id,"approved_line":iloc,"recorded_family_label":prior_label,
          "approved_table_sha256":table,"word":stem,"pos":record["pos"],"reading":record["sense"],
          "source_refs":record["sources"],"formal_chain_sha256":sha256(record["formal_chain"].encode()).hexdigest()}
        for word,line,slots,carrier in targets:
            key=(lang,q,word);r=by[key]
            if key in taken:raise ValueError("same word allocated twice")
            taken.add(key)
            cite,=[w for w in r["candidate_routes"] if w["line"]==line and tuple(w.get("anchor",w.get("key")))==(lang,stem)]
            article,=[a for a in r["reading_options"] if a["line"]==line and a["raw_sha256"]==cite["raw_sha256"]]
            if carrier.casefold() not in U.normalize("NFC",word).casefold():raise ValueError("carrier not retained")
            if article["pos"]!=cite["pos"]:raise ValueError("POS drift")
            for i in slots:
                reading=article["senses"][i]
                if reading["slot"]!=i or not reading["glosses"] or reading["form_of"] or reading["alt_of"]:
                    raise ValueError("selected slot is not a lexical reading")
                result.append({"query":q,"family":"et11:family:"+family,"language":lang,"word":word,
                    "part_of_speech":article["pos"],"source_reading":{"archive_sha256":article["archive_sha256"],
                    "raw_sha256":article["raw_sha256"],"line":line,"slot":i,"glosses":reading["glosses"]},
                    "exact_route_witness":cite,"approved_anchor":source,"historical_lexicon":[hist[k] for k in keys.split()],
                    "supplementary_headword_refs":[SUPPLEMENT[word]] if word in SUPPLEMENT else [],
                    "retained_national_carrier":carrier,"evidence_analysis":note,
                    "evidence_status":"confirmed_documentary","stable_registry_id_assigned":False,
                    "frequency_status":"not_changed_or_assigned","published_membership_changed":False})
    digest=dump(root/(output+"-readings.jsonl.gz"),result)
    receipt={"status":"finite_branch_pass_stage_open","branches":len(TARGETS),"word_family_pairs_with_reviewed_positive_senses":len(taken),
             "reviewed_positive_senses":len(result),"by_language":dict(Counter(r["language"] for r in result)),
             "all_pairs_in_original_native_cohort":len(by),"output_uncompressed_sha256":digest,"production_changed":False}
    (root/(output+"-receipt.json")).write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n")
    print(receipt)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for x in ("work","diagnostic","approved","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.diagnostic,a.approved,a.lewis)
