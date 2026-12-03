"""Common fail-closed verifier for grouped developmental lexical proofs."""
from argparse import ArgumentParser
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from itertools import islice
import gzip
import json
from inventory_stage643_exact_remaining_work import locked
from bind_direct_archive_formations import normal,readings
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import E,H,LS_PIN,LS_URL,latin
from verify_manufactura_recipient_cohort import editorial

@dataclass(frozen=True)
class Case:
    family: str
    language: str
    word: str
    pos: str
    slot: int
    gloss: str
    articles: tuple
    # Native route can stop at an entry; extra editorially verified ancestry
    # is separate, never filled in as an automatic inheritance.
    native_prefix: tuple | None
    full_classical_chain: tuple
    first_component: str
    model_tail: str
    reason: str
    authority: str="exact_confirmed_archive_scope"
    exact_native_article_sha256: str | None=None
    # Explicit human-reviewed equivalence only: (article gloss, local filename,
    # edition digest, line, row digest, sense slot, local exact gloss).
    local_gloss_bridge: tuple | None=None

def args():
    p=ArgumentParser()
    for arg in ("work","native","source","editors"):
        p.add_argument("--"+arg,type=Path,required=True)
    return p.parse_args()

def run_package(w,native,source,ed,label,cases,historical):
    if digest(source)!=LS_PIN:
        raise ValueError("unapproved Latin edition")
    nodes={m[1].decode():m[0] for m in E.finditer(source.read_bytes()) if m[1].decode() in historical}
    if set(nodes)!=set(historical):
        raise ValueError("historical nodes missing")
    for k,(form,*qs) in historical.items():
        if latin(H.search(nodes[k])[1].decode())!=form or not all(q in nodes[k] for q in qs):
            raise ValueError(f"unverified original word or role: {k!r}")
    ids={"et11:membership:"+i for i in cases}
    dev={r["id"] for q in locked(w,"archival-model-scopes-4362.jsonl.gz","scope-intake-receipt.json","scope_sha256")
         for r in q["archive_scope_rows"] if r["id"] in ids and r["input_partition"]=="development"}
    if ids!=dev:
        raise ValueError("not exclusively development")
    arc={q["scope"]:q for q in locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256") if q["scope"] in dev}
    nat={q["archive_id"]:q for q in locked(native,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256") if q["archive_id"] in dev}
    needs_articles={"et11:membership:"+i for i,c in cases.items() if c.native_prefix is None}
    native_articles={q["archive_id"]:q for q in locked(native,"archive-model-article-options.jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256")
                     if q["archive_id"] in needs_articles} if needs_articles else {}
    out=[]
    seen_lexical_sources={}
    seen_edition_hashes={}

    for i,c in cases.items():
        k="et11:membership:"+i; r=arc[k]
        if (r["family"],r["language"],r["word"],r["gloss"],r["authority"])!=(
              "et11:family:"+c.family,c.language,c.word,c.gloss,c.authority) or r["role"]=="base" or r.get("owner"):
            raise ValueError(f"exact archived recipient changed: {k}")
        local=[]
        if c.native_prefix is None:
            a = native_articles[k]
            if not c.exact_native_article_sha256 or (a["language"],a["word"],a["lexeme"],a["sense"])!=(
                    c.language,c.word,r["lexeme"],r["sense"]):
                raise ValueError(f"unverified independently bound native article: {k}")
            frozen_gloss=c.gloss
            if c.local_gloss_bridge is not None:
                frozen_gloss,filename,edition,line,body_digest,slot,gloss=c.local_gloss_bridge
                if filename!=c.language+"-native.gz" or line<1 or slot<0:
                    raise ValueError("unapproved local language edition or slot")
                path=source.parent/filename
                if path not in seen_edition_hashes:
                    seen_edition_hashes[path]=digest(path)
                if seen_edition_hashes[path]!=edition:
                    raise ValueError("local article edition changed")
                with gzip.open(path,"rb") as stream:
                    raw=next(islice(stream,line-1,line))
                article=json.loads(raw)
                if sha256(raw).hexdigest()!=body_digest or (
                    article.get("lang_code"),article.get("word"),article.get("pos"),article["senses"][slot].get("glosses")
                )!=(c.language,c.word,c.pos,[gloss]):
                    raise ValueError("exact local native-language witness changed")
                local.append(["local_native_dictionary_lexical_witness",filename,edition,line,body_digest,slot])
            choices = [(ar,slot) for ar in a["article_options"] if ar["pos"]==c.pos for slot in readings(ar)
                       if normal(frozen_gloss) in {normal(g) for g in slot["glosses"]}]
            if len(choices)!=1:
                raise ValueError("the independently reviewed source is not scoped to one native reading")
            ar,slot=choices[0]
            if (ar["raw_sha256"],slot["slot"])!=(c.exact_native_article_sha256,c.slot):
                raise ValueError("native source identity drift")
            native_locus=[ar["pin"],ar["line"],c.slot,ar["raw_sha256"]]
        else:
            a=nat[k]
            if (a["word"],a["lexeme"],a["sense"],a["archived_pos"],a["native_locus"][2])!=(c.word,r["lexeme"],r["sense"],c.pos,c.slot):
                raise ValueError(f"exact native recipient changed: {k}")
            links=a["classical_chain"]
            if tuple(z["entry"] for z in links)!=c.native_prefix or any(
                  z["byte_sha256"]!=sha256(nodes[z["entry"]]).hexdigest() for z in links):
                raise ValueError("classical identity or route changed")
            native_locus=a["native_locus"]
        prefix=c.native_prefix or ()
        if not c.full_classical_chain or c.full_classical_chain[:len(prefix)]!=prefix:
            raise ValueError("extra roles would replace previously exact route")
        mod=f"stage643:model:{c.family}:{c.language}:{c.model_tail}"
        if r["documented_model"] not in (None,mod):
            raise ValueError("cannot displace documented model")
        for pub in c.articles:
            if pub not in seen_lexical_sources:
                seen_lexical_sources[pub]=editorial(*pub,ed)
        out.append(dict(archive_id=k,language=c.language,word=c.word,family=r["family"],lexeme=r["lexeme"],sense=r["sense"],
           first_component=c.first_component,stable_model=mod,
           reference=[*[seen_lexical_sources[p] for p in c.articles],native_locus,*local,[LS_URL,[[p,sha256(nodes[p]).hexdigest()] for p in c.full_classical_chain]]],
           decision_reason=c.reason,no_membership_or_frequency_transferred=True,production_changed=False))
    rc=dict(working_scope_count=len(out),new_memberships=0,frequencies_transferred=0,
        editorial_source_checks=len(seen_lexical_sources),historical_nodes_checked_once=len(nodes),
        production_changed=False,output_sha256=dump(w/(label+".jsonl.gz"),out))
    (w/(label+"-receipt.json")).write_text(json.dumps(rc,sort_keys=True,indent=2)+"\n")
    print(rc)
