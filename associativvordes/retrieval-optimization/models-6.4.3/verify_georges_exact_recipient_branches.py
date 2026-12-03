"""Verify shared source roles in exact modern scope without republishing Georges."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re,sqlite3,zlib
from audit_georges_1913_exact_absent_donors import PIN,PUB,SRC,EDITION,literal_key,exact_article_slices
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
RULES={
 "attractiuus":(5292,"attraho","n4383","attraho","trah","ad-","prefix:direction:ad",
 "Georges confirms the exact historical adjective and its attrahere branch. Both exact donor routes retain the earlier toward-drawing prefix even when the modern adjective ends in a local or Latin adjectival form."),
 "intensus":(26797,"intendo","n24136","intendo","tend","in-","prefix:direction:in",
 "The named adjective is the participial derivative of in-tendo. The already documented earlier directional prefix precedes the participial construction; the old and current adjectival readings do not determine token frequency."),
 "portator":(39124,"porto","n37152","porto","port","-tor","latin-pivot:portator",
 "Georges explicitly links the carrier noun to porto. RAE documents this same substantive noun route; the accepted scope is a carrier, not a similar word class or a different technical lexical head."),
 "retrogradus":(43595,"retrogradior","n19798","gradior","grad","retro-","prefix:back:retro",
 "Georges identifies retrogradior and separately attests the exact parent with the backward-step sense. The historical retro- affix is distinct from the model announced by bare re-; the Spanish adjective retains the earlier route."),
}
CASES={
 "12151":("attractive","en","adj","attractiuus","https://www.merriam-webster.com/dictionary/attractive"),
 "12195":("atractivo","es","adj","attractiuus","https://dle.rae.es/atractivo"),
 "11850":("intense","en","adj","intensus","https://www.merriam-webster.com/dictionary/intense"),
 "11881":("intense","fr","adj","intensus","https://www.cnrtl.fr/etymologie/intense"),
 "11900":("intenso","es","adj","intensus","https://dle.rae.es/intenso"),
 "11919":("intenso","it","adj","intensus","https://www.treccani.it/vocabolario/intenso/"),
 "9291":("portador","es","noun","portator","https://dle.rae.es/portador"),
 "4982":("retrógrado","es","adj","retrogradus","https://dle.rae.es/retr%C3%B3grado"),
}
HOLDS={
 "reclamo":"The pending English scope is a historical noun in falconry, not the separately documented modern reclaim verb.",
 "sacrificium":"The historical donor is clear; first model notation must preserve the bound formative element of the historical compound instead of assigning generic Latinate noun morphology.",
 "uestitura":"The exact historical Latin cloth noun is attested, but the currently frozen English covering-of-clothing reading needs an independent recipient link beyond similarly glossed garments.",
}
def get_slices(source):
    ids={v[0] for v in RULES.values()}|{43592}
    out={}
    with sqlite3.connect(source.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as c:
        c.execute("pragma query_only=on")
        for i,(start,off,size,att) in exact_article_slices(c,ids,54743).items():
            word,=c.execute("select word from words where word_id=?",(i,)).fetchone()
            packed,=c.execute("select article_block from article_blocks where article_block_id=?",(start,)).fetchone()
            data=zlib.decompress(packed)[off:off+size]
            if sha256(data).hexdigest()!=att:raise ValueError("article bytes differ")
            out[i]=(literal_key(word),unescape(re.sub(r"<[^>]*>", " ",data.decode())),att)
    return out
def run(w,source,lewis):
    if (digest(source),digest(lewis))!=(PIN,LS_PIN):raise ValueError("source bytes changed")
    target=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    native=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    articles=get_slices(source); older={m[1].decode():m[0] for m in E.finditer(lewis.read_bytes())}
    aux=articles[43592]
    if aux[0]!="retrogradior" or not re.search(r"gressus sum.+rückwärts",aux[1]):
        raise ValueError("no independently printed backward step verbal ancestor")
    out=[]
    for n,(word,l,p,d,ref) in CASES.items():
        a,marker,oldid,oldhead,f,first,pattern,why=RULES[d]
        i="et11:membership:"+n; x,y=native[i],target[i]
        m=f"stage643:model:{f}:{l}:{pattern}"
        if (y["word"],y["language"],y["family"],x["archived_pos"],x["lexeme"],x["sense"])!=(word,l,"et11:family:"+f,p,y["lexeme"],y["sense"]) or y["role"]=="base" or y["documented_model"] not in (None,m) or y["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"} or y.get("owner_derivative_rank_exclusion"):
            raise ValueError(("inadmissible scope for conservative role evidence",i))
        if x["latin_mention_sequence"][0]["key"]!=d:raise ValueError(("frozen native evidence does not bind named donor",i))
        b,title_source,primary_hash=articles[a]
        if b!=d or marker not in title_source or latin(H.search(older[oldid])[1].decode()).replace("-","")!=oldhead:
            raise ValueError(("source-defined lexical role changed",i))
        source_claims=[[PUB,EDITION,SRC,a,primary_hash],[LS_URL,oldid,sha256(older[oldid]).hexdigest()],ref,["pinned_exact_native_scope",x["native_locus"]]]
        if d=="retrogradus":source_claims.append([PUB,43592,aux[2]])
        out.append(dict(archive_id=i,word=word,language=l,family=y["family"],lexeme=y["lexeme"],sense=y["sense"],exact_archive_POS=p,
             first_component=first,stable_model=m,decision_reason=why,reference=source_claims,
             no_source_article_text_redistributed=True,membership_unchanged=True,frequency_transferred=False,production_changed=False))
    slug="georges1913-exact-recipient-branches"
    receipt=dict(exact_recipient_scopes=len(out),exact_historical_cohorts=len(RULES),by_language=dict(Counter(s["language"] for s in out)),
        ambiguous_held_readings=HOLDS,publisher_rights_retained=True,production_changed=False,output_sha256=dump(w/(slug+".jsonl.gz"),out))
    (w/(slug+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(receipt)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.lewis)
