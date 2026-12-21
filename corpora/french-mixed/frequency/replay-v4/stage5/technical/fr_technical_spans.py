#!/usr/bin/env python3
"""Identify only the frozen 88milSMS anonymisation tags, never names, ordinary words or unidentified placeholders. Source text remains unchanged; source-codepoint addresses only."""
import hashlib,io,json,re,sys,collections as C,os
from pathlib import Path
import zstandard as z
ROOT='a3eb010a995809512662c7afc0c47b8c30f28638d29dc864a913a5acc8acbbb4'
TAGS={'forename':'PRE','surname':'NOM','nickname':'SUR','address':'ADR','location':'LIE','tel':'TEL','code':'COD','url':'URL','brand':'MAR','email':'MEL'}
ORIGIN='https://repository.ortolang.fr/api/content/comere/8/cmr-88milsms/cmr-88milsms-guide.pdf'
rx=re.compile(r'\[_('+'|'.join(TAGS)+r')_\]')
def spans(source,text):
 if source!='comere_88milSMS':return []
 return [(m.start(),m.end(),m[1],TAGS[m[1]]) for m in rx.finditer(text)]
def tests():
 assert spans('comere_88milSMS','À [_forename_], oui')==[(2,14,'forename','PRE')]
 assert not any(spans(s,t) for s,t in [('other','[_tel_]'),('comere_88milSMS','prénom surname [_Doll_]'),('comere_88milSMS','[surname]'),('comere_88milSMS','[_FORename_]'),('comere_88milSMS','Marie'),('comere_88milSMS','[_surname]')])
 assert all(len(spans('comere_88milSMS',f'[_{t}_]'))==1 for t in TAGS)
def digest(f):
 with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def run(path,o):
 tests();p=Path(path);o=Path(o);o.mkdir(parents=True,exist_ok=True)
 if digest(p)!=ROOT:raise ValueError('Wrong sealed corpus')
 tally=C.Counter();nd=0;rows=0;doc_tech=0;tot=0
 out=o/'fr_technical_spans.jsonl.zst';tmp=o/'writing.partial.zst'
 with p.open('rb') as raw,z.ZstdDecompressor().stream_reader(raw) as stream,tmp.open('wb') as b,z.ZstdCompressor(level=7,write_checksum=True).stream_writer(b) as w:
  for ln in io.BufferedReader(stream):
   r=json.loads(ln);rows+=1
   if r['source']!='comere_88milSMS':continue
   nd+=1;rr=spans(r['source'],r['text'])
   if not rr:continue
   doc_tech+=1
   for a,e,tag,orig in rr:
    assert r['text'][a:e]==f'[_{tag}_]';tally[tag]+=1;tot+=1
   w.write((json.dumps([r['id'],r['sha256'],[[a,e,tag] for a,e,tag,orig in rr]],separators=(',',':'))+'\n').encode())
 os.replace(tmp,out)
 d={'language':'fr','status':'validated_source_character_mask_not_a_token_count','corpus_sha256':ROOT,'coverage':{'all_source_records_scanned':rows,'SMS_records':nd,'SMS_records_affected':doc_tech,'all_flagged_spans':tot,'by_mask_type':tally},'purpose':'Placeholder words introduced by anonymisation are not observations of the words they replace. Underlying hidden words and their counts are unknown. French surface corpus remains byte-identical.','official_source_guide':ORIGIN,'upstream_original_category_crosswalk':TAGS,'scope':'ONLY comere_88milSMS complete literal bracketed markers. Never remove other bracket text, names within ordinary prose or chat slurs; no unknown tag is automatically removed.','contract':'rows = [doc_id, original_sha256, [[begin,end,normalized_placeholder_type],...]]. Actual reducer counts need exact wholly-contained child spans and source hash, with preexisting exclusions kept distinct. Do not equate masks with lexical denominator decrease.','sha256':digest(out),'bytes':out.stat().st_size}
 (o/'metadata.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(json.dumps(d['coverage']),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
