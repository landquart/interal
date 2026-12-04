"""Read-only evidence availability audit of the frozen target queue, not membership adjudication.
Uses only archive input identities/glosses, never scientific_label or reference verdicts.
Independent rows are not used in development, no admission/exclusion is inferred.
"""
import argparse,collections,hashlib,gzip,json,sqlite3,pathlib,zipfile
from apply_stage642_memberships import canonical,sha

BASE='014c7da91e162142ffacd5193363ad4853cdbaf44a5162936ca632289be3aa97'
PREFIX_PIN='eaa4e73c14a75c6be323cfc5458b016c8005a081904f04d20835f8325c1b8ed5'
PINS={'worklist.sqlite': '7f4802901e1a0a2a386a33158554baf0f6a9e3a1b8be7e10c2a7decdf73dfb3b', 'frame.sqlite': '27cf824d73284a6894c915393559e48e2cecd06259fec2e6d9a423d815d5cf3a', 'stage642-intake-supplemental-sources.jsonl.gz': 'f3b50efe8c3f8462a44e8e8f64502b5a5ba4ed6cb236a327f8308a69e7a1e9f5', 'target-records.jsonl.gz': '6e18dcf8ddb573dd2e96ce68f63a4b08bb09300958fec990759a1c8cb7d58ea1', 'intake-de-original-articles.jsonl.gz': 'c4ef05bed0a779833a74cd67004f3cc5b7e38ee1dca186f2a3592cd102a1cc82', 'historical-articles.jsonl.gz': '867cbfb5dd10ef0e70753183d0499dfbc9d534a8b954f2e7c1f84520a80114d0', 'dictionary-missing.jsonl.gz': 'd1a496c5bcb808201c2145925fc3daf5efdeffbd91b8124f4994de1613c3faa7', 'evidence-records.jsonl.gz': '9cb7c9f6d1749a848d14473986f6136582f3979f62f61107a084ea51232aa2da', 'Interal_6.4.2_pending247_source_capture_20261204.zip': '3ab115d37a2a041028c98e25ea412b0a98f21fa6bb3b8a8a2aa0dd4551c1cceb'}

def check(x,m):
 if not x:raise ValueError(m)
