"""Read a scoped geometry card from a registered v5 segment. No production effects or dictionary exports."""
import json,sys,sqlite3,pathlib,gzip,hashlib
def lookup(db,root,shard,ordinal,comp=0,ev=0,private=None):
 q=sqlite3.connect(pathlib.Path(db).resolve().as_uri()+'?mode=ro',uri=True)
 pos=q.execute('select language,native_start,native_end,native_stem_end,pos,source_analysis_hash,independent_lexicon,parallel_component_parse,alternative_full_word_reading from inflection_geometry_r28 where shard=? and ordinal=? and component_ordinal=? and evidence_ordinal=?',(shard,ordinal,comp,ev)).fetchone()
 if not pos:return None
 l,a,e,b,p,h,source,alt,other=pos;sha,live=q.execute('select base_blob,live_blob from v5_evidence_shard where path=?',(shard,)).fetchone();raw=(pathlib.Path(root)/shard).read_bytes()
 if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() not in (sha,live):raise ValueError('Unregistered shard; no ordinal join')
 off=0
 for fid,rs in json.loads(gzip.decompress(raw)).items():
  if ordinal < off+len(rs):
   row=rs[ordinal-off];break
  off+=len(rs)
 else:raise IndexError(ordinal)
 w=row['word'];component=row['components'][comp];evid=component['evidence'][ev]
 assert evid['source']=='candidate_index' and evid['type']=='compound_morphology' and a<b<e<=len(w)
 out=dict(family=fid,lemma_id=row['lemma_id'],word=w,native_slice=w[a:e],stored_component=component['surface'],stem_not_etymological_root=w[:b],inflection=w[b:],native_offsets=[a,b,e],pos=p,independent_lexicon=source,parallel_component_parse=bool(alt),other_whole_word_reading_observed=bool(other),scope='this analysis and evidence occurrence only; no exclusion')
 if private:
  for x in json.loads(pathlib.Path(private).read_text()):
   if x[:4]==[shard,ordinal,comp,ev]:
    if hashlib.sha256(json.dumps(x[13],sort_keys=True,ensure_ascii=False).encode()).hexdigest()!=h:raise ValueError('wrong evidence version')
    out['private_source_analyses']=x[13];break
 return out
if __name__=='__main__':
 db,root,shard,j,*args=sys.argv[1:];print(json.dumps(lookup(db,root,shard,int(j),int(args[0]) if args else 0,int(args[1]) if len(args)>1 else 0,args[2] if len(args)>2 else None),ensure_ascii=False))
