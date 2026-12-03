"""Rebind the exact anatomical verb to the printed RAE head, not penitence."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from itertools import islice
import gzip,json,re,subprocess
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql
from reopen_classical_model_chains import E,LS_PIN,LS_URL
from verify_manufactura_recipient_cohort import editorial

LABEL="mortificar-spanish-anatomical-early-compound"
ES_PIN="206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1"
SCAN="5050f77425a7fded4ea50da8cdefdf315353197e60e9f18245da8956802bb26a"
HEAD=("rae1884.html","60bd1f25db7cdd5e189e91799ee0c5a23bc1731133022b3883f3c1f95a743a03",
 "https://lalengua.es/d/academia-1884/mortificar",("Privar de vitalidad alguna parte del cuerpo","Del lat, mortificare"))
LAB=("labayru.html","6f66d5f899099344f75b62c57efbc02bbf73ceec6096152903ecca87a6e1b109",
 "https://hiztegia.labayru.eus/emaitza/LH/eu/mortificar/2502962?locale=es",("Causar dolor físico","Gangrenarse o necrosarse"))
G="Privar de vitalidad o dañar con severidad alguna parte del cuerpo."

def run(w,member,lewis,editors,spanish_native):
    p=editors/"rae1884-p720-a.jpg"
    if (digest(member),digest(lewis),digest(spanish_native),digest(p))!=(MEMBER_LOCK,LS_PIN,ES_PIN,SCAN):
        raise ValueError("fixed document or original scan changed")
    raw=subprocess.run(["tesseract",str(p),"stdout"],capture_output=True,check=True,text=True).stdout
    t=" ".join(raw.split()).casefold()
    m=re.search(r"mi?ortificar\w*\. \(del lat\. mortificare\.\).{0,14}med\. privar de [vy]italidad alguna parte del cuerpo",t)
    if not m:raise ValueError("original page does not match the independent transcript")
    norm_source=editorial(*HEAD,editors)
    modern=editorial(*LAB,editors)
    with gzip.open(spanish_native,"rb") as f: line=next(islice(f,85158,85159))
    es=json.loads(line)
    if (es["word"],es["pos"],es["lang_code"],es["senses"][2]["glosses"])!=("mortificar","verb","es",[G]) or es["etymology_texts"]!=["Del latín mortificāre."]:
        raise ValueError("frozen native reading no longer matches exact sense 2")
    ids={b"n29741",b"n29742"}
    ls={m[1]:m[0] for m in E.finditer(lewis.read_bytes()) if m[1] in ids}
    if b"<etym>mortificus</etym>" not in ls[b"n29741"] or b"<etym>mors - facio</etym>" not in ls[b"n29742"]:
        raise ValueError("early Latin death compound evidence changed")
    cl=[LS_URL,[[k.decode(),sha256(ls[k]).hexdigest()] for k in sorted(ids)]]
    a=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")["et11:membership:1341"]
    old=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    with sql(member) as conn:
        data,=conn.execute("SELECT document_json FROM archive_evidence WHERE id='1341' AND pos='verb' AND archive_status='confirmed'").fetchall()
    d=json.loads(data[0]); form=d["formal_chain"]
    if (a["language"],a["word"],a["gloss"],a["family"],d["sense"])!=("es","mortificar",G,"et11:family:fac",G) or "mortificare" not in form or "vivific" not in form or a["role"]=="base" or a["authority"]!="exact_confirmed_archive_scope" or a.get("owner_derivative_rank_exclusion"):
        raise ValueError("exact formative scope drift")
    m="stage643:model:fac:es:latin-pivot:mortifico"
    if a["documented_model"] not in (None,m):raise ValueError("would displace verified model")
    n=a["scope"]; row,=[o for o in old.values() if o["first_actual_blocker"]=="earliest_model_documentation_needed" and o["scopes_awaiting_current_formative_proof"]==[n]]
    ref=[["https://archive.org/details/diccionariodel00acaduoft/page/n745/mode/1up","RAE 12th edition, printed page 720, transitive medical reading",SCAN],
         norm_source,modern,["https://es.wiktionary.org/wiki/mortificar",ES_PIN,85159,sha256(line).hexdigest(),2],cl]
    out=[dict(archive_id=n,language="es",word=a["word"],family=a["family"],lexeme=a["lexeme"],sense=a["sense"],exact_archive_POS="verb",
        first_component="morti-:lexical_compound",stable_model=m,reference=ref,
        decision_reason="The printed RAE noun-free medical verb expressly links loss of vitality in a body part with Latin mortificare. The current bilingual publisher distinguishes pain, anguish and a pronominal necrosis branch. No proof of the specific transitive medical frequency follows, and the archived comparative vivificare is not this word's donor.",
        previous_single_formative_blocker_group=row["old_model"],membership_unchanged=True,frequency_transferred=False,production_changed=False)]
    rec=dict(exact_recipient_formations=1,formerly_single_blocker_groups=1,not_independent_validation_or_final_group_closure=True,production_changed=False,
        excludes_vivifico_as_donor=True,original_printed_medical_scope=True,output_sha256=dump(w/(LABEL+".jsonl.gz"),out))
    (w/(LABEL+"-receipt.json")).write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec)
if __name__=="__main__":
    p=ArgumentParser()
    for k in ("work","member","lewis","editors","spanish-native"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis,a.editors,a.spanish_native)
