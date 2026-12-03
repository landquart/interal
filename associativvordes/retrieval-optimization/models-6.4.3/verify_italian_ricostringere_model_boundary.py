"""Gate an independently documented Italian root-prefix boundary without scoring absence."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json,re,subprocess
from lxml import html
from verify_english_gcide_first_models import load

URL="https://www.sapere.it/sapere/dizionari/dizionari/Italiano/R/RI/ricostringere.html"
def run(w,cache):
    o=cache/"ricostringere-sapere-official.html"
    if not o.exists():
        data=subprocess.run(["curl","-fsSL","--max-time","15","--max-filesize","2500000",URL],capture_output=True,check=True).stdout
        o.write_bytes(data)
    b=o.read_bytes();d=html.fromstring(b)
    h=[z for x in d.xpath("//h1") if (z:=" ".join(x.text_content().split())).casefold()=="ricostringere"]
    body=" ".join(d.text_content().split()).casefold()
    if len(h)!=1 or not re.search(r"comp\.\s+di\s+ri-\s+e\s+costringere",body) or "costringere di nuovo" not in body:
        raise ValueError("same lexeme not verified in independent published dictionary")
    scopes=load(w,"integrated-model-scope-evidence","scope_sha256")
    a,=[x for x in scopes if x["scope"]=="et11:membership:11262"]
    if a["word"]!="costringere" or (m:=a["documented_model"])!="stage643:model:strig:it:prefix:together:con":
        raise ValueError("model boundary not attached to the correct incumbent")
    r=dict(word="ricostringere",root_original_model=m,verified_other_first_model="stage643:model:strig:it:prefix:repetition:ri",
           current_publisher_article=URL,article_sha256=sha256(b).hexdigest(),
           assigned_normative_membership=False,frequency_assigned=False,global_model_horizon_complete=False,
           verified_separate_prefix_governs_independent_current_verb=True,production_changed=False)
    (w/"italian-ricostringere-other-model-boundary-receipt.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","cache"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache)
