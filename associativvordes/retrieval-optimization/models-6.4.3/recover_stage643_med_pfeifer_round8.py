"""Frozen MED entries and publisher Pfeifer article recovery for the exact round-7 residual.
Retrieval only. No membership, first formative, frequency, or rank inferred."""
import base64,gzip,hashlib,io,json,re,sys,urllib.request,zipfile,unicodedata as U
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict,Counter
from lxml import html
from lxml import etree
from audit_stage643_med_short_routes import MIRROR,XML_PIN,ENTRY
W=Path(__file__).parent; O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True)
H=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress(base64.b64decode((W/'stage643-national-round7-remaining-scopes.jsonl.gz.b64.txt').read_bytes()))
Q=list(map(json.loads,raw.splitlines()));assert len(Q)==len({r['scope'] for r in Q})==614
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Interal lexicographic research; source recovery'})
    with urllib.request.urlopen(req,timeout=60) as f:return f.read()
def dump(n,rows):
    b=b''.join((json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n').encode() for x in rows)
    (O/(n+'.jsonl.gz')).write_bytes(gzip.compress(b,mtime=0));return dict(count=len(rows),uncompressed_sha256=H(b))
def key(x):return U.normalize('NFC',x.strip()).casefold()
def med():
    routes=defaultdict(set)
    for r in Q:
        if r['language']!='en' or r['additional_path_hold']:continue
        for e in r['historical_routes']:
            l,h=e['route']
            if l=='enm':routes[key(h)].add(r['scope'])
    with zipfile.ZipFile(io.BytesIO(get(MIRROR))) as z:
        a=[]
        for i in z.infolist():
            if i.is_dir() or i.file_size>200_000_000:continue
            b=z.read(i)
            if H(b)==XML_PIN:a.append((i.filename,b))
    assert len(a)==1,'locked MED XML not found'
    member,b=a[0]; rows=[];seen=set();count=0
    for m in re.finditer(rb'<ENTRY\b.*?</ENTRY>',b,re.S):
        v=m[0];e=etree.fromstring(v);i=e.attrib['ID'];assert i not in seen;seen.add(i);count+=1
        heads={key(''.join(n.itertext())) for n in e.findall('FORM/HDORTH/REG')}
        variants={key(''.join(n.itertext())) for n in e.findall('.//ORTH/REG')}-heads
        hits=(heads|variants)&routes.keys()
        if not hits:continue
        # The frozen byte range is the evidence locator. Include etymology and
        # short sense descriptions only in the review transport, not public article prose.
        et=[' '.join(''.join(n.itertext()).split()) for n in e.xpath('.//ETY | .//ETYM | .//ETYMOL')]
        defs=[' '.join(''.join(n.itertext()).split()) for n in e.xpath('.//DEF')]
        rows.append(dict(entry=i,url=ENTRY+i,member=member,offset=m.start(),entry_sha256=H(v),source_sha256=XML_PIN,
                         hits=[dict(term=h,kind='head' if h in heads else 'variant',scopes=sorted(routes[h])) for h in sorted(hits)],
                         heads=sorted(heads),pos=sorted({n.attrib.get('EXPAN','') for n in e.findall('FORM/POS/PS')}),
                         flags=sorted(k for k in ('DUB','DEL') if k in e.attrib),etymology=et,definitions=defs,
                         raw_base64=base64.b64encode(v).decode()))
    assert count==57028, count
    # Frozen headword XML contains only entry IDs and head/POS. Fetch the
    # publisher's current full entry independently, pinning every fetched byte
    # sequence, without pretending that it is the frozen headword edition.
    def full(r):
        from urllib.parse import urlsplit
        u=urlsplit(r['url']);assert u.scheme=='https' and u.hostname=='quod.lib.umich.edu'
        d=dict(entry=r['entry'],url=r['url'],headword_entry_sha256=r['entry_sha256'],hits=r['hits'],headword_source_sha256=XML_PIN)
        try:
            v=get(r['url']);t=html.fromstring(v);text=' '.join(t.text_content().split())
            d.update(full_article_sha256=H(v),full_article_byte_count=len(v),title=t.xpath('string(//title)'),exact_entry_id_in_page=r['entry'] in v.decode('utf-8','replace'),
                     sections=[dict(tag=n.tag,cls=n.get('class'),text=' '.join(n.text_content().split())) for n in t.xpath("//*[contains(translate(@class,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'etym') or contains(translate(@class,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'definition') or contains(@class,'sense')]") if len(n.text_content().strip())<3500][:80],
                     article_text=text[:16000],status='publisher_article_retrieved',raw_base64=base64.b64encode(v).decode())
        except Exception as e:d.update(status='retrieval_failed',error=repr(e))
        return d
    with ThreadPoolExecutor(max_workers=4) as pool:fullrows=list(pool.map(full,rows))
    return dict(status='exact_edition_verified',source_sha256=XML_PIN,entries_scanned=count,target_terms=len(routes),target_scopes=len(set().union(*routes.values())),full_articles=dict(states=dict(Counter(r['status'] for r in fullrows)),**dump('med-full-entries',fullrows)),**dump('med-exact-entries',rows))
def pfeifer():
    f=W/'pfeifer-exact-head-priority-articles.expanded.jsonl.gz';b=gzip.decompress(f.read_bytes())
    rec=json.loads((W/'pfeifer-exact-head-priority-articles.expanded-receipt.json').read_text())
    assert H(b)==rec['output_sha256']
    targets=defaultdict(set)
    for r in Q:
        if r['language']=='de' and not r['additional_path_hold']:targets[r['word']].add(r['scope'])
    rows=[r for r in map(json.loads,b.splitlines()) if r['word'] in targets and r['status']=='article_names_exact_head']
    def fetch(r):
        from urllib.parse import urlsplit
        u=urlsplit(r['url']);assert u.scheme=='https' and u.hostname=='www.dwds.de' and u.path.startswith('/wb/etymwb/')
        d=dict(word=r['word'],scopes=sorted(targets[r['word']]),url=r['url'],previous_byte_sha256=r['public_article_byte_sha256'])
        try:
            raw=get(r['url']);tree=html.fromstring(raw);d['current_byte_sha256']=H(raw)
            old={x['normalized_article_sha256'] for x in r['exact_head_sections']}
            ss=[]
            for e in tree.xpath("//*[contains(concat(' ',normalize-space(@class),' '),' etymwb-entry ')]"):
                names=[n.text_content().strip() for n in e.xpath(".//*[contains(concat(' ',normalize-space(@class),' '),' etymwb-orth ')]")]
                if r['word'] not in names:continue
                t=' '.join(e.text_content().split());h=H(t.encode())
                ss.append(dict(heads=names,normalized_sha256=h,normalized_pin_match=h in old,section_text=t if h in old else None))
            d['sections']=ss;d['status']='exact_normalized_article_verified' if len(ss)==1 and ss[0]['normalized_pin_match'] else 'article_changed_or_ambiguous'
        except Exception as e:d.update(status='retrieval_failed',error=str(e))
        return d
    with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(fetch,rows))
    return dict(status='completed_locator_cohort',prior_receipt_pin=rec['output_sha256'],targets=len(targets),attempted=len(rows),states=dict(Counter(r['status'] for r in out)),**dump('pfeifer-exact-entries',out))
def safe(f):
    try:return f()
    except Exception as e:return dict(status='failed',error=repr(e))
with ThreadPoolExecutor(max_workers=2) as pool:results=dict(zip(('MED','Pfeifer'),pool.map(safe,[med,pfeifer])))
receipt=dict(schema='stage643-national-round8-source-recovery/1',input_sha256=H(raw),scopes=len(Q),results=results,automatic_model_assignments=0)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,indent=2))
