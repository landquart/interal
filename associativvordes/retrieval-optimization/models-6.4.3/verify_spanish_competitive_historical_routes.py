"""Distinguish competing Spanish archive models using explicit documented donor paths."""
from argparse import ArgumentParser
from pathlib import Path
import json,re
from hashlib import sha256
from inventory_model_frequency_scopes import MEMBER_LOCK,sql,digest,dump
from reopen_classical_model_chains import LS_PIN,LS_URL

NOTES={
 "700":("auditorio","et11:family:aud","-tor","stage643:model:aud:es:latin-pivot:auditor",
      ["https://dle.rae.es/auditorio",LS_URL],
      "RAE noun 1 borrows Latin auditorium, documented as a substantivization of auditorius; Lewis and Short gives auditor as the parent adjective base and audio as the agent noun base. Do not conflate the Spanish adjective homograph or the -tio process branch."),
 "12387":("valioso","et11:family:val","valía_nominalization","stage643:model:val:es:native-pivot:valia",
      ["https://bibliamedieval.es/bibliateca.es/corominas/DATA/HTML/valer.html",
       "https://dle.rae.es/val%C3%ADa",
       "https://temporalweb.asale.org/gram%C3%A1tica/morfolog%C3%ADa/sufijos-caracter%C3%ADsticos-de-los-adjetivos-calificativos-i-el-sufijo-oso-osa"],
      "Corominas groups valioso under valía, and the Academy grammar classifies the adjective as noun-based. RAE identifies valer as the source of the independent noun valía. Use the earlier lexicalized noun pivot, not a free suffix inferred from visual endings or the separate valor branch."),
 "12395":("evaluar","et11:family:val","e-","stage643:model:val:es:prefix:historical-evaluation:e",
      ["https://dle.rae.es/evaluar","https://www.cnrtl.fr/etymologie/%C3%A9valuer"],
      "RAE identifies the French donor; the TLFi identifies a distinct independent é- step on Old French value. This does not descend from the Spanish noun valor."),
 "12396":("evaluación","et11:family:val","e-","stage643:model:val:es:prefix:historical-evaluation:e",
      ["https://dle.rae.es/evaluaci%C3%B3n","https://dle.rae.es/evaluar","https://www.cnrtl.fr/etymologie/%C3%A9valuer"],
      "RAE attaches the noun to evaluar. Its -ción is later than the independently documented French donor prefix."),
}
def run(work,member,lewis):
    if (digest(member),digest(lewis))!=(MEMBER_LOCK,LS_PIN):raise ValueError("classical witness or scoped membership drift")
    raw=lewis.read_bytes();ancestry={}
    for id,term in (("n4459","<etym>auditor</etym>"),("n4457","<etym>audio</etym>")):
        b=re.search(rb'<entryFree\b[^>]*\bid="'+id.encode()+rb'"[^>]*>.*?</entryFree>',raw,re.S)
        if not b or term not in b[0].decode() or (id=="n4459" and "audītōrĭum" not in b[0].decode()):
            raise ValueError("classical documented stem relation no longer holds")
        ancestry[id]=sha256(b[0]).hexdigest()
    chosen=[]
    with sql(member) as d:
        for i,(w,fa,c,model,refs,reason) in sorted(NOTES.items()):
            (word,l,p,f,x,s,link,det),=d.execute("""SELECT a.word,a.language,a.pos,x.family,x.lexeme,x.sense,x.linkage,a.document_json
                   FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
                   WHERE a.id=? AND a.archive_status='confirmed'""",(i,)).fetchall()
            if (word,l,f)!=(w,"es",fa) or not link.startswith("exact_archival_scope"):raise ValueError("no exact frozen reading")
            if i=="700" and p!="noun":raise ValueError("unrelated Spanish adjective")
            chosen.append(dict(archive_id="et11:membership:"+i,word=w,language=l,family=f,lexeme=x,sense=s,
                 first_component=c,stable_model=model,reference=refs,decision_reason=reason,
                 classical_edition_witnesses=ancestry if i=="700" else {},production_changed=False))
    hold=[dict(word="auditorio",source="https://dle.rae.es/auditorio",reason=
          "Do not include the separate archaic adjective under the noun's CORPES allocation.")]
    r=dict(model_scopes=len(chosen),held_separate_visible_cases=hold,
           output_sha256=dump(work/"spanish-competitive-historical-models.jsonl.gz",chosen),production_changed=False)
    (work/"spanish-competitive-historical-models-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis)
