"""Re-read only missing public Kaikki articles. Never substitute another edition."""
import concurrent.futures,gzip,hashlib,json,sys,urllib.request,urllib.parse,time
from pathlib import Path
languages={'de':'German','es':'Spanish','en':'English'}
def read(row):
    w=row['word']
    url='https://kaikki.org/dictionary/'+languages[row['language']]+'/meaning/'+'/'.join(urllib.parse.quote(x,safe='') for x in (w[:1],w[:2],w))+'.jsonl'
    rec=dict(id=row['id'],word=w,url=url,source=row['source'],status='unavailable')
    for attempt in range(2):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Interal lexicography/1.0 (github.com/landquart/interal)'})
            with urllib.request.urlopen(req,timeout=12) as res: body=res.read(16000000)
            rec['response_sha256']=hashlib.sha256(body).hexdigest()
            rec['status']='no_article_match'
            for line in body.splitlines(keepends=True):
                x=json.loads(line)
                if x.get('word')!=w or x.get('pos')!=row['pos'] or x.get('lang_code')!=row['language']:continue
                slots=x.get('senses',[])
                rec['status']='different_edition'
                rec['supplemental_readings']=[z.get('glosses',[]) for z in slots]
                if row['source'][3] not in {hashlib.sha256(b).hexdigest() for b in (line,line.rstrip(b'\r\n'),line.rstrip(b'\r\n')+b'\n')}:continue
                slot=row['source'][4]
                if slot<len(slots) and slots[slot].get('glosses'):
                    rec.update(status='exact_row',gloss=slots[slot]['glosses']);break
            break
        except Exception as e:
            rec['error']=str(e)[:140]
            if getattr(e,'code',0) in (403,404,429):break
            time.sleep(1)
    time.sleep(.25)
    return rec
if __name__=='__main__':
    import collections
    rows=json.loads(Path(__file__).with_name('public_d412.json').read_text())
    assert len(rows)==len({r['id'] for r in rows})==66
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        records=list(pool.map(read,rows))
    print(collections.Counter(x['status'] for x in records))
    for r in records: print(r['word'],r['status'],r.get('error',''),str(r.get('supplemental_readings'))[:160])
    Path('readings.json').write_text(json.dumps(records,ensure_ascii=False,sort_keys=True))
