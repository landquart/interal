#!/usr/bin/env python3
"""Prioritize cross-language first formative validation. Never a source assignment by itself."""
import argparse,collections,functools,gzip,hashlib,json,re,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
N={'en','de','ru'}
EXACT=re.compile(r"\b(?:borrowed from|learned borrowing from|from latin|late latin|lateinisch|лат\.|из французского|из нем\.|aus [^;,.:]{1,30} entlehnt)\b",re.I)
TEMPLATES={'bor','borrowed','lbor','learned borrowing','der','inh','af','affix','prefix','suffix','compound','etymon'}
def source_lines(x):
 def candidates(o,path='',depth=0):
  if depth>9:return
  if isinstance(o,dict):
   for k,v in sorted(o.items()):
    if isinstance(v,str)and k in ('decision_reason','archive_formal_chain','etymology','etymology_text','parent_formation_bridge','source_formation'):
     yield (path+'/'+k,v)
    elif isinstance(v,list)and k in ('etymology','source_formation'):
     for a in v:
      if isinstance(a,str):yield(path+'/'+k,a)
    elif k not in ('evidence_ids','word','historical_sources','matching_gloss_refs','documented_model','_packet'):
     yield from candidates(v,path+'/'+k,depth+1)
  elif isinstance(o,list):
   for i,v in enumerate(o):yield from candidates(v,path+'/'+str(i),depth+1)
 return list(dict.fromkeys(candidates(x)))
def run(root,dbp,out,lane):
 d=sqlite3.connect(dbp.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 pin={r['language']:r for r in json.loads((root/'v107-original-cache-receipt.json').read_text())}
 cs={}
 for l,x in pin.items():
  p=root/'v107-original-cache'/x['language_file']
  require(digest(p)==x['cache_sha256'],'physical source edition drift')
  cs[l]=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 @functools.lru_cache(None)
 def entry(l,w,p0):
  q=cs[l].execute('select line,pos,sha256,body_z from raw where word=? order by line',(w,));items=[]
  for i,p,h,b in q:
   if p0 and p!=p0:continue
   b=zlib.decompress(b);require(hashlib.sha256(b).hexdigest()==h,'physical reading changed')
   a=json.loads(b);f=a.get('etymology_templates')or[]
   z=[dict(tag=t.get('name'),arguments=t.get('args',{}))for t in f if isinstance(t,dict)and t.get('name')in TEMPLATES]
   g=[dict(identifier=s.get('id'),gloss= s.get('glosses'),slot=k)for k,s in enumerate(a.get('senses',[]))if not s.get('form_of') and not s.get('alt_of')]
   fh=a.get('etymology_text')
   items.append(dict(physical_line=i,original_pos=p,source_sha256=h,formation_literal=fh,template_items=z,lexical_readings=g))
  return items
 q=d.execute("""select m.id,m.sense_id,m.lexeme_id,m.family,m.language,m.payload,b.model_id,l.word
     from membership m join binding b on m.id=b.membership_id join ipm_lexeme l on l.id=m.lexeme_id
     where m.language in ('en','de','ru') and b.model_id like '%:prefix:%' and b.model_id not like '%:postroot:%'
     order by m.family,m.language,b.model_id,m.id""")
 r=[];c=collections.Counter()
 for sid,si,le,fa,lg,p,mo,w in q:
  v=json.loads(p);pos=v.get('POS',v.get('pos'))
  pos={'adjective':'adj','adverb':'adv'}.get(pos,pos)
  txt=source_lines(v);x=entry(lg,w,pos)
  if not x and pos: x=[]  # never silently pick another POS
  selected=[]
  for a in x:
   b=[s for s in a['lexical_readings']if v.get('gloss') and v['gloss']in (s.get('gloss') or [])]
   if b:
    selected.append(dict(a,lexical_readings=b))
  c[lg,'exact_active_literal_source_gloss' if selected else 'translation_or_missing_exact_gloss']+=1
  c[lg,'explicit_archived_or_native_donor_source']+=bool(any(EXACT.search(t)for _,t in txt)or any(EXACT.search(j['formation_literal']or'')for j in selected))
  c[lg,'family_scope_rows']+=1
  r.append(dict(language=lg,lane=lane,family=fa,prior_model=mo,scope=sid,sense=si,lexeme=le,word=w,
     live_payload_sha256=hashlib.sha256(p.encode()).hexdigest(),archival_retrieval_contexts=txt,
     frozen_literal_gloss_links=selected,frozen_unaligned_source_coordinates=[(a['physical_line'],a['source_sha256'])for a in x if a not in selected],
     validated_branch_only_after_independent_direction_and_source_scope_review=True))
 out.mkdir(exist_ok=True,parents=True)
 dest=out/(lane+'-postroot-ordinal-evidence-index.jsonl.gz')
 dest.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in r).encode(),mtime=0))
 receipt=dict(lane=lane,input_sha256=digest(dbp),counts=[[list(k),v]for k,v in sorted(c.items())],rows=len(r),
     output_sha256=digest(dest),not_membership_or_model_edits=True)
 (out/(lane+'-postroot-ordinal-evidence-index.json')).write_text(canon(receipt)+'\n');print(canon(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','db','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();run(a.root,a.db,a.out,a.lane)
