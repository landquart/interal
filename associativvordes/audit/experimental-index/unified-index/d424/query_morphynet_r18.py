"""Research-only lookup, no fallback to guessing. All data reads are local, all source words supplied by the user's separately obtained MorphyNet resource.
python query_morphynet_r18.py D424.sqlite locally-generated-edges.sqlite
python query_morphynet_r18.py D424.sqlite locally-generated-edges.sqlite shard live_git_blob ordinal
"""
from pathlib import Path
import sqlite3,struct,json,sys
def ro(p):return sqlite3.connect('file:'+str(Path(p).resolve())+'?mode=ro',uri=True)
def lookup(d,s,p,h,i):
 r=d.execute('select N,live_blob from v5_evidence_shard where path=?',(p,)).fetchone()
 if not r or h!=r[1] or not 0<=i<r[0]:raise ValueError('stale or unknown index address')
 return [dict(family=f,child_lemma_id=c,parent_lemma_id=k,parent_ordinal=j,source_row=row,scope='formal-only/reported-MorphyNet',establishes_target_sense=False) for j,row,f,c,k in s.execute('select parent_ordinal,source_row,family,child_lemma_id,parent_lemma_id from morphynet where shard=? and child_ordinal=? order by parent_ordinal',(p,i))]
def verify(d,s):
 aggregate={};count=0
 for l,n,uv,ov in d.execute('select lang,filtered_address_pairs,unique_word_pairs,shared_with_uder from six_language_morphynet_r18'):
  seen=shared=0
  for p,native,h,flags in d.execute('select path,N,live_blob,overlay from v5_evidence_shard where path like ?',('members/'+l+'/%',)):
   weak={i for i,m in struct.iter_unpack('<IB',flags) if m&1}
   for i,j,z,c,pa,pr in s.execute('select child_ordinal,parent_ordinal,source_row,child_lemma_id,parent_lemma_id,in_uder from morphynet where shard=?',(p,)):
    assert 0<=i<native and 0<=j<native and i!=j and c!=pa and z>0 and not ({i,j}&weak);seen+=1;shared+=pr
  assert seen==n and shared==ov;aggregate[l]=seen;count+=seen
 assert count==83479 and d.execute('select count(*) from reviewed_derivative_route').fetchone()[0]==8188
 p,i=s.execute('select shard,child_ordinal from morphynet limit 1').fetchone();h=d.execute('select live_blob from v5_evidence_shard where path=?',(p,)).fetchone()[0];assert lookup(d,s,p,h,i)
 try:lookup(d,s,p,'invalid-sha',i)
 except ValueError:pass
 else:raise AssertionError
 return aggregate
if __name__=='__main__':
 d=ro(sys.argv[1]);s=ro(sys.argv[2]);print(json.dumps(verify(d,s) if len(sys.argv)==3 else lookup(d,s,sys.argv[3],sys.argv[4],int(sys.argv[5]))))
