"""Record exact sources for recoverable alias routes without changing any held lexical role."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from html import unescape
import json,re,subprocess
from lxml import html
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from audit_spanish_dicca_historical_index import get
from verify_english_gcide_first_models import load

PLAN="""10845|fr|dissoudre|solu|dissoluere|dissoluo|n14429|dis-|prefix:separation:dis
10847|fr|résoudre|solu|resoluere|resoluo|n41359|re-|prefix:back:re
10849|fr|absoudre|solu|absoluere|absoluo|n223|ab-|prefix:separation:ab
12170|fr|extraire|trah|extrahere|extraho|n17386|ex-|prefix:out:ex
12176|fr|distraire|trah|distrahere|distraho|n14485|dis-|prefix:apart:dis
12185|es|atraer|trah|attrahere|attraho|n4383|ad-|prefix:direction:ad
12187|es|extraer|trah|extrahere|extraho|n17386|ex-|prefix:out:ex
12191|es|retraer|trah|retrahere|retraho|n41518|re-|prefix:back:re
12193|es|distraer|trah|distrahere|distraho|n14485|dis-|prefix:apart:dis
12202|it|attrarre|trah|attrahere|attraho|n4383|ad-|prefix:direction:ad
12204|it|estrarre|trah|extrahere|extraho|n17386|ex-|prefix:out:ex
12208|it|ritrarre|trah|retrahere|retraho|n41518|re-|prefix:back:re
12210|it|distrarre|trah|distrahere|distraho|n14485|dis-|prefix:apart:dis"""
def retrieve(path,u):
    if not path.exists():
        proc=subprocess.run(["curl","-fsSL","--max-time","12","--max-filesize","3000000",u],capture_output=True)
        if proc.returncode:return None
        path.write_bytes(proc.stdout)
    return path.read_bytes()
def original(l,word,cl,cache):
    base="https://www.cnrtl.fr/etymologie/" if l=="fr" else "https://www.treccani.it/vocabolario/"
    u=base+quote(word,safe="")+("/verbe" if l=="fr" else "/")
    root=cache/("fr" if l=="fr" else "it")
    root.mkdir(parents=True,exist_ok=True)
    raw=retrieve(root/(sha256(u.encode()).hexdigest()+".html"),u)
    if not raw:return None
    d=html.fromstring(raw)
    if l=="fr":
        for x in d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," s-etymology ")]'):
             t=" ".join(x.text_content().split())
             if cl in latin(t):return u,sha256(t.encode()).hexdigest()
    else:
        s=d.xpath("//script[@id='__NEXT_DATA__']/text()")
        if not s:return None
        b=json.loads(s[0])["props"]["pageProps"]["data"]["content"]
        a=html.fragment_fromstring(b,create_parent="div")
        for p in a.xpath("./p[position()<=4]"):
            t=" ".join(p.text_content().split())
            for m in re.finditer(r"\[([^]]+)\]",t):
                if re.search(r"\b"+cl+r"\b",latin(m[1])):return u,sha256(m[1].encode()).hexdigest()
    return None

def run(w,lewis,cache,dicca):
    if digest(lewis)!=LS_PIN:raise ValueError("classical edition changed")
    q={a["stable_archive_scope"]:a for a in load(w,"stage643-development-family-alias-candidate-routes","output_sha256")}
    known={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    s=Counter(); out=[]
    es=defaultdict(list)
    wanted={v.split("|")[2] for v in PLAN.splitlines() if v.split("|")[1]=="es"}
    for i in range(1,349):
        f=dicca/(str(i)+".html")
        if not f.exists():raise ValueError("full fixed Spanish article index is required")
        _,url,_,_,rows=get(dicca,i)
        for v,t in rows:
            if t[0].casefold() in wanted:es[t[0].casefold()].append((url,v,t[1]))
    for line in PLAN.splitlines():
        i,l,word,f,parent,latin_head,lid,comp,kind=line.split("|")
        rk="et11:membership:"+i;a=q[rk];fam="et11:family:"+f
        if (a["word"],a["language"],a["current_possible_family_ids"],a["archive_wordclass"])!=(word,l,[fam],"verb") or a["family_membership_assigned"]:
            raise ValueError(("held archive role does not match",word))
        # Validate exact inflectional stem independently of the current
        # historical dictionary; inadequate locators fail closed.
        article=known.get(lid)
        if article is None or latin(unescape(H.search(article)[1].decode())).replace("-","").replace("^","")!=latin_head:
            s["classical_exact_donor_locus_pending"]+=1;continue
        if l=="es":
            obs=[(u,sha256(t.encode()).hexdigest()) for u,p,t in es[word] if re.search(r"\b"+parent+r"\b",latin(t))]
            source=obs[0] if len(obs)==1 else None
        else:source=original(l,word,parent,cache)
        if source is None:s["exact_native_source_clause_pending"]+=1;continue
        out.append(dict(stable_archive_scope=rk,language=l,word=word,current_family_routing_candidate=fam,
             proposal_first_component=comp,proposal_working_model_if_admitted=f"stage643:model:{f}:{l}:{kind}",
             exact_native_source=source,independent_Latin_primary_locus=[lid,sha256(article).hexdigest(),LS_URL],
             authority_pending_not_changed=True,no_new_membership_or_rank_assignment=True,production_changed=False))
        s["reviewed_historical_route_to_existing_root"]+=1
    p=dict(named_held_development_routes=len(out),states=dict(s),
        normalized_live_alias_needs_ordinary_lexical_boundary_review=True,private_evaluation_not_used=True,
        production_changed=False,output_sha256=dump(w/"stage643-alias-source-bound-model-candidates.jsonl.gz",out))
    (w/"stage643-alias-source-bound-model-candidates-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
from collections import defaultdict
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","lewis","cache","dicca"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.lewis,a.cache,a.dicca)
