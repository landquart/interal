"""Read-only D424 views. D423 semantic routes and v5 form evidence are different namespaces."""
import sqlite3,struct,collections,argparse,json
def bits(blob,i):return blob[i//4]>>(2*(i%4))&3
def reviewed(d,language,word):
 return list(d.execute('select family,membership_id,sense_id,model_id from reviewed_derivative_route where language=? and word=?',(language,word)))
def classify(d,path,ordinal,live_blob):
 r=d.execute('select N,live_blob,classbits,overlay from v5_evidence_shard where path=?',(path,)).fetchone()
 if not r or r[1]!=live_blob or not 0<=ordinal<r[0]:raise ValueError('unknown or stale shard/address')
 c=bits(r[2],ordinal);m=next((v for j,v in struct.iter_unpack('<IB',r[3]) if j==ordinal),0)
 supp=bool(d.execute('select 1 from supplementary_direct_source where shard=? and ordinal=?',(path,ordinal)).fetchone())
 return policy(c,m,supp)
def policy(c,m,supp):
 return dict(searchable=True,target_sense_confirmed=False,evidence=['component_only','other_family_evidence','named_word_in_source','component_manual_override'][c],documented_formal_route=bool(m&2 or supp),weak_inflection_witness=bool(m&1))
def verify(d):
 total=collections.Counter();S={(x,y) for x,y in d.execute('select distinct shard,ordinal from supplementary_direct_source')}
 for p,n,a,b,c,e,bb,ov in d.execute('select path,N,C0,C1,C2,C3,classbits,overlay from v5_evidence_shard'):
  assert (n+3)//4==len(bb) and n==a+b+c+e
  idx=dict(struct.iter_unpack('<IB',ov));ss={i for q,i in S if q==p};assert all(0<=i<n for i in ss|set(idx));total['searchable']+=n;total['weak_witness']+=sum(bool(v&1) for v in idx.values());total['external_formal']+=len(ss|{i for i,v in idx.items() if v&2});total['class_named']+=c;total['manual']+=e
 total['reviewed_semantic_routes']=d.execute('select count(*) from reviewed_derivative_route where sense_id!="" and model_id!="" and membership_id!=""').fetchone()[0];total['individual_collision_guards']=d.execute('select count(*) from donor_witness_guard where suppress_same_donor_inference=1').fetchone()[0]
 assert total['searchable']==10078319 and total['reviewed_semantic_routes']==8188 and total['weak_witness']==4329 and total['individual_collision_guards']==3
 p,h,n=d.execute('select path,live_blob,N from v5_evidence_shard where N>0 limit 1').fetchone();assert classify(d,p,0,h)['searchable']
 for i,b in ((n,h),(0,'not-current')):
  try:classify(d,p,i,b)
  except ValueError:continue
  raise AssertionError
 assert reviewed(d,'en','action');return total
if __name__=='__main__':
 import sys
 d=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)
 print(json.dumps(verify(d) if len(sys.argv)==2 else reviewed(d,*sys.argv[2:4]) if len(sys.argv)==4 else classify(d,sys.argv[2],int(sys.argv[3]),sys.argv[4]),ensure_ascii=False))
