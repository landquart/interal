import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
C=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
H=lambda x:hashlib.sha256(x).hexdigest()
F=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
DB=lambda p:sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
I=lambda n:'et11:membership:'+str(n)
P='stage643:model:'
R=Path('interal643-work')
T=Path(__file__).parent
def source(p,lines,pin):
 assert F(p)==pin
 out={}
 for i,x in enumerate(gzip.open(p,'rb'),1):
  if i in lines:out[i]=(json.loads(x),H(x),H(x.rstrip(b'\r\n')))
  if i==max(lines):break
 assert len(out)==len(lines)
 return out
class Batch:
 def __init__(self,q):
  self.c=DB(q/'index.sqlite');self.b=DB(R/'Interal_6.4_owner_batch_applied/effective-index.sqlite')
  self.p={x['id']:x for x in map(json.loads,gzip.open(q/'remaining.jsonl.gz','rt'))};self.out=[]
 def archive(self,n):return json.loads(self.b.execute('select payload from archival_diagnostic where id=?',(I(n),)).fetchone()[0])
 def use(self,n,key,comp,proof,witness=None,base=None):
  id=I(n); x=self.p[id]; d=self.archive(n)
  assert d['source_status']=='confirmed' and d['effective_state']=='derivative_working_only' and not x['protected'],id
  family,lang=key.split(':')[:2]
  assert x['family']=='et11:family:'+family and (x['language'],x['word'],x['lexeme'])==(lang,d['word'],d['lexeme_id'])
  for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
   assert not self.c.execute(sql,(id,)).fetchone(),id
  assert not self.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],lang,x['word'])).fetchone()
  f=self.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(d['lexeme_id'],)).fetchone(); assert f[:2]==(lang,d['word'])
  if witness:
   w=json.loads(self.c.execute("select m.payload from membership m join binding z on m.id=z.membership_id where m.id=?",(I(witness),)).fetchone()[0]); assert w['documented_first_component']==comp
   proof.update(witness_scope=I(witness),witness_payload_sha256=H(C(w).encode()))
  if base:
   w=self.archive(base); assert w['effective_state']=='base_classification_only' and w['source_status']=='confirmed'
   proof.update(base_scope=I(base),base_payload_sha256=H(C(w).encode()))
  proof.update(exact_authorized_scope_locus=d['locator'],archive_gloss=d['gloss'])
  self.out.append(dict(x,scope=id,lexeme=x['lexeme'],sense=d['sense_id'],documented_model=P+key,documented_first_component=comp,
   first_component_proven=True,authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=proof))
 def write(self,path,count):
  assert len({x['scope'] for x in self.out})==len(self.out)==count
  blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(self.out,key=lambda y:y['scope'])).encode(),mtime=0)
  Path(path).write_bytes(blob); print(count,H(blob))
