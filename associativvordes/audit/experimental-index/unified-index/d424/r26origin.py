import re,gzip,json
words={'counterrevolutionary','counter-revolutionary','overreaction','misinterpretation','nonexistent','reinterpretation','valuation','valuate','overvaluation','undervaluation','reactivation'};rx=re.compile(b'"word"\\s*:\\s*"('+b'|'.join(w.encode() for w in words)+b')"')
out={}
for ln,line in enumerate(gzip.open('/workspace/scratch/61b362d85208/interal641/kaikki/en.gz','rb'),1):
 if not rx.search(line):continue
 x=json.loads(line);w=x['word']
 if w in words and x.get('lang_code')=='en':out.setdefault(w,[]).append([ln,x.get('pos'),x.get('etymology_text','')[-550:],[(t['name'],t.get('args',{})) for t in x.get('etymology_templates',[])][:5]])
json.dump(out,open('/tmp/r26-origin-private.json','w'));print(json.dumps(out,ensure_ascii=False)[:7000])
