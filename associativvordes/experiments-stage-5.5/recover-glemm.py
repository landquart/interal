"""Retry each exact locked GLeMM artifact independently; never substitute new data."""
import concurrent.futures,hashlib,json,pathlib,subprocess,sys
from preflight import HERE,atomic,read
sys.path.insert(0,str(HERE.parent/'importers'))
from fetch_sources import acquisition_urls
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);root.mkdir(parents=True,exist_ok=True)
lock=read(HERE.parents[1]/'data/morphology-evidence/sources/locks/glemm.json')
def acquire(a):
    p=root/a['path'];p.parent.mkdir(parents=True,exist_ok=True)
    attempts=[]
    for url in acquisition_urls(a['url']):
        tmp=p.with_suffix(p.suffix+'.partial')
        try:
            r=subprocess.run(['curl','--fail','--silent','--show-error','--location','--connect-timeout','12','--max-time','45','--output',str(tmp),url],capture_output=True,text=True,timeout=50)
            if r.returncode:attempts.append({'url':url,'status':'unavailable','error':r.stderr.strip()[:500]});continue
            with tmp.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
            if h!=a['sha256'] or tmp.stat().st_size!=a['bytes']:attempts.append({'url':url,'status':'mismatch','receivedSHA256':h});continue
            tmp.replace(p);return {'id':a['id'],'status':'verified','sha256':h,'bytes':a['bytes'],'attempts':attempts,'usedURL':url}
        except (OSError,subprocess.TimeoutExpired) as e:attempts.append({'url':url,'status':'unavailable','error':str(e)[:500]})
        finally:tmp.unlink(missing_ok=True)
    return {'id':a['id'],'status':'unavailable','sha256':a['sha256'],'attempts':attempts}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(acquire,lock['artifacts']))
result={'schema':'stage55-source-recovery/1','glemm':rows,'verified':sum(r['status']=='verified' for r in rows),'required':len(rows),'wiktextract':{'status':'unavailable','reason':'original provided raw-byte snapshot not accessible; no verified identical mirror found'},'candidateChanged':False,'independentTestUsed':False}
atomic(out,result);print(json.dumps(result,ensure_ascii=False))
