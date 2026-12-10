"""Audit the recoverable Leipzig wordforms against the fixed Interal DEU list."""
import argparse,collections,hashlib,json,math,sqlite3,tarfile,unicodedata
from decimal import Decimal as D,ROUND_HALF_UP
from pathlib import Path
C='de/deu_lemma_rank_word_ipm_corrected.json'
DEN=6434732
LOCK='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
RAW='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505'
MEM='deu_mixed-typical_2011_1M/deu_mixed-typical_2011_1M-words.txt'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def n(w):return unicodedata.normalize('NFC',w).lower()
def run(base,clean,raw):
 assert sha(clean)==LOCK and sha(raw)==RAW
 h=hashlib.sha256();word=collections.defaultdict(list);counts=collections.Counter();row_count=0;bad=0;mass=0
 with tarfile.open(raw,'r|gz') as t:
  for m in t:
   if m.name!=MEM:continue
   with t.extractfile(m) as fi:
    for row in fi:
     h.update(row);row_count+=1
     rank,w,cn=row.decode().rstrip('\n').split('\t');k=n(w);cn=int(cn)
     mass+=cn
     if not all(x.isalpha() for x in k.split('-')):bad+=cn;continue
     word[k].append((int(rank),w,cn,hashlib.sha256(row).hexdigest()));counts[k]+=cn
   break
 assert (row_count,mass)==(510064,7883994)
 d=json.loads(clean.read_bytes(),parse_float=D); approved={};freq={};q=D('.000001')
 for rid,o in d.items():
  (k,v),=o.items();v=D(v)
  f=int((v*DEN/1000000).quantize(D('1'),rounding=ROUND_HALF_UP))
  assert (D(f)*1000000/DEN).quantize(q,rounding=ROUND_HALF_UP)==v
  assert n(k)==k and k not in approved and f>0
  freq[k]=f;approved[k]=[int(rid),str(v)]
 assert len(freq)==356443 and sum(freq.values())==DEN
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 assert db.execute('select sha256 from ipm_source where id=?',(C,)).fetchone()==(LOCK,)
 r=[]
 for i,w in db.execute('select lexeme_id,word from ipm_lexeme_source where source_id=? and ipm_upper is null order by lexeme_id',(C,)):
  k=n(w); roster=db.execute('SELECT DISTINCT model_id FROM ipm_scope s JOIN binding b ON b.membership_id=s.id WHERE s.lexeme_id=? ORDER BY model_id',(i,)).fetchall()
  r.append(dict(id=i,word=w,approved=approved.get(k),raw_matching_rows=word.get(k,[]),models=[x for (x,) in roster]))
 assert len(r)==597
 exact=[(w,nr) for w,nr in freq.items() if counts[w]==nr]
 head=[dict(word=w,approved_reversed_count=freq[w],raw_literal_count=counts[w]) for w in list(freq)[:40]]
 diag=dict(raw_archive_sha256=RAW,raw_member=MEM,raw_member_sha256=h.hexdigest(),raw_rows=row_count,raw_token_mass=mass,
   raw_filter_mass=mass-bad,approved_sha256=LOCK,approved_implied_mass=DEN,approved_quantized_rows=len(freq),
   exact_literal_agreement_rows=len(exact),exact_literal_agreement_mass=sum(v for _,v in exact),
   raw_spelling_positive_unresolved=sum(bool(x['raw_matching_rows']) for x in r),
   normalized_approved_spelling_positive_unresolved=sum(bool(x['approved']) for x in r),
   exact_head_checks=head,source_transform_reproduced=False,source_identifier_version='strong matching corpus fingerprint, underlying form-to-lemma transform unknown',
   any_new_IPM=False,any_new_cutoff=False,rule='Range matching or mass balance alone does not establish a lemma, absence, POS, or sense.')
 return dict(summary=diag,remaining_exact_source_rows=r)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','clean','original'):p.add_argument(k,type=Path)
 a=p.parse_args()
 print(json.dumps(run(a.base,a.clean,a.original),sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False))
