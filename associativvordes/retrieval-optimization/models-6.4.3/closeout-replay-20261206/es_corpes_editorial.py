"""Acquire only strict native single-sense shortlist original DLE pages."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import collections,gzip,json,sys,urllib.request,urllib.parse,unicodedata,re
from lxml import html
from automatic_frequency import digest
n=lambda s:re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
POS={'N':'sustantivo','V':'verbo','A':'adjetivo','R':'adverbio'}
EXPLICIT_HOLD={'ciudadano','equivalente','convocatoria','resignar','homocigoto','numerador','libertador','dormancia'}
def editorial(path,w,code):
    if not path.is_file():return None
    d=html.parse(str(path)); aa=d.xpath('//article[@class="o-main__article"]')
    if len(aa)!=1:return None
    a=aa[0]; heads=[x.text_content().strip() for x in a.xpath('.//h1')]
    tags=sorted({x.get('title','') for x in a.xpath('.//abbr[@class="cat"]')})
    allowed={w}
    if code in {'N','A'}:
        if w.endswith('o'):allowed.add(w+', '+w[:-1]+'a')
        elif w.endswith(('or','ón','ín')):allowed.add(w+', '+w+'a')
    if len(heads)!=1 or heads[0] not in allowed or not any(g.startswith(POS[code]) for g in tags):return None
    return {'articleCount':1,'headings':heads,'pos':tags,'articleUrl':'https://dle.rae.es/'+urllib.parse.quote(w),
            'raw_sha256':digest(path)}
def strict(census):
    r={}
    for w,d in census.items():
        if w in EXPLICIT_HOLD or not all(len(x['exact_slots'])==1 for x in d['dictionary_hits']):continue
        es=next(x for x in d['dictionary_hits'] if x['edition']=='es')['exact_slots'][0]
        if n(d['archived_reading'] or '') not in {n(g) for g in es['gloss']}:continue
        r[w]=d
    return r
if __name__=='__main__':
    source,cache,out=map(Path,sys.argv[1:]); cache.mkdir(exist_ok=True)
    words=strict(json.load(gzip.open(source,'rt'))['review_candidates'])
    def acquire(t):
        w,d=t;f=cache/(w+'.html')
        try:
            if not f.exists():
                u='https://dle.rae.es/'+urllib.parse.quote(w)
                with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=10) as h:
                    raw=h.read(300000)
                    if len(raw)<800 or h.read(1): return w,None,'invalid_length'
                f.write_bytes(raw)
            e=editorial(f,w,d['lane']['grammatical_code'])
            return w,e,'editorial_pass' if e else 'editorial_head_or_POS_unproven'
        except Exception as x:return w,None,type(x).__name__
    print('strict DLE shortlist',len(words),flush=True)
    with ThreadPoolExecutor(max_workers=10) as ex: results=list(ex.map(acquire,words.items()))
    doc=dict(heads=dict((w,e) for w,e,r in results if e),statuses=dict((w,r) for w,e,r in results),counts=dict(collections.Counter(r for w,e,r in results)))
    out.write_bytes(gzip.compress((json.dumps(doc,ensure_ascii=False,sort_keys=True)+'\n').encode(),mtime=0))
    print(doc['counts'],sorted(doc['heads']))