def readrows(p):return map(json.loads,gzip.open(p,'rt'))
def audit(dbpath,prefixes,worklist,frame,rawfiles,zipcapture,out):
 check(sha(dbpath)==BASE and sha(prefixes)==PREFIX_PIN,'base or group pin mismatch');check({x.name:sha(x) for x in [worklist,frame,*rawfiles,zipcapture]}==PINS,'source pin mismatch')
 p=prefixes.read_text().split();check(len(p)==len(set(p))==973,'target group prefix count');p=set(p);groups={}
 with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
  for i,s in db.execute('select id,payload from archival_model_audit'):
   if i.split(':')[-1][:8] in p:groups[i]=json.loads(s)['active_archive_ids']
  check(len(groups)==973 and {i.split(':')[-1][:8] for i in groups}==p,'group crosswalk mismatch');ids={i for rs in groups.values() for i in rs};check(sum(map(len,groups.values()))==len(ids)==1896,'scope mismatch')
  fields='id,family,language,word,lexeme_id,sense_id,model_id,split,json_extract(payload,\'$.gloss\')';records=[r for r in db.execute('select '+fields+' from archival_diagnostic order by id') if r[0] in ids];check(len(records)==1896,'archive mismatch');check(collections.Counter(r[7] for r in records)=={'development':281,'internal_validation':1615},'split mismatch');active={i for i, in db.execute('select id from stage642_model_frequency_handoff')};qstatus=dict(db.execute('select id,status from stage642_current_membership_queue'));check(len(qstatus)==281,'development queue mismatch')
  check(not any(r[0] in active for r in records if r[7]=='internal_validation'),'protected membership modified')
  check(len({r[1] for r in records if r[7]=='development'}&{r[1] for r in records if r[7]=='internal_validation'})==0,'family split')
 keys={(r[2],r[3]) for r in records};sourceids=collections.defaultdict(list);articles=collections.defaultdict(list);seen=set()
 with sqlite3.connect(worklist.as_uri()+'?mode=ro',uri=True) as db:
  for i,e,n,s,l,w,pos,st,h in db.execute('select id,edition,line,slot,language,word,pos,reading_status,raw_sha256 from source_reading_identity order by id'):
   if (l,w) in keys:sourceids[l,w].append({'id':i,'edition':e,'line':n,'slot':s,'pos':pos,'reading_status':st,'raw_sha256':h})
 def add(a,l,w,source,loc):
  if (l,w) not in keys or not a.get('senses'):return
  k=(l,w,loc[-1]);
  if k in seen:return
  seen.add(k);articles[l,w].append({'source':source,'locator':loc,'pos':a.get('pos'),'has_etymological_statement':bool(a.get('etymology_texts',a.get('etymology_text'))),'readings':[{'slot':i,'glosses':s.get('glosses',[]),'form_or_variant':bool(s.get('form_of') or s.get('alt_of'))} for i,s in enumerate(a['senses'])]})
 with sqlite3.connect(frame.as_uri()+'?mode=ro',uri=True) as db:
  for e,n,l,w,h,b in db.execute('select edition,line,language,word,raw_sha256,payload from element order by edition,line'):
   if (l,w) in keys:add(json.loads(b),l,w,frame.name,[e,n,h])
 def read_captures(rows,source):
  for n,x in enumerate(rows,1):
   if (x.get('language'),x.get('word')) not in keys:continue
   for a in x.get('articles',[]):add(a['article'],x['language'],x['word'],source,[n,x.get('kind',x.get('edition')),x.get('sha256',x.get('raw_sha256')),a['line'],a['raw_sha256']])
 for f in rawfiles:
  if f.name in ('target-records.jsonl.gz','stage642-intake-supplemental-sources.jsonl.gz'):read_captures(readrows(f),f.name);continue
  for n,x in enumerate(readrows(f),1):
   s=x.get('source',{});s=s if isinstance(s,dict) else {};a=x.get('article',x.get('raw_article',s.get('article',{})));l,w=a.get('lang_code'),a.get('word')
   if (l,w) in keys:add(a,l,w,f.name,[n,x.get('edition',s.get('edition')),x.get('archive_sha256',x.get('source_sha256')),x.get('line',s.get('line')),x.get('raw_sha256',s.get('raw_sha256'))])
 with zipfile.ZipFile(zipcapture) as z:read_captures(map(json.loads,gzip.open(z.open('stage642-fresh-source-capture.jsonl.gz'),'rt')),zipcapture.name)
 result=[]
 for i,f,l,w,lex,sense,g,split,gloss in records:
  a=articles[l,w];loc=sourceids[l,w];exact=[{'source':x['source'],'locator':x['locator'],'pos':x['pos'],'slot':s['slot'],'has_etymological_statement':x['has_etymological_statement']} for x in a for s in x['readings'] if gloss in s['glosses'] and not s['form_or_variant']]
  if i in active:status='admitted_exact_scope';missing=None
  elif qstatus.get(i)=='held_composite_scope_partial_replacement':status=qstatus[i];missing='Exact residual reading identity and separate documentary proof.'
  elif qstatus.get(i)=='held_current_boundary':status=qstatus[i];missing='Unresolved boundary of national correspondence; prior decision retained.'
  elif any(x['has_etymological_statement'] for x in exact):status='candidate_exact_gloss_and_etymology';missing='Independent evidence review of the directed historical/morphological path and admissible national correspondence; a gloss match alone is insufficient.'
  elif exact:status='candidate_exact_gloss_no_etymology';missing='Historical/morphological connection and national correspondence for the exact reading.'
  elif a:status='candidate_articles_without_exact_gloss';missing='Reading-level identity across editions and historical/morphological and semantic proof.'
  elif loc:status='candidate_locators_without_raw_article';missing='Original source article bytes at the listed locator, exact sense and documented connection.'
  else:status='no_recovered_exact_article_or_locator';missing='Pinned exact dictionary article, sense identity and documented connection; no negative conclusion.'
  result.append({'id':i,'family':f,'language':l,'word':w,'lexeme_id':lex,'sense_id':sense,'archive_group':g,'split':split,'status':status,'available_reading_locators':loc,'available_article_count':len(a),'exact_gloss_candidates':exact,'missing_evidence':missing,'independent_candidate_only':split=='internal_validation'})
 out.mkdir(exist_ok=True,parents=True)
 for split in ('development','internal_validation'):
  rs=[r for r in result if r['split']==split];(out/f'{split}-availability.jsonl.gz').write_bytes(gzip.compress((''.join(canonical(r)+'\n' for r in rs)).encode(),mtime=0))
 report={'schema':'stage642-frozen-queue-availability/1','database_sha256':sha(dbpath),'group_source_git_blob':'63afb76a78f8d514c57674a64edbae92b8f05385','group_source_path':'associativvordes/retrieval-optimization/models-6.4.3/stage643-exclusive-outstanding-evidence.jsonl.gz','group_prefix_sha256':sha(prefixes),'source_pins':{x.name:sha(x) for x in [worklist,frame,*rawfiles,zipcapture]},'groups':len(groups),'scopes':len(result),'split_counts':{},'protected_scientific_labels_used':False,'independent_membership_adjudication_complete':False,'production_changed':False,'scope':'Exact source availability only; not a membership verdict, not a validation accuracy metric.'}
 for split in ('development','internal_validation'):
  rs=[r for r in result if r['split']==split];report['split_counts'][split]={'groups':len({r['archive_group'] for r in rs}),'scopes':len(rs),'by_status':dict(collections.Counter(r['status'] for r in rs)),'by_language':{l:dict(collections.Counter(r['status'] for r in rs if r['language']==l)) for l in ('en','de','fr','es','it','ru')}}
 (out/'stage642-queue-availability-receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--db',type=pathlib.Path,required=True);p.add_argument('--prefixes',type=pathlib.Path,required=True);p.add_argument('--worklist',type=pathlib.Path,required=True);p.add_argument('--frame',type=pathlib.Path,required=True);p.add_argument('--raw',type=pathlib.Path,nargs='+',required=True);p.add_argument('--zipcapture',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();audit(a.db,a.prefixes,a.worklist,a.frame,a.raw,a.zipcapture,a.out)
