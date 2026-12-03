"""Prove named struct branches without resegmenting spelling or merging homographs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,re,unicodedata
from inventory_model_frequency_scopes import dump,digest,sql,MEMBER_LOCK
from reopen_classical_model_chains import LS_URL,LS_PIN,E,H,latin
from verify_english_gcide_first_models import load
from reconcile_serial_history_and_sense_specific_French_sources import retrieve

BRANCH={
 "S":("latin-pivot:structura","-ura","n45624","structura"),
 "C":("prefix:together:con","con-","n10654","construo"),
 "I":("prefix:direction:in","in-","n24009","instruo"),
 "O":("prefix:against:ob","ob-","n31928","obstruo"),
 "D":("prefix:away:de","de-","n13471","destruo"),
 "R":("prefix:again:re","re-","n10654","construo"),
 "F":("prefix:under:infra","infra-","n45624","structura"),
}
# Native article markers bind exact POS and named historical donor, not a word ending.
# Each gloss anchor below is tied to the existing exact admitted archival sense.
ROWS=[
(11273,"en","structural","adj","Of, relating to", "S","structure + -al"),
(11276,"en","constructor","noun","конструктор","C","Borrowed from Medieval Latin cōnstrūctor, from Latin cōnstruō"),
(11277,"en","instruct","verb","To teach","I","participle of īnstruō"),
(11278,"en","instruction","noun","предписание","I","from Latin instructio"),
(11279,"en","obstruct","verb","to block or fill","O","from ob (“against”) + struere"),
(11280,"en","obstruction","noun","преграда","O","from obstruo"),
(11282,"en","destruction","noun","act of destroying","D","from Latin dēstrūctiō"),
(11283,"en","reconstruct","verb","To construct again","R","From re- + construct."),
(11284,"en","reconstruction","noun","action de rebâtir","R","From re- + construction."),
(11285,"en","constructive","adj","Relating to or causing construction","C","From Latin cōnstrūctīvus"),
(11286,"en","structuralism","noun","theory of sociology","S","From structural + -ism."),
(11287,"en","infrastructure","noun","underlying base","F","Borrowed from French infrastructure"),
(11288,"en","destructive","adj","Causing destruction","D","participle of dēstruere"),
(11292,"de","konstruieren","verb","technisches Objekt","C","from Latin construere"),
(11294,"de","Obstruktion","noun","obstruction","O","From Latin obstructio"),
(11297,"de","rekonstruieren","verb","originalgetreu","R","after French reconstruire"),
(11306,"fr","constructeur","noun","qui construit","C","b. lat. constructor"),
(11307,"fr","instruire","verb","Enseigner quelque chose","I","lat. instruere"),
(11308,"fr","instruction","noun","обучение","I","supin instructum de instruere"),
(11311,"fr","destruction","noun","Action de détruire","D","lat. impérial destructio"),
(11312,"fr","reconstruction","noun","reconstruire un bâtiment","R","Dér. de reconstruire"),
(11314,"fr","constructif","adj","résultat positif","C","b. lat. constructivus"),
(11315,"fr","structuralisme","noun","structuralism","S","Dér. de structural"),
(11317,"fr","destructif","adj","разрушительный","D","b. lat. destructivus"),
(11318,"es","estructura","noun","структура","S","Latin strūctūra, from struō"),
(11319,"es","estructural","adj","structural","S","From estructura + -al"),
(11320,"es","construir","verb","to build","C","borrowing from Latin cōnstruere"),
(11322,"es","constructor","adj","Que construye","C","Late Latin cōnstructor"),
(11323,"es","instruir","verb","to instruct","I","Latin īnstruere"),
(11324,"es","instrucción","noun","instruction","I","Latin īnstrūctiōnem"),
(11325,"es","obstruir","verb","to obstruct","O","borrowing from Latin obstruere"),
(11326,"es","obstrucción","noun","obstruction","O","Derived from Latin obstrūctiōnem"),
(11327,"es","destruir","verb","разрушать","D","Latin dēstruō."),
(11328,"es","destrucción","noun","destruction","D","from dēstruō"),
(11330,"es","reconstruir","verb","construir de nuevo","R","Latin re- + cōnstruō"),
(11332,"es","estructuralismo","noun","structuralism","S","From estructural + -ismo"),
(11333,"es","infraestructura","noun","infrastructure","F","From infra- + estructura"),
(11334,"es","destructivo","adj","разрушительный","D","Latin dēstrūctīvus"),
(11336,"it","strutturale","adj","attinente alla struttura","S","From struttura + -ale"),
(11340,"it","istruire","verb","per un determinato compito","I","From Latin īnstruō"),
(11341,"it","istruzione","noun","con insegnamenti teorici","I","From Latin īnstrūctiōnem"),
(11342,"it","ostruire","verb","to obstruct","O","Borrowed from Latin obstruere"),
(11343,"it","ostruzione","noun","obstruction, blockage","O","From Latin obstrūctiōnem"),
(11345,"it","distruzione","noun","ingente danno","D","Borrowed from Latin dēstrūctiōnem"),
(11348,"it","costruttivo","adj","utile a costruire","C","constructivus"),
(11349,"it","strutturalismo","noun","strutture portanti","S","strutturale"),
(11351,"it","distruttivo","adj","destructive","D","past participle of Latin dēstruere"),
(11355,"ru","конструктор","noun","специалист, конструирующий","C","from Late Latin cōnstructor"),
(11361,"ru","конструктивный","adj","constructive (helpful)","C","ultimately from Latin cōnstructīvus"),
(11363,"ru","инфраструктура","noun","комплекс структур","F","инфра- (infra-) + структу́ра"),
]
HOLD={
 "11309":"French obstruction archival gloss is not enough to distinguish Latin path from source-specific later political/sports English adoption.",
 "11339":"Treccani verifies noun costruttore, but exact archived role here is adjective. Do not reuse noun frequency or silently change POS.",
 "11352":"Unbound exact Russian noun historical route; inherited adjectives must not be claimed by shape alone.",
 "11357":"Russian political obstruction exact donor not directly documented by the broad lexical article.",
 "11360":"Recipient route explicitly marked possible, not demonstrated.",
 "11364":"Recipient route explicitly marked possible, not demonstrated.",
}
URL={"en":"https://www.merriam-webster.com/dictionary/","de":"https://www.duden.de/rechtschreibung/","es":"https://dle.rae.es/","it":"https://www.treccani.it/vocabolario/","ru":"https://gramota.ru/poisk?mode=slovari&query="}
SERIAL={11273:(11272,),11278:(11277,),11284:(11283,),11286:(11273,),11287:(11316,),11297:(11313,),11312:(11313,),11319:(11318,),11332:(11319,),11336:(11335,),11349:(11336,)}
INTERMEDIATES={11278:"n24003",11280:"n31924",11282:"n13468",11294:"n31924",11308:"n24003",11311:"n13468",11324:"n24003",11326:"n31924",11328:"n13468",11341:"n24003",11343:"n31924",11345:"n13468"}
def signed(work,path,receipt,hash_key):
    raw=gzip.decompress((work/path).read_bytes())
    if sha256(raw).hexdigest()!=json.loads((work/receipt).read_text())[hash_key]:
        raise ValueError(("source drift",path))
    return list(map(json.loads,raw.splitlines()))
def run(w,ls,member,cache):
    if digest(ls)!=LS_PIN or digest(member)!=MEMBER_LOCK:raise ValueError("wrong pinned receipts")
    ids={m[1].decode():dict(entry=m[1].decode(),locus_sha256=sha256(m[0]).hexdigest(),
                head=H.search(m[0])[1].decode()) for m in E.finditer(ls.read_bytes())
         if m[1].decode() in {r[2] for r in BRANCH.values()}|set(INTERMEDIATES.values())|{"n45638"}}
    for _,_,i,head in BRANCH.values():
        if latin(ids[i]["head"]).replace("-","")!=head:raise ValueError(("Latin head drift",i,head))
    article={r["archive_id"]:r["article_options"] for r in signed(w,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")}
    ar={r["scope"]:r for r in load(w,"integrated-model-scope-evidence","scope_sha256")}
    fr=retrieve(w,cache)
    it_data=load(w,"it-treccani-current-pos-formation-cues","output_sha256")
    it={r["word"]:r for r in it_data}
    with sql(member) as d: pos={"et11:membership:"+i.rsplit(":",1)[-1]:p for i,p in d.execute("select id,pos from archive_evidence")}
    out=[]
    m_effective={}
    for i,l,word,p,gl,b,mark in ROWS:
        k=f"et11:membership:{i}";r=ar[k]; key,first,lat,_=BRANCH[b];m=f"stage643:model:struct:{l}:{key}"
        if (r["language"],r["word"],pos[k],r["authority"],r["family"])!=(l,word,p,"exact_confirmed_archive_scope","et11:family:struct") or gl.casefold() not in r["gloss"].casefold() or r["documented_model"] not in (None,m):
            raise ValueError(("archival reading changed",i,word,r["gloss"]))
        if l=="fr":
            url,hash_,txt,t=fr[k]
            if t!={"adj":"adjectif","noun":"nom","verb":"verbe"}[p] or mark not in txt:raise ValueError((i,"TLFi exact donor drift"))
            evidence=[url,hash_,sha256(txt.encode()).hexdigest()]
        elif i in (11348,11349):
            a=it[word]
            if [k,r["family"],p] not in a["current_archive_exact_PoS_scopes"] or not any(x["literal"]==mark for x in a["leads"]):raise ValueError((i,"Treccani drift"))
            evidence=[a["publisher_article"],a["article_byte_sha256"],a["original_etymology_sha256"]]
        else:
            q=[x for x in article.get(k,[]) if x["pos"]==p and mark in unicodedata.normalize("NFC",str(x.get("etymology_text") or ""))]
            if not q:raise ValueError((i,word,mark,"pinned current documentary clause lost"))
            evidence=[URL[l]+word+("/" if l=="it" else ""),[[x["pin"],x["line"],x["raw_sha256"]] for x in q]]
        serial=[]
        for pre in SERIAL.get(i,()):
            parent=f"et11:membership:{pre}"
            kprev=m_effective.get(pre) or ar[parent]["documented_model"]
            if not kprev or kprev.split(":",4)[-1]!=key:raise ValueError((i,pre,"wrong bound serial branch"))
            serial.append(parent)
        out.append(dict(archive_id=k,word=word,language=l,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
            exact_archive_POS=p,first_component=first,stable_model=m,
            reference=[evidence,[LS_URL,ids[lat]]],
            serial_parent_scopes=serial,decision_reason="Explicit earliest branch with exact ancient anchor, not an identical modern ending",
            membership_unchanged=True,frequency_transferred=False,production_changed=False))
        if i in INTERMEDIATES:out[-1]["reference"].append([LS_URL,ids[INTERMEDIATES[i]]])
        m_effective[i]=m
    name="structura-independent-historical-branch-scopes"
    q=dict(approved_archive_histories=len(out),by_language=dict(Counter(r["language"] for r in out)),
           by_exact_first_component=dict(Counter(r["first_component"] for r in out)),documented_holds=HOLD,
           no_frequency_transferred=True,production_changed=False,output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(q,sort_keys=True,indent=2)+"\n")
    print(q)

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for x in ("work","ls","member","cache"):parser.add_argument("--"+x,type=Path,required=True)
    a=parser.parse_args();run(a.work,a.ls,a.member,a.cache)
