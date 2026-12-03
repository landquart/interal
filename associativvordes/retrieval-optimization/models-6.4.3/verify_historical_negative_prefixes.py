"""Bridge the negative prefix in uniquely attested Latin loans, not by local spelling."""
from argparse import ArgumentParser
from hashlib import sha256
import json,re
from pathlib import Path
from inventory_model_frequency_scopes import MEMBER_LOCK,dump,digest,sql
from reopen_classical_model_chains import LS_PIN,LS_URL,latin

CASES={
 "4289":("en","flex","inflexible","in-","inflexibilis","in-flexibilis",
     "https://www.oxfordlearnersdictionaries.com/definition/english/inflexible"),
 "923":("fr","mor","immortel","im-","immortalis","immortalis",
     "https://www.dictionnaire-academie.fr/article/A9I0276"),
 "929":("fr","mor","immortalité","im-","immortalitas","immortalitas",
     "https://www.dictionnaire-academie.fr/article/A9I0275"),
 "945":("it","mor","immortale","im-","immortalis","immortalis",
     "https://www.treccani.it/vocabolario/immortale/"),
}
LAT={
 "inflexibilis":("n23246",r'<orth lang="la" extent="full">in-flexĭbĭlis</orth>'),
 "immortalis":("n21758",r'<etym>in-mortalis</etym>'),
 "immortalitas":("n21759",r'<etym>immortalis</etym>')
}
def run(work,member,lewis):
    if (digest(member),digest(lewis))!=(MEMBER_LOCK,LS_PIN):raise ValueError("different documentary sources")
    raw=lewis.read_bytes();marks={}
    for w,(i,segment) in LAT.items():
        text=re.search(rb'<entryFree\b[^>]*\bid="'+i.encode()+rb'"[^>]*>.*?</entryFree>',raw,re.S)
        if not text or not re.search(segment,text[0].decode()):raise ValueError("old Latin documentary edge missing")
        marks[w]=dict(entry=i,record_sha256=sha256(text[0]).hexdigest(),source=LS_URL)
    out=[]
    with sql(member) as db:
        for i,(l,f,w,c,from_lat,expected,link) in sorted(CASES.items()):
            rec=db.execute("""SELECT a.word,a.language,a.pos,a.archive_status,a.document_json,
                 x.family,x.lexeme,x.sense,x.linkage
              FROM archive_evidence a JOIN development_archive_crosswalk x ON x.archive_id=a.id WHERE a.id=?""",(i,)).fetchall()
            if len(rec)!=1:raise ValueError("missing exact native lexical alignment")
            head,l2,pos,st,doc,f2,lex,sense,bind=rec[0];q=json.loads(doc)
            if (head,l2,st,f2)!=(w,l,"confirmed","et11:family:"+f) or not bind.startswith("exact_archival_scope"):
                raise ValueError("borrowed prefix crossed scoped lexeme")
            chain=[marks[from_lat]]
            if from_lat=="immortalitas":chain.append(marks["immortalis"])
            prose=latin(q["formal_chain"]).replace("-","")
            if expected.replace("-","") not in prose:raise ValueError("original modern evidence does not contain exact intended form")
            key=f"stage643:model:{f}:{l}:prefix:negative:{c.rstrip('-')}"
            out.append(dict(archive_id="et11:membership:"+i,family=f2,language=l,word=w,lexeme=lex,sense=sense,
                first_component=c,stable_model=key,independent_negative_prefix=True,native_dictionary=link,
                classical_route=chain,exact_pos=pos,frequency_asserted=False,production_changed=False))
    r=dict(exact_derived_scopes=len(out),separate_language_local_keys=len({x["stable_model"] for x in out}),
           sha256=dump(work/"documented-historical-negative-prefixes.jsonl.gz",out),
           no_root_model_reassigned_by_spelling=True,production_changed=False)
    (work/"documented-historical-negative-prefixes-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.lewis)
