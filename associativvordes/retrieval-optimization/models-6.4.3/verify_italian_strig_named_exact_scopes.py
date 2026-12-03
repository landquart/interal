"""Complete the named accepted Italian constriction and restriction formations."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
import json,subprocess,re
from lxml import html
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump
from reopen_classical_model_chains import E,LS_PIN,LS_URL,latin
from verify_english_gcide_first_models import load

PLAN={
 "11260":("restrizione","prior_owner_working_scope","restrictio","restringere","re-","prefix:back:re"),
 "11261":("restringere","exact_confirmed_archive_scope","restringere","stringere","re-","prefix:back:re"),
 "11263":("costrizione","prior_owner_working_scope","constrictio","constringere","con-","prefix:together:con"),
 "11264":("restrittivo","exact_confirmed_archive_scope","restrictus","restringere","re-","prefix:back:re"),
}
def run(w,base,lewis,cache):
    if (digest(base),digest(lewis))!=(BASE_LOCK,LS_PIN):raise ValueError("unmatched fixed source")
    base_scopes={a["scope"].split(":")[-1]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    classical={}
    for m in E.finditer(lewis.read_bytes()):
        raw=m[0]; intro=re.split(rb"<sense\b",raw,maxsplit=1)[0]
        if m[1].decode() in ("n10651","n10646") or re.search(rb'key="restringo"',intro):
            classical[m[1].decode()]=sha256(raw).hexdigest()
    if len(classical)!=3:raise ValueError("exact Latin reference paths changed")
    out=[]
    for k,(wrd,auth,donor,parent,comp,mode) in PLAN.items():
        s=base_scopes[k];key="stage643:model:strig:it:"+mode
        if (s["word"],s["authority"],s["family"],s["language"])!=(wrd,auth,"et11:family:strig","it") or s["documented_model"] not in (None,key):
            raise ValueError("owner or archive scope drift")
        u="https://www.treccani.it/vocabolario/"+quote(wrd)+"/"
        loc=cache/(sha256(u.encode()).hexdigest()+".html")
        if not loc.exists():
            b=subprocess.run(["curl","-fsSL","--max-time","15","--max-filesize","3000000",u],capture_output=True,check=True).stdout
            loc.write_bytes(b)
        b=loc.read_bytes();d=html.fromstring(b)
        raw=d.xpath("//script[@id='__NEXT_DATA__']/text()")
        if len(raw)!=1:raise ValueError("wrong Treccani container")
        body=json.loads(raw[0])["props"]["pageProps"]["data"]["content"]
        root=html.fragment_fromstring(body,create_parent="div")
        can=d.xpath("//link[@rel='canonical']/@href"); used=[]
        if not can or can[0]!=u:raise ValueError("not the exact official Italian head")
        for p in root.xpath("./p[position()<=4]"):
            t=" ".join(p.text_content().split())
            for z in re.findall(r"\[([^]]+)\]",t):
                x=latin(z);low=re.sub(r"[^a-z]+"," ",x).split()
                if donor in low and parent in low:
                    if wrd=="restringere" and not re.search(r"\bre-\b|\bre-\s",x):continue
                    used.append(sha256(z.encode()).hexdigest())
        if len(used)!=1:raise ValueError(("literal first parent not located",wrd,used))
        out.append(dict(archive_id=s["scope"],family=s["family"],language="it",word=s["word"],lexeme=s["lexeme"],sense=s["sense"],
          first_component=comp,stable_model=key,reference=[u,LS_URL],historical_clause_sha256=used[0],exact_classical_anchors=classical,
          decision_reason=f"Exact Italian source names {donor} and {parent}; the ancestor is already a separately prefixed branch.",
          retained_owner_scope=auth=="prior_owner_working_scope",new_membership_awarded=False,production_changed=False))
    r=dict(model_scopes=len(out),exact_preexisting_owner_scopes=sum(x["retained_owner_scope"] for x in out),
        output_sha256=dump(w/"italian-strig-exact-existing-model-scopes.jsonl.gz",out),production_changed=False)
    (w/"italian-strig-exact-existing-model-scopes-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","base","lewis","cache"):p.add_argument("--"+a,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.lewis,a.cache)
