"""Bound the documented Italian costrittivo contender without conferring membership."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
import json,subprocess
from lxml import html
from inventory_model_frequency_scopes import digest
from review_frequency_model_frontier import recalc
from recover_public_wac_unigrams import SOURCES,read_totals,norm_ipm
import reconstruct_hermit_lookup_pipeline as h

TARGET="costrittivo"; FORMS={TARGET,"costrittiva","costrittivi","costrittive"}

def go(w,repo,pkg,wheel,src,itwac,cache):
    u="https://www.treccani.it/vocabolario/"+quote(TARGET)+"/"
    p=cache/(sha256(u.encode()).hexdigest()+".html")
    if not p.exists():
        b=subprocess.run(["curl","-fsSL","--max-time","15","--max-filesize","2500000",u],capture_output=True,check=True).stdout;p.write_bytes(b)
    raw=p.read_bytes();d=html.fromstring(raw)
    j=d.xpath("//script[@id='__NEXT_DATA__']/text()")
    f=html.fragment_fromstring(json.loads(j[0])["props"]["pageProps"]["data"]["content"],create_parent="div")
    descriptor=" ".join(f.xpath('./p')[1].text_content().split()).casefold()
    if not {"constrictivus","constringĕre"}<=set(descriptor.replace(',',' ').replace(':',' ').replace('[',' ').replace(']',' ').split()) or d.xpath("//link[@rel='canonical']/@href")!=[u]:
        raise ValueError("separate Italian documentary adjective not proved")
    public=json.loads((w/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    cfg={x["id"]:x for x in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if x["language"]=="it"}
    h.TRACK["it"].update(FORMS)
    data=[];bounds=[]
    for y in ("2016","2018"):
        r=h.go("it",y,pkg,wheel,src,repo,public[y+"-it"])
        if not r["byte_identical_uncleaned"]:raise ValueError("detached subtitles dated edition")
        lx={}
        for form in sorted(FORMS):
            x=r["heads"][form];lo=x["historical_intermediate"];hi=x["approved_cleaned"]
            if lo!=hi and (not lo or not hi or lo[-1]!=hi[-1]):raise ValueError(("unexplained final lookup form",form))
            lx[form]=x
        upper=sum(v["approved_cleaned"][-1] for v in lx.values() if v["approved_cleaned"])
        # Count every separately mapped morphological variant in addition
        # to the canonical entry. Do not allocate any row to one reading.
        bounds.append(dict(source=r["source"],ipm=[0,upper]))
        data.append(dict(source=r["source"],spelling_upper_ipm=upper,hash=r["published_uncleaned_sha256"],raw_loci=lx))
    _,pin,bod,den,_,rows,count=SOURCES["it"]
    if digest(itwac)!=pin:raise ValueError("wrong complete original itWaC")
    n,t,k,s,_=read_totals(itwac,FORMS,FORMS)
    if (n,t,k)!=(rows,count,bod):raise ValueError("changed complete original itWaC counting universe")
    sid=next(a for a in cfg if "sorted.it.lemma" in a)
    file=repo/"frequency lists"/sid
    if digest(file)!=cfg[sid]["sha256"]:raise ValueError("bad approved itWaC revision")
    normalized={k:Decimal(v) for r in json.loads(file.read_text(),parse_float=Decimal).values() for k,v in r.items() if k in FORMS}
    if TARGET not in normalized or norm_ipm(s[TARGET],den)!=normalized[TARGET]:raise ValueError("cannot reconcile participant")
    upper=float(sum(max(norm_ipm(s[x],den),normalized.get(x,0)) for x in FORMS))
    data.append(dict(source=sid,spelling_upper_ipm=upper,raw_exact_form_counts=dict(s),complete_original_token_scope_read=True))
    bounds.append(dict(source=sid,ipm=[0,upper]))
    f,ipm=recalc(bounds,cfg)
    saved=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    r=dict(word=TARGET,model="stage643:model:strig:it:prefix:together:con",dictionary=u,
      named_derived_adjective=True,source_article_sha256=sha256(raw).hexdigest(),F=f,weighted_ipm=ipm,ipm_by_source=bounds,
      data=data,frequency_has_no_allocated_sense=True,target_family_membership_not_awarded=True,
      whole_model_pool_closed=False,joined_archive_sha256=saved["scope_sha256"],production_changed=False)
    recip=w/"italian-costrittivo-bounded-competitor-receipt.json"
    recip.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(f,bounds,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","repo","pkg","wheel","src","itwac","cache"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();go(a.work,a.repo,a.pkg,a.wheel,a.src,a.itwac,a.cache)
