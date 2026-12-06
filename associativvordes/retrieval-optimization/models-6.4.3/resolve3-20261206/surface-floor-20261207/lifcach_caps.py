#!/usr/bin/env python3
"""Reconcile public complete LIFCACH 1.1 against the locked derived list.
Only ceilings in the observed normalization inventory; not true token POS.
"""
import argparse,collections as C,csv,hashlib,io,json,sqlite3,sys,zipfile
from pathlib import Path
from full_scan import sha,check,canon,broad,gzread
from original_caps import emit,rounded,upper,load_approved,need
SID='es/lifcach_1.1_all.lemma.cleaned_ipm6.json'
DEN=451339902
# Full published original is newly recovered; exact source version and numeric mass verified.
def run(index,external,approved,artifact,out):
 out.mkdir(exist_ok=False,parents=True)
 with sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True) as db:
  cfg=json.loads(db.execute('select payload from ipm_source where id=?',(SID,)).fetchone()[0])['lock'];words={w for w, in db.execute("select distinct word from ipm_lexeme where language='es'")}
 words.update(x['word'] for x in gzread(external) if x['language']=='es');wanted={broad(w) for w in words};ap=load_approved(cfg,approved);exact=C.Counter();buckets=C.defaultdict(list);tags=C.Counter();tot=0;h=hashlib.sha256()
 with zipfile.ZipFile(artifact) as az:
  body=az.read('lifcach-1.1.zip');inner=hashlib.sha256(body).hexdigest()
 with zipfile.ZipFile(io.BytesIO(body)) as z:
  names=z.namelist();need(names==['Sadowsky_&_Martinez_-_LIFCACH-1.1_ALL.csv'],'original member');csvbytes=z.read(names[0]);h.update(csvbytes);r=csv.reader(io.StringIO(csvbytes.decode('latin1'),newline=''));hdr=next(r);need(hdr[:4]==['Lemma','POS','Total occurences','Per million words'],'schema');first=next(r);need(first[:3]==['_ALL_','_ALL_','451,339,902'],'original denominator');n=0
  for n,row in enumerate(r,1):
   need(len(row)==len(hdr),'raw row width');w,tag,count=row[:3];cnt=int(count.replace(',',''));need(cnt>=0,'negative');tot+=cnt;exact[w.lower().strip()]+=cnt;tags[tag]+=1;k=broad(w)
   if k in wanted:buckets[k].append([n+2,w,tag,cnt,upper(cnt,DEN)])
 need(n==844893 and tot==DEN,'complete original count mass');need(len(ap)==73069 and all(w in exact and rounded(exact[w],DEN)>=v for w,v in ap.items()),'approved row domination');match=sum(rounded(exact[w],DEN)==v for w,v in ap.items());need(match==73028,'version reconciliation');meta=dict(original_sha256=inner,original_csv_sha256=h.hexdigest(),original_artifact_sha256=sha(artifact),original_rows=n,original_total=tot,normalizer=DEN,approved_reconciled=match,approved_dominated=len(ap),tags=dict(tags),source_url='https://www.sadowsky.cl/lifcach-es.html',source_version='1.1 ALL',coverage='complete published raw lemma inventory with exact mass; conditional on recorded normalization, no context-observed POS',license='noncommercial academic use with citation; original raw archive not redistributed');src=emit(cfg,words,ap,buckets,meta,out);receipt=dict(schema='stage643-lifcach-complete-raw-envelope/1',input_index_sha256=sha(index),sources=[src],production_changed=False,global_certified=0);(out/'receipt.json').write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for k in ('index','external','approved','artifact','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.index,a.external,a.approved,a.artifact,a.out)
