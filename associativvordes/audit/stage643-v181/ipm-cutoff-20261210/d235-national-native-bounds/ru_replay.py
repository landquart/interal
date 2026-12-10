"""Conservative finite bounds for exact recorded Russian lexical heads."""
import argparse,collections,hashlib,json,lzma,sqlite3,unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
C={
 'rnc':('rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json','c832651af893bba8ec251af4c18991c2da609850590d66bf8025d077b48911c2','5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827',64241339,55425,52379),
 'ruwac':('ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json','3ef3d1d8240c41dd970bc0bbbad4783cfcc29d3ac37ca223223d7418ce988369','200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6',1464816263,493246,162487)}
I={'1652':'актёр','9324':'репортёр','12803':'волонтёр','12878':'манёвр'}
BASE='ae0489e8818fbcd3c99adc7497f3e21b5ef8adb0f1c56f0dca4282506e3e6032'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ck(v,s):
 if not v:raise ValueError(s)
def n(s): return unicodedata.normalize('NFC',s).casefold().replace('ё','е').replace('\xad','')
def run(base,raw,approved):
 ck(sha(base)==BASE,'parent bytes')
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 out=[]
 for k,(file,h,o,den,num,clean_n) in sorted(C.items()):
  s='ru/'+file; rp=raw/(k+'.tsv.xz'); ap=approved/file
  ck(sha(rp)==o and sha(ap)==h and db.execute('select sha256 from ipm_source where id=?',(s,)).fetchone()==(h,), 'source lock')
  rs=collections.defaultdict(list);hits=collections.defaultdict(list)
  folded={n(w) for w in I.values()}
  with lzma.open(rp,'rt',encoding='utf-8') as f:
   for j,row in enumerate(f,1):
    parts=row.split('\t',1)[0].rsplit('_',1);w,tag=(parts if len(parts)==2 else (parts[0],None))
    if n(w) in folded:rs[n(w)].append([j,w,tag,int(row.split('\t')[1]),hashlib.sha256(row.encode()).hexdigest()])
  clean=json.loads(ap.read_bytes());ck(j==num and len(clean)==clean_n,'source census')
  for rank,row in clean.items():
   for w,v in row.items():
    if n(w) in folded:hits[n(w)].append([rank,w,v])
  for sk,w in sorted(I.items()):
   i='et11:lexeme:'+sk
   r=db.execute('select ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()
   ck(r and list(r[1:3])==[None,None] and r[4:6]==('ru',w) and not json.loads(r[-1])['conflicts'],'canonical source row')
   ck(db.execute("select 1 from ipm_scope where id=? and lexeme_id=?",('et11:membership:'+sk,i)).fetchone(),'scope anchor')
   rows=rs[n(w)];clean_rows=hits[n(w)]
   ck(rows and len(clean_rows)==1,'positive exact folded head')
   tag='s' if k=='rnc' else 'n'
   ck(all(z[2]==tag for z in rows),'non-noun tag requires review')
   cv=D(str(clean_rows[0][2])); v=D(sum(z[3] for z in rows))*1000000/D(den)
   ck(v>=cv-D('.000001'),'raw group does not cover approved row')
   if r[0]:
    ps=json.loads(r[-1])['proofs']
    ck(any(z['proof']['raw_sha256']==o and [a[:4] for a in rows]==z['proof']['raw_rows_in_complete_normalization_scan'] for z in ps),'prior normalization evidence changed')
   cap=float(max(cv,v).quantize(D('.000001'),rounding=ROUND_CEILING))
   # Always leave a nonpoint interval; no backdating official spelling hits.
   if cap<=r[0]:cap=float((D(str(r[0]))+D('.000001')).quantize(D('.000001')))
   out.append(dict(lexeme=i,source=s,language='ru',word=w,new=[r[0],cap,None],prior=list(r[:4]),approved_sha256=h,original_sha256=o,
    proof=dict(kind='positive_recorded_normalized_head_all_native_tag_rows',approved_rows=clean_rows,raw_rows=rows,denominator=den,
    all_tags_in_folded_recorded_group=True,scope='et11:membership:'+sk, sense_IPM_certified=False,source_native_recorded_scope_only=True)))
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','original','approved'):p.add_argument(k,type=Path)
 a=p.parse_args()
 print(json.dumps(run(a.base,a.original,a.approved),ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
