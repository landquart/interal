"""Recover pinned public source editions for the exact post-round3 residual.
Output original locators, not automatic model or membership decisions."""
import base64,gzip,hashlib,io,json,re,tarfile,unicodedata as U,urllib.request,zipfile,csv,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from html import unescape
W=Path(__file__).parent; out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
raw=gzip.decompress(base64.b64decode((W/'stage643-national-integrated-remaining-scopes.jsonl.gz.b64.txt').read_text()))
rows=[json.loads(x) for x in raw.splitlines()]; assert len(rows)==761
H=lambda b:hashlib.sha256(b).hexdigest()
norm=lambda s:U.normalize('NFC',s).casefold().replace('\u0301','').strip()
targets={l:{norm(r['word']) for r in rows if r['language']==l} for l in ['en','de','ru']}
def get(url,pin):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Interal source-locked lexicographic research'}),timeout=90) as f:
        b=f.read()
    if H(b)!=pin:raise ValueError('source checksum mismatch '+H(b))
    return b
def dump(name,records):
    b=b''.join((json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n').encode() for x in records)
    (out/(name+'.jsonl.gz')).write_bytes(gzip.compress(b,mtime=0));return {'count':len(records),'sha256':H(b)}
def gcide():
    pin='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
    b=get('https://ftp.gnu.org/gnu/gcide/gcide-0.54.tar.xz',pin)
    ent=re.compile(rb'<ent>(.*?)</ent>',re.S|re.I);et=re.compile(rb'<ety>(.*?)</ety>',re.S|re.I);pos=re.compile(rb'<pos>(.*?)</pos>',re.S|re.I)
    plain=lambda x:' '.join(unescape(re.sub(rb'<[^>]*>',b' ',x).decode('iso-8859-1')).split())
    result=[];n=0;files={}
    with tarfile.open(fileobj=io.BytesIO(b),mode='r:xz') as z:
        for i in z:
            if not re.fullmatch(r'gcide-0\.54/CIDE\.[A-Z]',i.name):continue
            s=z.extractfile(i).read();files[i.name]=H(s);a=list(ent.finditer(s));n+=len(a)
            for k,m in enumerate(a):
                w=plain(m[1])
                if norm(w) not in targets['en']:continue
                block=s[m.start():a[k+1].start() if k+1<len(a) else len(s)]
                e=et.search(block);p=pos.search(block)
                result.append(dict(word=w,member=i.name,offset=m.start(),raw_sha256=H(block),raw_base64=base64.b64encode(block).decode(),etymology=plain(e[1]) if e else None,pos=plain(p[1]) if p else None,source_sha256=pin))
    assert len(files)==26 and n==131563
    return dict(source_sha256=pin,total_entries=n,members=files,**dump('gcide-residual',result))
def morph(l,code,pin):
    url='https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/'+code+'/'+code+'.derivational.v1.tsv'
    b=get(url,pin); result=[];n=0
    for n,line in enumerate(b.splitlines(keepends=True),1):
        a=line.decode('utf-8').rstrip('\r\n').split('\t')
        if any(norm(x) in targets[l] for x in a[:2]):result.append(dict(language=l,line=n,raw_sha256=H(line),fields=a,raw_base64=base64.b64encode(line).decode(),source_sha256=pin))
    return dict(source_sha256=pin,total_entries=n,url=url,**dump('morphynet-'+l,result))
def vasmer():
    pin='1ed5e4c0232d2370597a793cd6f763acd50846d132aecc3058349ba460f127e7'
    url='https://raw.githubusercontent.com/tamila-krashtan/vasmer/master/articles.csv';b=get(url,pin);a=csv.DictReader(io.StringIO(b.decode()),delimiter='\t');r=[];n=0
    for n,x in enumerate(a,2):
        if norm(x['word']) in targets['ru']:
            r.append(dict(source_sha256=pin,record=n,last_physical_line=a.line_num,article=x,raw_sha256=H(json.dumps(x,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode())))
    return dict(source_sha256=pin,total_entries=n-1,url=url,**dump('vasmer-residual',r))
def etymdb():
    pins={'etymdb_values.csv':'cad152fb7d903d2b23a3c462416d7a5177ca1aa337c5f4725bf4ca0538829f54','etymdb_links_index.csv':'eb8276477487a4134911aa65fff1742544d14659db84d5c0e664098d3f442f3d','etymdb_links_info.csv':'d7c91df0e4fdc549ad26208ea99a7c881603dcd9cbc6b80d6200b0fed9363c10'}
    root='https://raw.githubusercontent.com/clefourrier/EtymDB/master/data/split_etymdb/'
    src={k:get(root+k,v) for k,v in pins.items()}
    # Match exact lexical head; retain the complete source row and all matching
    # edge rows and multi-parent groups. No inferred direction beyond source field.
    vals={};match=set();n=0
    for n,line in enumerate(src['etymdb_values.csv'].splitlines(keepends=True),1):
        x=line.decode('utf-8').rstrip('\r\n').split('\t')
        if len(x)<4:raise ValueError('unexpected EtymDB value row format')
        vals[x[0]]=(n,x,line)
        if x[1] in targets and norm(x[3]) in targets[x[1]]:match.add(x[0])
    assert len(match)>0, 'EtymDB head lookup returned no matches'
    groups={}
    for i,line in enumerate(src['etymdb_links_index.csv'].splitlines(keepends=True),1):
        x=line.decode('utf-8').split();groups[x[0]]=(i,x[1:],line)
    links=[];ids=set(match)
    for i,line in enumerate(src['etymdb_links_info.csv'].splitlines(keepends=True),1):
        x=line.decode('utf-8').split()
        if len(x)!=3:continue
        rel,child,parent=x
        # The frozen input may store relation as field 2; retain raw columns
        # and use numeric child and parent only when source parsing matches.
        if child not in match:continue
        ps=groups[parent][1] if parent in groups else [parent];ids.update(ps)
        links.append(dict(line=i,fields=x,raw_sha256=H(line),raw_base64=base64.b64encode(line).decode(),group_line=groups[parent][0] if parent in groups else None,group_raw=base64.b64encode(groups[parent][2]).decode() if parent in groups else None,parent_ids=ps))
    result=[dict(id=k,line=vals[k][0],fields=vals[k][1],raw_sha256=H(vals[k][2]),raw_base64=base64.b64encode(vals[k][2]).decode(),target=k in match) for k in sorted(ids) if k in vals]
    return dict(source_pins=pins,total_values=n,matched_ids=len(match),values=dump('etymdb-residual-values',result),links=dump('etymdb-residual-links',links))
tasks={'gcide':gcide,'vasmer':vasmer,'etymdb':etymdb,
       'morphynet-en':lambda:morph('en','eng','5920edacc1888b14464fc5cd96beea0a721221d56d1dc0e49de22f4c7c537c50'),
       'morphynet-de':lambda:morph('de','deu','21a5fb2432e14fd995cc3ce1b44fef0f975c25c2e8368232df006395cf97033c'),
       'morphynet-ru':lambda:morph('ru','rus','ad3c778df01ee168cb5fbebc25ef9d02195ce2337feb29e8b70405af4a6419a0')}
def run(f):
    try:return {'status':'verified',**f()}
    except Exception as e:return {'status':'unavailable_or_pin_mismatch','error':str(e)}
with ThreadPoolExecutor(max_workers=6) as pool:
    results=dict(zip(tasks,pool.map(run,tasks.values())))
(out/'receipt.json').write_text(json.dumps(dict(input_sha256=H(raw),scopes=len(rows),target_heads={l:len(v) for l,v in targets.items()},results=results,automatic_model_assignments=0),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(results,ensure_ascii=False,indent=2))
