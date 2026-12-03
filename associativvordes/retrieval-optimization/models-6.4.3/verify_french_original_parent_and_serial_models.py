"""Bind an exact TLFi loan and separate its first component from later French suffixes."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import json,re
from lxml import html
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_english_gcide_first_models import load

# Scope, immediate Latin form/Italian relay, Latin control locus, first
# component and already corroborated model key or new distinct oldest model.
ROOTS="""6147|local|localis|n26878|localis|-alis|latin-pivot:localis
7037|mental|mentalis|n28722|mentalis|-alis|latin-pivot:mentalis
6027|libéral|liberalis|n26471|liberalis|-alis|latin-pivot:liberalis
852|consentir|consentire|n10470|con-sentio|con-|prefix:together:con
9267|transporter|transportare|n48870|trans-porto|trans-|prefix:across:trans
12830|révolution|reuolutio|n41619|re-uoluo|re-|prefix:back:re
2684|civil|ciuilis|n8460|ciuilis|-ilis|latin-pivot:civilis
3220|concret|concretus|n9917|con-cresco|con-|prefix:together:con
11175|constant|constans|n10640|con-sto|con-|prefix:together:con
10923|résonner|resonare|n41363|re-sono|re-|prefix:back:re
291|pédale|pedalis|n34318|pedalis|-alis|latin-pivot:pedalis
10548|séquence|sequentia|n43813|sequentia|-entia|latin-pivot:sequentia
10551|conséquent|consequens|n10479|con-sequor|con-|prefix:continuous_following:con
765|mobile|mobilis|n29348|mobilis|-ibil(is)|latin-pivot:movibilis"""
LATER="""6149|6147|-iser
7041|7037|-ment
861|852|-ment
9277|9267|-eur
11180|11175|-ment
3222|3220|-iser
10920|10923|-ance
10549|10548|-el
10558|10551|-ment
1589|1585|-ation
1596|1585|-iste
1597|1585|-isme
4359|4358|-ité
4366|4358|-ifier
862|863|-ment
3105|3097|-isme
776|765|-ier
772|765|-iser"""
# The conditions are matched against the etymology sections locked in the
# original complete lexical census rather than against whole-page hits.
ROLE={
"852":r"empr[.] au lat[.] consentire","9267":r"empr[.] au lat[.] class[.] transportare.*comp[.] de trans-.*portare",
"12830":r"reuolutio.*der[.] du lat[.] reuoluere","3220":r"concretus.*part[.] passe de concrescere",
"11175":r"constans.*part[.] pres[.] de constare","10923":r"empr[.] au lat[.] resonare",
"291":r"empr[.] a l'ital[.] pedale.*du lat[.] pedalis", "10548":r"sequentia.*part[.] pres[.] sequens.*de sequi",
"10551":r"empr[.] au lat[.] consequens.*part[.] pres[.] du lat[.] class[.] consequi",
"765":r"empr[.] au lat[.] mobilis.*forme syncopee pour [*]mouibilis.*der[.] de mouere",
}
ADMITTED={"exact_confirmed_archive_scope","owner_accepted","prior_owner_working_scope"}
def main(w,cache,lewis):
    if digest(lewis)!=LS_PIN:raise ValueError("Latin evidence edition changed")
    all_citations=load(w,"fr-tlfi-priority-documentary-routes.full","output_sha256")
    pub={}
    for a in all_citations:
        if a["status"]=="exact_head_and_POS_one_history":
            for i,f in a["exact_archive_scopes"]:
                if i in pub:raise ValueError("two admitted current source articles for same reading")
                pub[i]=a
    sources={}
    for a in load(w,"fr-tlfi-audited-exact-formation-cues.full","output_sha256"):
        for i,f in a["scope_loci"]:sources[i]=a
    scopes={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    entries={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    models={k:(v["documented_model"],v["documented_first_component"]) for k,v in scopes.items() if v["documented_model"]}
    formed=[];counts=Counter();guard={}
    def article(i):
        a=pub[i];f=cache/(sha256(a["url"].encode()).hexdigest()+".html")
        raw=f.read_bytes()
        if sha256(raw).hexdigest()!=a["article_sha256"]:raise ValueError("fixed external citation changed")
        doc=html.fromstring(raw)
        one,=[" ".join(x.text_content().split()) for x in doc.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," s-etymology ")]') if x.text_content().strip()]
        h=sha256(one.encode()).hexdigest()
        if h!=a["history_observation_slots"][0]["text_sha256"]:raise ValueError("source etymology pointer changed")
        return a["canonical"],h,latin(one),a["requested_pos"]
    def export(i,k,c,ptr,detail,parent=None,suffix=None):
        s=scopes[i];p=pub[i]
        if ((s["language"],s["word"])!=("fr",p["word"]) or s["authority"] not in ADMITTED
            or s["role"] not in {"member","representative"} or [i,s["family"]] not in p["exact_archive_scopes"]):
            raise ValueError(("not this archived French reading",i))
        if models.get(i,(k,c))!=(k,c):raise ValueError(("attempt to overwrite distinct proven model",i,models[i],k,c))
        models[i]=(k,c); guard[i]=ptr
        formed.append(dict(archive_id=i,family=s["family"],language="fr",word=s["word"],lexeme=s["lexeme"],sense=s["sense"],
            first_component=c,stable_model=k,exact_archive_POS=p["requested_pos"],reference=ptr,
            decision_reason=detail,classical_prefix_anchor=ptr[1][1:3] if parent is None and ":prefix:" in k else None,current_French_parent_scope=parent,later_French_suffix_not_new_model=suffix,
            normative_membership_changed=False,model_pool_closed=False,production_changed=False))
    for line in ROOTS.splitlines():
        n,w0,donor,eid,template,c,m=line.split("|");i="et11:membership:"+n
        source,dig,clause,_=article(i); s=scopes[i]
        raw=entries[eid]; key=latin(unescape(H.search(raw)[1].decode()))
        if s["word"]!=w0 or not re.search(ROLE.get(n,r"(?:empr[.] au|du) (?:b[.] )?lat[.](?: class[.])?(?: de basse epoque)? "+donor+r"\b"),clause):
            raise ValueError(("unmatched French donor role",w0))
        if key!=template:raise ValueError(("unmatched Latin formative entry",w0,key))
        k="stage643:model:"+s["family"].split(":")[-1]+":fr:"+m
        export(i,k,c,[source,[dig,eid,sha256(raw).hexdigest(),LS_URL]],"The exact TLFi lexeme names this earlier lexical donor; the independently pinned ancient record identifies the first substantive component.")
        counts["exact_French_lexical_parent"]+=1
    for line in LATER.splitlines():
        n,p,sfx=line.split("|");i="et11:membership:"+n;b="et11:membership:"+p
        a=scopes[i];base=scopes[b];k,c=models[b];q=sources[i]
        if i==b or a["family"]!=base["family"] or base["language"]!="fr" or base["authority"] not in ADMITTED:
            raise ValueError(("same historically attested lexical branch is required",i,b))
        claims=[x for x in q["reviewed_clues"] if x.get("base")==base["word"] and x.get("first_candidate_component")==sfx
                  and x["type"]=="explicit_native_base_and_suffix" and not x["local_alternative_hypothesis"]]
        if len(claims)!=1 or len(q["reviewed_clues"])!=1:
            raise ValueError(("competing native and borrowed histories cannot be implicitly merged",i))
        src,dig,*_=article(i); bptr=guard.get(b) or [x["source"] for x in base["evidence_locators"]]
        export(i,k,c,[src,[dig,bptr]],"The explicit later French suffix continues a separately documented earliest model; it does not start another model.",b,sfx)
        counts["French_later_suffix_inherits_first_substantive_event"]+=1
    p=dict(verified_french_parent_and_serial_scopes=len(formed),scope_types=dict(counts),
        excluded_known_competing_formations_untouched=True,production_changed=False,
        output_sha256=dump(w/"french-original-parent-and-serial-models.jsonl.gz",formed))
    (w/"french-original-parent-and-serial-models-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","cache","lewis"):p.add_argument("--"+s,type=Path,required=True)
    a=p.parse_args();main(a.work,a.cache,a.lewis)
