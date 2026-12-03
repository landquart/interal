"""Resolve editorial references to a named ancestor's numbered lexical reading."""
from argparse import ArgumentParser
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_scoped_french_readings_with_classical_formations import ascii_space
from verify_english_gcide_first_models import load

M="https://www.merriam-webster.com/dictionary/"
R=re.compile(r"(\w+),? +(I|II|III|IV|V)(?:\. ([A-Z])(?:\. (\d+))?)?\.")
CASES=(
 ("1000","ven","event","An occurrence","euentus","n16462","n16459","e-uenio","ex-","prefix:out:ex",M+"event"),
 ("11148","st","stationary","Not moving.","stationarius","n45277","n45275","sto","-tio","latin-pivot:statio",M+"stationary"),
 ("11208","st","stazionario","stationary, stable","stationarius","n45277","n45275","sto","-tio","latin-pivot:statio","https://www.treccani.it/vocabolario/stazionario/"),
 ("11703","tempor","temporality","condition of being bounded in time","temporalitas","n47729","n47728","tempus","-alis","latin-pivot:temporalis",M+"temporality"),
 ("3144","cred","credulous","ready to believe","credulus","n11527","n11525","credo","-ulus","latin-pivot:credulus",M+"credulous"),
 ("490","scrib","conscription","enrolling or registering","conscriptio","n10437","n10436","con-scribo","con-","prefix:together:con",M+"conscription"),
 ("8810","pend","suspension","act of suspending","suspensio","n47121","n47119","sus, from subs, for sub","sub-","prefix:under:sub",M+"suspension"),
 ("8833","pend","suspension","suspension","suspensio","n47121","n47119","sus, from subs, for sub","sub-","prefix:under:sub","https://www.cnrtl.fr/definition/suspension"),
)
def run(w,ls):
    if digest(ls)!=LS_PIN:raise ValueError("unverified Latin archive")
    a={q["scope"]:q for q in load(w,"integrated-model-scope-evidence","scope_sha256")}
    body=gzip.decompress((w/"classical-exact-model-route-evidence.jsonl.gz").read_bytes())
    if sha256(body).hexdigest()!=json.loads((w/"classical-model-route-receipt.json").read_text())["exact_route_sha256"]:
        raise ValueError("earlier exact vernacular donor scopes changed")
    named={q["archive_id"]:q for q in map(json.loads,body.splitlines())}
    ids={n for _,_,_,_,_,d,p,*_ in CASES for n in [d,p]}
    entries={p[1].decode():p[0] for p in E.finditer(ls.read_bytes()) if p[1].decode() in ids}
    o=[]
    for i,f,v,gloss,donor,d,p,mark,first,typ,url in CASES:
        k="et11:membership:"+i;row=named[k];current=a[k];l=current["language"];star=f"stage643:model:{f}:{l}:{typ}"
        if (row["word"],current["family"],current["authority"])!=(v,"et11:family:"+f,"exact_confirmed_archive_scope") or gloss not in current["gloss"] or current["documented_model"] not in (None,star):
            raise ValueError(("unexpected exact historical reading",v))
        old=row["classical_chain"][0]
        if old["entry"]!=d or old["byte_sha256"]!=sha256(entries[d]).hexdigest() or row["unlinked_latin_mentions"] or row["latin_mention_sequence"][0]["key"]!=donor:
            raise ValueError(("ambiguous or wrong donor",v))
        m=R.fullmatch(old["documentary_etymon_text"])
        if not m:raise ValueError("not a controlled numbered etymon reference")
        parent=entries[p];hh=H.search(parent)
        if not hh or latin(unescape(hh[1].decode())).replace("-","")!=latin(m[1]):
            raise ValueError("named etymon is not the ancestor with a numbered reading")
        positions=[v for v in m.groups()[1:] if v]
        markup=[xs.decode() for xs in re.findall(rb'<sense\b[^>]*\bn="([^"]+)"',parent)]
        if not all(x in markup for x in positions):
            raise ValueError(("older part of entry missing",v,positions))
        if latin(mark) not in latin(ascii_space(parent.decode())):
            raise ValueError(("independent forming element not confirmed",v))
        o.append(dict(archive_id=k,family=current["family"],language=l,word=v,lexeme=current["lexeme"],sense=current["sense"],
            first_component=first,stable_model=star,reference=[url,LS_URL,[d,old["byte_sha256"]],[p,sha256(parent).hexdigest(),positions]],
            exact_archive_POS=row["archived_pos"],decision_reason="Recovered a named older etymon through its numbered reading and verified the independently documented earlier formation.",
            model_pool_closed=False,membership_unchanged=True,production_changed=False))
    r=dict(verified_numbered_ancestor_scopes=len(o),unlinked_donors_not_promoted=True,production_changed=False,
           output_sha256=dump(w/"classical-numbered-ancestor-roles.jsonl.gz",o))
    (w/"classical-numbered-ancestor-roles-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","lewis"):p.add_argument("--"+n,type=Path,required=True)
    z=p.parse_args();run(z.work,z.lewis)
