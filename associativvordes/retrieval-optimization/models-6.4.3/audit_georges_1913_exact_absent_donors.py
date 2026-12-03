"""Find named Latin donor headings in the UZH version of Georges without republishing entries."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re,sqlite3,struct,zlib
from audit_remaining_earliest_source_paths import locked
from audit_classical_source_presentation_gaps import normalized_heads
from inventory_model_frequency_scopes import digest,dump
from reopen_classical_model_chains import latin

PIN="843408819700d951fa4d7ada58fb0a0f9bd0893388db58720bdbe36bb60a0eb2"
PUB="https://www.iaka.uzh.ch/de/klph/it/mls.html"
SRC="https://www.iaka.uzh.ch/apps/static/MLS/files/dictan/Georges_Karl_Ernst_-_Lateinisch-Deutsch_vers.5.fdb"
EDITION="K. E. Georges (1913); UZH/Roelli digital version 5, 2016-09-01"
def literal_key(word):
    return latin(re.sub(r"^\s*\d+[.)]?\s+","",word.strip()).strip(".,;")).replace("-","")

def exact_article_slices(c, wanted, total):
    seen=0;out={}
    for start,compress in c.execute("select article_block_id,article_block from article_blocks order by article_block_id"):
        data=zlib.decompress(compress)
        count=struct.unpack_from(">I",data)[0]
        if start!=seen or count<=0 or start+count>total:raise ValueError("noncontinuous article index block")
        lengths=struct.unpack_from(f">{count}I",data,4);off=(count+1)*4
        if off+sum(lengths)+4!=len(data) or data[-4:]!=b"\0"*4:raise ValueError("dictionary container article framing mismatch")
        for j,n in enumerate(lengths):
            i=start+j
            if i in wanted:out[i]=(start,off,n,sha256(data[off:off+n]).hexdigest())
            off+=n
        seen+=count
    if seen!=total or len(out)!=len(wanted):raise ValueError("all original lexical entries need independently reconciled article locators")
    return out

def run(w,source,lewis):
    if digest(source)!=PIN:raise ValueError("wrong UZH alternative source bytes")
    h=locked(w,"classical-exact-model-route-evidence.jsonl.gz","classical-model-route-receipt.json","exact_route_sha256")
    s=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    old=normalized_heads(lewis); wanted=defaultdict(list)
    for i,x in h.items():
        y=s[i]
        if x["status"]!="not_in_exact_classical_edition" or y["documented_model"] or y.get("owner_derivative_rank_exclusion") or y["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope","owner_accepted"} or y["role"]=="base":continue
        d=x["latin_mention_sequence"][0]["key"]
        if d not in old:wanted[d].append((i,y))
    hits=defaultdict(list)
    with sqlite3.connect(source.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as c:
        c.execute("pragma query_only=on")
        n=0
        for i,printed in c.execute("select word_id,word from words order by word_id"):
            if i!=n:raise ValueError("published head identifiers are not contiguous")
            n+=1
            key=literal_key(printed)
            if re.fullmatch("[a-z]+",key) and key in wanted:hits[key].append(i)
        if n!=54743:raise ValueError("expected complete alternate digital dictionary release")
        body=exact_article_slices(c,{i for v in hits.values() for i in v},n)
    names=(("stage643-gaffiot1934-draft-exact-head-locators","output_sha256","scope"),
           ("stage643-ducange-exact-alternative-medieval-coverage","local_private_named_source_locators_sha256","scoped_archive"))
    earlier=set()
    for name,ld,field in names:
        blob=gzip.decompress((w/(name+".jsonl.gz")).read_bytes())
        if sha256(blob).hexdigest()!=json.loads((w/(name+"-receipt.json")).read_text())[ld]:
            raise ValueError("prior original secondary lookup pin mismatch")
        earlier.update(json.loads(line)[field] for line in blob.splitlines())
    out=[]
    for key,ids in sorted(hits.items()):
        locs=[dict(article_index=i,block_index=body[i][0],offset=body[i][1],encoding_size=body[i][2],source_record_hash=body[i][3]) for i in ids]
        for i,y in wanted[key]:
            out.append(dict(scope=i,language=y["language"],word=y["word"],family=y["family"],named_donor=key,
                possible_georges_editorial_locators=locs,new_to_the_other_retained_lookup_sets=i not in earlier,witness_only_no_model_promotion=True))
    name="stage643-georges1913-exact-head-locators"
    receipt=dict(edition=EDITION,publisher=PUB,publisher_file=SRC,source_bytes_sha256=PIN,
      original_source_lookup_records=n,source_article_locators_independently_verified=len(body),
      distinct_donor_keys_censused=len(wanted),unresolved_archival_scopes_censused=sum(map(len,wanted.values())),
      distinct_published_donor_head_matches=len(hits),matched_recipient_scope_locators=len(out),
      matched_scopes_not_in_prior_Du_Cange_or_Gaffiot_lookups=sum(q["new_to_the_other_retained_lookup_sets"] for q in out),
      by_language=dict(Counter(q["language"] for q in out)),no_source_content_redistributed=True,
      no_lexical_or_frequency_claims_accepted_by_lookup=True,production_changed=False,
      output_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.lewis)
