#!/usr/bin/env python3
"""Read OPUS ZIP metadata and a bounded number of native XML documents using
HTTP ranges. Never infer equivalence from similar names or corpus release
labels. A document-selection plan retains exact archive offsets, CRCs and
member names, and the sample reports whether native lemma/POS exists.
"""
import argparse,collections as C,hashlib,io,json,re,sys,urllib.request as U,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
BASE='https://object.pouta.csc.fi/OPUS-OpenSubtitles'
def need(x,m):
    if not x:raise ValueError(m)
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
class RemoteZip(io.RawIOBase):
    def __init__(self,url):
        super().__init__();self.url=url
        with U.urlopen(U.Request(url,method='HEAD'),timeout=30) as r:
            self.length=int(r.headers['Content-Length']);self.etag=r.headers.get('ETag');self.final=r.url
        need(self.length>0 and self.etag,'immutable object metadata')
        self.p=0;self.request_count=0;self.transferred=0
        self.cache_offset=0;self.cache=b''
    def seekable(self):return True
    def readable(self):return True
    def tell(self):return self.p
    def seek(self,offset,whence=0):
        self.p=(0 if whence==0 else self.p if whence==1 else self.length)+offset
        need(self.p>=0,'negative seek');return self.p
    def fetch(self,start,end):
        need(0<=start<=end<self.length,'valid source range')
        req=U.Request(self.final+f'?interal_range={start}-{end}',headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity','Cache-Control':'no-cache','User-Agent':'Interal source reproducibility audit/1.0'})
        with U.urlopen(req,timeout=120) as r:
            need(r.status==206 and r.headers.get('Content-Range')==f'bytes {start}-{end}/{self.length}',f'exact publisher range: requested {start}-{end}/{self.length}; received {r.status} {r.headers.get("Content-Range")}')
            need(r.headers.get('ETag')==self.etag,'source changed during read')
            body=r.read(end-start+2)
        need(len(body)==end-start+1,'complete range')
        self.request_count+=1;self.transferred+=len(body);return body
    def read(self,n=-1):
        if self.p>=self.length:return b''
        if n<0:n=self.length-self.p
        n=min(n,self.length-self.p)
        if not n:return b''
        start=self.p;end=start+n;self.p=end
        if self.cache_offset<=start and end<=self.cache_offset+len(self.cache):
            return self.cache[start-self.cache_offset:end-self.cache_offset]
        # Cache small adjacent header/member reads; large central directory
        # requests are issued exactly once.
        if n<1024*1024:
            self.cache_offset=start;self.cache=self.fetch(start,min(self.length-1,start+1024*1024-1))
            return self.cache[:n]
        return self.fetch(start,end-1)
def relative(name,lang):
    parts=name.split('/')
    idx=[j for j,x in enumerate(parts[:-1]) if x==lang]
    need(len(idx)==1,'unique source-language directory '+name)
    return '/'.join(parts[idx[0]+1:])
def records(z,l):
    rs=[]
    for f in z.infolist():
        if f.is_dir() or not f.filename.lower().endswith('.xml'):continue
        rel=relative(f.filename,l)
        rs.append(dict(name=f.filename,relative=rel,parent=rel.rpartition('/')[0],crc=f.CRC,offset=f.header_offset,
                       compressed=f.compress_size,size=f.file_size,method=f.compress_type))
    need(rs and len({r['relative'] for r in rs})==len(rs),'unique XML member identity')
    return rs
def selected(rs):
    first={}
    for r in rs:first.setdefault(r['parent'].lower(),r)
    return list(first.values())
def words(b):
    tree=ET.fromstring(b)
    rows=[]
    for e in tree.iter():
        if e.tag.rsplit('}',1)[-1]!='w':continue
        rows.append((''.join(e.itertext()),dict(e.attrib)))
    return rows
def compare_sample(a,b):
    if len(a)!=len(b):return dict(raw_tokens=len(a),parsed_tokens=len(b),same_surface_sequence=False,attribute_names=sorted(set(k for _,at in b for k in at)))
    attrs=C.Counter(k for _,at in b for k in at)
    return dict(raw_tokens=len(a),parsed_tokens=len(b),same_surface_sequence=all(w==v for (w,_),(v,_) in zip(a,b)),
                same_lowercase_surface_sequence=all(w.lower()==v.lower() for (w,_),(v,_) in zip(a,b)),attribute_names=sorted(attrs),
                attribute_coverage=dict(attrs),nonempty_parsed_tokens=sum(bool(w) for w,_ in b))
def run(a):
    a.out.mkdir(parents=True,exist_ok=False)
    raw=RemoteZip(f'{BASE}/v{a.year}/xml/{a.language}.zip')
    parsed=RemoteZip(f'{BASE}/v{a.year}/parsed/{a.language}.zip') if a.year==2018 else None
    with zipfile.ZipFile(raw) as rz:
        rr=records(rz,a.language);sel=selected(rr)
        samples=[];matched=0;missing=0
        if parsed:
            with zipfile.ZipFile(parsed) as pz:
                pr=records(pz,a.language);pby={r['relative']:r for r in pr}
                plan=[dict(raw=r,parsed=pby.get(r['relative'])) for r in sel]
                matched=sum(x['parsed'] is not None for x in plan);missing=len(plan)-matched
                available=[x for x in plan if x['parsed']]
                # Spread samples across the full archive, not just its start.
                n=min(a.samples,len(available))
                for j in sorted({k*(len(available)-1)//max(1,n-1) for k in range(n)}):
                    x=available[j];r,p=x['raw'],x['parsed']
                    try:
                        rb=rz.read(r['name']);pb=pz.read(p['name'])
                        result=compare_sample(words(rb),words(pb))
                        result.update(raw_sha256=hashlib.sha256(rb).hexdigest(),parsed_sha256=hashlib.sha256(pb).hexdigest())
                    except Exception as e:result=dict(error=repr(e),same_surface_sequence=False)
                    samples.append(dict(relative=r['relative'],**result))
                result=dict(parsed_archive_members=len(pr),matched_selected_documents=matched,missing_selected_documents=missing,
                            selected_parsed_compressed_bytes=sum(x['parsed']['compressed'] for x in plan if x['parsed']),
                            parsed_archive=dict(url=parsed.final,etag=parsed.etag,bytes=parsed.length,metadata_and_sample_bytes=parsed.transferred,
                                                requests=parsed.request_count))
        else:
            plan=[dict(raw=r,parsed=None) for r in sel]
            result=dict(parsed_archive_members=0,matched_selected_documents=0,missing_selected_documents=len(sel),
                        selected_parsed_compressed_bytes=0,parsed_archive=None)
        # Keep exact document selection and CRCs. The text itself is not
        # republished; only the publisher archive locators are retained.
        import gzip
        f=a.out/'selection-plan.jsonl.gz'
        with f.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
            for x in plan:g.write((J(x)+'\n').encode())
        receipt=dict(year=a.year,language=a.language,raw_archive_members=len(rr),selected_documents=len(sel),
            selected_raw_compressed_bytes=sum(r['compressed'] for r in sel),
            raw_archive=dict(url=raw.final,etag=raw.etag,bytes=raw.length,metadata_and_sample_bytes=raw.transferred,requests=raw.request_count),
            selection_plan_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
            selection_rule='first XML member in archive order per case-insensitive directory; publisher program at 525f9b560de45753a5ea01069454e72e9aa541c6',
            samples=samples,identical_surface_samples=sum(x.get('same_surface_sequence',False) for x in samples),
            full_published_surface_count_parity_verified=False,source_replacement_authorized=False,production_changed=False,**result)
        (a.out/'receipt.json').write_text(J(receipt)+'\n',encoding='utf8')
        print('OPUS_DOCUMENT_PROBE',J(receipt),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--year',type=int,choices=(2016,2018),required=True);p.add_argument('--language',required=True)
    p.add_argument('--samples',type=int,default=5);p.add_argument('--out',type=Path,required=True)
    run(p.parse_args())
