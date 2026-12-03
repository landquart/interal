"""Rebind exact existing recipient readings to a shared classical carnivorus branch."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import BASE_LOCK,MEMBER_LOCK,digest,dump,sql
from prepare_development_registry_extension_rebinds import ARCHIVE
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

LABEL="registry-extension-carnivorus-exact-recipient-readings"
LATIN="3608fe92a92f7d62d845761aceba0999510bc6b2a4412d009bdac2593b03ac4e"
CASES={
 "13085":("en","carnivore","noun","плотоядное животное",8624,26541,0,
  "4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",
  "3358dab038d8951bc4334a79a0df8ee42a21b33737f2d3bc58b2ce57a596d23d",
  ("An organism that feeds chiefly on animals","an animal that feeds on meat as the main part of its diet"),
  "Borrowed from French carnivore, from Latin carnivorus.",
  "https://www.ahdictionary.com/word/search.html?q=carnivore","3c720c4e1b5680ba7820129cbcd60c37179762b9d9b782017cbc263a15515670",
  ("other flesh-eating animals","From French, meat-eating, from Latin carnivorus")),
 "13108":("fr","carnivore","adj","плотоядный",8647,4051,0,
  "224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",
  "c0df747d12f0e3cb80aeb2075de3370225598d5e5f39235b3e898340a92fad60",
  ("carnivorous (predatory or flesh-eating)",),"Learned borrowing from Latin carnivorus.",
  "https://www.dictionnaire-academie.fr/article/A9C0869","1a0663bdb3663339f742bffabedf077a7a201d59fe1627aec7f6d7ce8251044b",
  ("Emprunté du latin carnivorus","se nourrit principalement de la chair d’autres animaux")),
 "13140":("it","carnivoro","adj","плотоядный",8679,19899,0,
  "edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63",
  "639317c0219c312f21ae5c64fd0609bda13981f00bc330113919baf1643ded2f",
  ("carnivorous",),"borrowed from Latin carnivorus.",
  "https://www.treccani.it/vocabolario/carnivoro/","8480cde30964ff9f690ce9d3b8e63d18d01c9bf98e9d8d94927f5d63eb74a7c7",
  ("dal lat. carnivŏrus","tema di vorare","prevalentemente o esclusivamente di carne")),
}
PANARIUM_CASES={
 "12988":("en","pannier","noun","корзина для переноски груза",8527,82107,0,
  "4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99",
  "65fd2943d2668b2e2c1c1f03113c704b1299a78595a8e2445b19a7d7180b5795",
  ("A large basket or bag","pack animal"),"from Latin pānārium",
  "https://www.ahdictionary.com/word/search.html?q=pannier","3ef8e9fa663dc3eea0e05c6e1785f2c5be6bf6a0434d0014203d17016746c05e",
  ("A large wicker basket","pack animal","from Latin pānārium")),
 "13009":("fr","panier","noun","корзина",8548,1353,0,
  "224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7",
  "1bcbfb8254dbc6f10a2182c2736bb3d8b0f7dc2207d81f152f99a93d050caa88",
  ("basket",),"from Latin pānārium",
  "https://www.cnrtl.fr/etymologie/panier","1275d7243f0c9a9361ff47c35e3295e42b2e3e79b96018148e40cf009001c2c0",
  ("pānārĭum","corbeille à pain","sert à contenir")),
}
# Cohort-specific linguistic decisions are explicit. Only the byte/scope
# checks and serialization are shared; a similar result cannot fill a case.
COHORTS={
 "carnivorus":dict(cases=CASES,label=LABEL,family="carn",lemma="carnivorus",form="carniuorus",locus="n6841",
                   pin=LATIN,latin_cue=b"caro-voro",component="vorare:classical_compound"),
 "panarium":dict(cases=PANARIUM_CASES,label="registry-extension-panarium-exact-recipient-readings",family="pan",
                 lemma="panarium",form="panarium",locus="n33588",
                 pin="cd10126235925cafa28d3e2b2d641ed7d852ff04217b0015ddd777b8315867a5",
                 latin_cue=b"<etym>panis</etym>",component="-arium:classical_receptacle_noun"),
}
def run(work,registry,base,member,editions,lewis,editors,cohort="carnivorus"):
    cfg=COHORTS[cohort]
    if (digest(registry),digest(base),digest(member),digest(lewis))!=(ARCHIVE,BASE_LOCK,MEMBER_LOCK,LS_PIN):
        raise ValueError("fixed registry or historical edition changed")
    lat=next(m[0] for m in E.finditer(lewis.read_bytes()) if m[1].decode()==cfg["locus"])
    if sha256(lat).hexdigest()!=cfg["pin"] or latin(H.search(lat)[1].decode())!=cfg["form"] or cfg["latin_cue"] not in lat:
        raise ValueError("different classical compound")
    with ZipFile(registry) as a:
        raw=a.read("database/source_rows.jsonl")
        source_pin=json.loads(a.read("database/SHA256SUMS.json"))["source_rows.jsonl"]
        if sha256(raw).hexdigest()!=source_pin:raise ValueError("signed source table changed")
        rows=raw.splitlines()
    out=[]
    with sql(base) as b,sql(member) as m:
        for i,(l,word,pos,gloss,j,k,slot,archivepin,rowpin,gls,etym,url,pagepin,cues) in sorted(cfg["cases"].items()):
            scope="et11:membership:"+i
            f,x,s,old,doc=b.execute("""SELECT family,lexeme_id,sense_id,model_id,payload FROM archival_diagnostic
              WHERE id=? AND word=? AND language=? AND split='development'""",(scope,word,l)).fetchone()
            d=json.loads(doc)
            if (f,d["gloss"],d["source_status"],d["status"],d["role_route"],d["scientific_label"])!=(
                "et11:family:"+cfg["family"],gloss,"confirmed","working_included","derivative_candidate",None):
                raise ValueError("different old working scope")
            if m.execute("SELECT COUNT(*) FROM archive_evidence WHERE CAST(id AS INTEGER)>=?",(int(i),)).fetchone()[0] or \
                m.execute("SELECT COUNT(*) FROM development_archive_crosswalk WHERE archive_id=?",(i,)).fetchone()[0]:
                raise ValueError("not a missing archived scope")
            row=rows[j-1];rec=json.loads(row);r=rec["raw"]
            if (rec["membership_id"],r["id"],r["family"],r["language"],r["word"],r["sense"],r["current_status"])!=(
                scope,i,cfg["family"],l,word,gloss,"confirmed"):raise ValueError("signed source identity drift")
            native=editions/(l+".gz")
            if digest(native)!=archivepin:raise ValueError("native dictionary changed")
            with gzip.open(native,"rb") as a:
                raw_hit=next(raw for z,raw in enumerate(a,1) if z==k)
            v=json.loads(raw_hit)
            if (sha256(raw_hit).hexdigest(),v["word"],v["pos"],v["lang_code"])!=(rowpin,word,pos,l) or etym not in v["etymology_text"]:
                raise ValueError("changed native chain or lexical POS")
            glosses=v["senses"][slot]["glosses"]
            if not all(any(g in phrase for phrase in glosses) for g in gls):raise ValueError("native archive witness different exact reading")
            publisher=editorial(l+"-"+word+".html",pagepin,url,cues,editors)
            out.append(dict(archive_id=scope,family=f,language=l,word=word,lexeme=x,sense=s,old_model=old,archive_gloss=gloss,
                exact_archive_POS=pos,partition="development",old_archive_working_membership_recovered=True,
                first_component=cfg["component"],stable_model=f'stage643:model:{cfg["family"]}:{l}:latin-pivot:{cfg["lemma"]}',
                reference=[publisher,[archivepin,k,slot,rowpin]],original_registry_row=[source_pin,j,sha256(row).hexdigest()],
                shared_classical_reference=[LS_URL,cfg["locus"],cfg["pin"]],
                independent_publisher_exact_sense_and_native_chain=True,
                membership_unchanged=True,frequency_transferred=False,production_changed=False))
    rc=dict(exact_previous_development_links_restored=len(out),validated_old_archive_links_only=True,
      no_new_memberships=True,no_validation_partition_access=True,production_changed=False,registry_sha256=ARCHIVE,
      shared_historical_checks_performed=1,
      output_sha256=dump(work/(cfg["label"]+".jsonl.gz"),out))
    if cohort=="carnivorus":rc["held_spanish_polysemy_requires_more_precise_binding"]=True
    if cohort=="panarium":rc["not_generalized_to_Spanish_recipient_readings"]=True
    (work/(cfg["label"]+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","registry","base","member","editions","lewis","editors"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--cohort",choices=COHORTS,default="carnivorus")
    a=p.parse_args()
    run(a.work,a.registry,a.base,a.member,a.editions,a.lewis,a.editors,a.cohort)
