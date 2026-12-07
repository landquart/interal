#!/usr/bin/env python3
"""Regenerate all exact target physical entries from the full pinned English edition."""
import argparse,gzip,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('english_dump',type=Path);z=p.parse_args()
with z.english_dump.open('rb') as f:pub=hashlib.file_digest(f,'sha256').hexdigest()
assert pub=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
a=[]
with gzip.open(z.english_dump,'rb') as f:
 for i,b in enumerate(f,1):
    if b'"beneceptor"' not in b and b'"CM"' not in b:continue
    q=json.loads(b)
    if q['word'] not in ('beneceptor','CM') or q.get('lang_code')!='en':continue
    a.append(dict(line=i,word=q['word'],pos=q['pos'],sha256=hashlib.sha256(b.rstrip(b'\r\n')).hexdigest(),sense_count=len(q['senses'])))
assert {(x['line'],x['word'],x['sense_count']) for x in a if x['pos']=='noun'}=={(898951,'beneceptor',1),(5083,'CM',12)}
print(json.dumps(dict(edition_sha256=pub,total_lines=i,all_exact_english_cased_head_pos=a),sort_keys=True,ensure_ascii=False))
