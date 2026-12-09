#!/usr/bin/env python3
"""Find BNC alignment metadata for aftermarket with a limited syntactic inspection."""
import hashlib,html,json,re,sys,zipfile
from pathlib import Path
src=Path(sys.argv[1])
with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()=='5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'
t=re.compile(rb'<w\b(?P<attrs>[^>]*)>\s*aftermarket\s*</w>',re.I)
senses={
 ('download/Texts/B/BN/BNV.xml',1678909):('VVB-NN1','These aftermarket modifications','attributive_nominal_modifier'),
 ('download/Texts/C/CS/CS8.xml',192315):('NN1-VVB','to the Sun aftermarket','head_of_prepositional_complement')}
out=[]
with zipfile.ZipFile(src) as z:
 for (doc,position),(tag,marker,reading) in senses.items():
  b=z.read(doc);m=t.match(b,position)
  assert m and tag.encode() in m['attrs']
  st=b.rfind(b'<s ',0,m.start()); en=b.find(b'</s>',m.end())+4
  ar=b[st:en]; clean=html.unescape(re.sub(rb'<[^>]+>',b'',ar).decode())
  assert marker in clean
  out.append(dict(doc=doc,byte_offset=position,tag=tag,reading=reading,source_document_hash=hashlib.sha256(b).hexdigest(),
                  source_sentence_sha256=hashlib.sha256(ar).hexdigest(),verbal_use=False))
Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
