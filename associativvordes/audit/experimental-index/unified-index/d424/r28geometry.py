from pathlib import Path
import sqlite3,json,collections,hashlib,zipfile,glob,gzip,re,unicodedata,sys,itertools
A=Path('/workspace/library-files/primary_restore');root=Path('/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5'); lg={'de':'deu','fr':'fra','es':'spa','it':'ita','ru':'rus'}
ru=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
def char(c):return ''.join(d for d in unicodedata.normalize('NFD',ru.get(c.lower(),c.lower()).replace('ß','ss')) if unicodedata.category(d)!='Mn')
def nr(w):return ''.join(map(char,w))
def stemset(l,p,lemma):
 s={lemma}
 if p=='V':
  ends={'de':('en','n'),'fr':('er','re','ir'),'es':('ar','er','ir'),'it':('are','ere','ire'),'ru':('ть','ти')}[l]
 elif p=='N':ends={'de':(),'fr':(),'es':(),'it':('e','a','o'),'ru':('а','я','о','е','й','ь','и')}[l]
 else:ends={'de':(),'fr':(),'es':('o','a'),'it':('e','o','a'),'ru':('ий','ый','ой','ая','ое','яя','ее')}[l]
 return s|{lemma[:-len(e)] for e in ends if lemma.endswith(e)}
def geom(l):
 Q=sqlite3.connect('file:/tmp/d424-path-r27.sqlite?mode=ro',uri=True);locks=json.load(open(root.parents[1]/'data/morphology-evidence/sources/locks'/('morphynet-'+lg[l]+'.json')))['artifacts'];D={};conflict=set();allb={}
 for a in locks:
  if a['format']!='morphynet_inflection':continue
  file=Path('/tmp/r28-'+a['path'].split('/')[-1]);assert file.stat().st_size==a['bytes'] and hashlib.file_digest(file.open('rb'),'sha256').hexdigest()==a['sha256']
  rd=zipfile.ZipFile(file).open('rus.inflectional.v1.tsv') if file.suffix=='.zip' else file.open('rb')
  for ln,b in enumerate(rd,1):
   v=b.decode().rstrip('\r\n').split('\t')
   if len(v)!=4:continue
   le,w,tag,seg=v
   if not w.isalpha() or not le.isalpha() or w==le:continue
   if w in allb:
    if allb[w]!=le:conflict.add(w)
   else:allb[w]=le
   # Exactly one proposed suffix; no detachable prefixes, clitics or internal changes.
   sp=seg.split('|');p=re.split('[;|]',tag,1)[0]
   if p not in ('V','N','ADJ') or len(sp)!=2 or ' ' in tag or any(y in tag for y in (';PRO;','+','NFIN')):continue
   if p=='N' and l in ('fr','es','it') and 'PL' not in re.split('[;|]',tag):continue
   a0,ending=sp
   if l=='de':ending=ending.removeprefix('-')
   if not ending.isalpha() or not w.endswith(ending) or len(w)<=len(ending)+1:continue
   st=w[:-len(ending)]
   if st not in stemset(l,p,le) or a0 not in {le,st}:continue
   if p=='V' and l=='es' and any(t in tag for t in ('DAT','ACC','REFL','INFM;PERS')):continue
   D.setdefault(w,[]).append((le,st,ending,p,tag,ln,file.name))
  rd.close()
 C=collections.Counter();out=[];fsmap={}
 tree={s.split('\t')[1].strip().split('family-index-v5/',1)[-1]:s.split('\t')[0].split()[-1] for s in (A/'auxiliary/v8-source-tree.txt').read_text().splitlines()}
 for h in range(256):
  bn=f'{h:02x}.json.gz';path=f'members/{l}/{bn}';fp='families/'+bn
  bb=(root/fp).read_bytes();assert hashlib.sha1(b'blob '+str(len(bb)).encode()+b'\0'+bb).hexdigest()==tree[fp];F=json.loads(gzip.decompress(bb))
  b=(root/path).read_bytes();n,sha,live,ov=Q.execute('select N,base_blob,live_blob,overlay from v5_evidence_shard where path=?',(path,)).fetchone();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() in (sha,live)
  import struct
  old={j for j,v in struct.iter_unpack('<IB',ov) if v&1};j=0
  for fid,rows in json.loads(gzip.decompress(b)).items():
   if F[fid].get('source')!='surface_singleton':j+=len(rows);continue
   for off,r in enumerate(rows,j):
    w=r['word'];C['surface']+=1
    if w not in D or w in conflict:continue
    ch=[char(c) for c in w];nw=''.join(ch);bounds=[0]+list(itertools.accumulate(map(len,ch)));C['aligned_word']+=1
    for ci,c in enumerate(r.get('components',[])):
     sf=c.get('surface','')
     if not sf or c.get('canonical_candidate')!=sf or fid!='surface:'+l+':'+sf:continue
     for ei,e in enumerate(c.get('evidence',[])):
      if e.get('type')!='compound_morphology' or e.get('source')!='candidate_index' or e.get('path')!=[nw,sf,sf]:continue
      oc=[m.start() for m in re.finditer('(?='+re.escape(sf)+')',nw)]
      if len(oc)!=1:continue
      a=oc[0];end=a+len(sf)
      if bounds.count(a)!=1 or bounds.count(end)!=1:continue
      aa=bounds.index(a);ee=bounds.index(end)
      if any(not x for x in ch[aa:ee]):continue
      rr=[v for v in D[w] if aa<len(v[1])<ee and bounds.count(bounds[len(v[1])])==1 and sf not in nr(v[0]) and sf not in nr(v[1])]
      if rr:
       out.append([path,off,ci,ei,fid,r['lemma_id'],w,sf,aa,ee,rr,off in old]);C['old' if off in old else 'candidate']+=1
   j+=len(rows)
  assert j==n;C['shard']+=1
 print(l,C,flush=True);Path('/tmp/r28-candidates-'+l+'.json').write_text(json.dumps(out,ensure_ascii=False));Path('/tmp/r28-stats-'+l+'.json').write_text(json.dumps(C))
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(max_workers=2) as ex:list(ex.map(geom,['de','fr','it','es','ru']))
