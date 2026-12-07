import gzip, hashlib, json, pathlib, sys
p=pathlib.Path(sys.argv[1])
h=hashlib.sha256()
with p.open('rb') as f:
 for x in iter(lambda:f.read(2**20),b''): h.update(x)
assert h.hexdigest()=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
a=[]; n=0
with gzip.open(p,'rb') as f:
 for n,line in enumerate(f,1):
  r=line.lower()
  if not any(w in r for w in (b'"libtard"',b'"emocore"')):continue
  raw=line.rstrip(b'\r\n');z=json.loads(raw)
  if z.get('word','').casefold() not in ('libtard','emocore'):continue
  a.append(dict(line=n,sha256=hashlib.sha256(raw).hexdigest(),word=z['word'],pos=z['pos'],lang=z['lang_code'],etymology=z.get('etymology_text'),templates=z.get('etymology_templates'),senses=z['senses']))
print(json.dumps(dict(total_source_lines=n,source_sha256=h.hexdigest(),heads=a),sort_keys=True,ensure_ascii=False))
