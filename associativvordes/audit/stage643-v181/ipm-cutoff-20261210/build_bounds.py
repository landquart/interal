
import argparse,collections,decimal,gzip,hashlib,json,re,sqlite3,sys,tempfile,unicodedata,zipfile
from pathlib import Path
from read_public_7z import member_bytes
from decimal import Decimal as D, ROUND_CEILING
from cutoff_rules import *
def build(base,root,m,out):
 assert sha(base)==BASE
 manifest=json.loads((m/'ipm-reconstruction/source-manifest.json').read_text())
 con=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 patch=[];audit={}
 for l,(s,receipt,den,nrows,mass,bodysha) in SPECS.items():
  spec=manifest[s];proof=m/receipt;pr=json.loads(proof.read_text())
  assert pr['full_original_approved_json_byte_parity'] and pr['eligibility_complete'] and pr['approved_denominator']==den and pr['raw_rows']==nrows and pr['raw_total_tokens']==mass and pr['approved_sha256']==spec['adapted_sha256'] and pr['original_archive_sha256']==spec['sha256']
  candidates=[]
  for i,w,lo,st,ev,ob in con.execute('select a.lexeme_id,a.word,a.ipm_lower,a.state,a.evidence,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.source_id=? and a.ipm_upper is null order by a.lexeme_id',(s,)):
   ev=json.loads(ev);ob=json.loads(ob)
   if not w.isalpha() or not eligible(l,normal(w)) or ev.get('conflicts') or ob.get('state')!='truncated_absent' or ob.get('exact_rows') or ob.get('variant_rows') or ob.get('source_sha256')!=spec['adapted_sha256']:continue
   candidates.append((i,w,lo,st))
  wanted={broad(w) for i,w,lo,st in candidates};hits=collections.defaultdict(list);n=total=0;h=hashlib.sha256();rest=b''
  with tempfile.TemporaryDirectory() as td:
   raw=Path(td)/spec['member']
   with zipfile.ZipFile(root/f"github-actions-artifact-{spec['artifact']}.zip") as z, z.open(spec['member']) as f,raw.open('wb') as g:
    import shutil;shutil.copyfileobj(f,g)
   assert sha(raw)==spec['sha256']
   for chunk in member_bytes(raw):
    h.update(chunk);lines=(rest+chunk).split(b'\n');rest=lines.pop()
    for line in lines:
     a,b=line.rstrip(b'\r').split(b'\t',1);v=int(a);n+=1;total+=v
     w=b.decode('latin1');k=broad(w)
     if k in wanted:hits[k].append([n,w,v])
  assert not rest.strip() and (n,total,h.hexdigest())==(nrows,mass,bodysha)
  before=len(patch)
  for i,w,lo,st in candidates:
   rows=hits[broad(w)];exact=sum(x[2] for x in rows if normal(x[1])==normal(w))
   if exact>=100:continue
   count=max(99,sum(x[2] for x in rows))
   hi=float((D(count)*1000000/D(den)).quantize(D('.000001'),rounding=ROUND_CEILING))
   if lo>hi:continue
   patch.append(dict(lexeme=i,source=s,language=l,word=w,prior=[lo,None,None,st],new=[lo,hi,None],state='native_recorded_lemma_cutoff_upper',approved_sha256=spec['adapted_sha256'],original_sha256=spec['sha256'],revision='native-cutoff-envelope-v1',proof=dict(source_receipt=receipt,receipt_sha256=sha(proof),body_sha256=bodysha,denominator=den,count=count,exact_normalized_count=exact,raw_rows=rows,scope='recorded normalized native lemma spelling envelope; no sense or unverified aliases',sense_IPM_certified=False)))
  audit[s]=dict(raw_rows=n,raw_total=total,body_sha256=bodysha,receipt_sha256=sha(proof),candidate_rows=len(candidates),changed=len(patch)-before)
  print(s,audit[s],flush=True)
 with (out/'bounds.jsonl.gz').open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as g:
  for row in sorted(patch,key=lambda x:(x['lexeme'],x['source'])):g.write((J(row)+'\n').encode())
 (out/'source-audit.json').write_text(J(dict(base_sha256=BASE,correction_sha256=sha(out/'bounds.jsonl.gz'),sources=audit,corrections=len(patch),source_manifest_sha256=sha(m/'ipm-reconstruction/source-manifest.json')))+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','root','models','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();build(a.base,a.root,a.models,a.out)
