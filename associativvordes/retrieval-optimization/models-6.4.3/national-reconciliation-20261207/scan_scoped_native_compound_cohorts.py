#!/usr/bin/env python3
"""Mass exact modern-compound/prefix retrieval against open comparison and active lexical base."""
import argparse,base64,collections,json,re,sqlite3
from pathlib import Path
from integrate_national_competitor_evidence import load
from attach_v12_documentary_evidence import sha
from reconcile_national_formation import canon,digest,require
from apply_indexed_national_morphology_clusters import CACHES
from scan_lone_lexical_chain_opportunities import norm,ordinary

def direct(z):
 t=(z.get('etymology_text') or '').strip()
 last=t.rsplit('\n',1)[-1] if t.startswith('Etymology tree\n') else t
 if not last or '\n' in last:return []
 # No second or alternate formal proposal swallowed by an over-greedy regexp.
 if re.search(r'\b(?:or|compare|perhaps|probably|equivalent|influenced|analogy|possible|Latin|back-formation)\b',last,re.I):return []
 cand=[]
 for d in z.get('etymology_templates',[]):
  name=d.get('name');a=d.get('args',{})
  if name not in ('compound','prefix','pre','af','affix','ety','etymon') or a.get('1')!='en':continue
  if name in ('ety','etymon') and a.get('2') not in (':af',':compound',':prefix'):continue
  idx=3 if name in ('ety','etymon') else 2
  v=[a.get(str(i),'').split('<',1)[0].split('#',1)[0] for i in (idx,idx+1)]
  if len(set(v))!=2 or not all(v):continue
  if not re.match(r'^(?:[Ff]rom |[Cc]ompound of )?'+re.escape(v[0])+r'(?:\s*\([^)]{1,110}\))? \+ '+re.escape(v[1])+r'(?:[\s.(]|$)',last,re.I):continue
  if v[1].startswith('-'):continue # already tested suffix family stage
  cand.append((v[0],v[1],d,last))
 uniq={}
 for a,b,t,last in cand:uniq.setdefault((a,b),(a,b,t,last))
 return list(uniq.values())

def run(home,out):
 h=home/'national'; f=h/'sealed-source-cache/en-physical-rows.jsonl.gz'
 require(digest(f)==CACHES['en'],'freeze cache mismatch')
 work={(q['word'],q['lookup_pos']):q for q in load(h/'active-handoff-v33/prioritized-national-worklist.jsonl.gz')
       if q['language']=='en' and q['lookup_pos'] and q['needs_first_locus']}
 jobs=[]
 available=collections.Counter()
 for row in load(f):
  b=base64.b64decode(row['raw_base64'],validate=True);z=json.loads(b);q=work.get((z['word'],z['pos']))
  if q is None:continue
  require(sha(b)==row['raw_sha256'],'physical row mismatch')
  ao=direct(z)
  if not ao:continue
  available['heads_with_exact_native_template']+=1
  for a,c,d,t in ao:
   for i,x in enumerate(z['senses']):
    if not ordinary(x):continue
    for v in q['links']:
     if not(v['kind']=='external' and v['reference']==z['word']+'\t'+z['pos'] and v['status']=='needs_exact_documentary_work'):continue
     jobs.append((row,z,a,c,d,t,i,x,v))
 output={}; searched=collections.Counter()
 for lane in ('less','cond'):
  p=h/'live-v33'/f'{lane}.sqlite'
  with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
   anc=collections.defaultdict(list);pools={}
   for sc,id,w,s,sp in db.execute('''select m.id,b.model_id,l.word,m.sense_id,m.payload from binding b join membership m
              on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.language='en' '''):
    e=json.loads(sp)
    anc[id,w].append(dict(scope=sc,sense=s,gloss=e.get('gloss'),first_component=e.get('documented_first_component'),membership_payload_sha256=sha(sp.encode()),word=w))
   for src,z,a,b,t,last,i,sem,v in jobs:
    if v['lane']!=lane:continue
    m=v['model'];ref=v['reference'];w=z['word']
    head=[p for x in (a,b) for p in anc[m,x]]
    if not head:continue
    if m not in pools:
     ps=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
     pools[m]=sha(ps.encode()),json.loads(ps)
    sh,p0=pools[m];matches=[(j,k) for j,k in enumerate(p0['recorded_competitors']) if k[:2]==['external',ref]]
    if len(matches)!=1:continue
    exact=[]
    for a0 in head:
     root_token=norm(a0['word']);gl=norm(str(a0['gloss']))
     tokens=(set(gl.split())-{'a','the','is','be','or','that','of','to','over','in','its','s','and','on','as'})
     sc=0; shared=set()
     for x in sem['glosses']:
      gg=norm(x);ov=tokens & set(gg.split()); shared.update(ov);sc=max(sc,len(ov))
      if re.search(r'(?<![a-z])'+re.escape(root_token)+r'(?![a-z])',gg):sc+=3
     if sc:exact.append(a0|dict(literal_gloss_scope_score=sc,shared_gloss_words=sorted(shared)))
    if not exact:
     searched['active_base_confirmed_without_explicit_gloss_link']+=1
     continue
    idx,k=matches[0];floor=p0['representative_F_lower'];over=p0['unbounded_or_overlapping_recorded_competitors']
    key=lane,m,w,z['pos'],sem.get('id') or i
    if key in output:continue
    searched['ready_for_exact_semantic_scope_review']+=1
    output[key]=dict(lane=lane,language='en',reference=ref,model=m,word=w,family=p0['family'],pos=z['pos'],source_line=src['line'],
       source_row_sha256=src['raw_sha256'],source_edition=src['source_sha256'],source_slot=i,source_sense=sem.get('id'),
       current_pool_sha256=sh,current_pool_ordinal=idx,current_pool_record=k,base_candidate_scopes=sorted(exact,key=lambda k:-k['literal_gloss_scope_score']),
       source_glosses=sem['glosses'],literal_formation=last,literal_template=t,
       same_native_first_formative_not_inferred_without_semantic_review=True,
       normalized_lexical_eligibility_not_inferred=True,
       recorded_F_floor=floor,only_open_rank_role=(over==[k]))
 out.write_text(''.join(canon(v)+'\n' for k,v in sorted(output.items())))
 print(canon(dict(loaded_typed_targets=len(work),parsed_jobs=len(jobs),original_freeze_sha=digest(f),available=dict(available),searched=dict(searched),
                   receipt_sha256=digest(out),selection_or_frequency_change=False)))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--home',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 run(a.home,a.out)
