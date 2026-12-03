"""Bind manually checked shared-pivot cases and prevent copying a comparative lexical model."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,re,subprocess
from lxml import html
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_URL,LS_PIN,latin
from verify_english_gcide_first_models import load

# Reviewed after inspecting the literal exact publisher etymology and source
# anchor, not inferred simply from the machine's candidate string.
SAMPLE=set("""1740 4300 8078 9731 12702 10854 965
2526 1638 7488 1830 10880 1630 12278 716 8865 3741 12549 3119 10872
1351 1352 2768 12335 12741 4320 4382 4469 4529 3069 3799 9749 1074
12737 6053 7680 8050 12407 1067 9215 5001 11820 10748 11476 11911
8492 12690 3275 10981 11161 7632""".split())
AC="https://www.dictionnaire-academie.fr/article/A9E1090"
VERB="https://www.dictionnaire-academie.fr/article/A9E1108"

def remote(cache,url,name,phrase):
    p=cache/name
    if not p.exists():
        raw=subprocess.run(["curl","-fsSL","--max-time","15","--max-filesize","2200000",url],capture_output=True,check=True).stdout
        p.write_bytes(raw)
    b=p.read_bytes();d=html.fromstring(b)
    words=" ".join(d.text_content().split()).casefold().replace("’","'")
    if not all(x in words for x in phrase):raise ValueError(("required explicitly published origin missing",name))
    return sha256(b).hexdigest()

def run(w,base,member,lewis,cache):
    if (digest(base),digest(member),digest(lewis))!=(BASE_LOCK,MEMBER_LOCK,LS_PIN):raise ValueError("historical proof source changed")
    arch={x["scope"]:x for x in load(w,"integrated-model-scope-evidence","scope_sha256")}
    source=load(w,"documentary-shared-classical-candidate-routes","output_sha256")
    with sql(member) as db:
        pos={i:p for i,p in db.execute("SELECT id,pos FROM archive_evidence WHERE archive_status='confirmed'")}
    fr_pos={"noun":"nom","verb":"verbe","adj":"adjectif","adv":"adverbe"}
    records=[];moved=set()
    for p in source:
        k=p["archive_id"].split(":")[-1]
        if k not in SAMPLE:continue
        a=arch[p["archive_id"]]
        if not p["not_promoted_to_absolute_first_model"] or (a["lexeme"],a["sense"],a["family"],a["word"])!=(p["lexeme"],p["sense"],p["family"],p["word"]) or a["documented_model"] not in (None,p["proposed_model"]):
            raise ValueError("current proposed proof crosses a protected or competing existing model")
        if k in moved:raise ValueError("multiple competing literal citations for reviewed entry")
        if k=="7632":
            word=p["word"]; expected="https://www.dwds.de/wb/etymwb/Modell"
            src=Path("/tmp/interal-pfeifer-etym")/(sha256(expected.encode()).hexdigest()+".html")
            if p["explicit_native_source"]!=expected or word!="Modell":raise ValueError("wrong German borrowed head")
            paragraphs=html.fromstring(src.read_bytes()).xpath('//*[contains(concat(" ",normalize-space(@class)," ")," etymwb-entry ")]')
            hits=[" ".join(a.text_content().split()).casefold() for a in paragraphs]
            if not any(re.search(r"modello.{0,80}modellus.{0,80}modulus.{0,130}deminutivum.{0,35}modus",a) for a in hits):
                raise ValueError("the latest German lexical history does not document classical modulus as intermediary")
        moved.add(k)
        # Leave competition and source-specific allocation untouched.
        records.append(dict(archive_id=a["scope"],family=a["family"],language=a["language"],word=a["word"],lexeme=a["lexeme"],sense=a["sense"],
           stable_model=p["proposed_model"],first_component=p["proposed_first_component"],archive_POS=pos[k],exact_archive_POS=fr_pos.get(pos[k]),reference=[p["explicit_native_source"],LS_URL],
           independent_named_ancestor=p["immediate_named_Latin_source"],ancestor_exact_approved_path=p["historical_preserved_strict_path"],
           decision_reason="The exact encyclopedic citation and independently attested classical family share the already verified first substantive formation, not just a suffix spelling.",
           normative_membership_changed=False,model_pool_closed=False,production_changed=False))
    if moved!=SAMPLE:raise ValueError(("reviewed literal evidence missing",sorted(SAMPLE-moved)))
    q=arch["et11:membership:775"]; mkey="stage643:model:mov:fr:prefix:out:ex"
    if (q["word"],q["family"],q["language"],q["authority"])!=("émotion","et11:family:mov","fr","exact_confirmed_archive_scope") or q["documented_model"] not in (mkey,None):
        raise ValueError("different original reading, do not attach historical correction")
    a=remote(cache,AC,"academie-emotion-9.html",["dérivé d'émouvoir","ancien français motion"])
    b=remote(cache,VERB,"academie-emouvoir-9.html",["emovere","movere"])
    n,=[x[0] for x in E.finditer(lewis.read_bytes()) if x[1].decode()=="n15675"]
    if "exmou-" not in latin(n[:400].decode()):raise ValueError("documented separate prefix anchor absent")
    records.append(dict(archive_id=q["scope"],family=q["family"],language="fr",word=q["word"],lexeme=q["lexeme"],sense=q["sense"],
        stable_model=mkey,first_component="ex-",archive_POS=pos["775"],exact_archive_POS=fr_pos[pos["775"]],reference=[AC,VERB,LS_URL],
        encyclopedia_loci=[a,b],classical_prefix_anchor=["n15675",sha256(n).hexdigest()],
        decision_reason="The Academy names émouvoir as donor and motion as a morphological comparison, not its parent. The earlier substantive ancestor is Latin e-/ex-movere.",
        normative_membership_changed=False,model_pool_closed=False,production_changed=False))
    hs=dict(model_scopes=len(records),by_language=dict(Counter(x["language"] for x in records)),
            explicitly_rejected_comparative_donor_names=["émotion"],independently_corroborated_old_modulus_branch=["Modell"],
            output_sha256=dump(w/"verified-shared-classical-model-paths.jsonl.gz",records),production_changed=False)
    (w/"verified-shared-classical-model-paths-receipt.json").write_text(json.dumps(hs,sort_keys=True,indent=2)+"\n")
    print(hs,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","member","lewis","cache"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.lewis,a.cache)
