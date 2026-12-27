"""Authenticated 180 and 140 Word sources. Match visible section labels by actual national word lists, never array order alone."""
import csv,io,zipfile,xml.etree.ElementTree as ET,base64,lzma,json,hashlib,collections,re,pathlib
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
LANG=dict(zip('Английский Немецкий Французский Испанский Итальянский Русский'.split(),'en de fr es it ru'.split()))
def doc(fn,pin):
 assert sha(fn)==pin
 z=zipfile.ZipFile(fn);p=[''.join(e.itertext()) for e in ET.fromstring(z.read('word/document.xml')).find('{*}body')];x=ET.fromstring(z.read('customXml/item2.xml'));emb={e.get('name'):e for e in x}
 def part(n):
  e=emb[n];assert e.get('encoding')=='xz-base64';b=lzma.decompress(base64.b64decode(e.text));assert hashlib.sha256(b).hexdigest()==e.get('sha256');return b
 def tab(n):return list(csv.DictReader(io.StringIO(part(n).decode('utf-8-sig')),delimiter='\t'))
 return p,x.attrib,tab,part
def get_sources(d180,d140):
 ps,att,oldt,oldj=doc(d180,'2592c8ebe8a20c49756bf07d0c823baf67458dad8de406f0304be1ca6177e7da');newp,ast,newt,newj=doc(d140,'0c8657147dd23189a2570f2f58c72059e1e520443821a8701834f05f8a7dbc63')
 old=oldt('registry_final.tsv');updated=newt('registry_ipm_updated.tsv');removed=newt('removed_ipm_updated.tsv');summ=json.loads(newj('summary_ipm_updated.json'));assert len(old)==12890 and len(updated)==8842 and len(summ['roots'])==140 and len(summ['excluded_roots'])==44
 by=collections.defaultdict(set);vis={};am={}
 for row in old:by[row['family']].add((row['language'],row['word'].strip().casefold()))
 hdr=None
 for i,s in enumerate(ps):
  m=re.fullmatch(r'(\d+)\. (\S+) — (.+)',s)
  if m:hdr=int(m[1]);vis[hdr]=[m[2],m[3],set(),i+1];continue
  if hdr and ': ' in s:
   l,sep,txt=s.partition(': ')
   if l in LANG:
    for seg in txt.split(';'):
     w=seg.strip().split(' (')[0].strip().rstrip('.')
     if w:vis[hdr][2].add((LANG[l],w.casefold()))
 assert set(vis)==set(range(1,181))
 for ord,(shown,g,ws,pn) in vis.items():
  ranking=sorted(((len(ws&v),k) for k,v in by.items()),reverse=True);n,k=ranking[0];
  if shown in by:k=shown;n=len(ws&by[k]);assert n>0,(ord,shown)
  else:assert n>ranking[1][0] and n>0,(ord,shown,ranking[:3])
  assert k not in am;am[k]=(ord,shown,g,pn,n)
 assert set(am)==set(by)
 reasons=collections.defaultdict(collections.Counter)
 for z in removed:
  oldkey=z.get('old_family')or z['family'];reasons[oldkey][z['correction_reason']]+=1
 assert set(summ['excluded_roots'])<=set(reasons)
 assert set(by)-set(summ['excluded_roots'])==set(summ['roots'])-set(summ['extension']['added_families'])
 return old,updated,removed,summ,am,reasons
if __name__=='__main__':
 import sys
 a,b,c,s,m,r=get_sources(*sys.argv[1:]);print(len(a),len(b),len(c),len(m),min(x[4] for x in m.values()));print([(k,v[:2]) for k,v in m.items() if k!=v[1]])
