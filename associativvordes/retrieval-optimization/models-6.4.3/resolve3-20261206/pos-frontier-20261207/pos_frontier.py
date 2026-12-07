#!/usr/bin/env python3
"""Reconcile original POS counts for *recorded external POS hypotheses*, not
memberships or word-level frequencies. Recover omitted literal prior spellings.
Only exact observed spelling reconciliations with positive typed amounts qualify.
"""
import argparse,collections as C,csv,decimal as D,itertools,json,math,os,sqlite3,tempfile
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,recalc,scan_source,MODEL_ALIASES,broad,norm
from recorded_pool import classify,cap
from raw_pos_update import SOURCES,read_raw,strata
from resolve_head_ipm import require
PINS={'cond':('17bf557fe103092c2900623dd2ea8e392254751c5649d4d1a3b8ce45d284bceb','3ad7fe583787ef64b1f74d292a15efd47b1edf3f03205e83b40c137302d011d9'),'less':('9d4537822f604fdc66ac9a7179bdb4eef25dbeb144fd812c665040f859de9d98','21620a9c20b389422f940f77cd0feffaf11dc045306d42fcbfcbe33f93adfb79')}
TABLES=('stage643_model_rank','stage643_working_rank')
# Include auxiliary and proper-noun strata conservatively, unlike an exact POS identity.
TAGS={'book':{'noun':{'NOM','NOMPRO','PROPN'},'adj':{'ADJ','ADJ:num','ADJ:ind','ADJ:pos','ADJ:dem','ADJ:int'},'verb':{'VER','AUX'},'adv':{'ADV'}},'wiki':{'noun':{'NOUN','PROPN'},'adj':{'ADJ'},'verb':{'VERB','AUX'},'adv':{'ADV'}},'rnc':{'noun':{'s'},'adj':{'a'},'verb':{'v'},'adv':{'a','b'}},'ruwac':{'noun':{'n'},'adj':{'a'},'verb':{'v'},'adv':{'r'}}}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def pos_cap(sid,w,pos,o,old,rows):
 if len(o['exact_rows'])!=1 or o['variant_rows'] or o['observed_exact_spelling_IPM'] is None or o['exact_rows'][0][1]!=w:return None
 conf=SOURCES[sid];st=strata(conf,rows,o['observed_exact_spelling_IPM'])
 if not st:return None
 tags=TAGS[conf['mode'] if conf['mode']!='count' else ('rnc' if sid.startswith('ru/rnc') else 'ruwac')][pos]
 # Unknown tags are never assumed incompatible with a candidate.
 mode=conf['mode'] if conf['mode']!='count' else ('rnc' if sid.startswith('ru/rnc') else 'ruwac')
 known={'book':{'NOM','VER','ADJ','ADV','ONO','ADJ:num','AUX','PRE','PRO:per','PRO:ind','ADJ:ind','CON','ADJ:pos','PRO:pos','PRO:int','PRO:rel','PRO:dem','ART:def','ADJ:dem','ART:ind','ADJ:int','LIA'},'wiki':{'PROPN','NOUN','ADJ','VERB','ADV','INTJ','NUM','PRON','ADP','SCONJ','DET','CCONJ','AUX'},'rnc':set('savnbpic'),'ruwac':set('navmprsciq')}[mode]
 tags=tags|(set(st)-known)
 v=sum((st.get(t,D.Decimal(0)) for t in tags),D.Decimal(0))
 if v<=0:return None # absence of a tag does not authorize zero
 hi=float(v.quantize(D.Decimal('.000001'),rounding=D.ROUND_CEILING))
 if old[1] is not None and hi>=old[1]:return None
 return dict(source=sid,word=w,pos=pos,source_sha256=o['source_sha256'],original_sha256=conf['raw_sha'],raw_rows=rows,raw_strata={k:str(v) for k,v in sorted(st.items())},admissible_tags=sorted(tags),old_IPM=old,new_IPM=[0,hi],approved_observation=o,scope='recorded_external_POS_hypothesis_only_not_lexical_or_sense_frequency')
BOOK='fr/lexique383.livres.lemma.cleaned_ipm6.json'
def book_cap(w,rows):
 if not rows or not any(norm(x[1])==norm(w) for x in rows):return None
 if any(D.Decimal(x[3]) or D.Decimal(x[4]) for x in rows):return None
 return float(D.Decimal('.01')*len({(norm(x[1]),x[2]) for x in rows}))
def original_book(raw,wants):
 p=raw/SOURCES[BOOK]['file'];check(p,SOURCES[BOOK]['raw_sha']);rows=C.defaultdict(list);keys={broad(w) for w in wants};minimum=D.Decimal(1000000);n=0
 with p.open(encoding='utf8',newline='') as f:
  for n,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
   x=D.Decimal(r['freqlemlivres'])
   if x:minimum=min(x,minimum)
   k=broad(r['lemme'])
   if k in keys:rows[k].append([n,r['lemme'],r['cgram'],r['freqlemlivres'],r['freqlivres'],r['ortho'],r['islem']])
 require(n==142695 and minimum==D.Decimal('.07'),'Lexique original census')
 return rows

def inputs(base,external,approved,raw,lane):
 check(base,PINS[lane][0]);check(external,PINS[lane][1]);c=ro(base);cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}};tagged=C.defaultdict(set);wanted=set();models=C.defaultdict(list)
 for t in TABLES:
  for p, in c.execute('select payload from '+t):
   r=json.loads(p);l=r['language']
   for name,_ in r['open_external_competitors']:
    w,sep,pos=name.partition('\t')
    if sep and pos in ('noun','adj','verb','adv'):tagged[l,w].add(pos)
 for m,f,l,p in c.execute('select id,family,language,payload from model'):
  r=json.loads(p).get('prior_frontier') or {};models[MODEL_ALIASES.get(m,m)].append((m,f,l,r))
  for k in ('archive_open','newer_open','outside_open'):
   for x in r.get(k,[]):
    if x.get('word'):wanted.add((l,x['word']))
 ex={(x['language'],x['word']):x for x in gzread(external)};require(len(ex)==5897,'external roster');known={(l,w) for l,w in c.execute('select distinct language,word from stage643_spelling_rescan')};missing=wanted-set(ex)-known;missing_caps={}
 for l in sorted({k[0] for k in missing}):
  ws={w for lang,w in missing if lang==l};obs={s:scan_source(v,approved/s,ws) for s,v in bylang[l].items()}
  for w in sorted(ws):
   v={s:x[w] for s,x in obs.items()};iv={s:[0,cap(w,o)] for s,o in v.items()};missing_caps[l,w]=dict(language=l,word=w,IPM=iv,F_upper=recalc(bylang[l],iv)[0][1],observations=v,scope='literal_missing_prior_competitor_approved_scan')
 original={};census={}
 for sid,conf in SOURCES.items():
  l=cfg[sid]['language'];rows,n=read_raw(conf,raw,{w for lang,w in tagged if lang==l});original[sid]=rows;census[sid]=n
 typed={};book={};bc=original_book(raw,{w for l,w in ex if l=='fr'})
 for (l,w),x in sorted(ex.items()):
  if l!='fr' or x['IPM'][BOOK][1] is not None:continue
  o=x['observations'][BOOK];require(o['source_sha256']==cfg[BOOK]['sha256'],'approved book lock')
  if o['exact_rows'] or o['variant_rows']:continue
  rawrows=bc[broad(w)];hi=book_cap(w,rawrows)
  if hi is None:continue
  ipm=dict(x['IPM']);ipm[BOOK]=[0,hi];book[l,w]=dict(language=l,word=w,IPM=ipm,F_upper=min(x['F_upper'],recalc(bylang[l],ipm)[0][1]),source=BOOK,source_sha256=o['source_sha256'],original_sha256=SOURCES[BOOK]['raw_sha'],raw_rows=rawrows,old_IPM=x['IPM'][BOOK],new_IPM=[0,hi],scope='explicit_original_zero_display_lemma_and_wordform_conservative_rounding_cap_not_absence',approved_observation=o)
 for (l,w),poss in sorted(tagged.items()):
  x=ex[l,w]
  for pos in sorted(poss):
   ipm=dict(book.get((l,w),x)['IPM']);p=[]
   for sid in sorted(set(ipm)&set(original)):
    o=x['observations'][sid];require(o['source_sha256']==cfg[sid]['sha256'],'approved lock');q=pos_cap(sid,w,pos,o,ipm[sid],original[sid][w])
    if q is None:continue
    ipm[sid]=q['new_IPM'];p.append(q)
   if p:typed[l,w+'\t'+pos]=dict(language=l,word=w,pos=pos,F_upper=min(x['F_upper'],recalc(bylang[l],ipm)[0][1]),IPM=ipm,prior_F_upper=x['F_upper'],source_proofs=p,book_proof=book.get((l,w)))
 c.close();return ex,typed,missing_caps,models,census,book

def tighten(r,typed,missing,models,book):
 l=r['language'];ext=[];prior=[];changes=[]
 for j,(name,u) in enumerate(r['open_external_competitors']):
  v=typed.get((l,name)) or book.get((l,name.split('\t',1)[0]));h=min(u,v['F_upper']) if v else u;ext.append([name,h])
  if h<u:changes.append(dict(kind='external_POS' if v.get('pos') else 'external_book',ordinal=j,old=[name,u],new=ext[-1],evidence=v))
 for j,(k,ref,u) in enumerate(r['open_prior_competitors']):
  opts=[]
  for mid,f,lang,orig in models.get(r['model'],[]):
   for n,x in enumerate(orig.get(k,[])):
    if x.get('scope')!=ref or x.get('upper_F',100)<u:continue
    w=x.get('word');p=missing.get((lang,w));h=min(x.get('upper_F',100),p['F_upper']) if p else x.get('upper_F',100);opts.append(dict(origin=mid,ordinal=n,word=w,upper=h,evidence=p))
  h=min(u,max((x['upper'] for x in opts),default=u));prior.append([k,ref,h])
  if h<u:changes.append(dict(kind='missing_literal',ordinal=j,old=[k,ref,u],new=prior[-1],evidence=opts))
 return ext,prior,changes

def run(base,external,approved,raw,out,lane,dry=False):
 ex,typed,missing,models,census,book=inputs(base,external,approved,raw,lane);a=ro(base);internal=dict(a.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on l.id=m.lexeme_id'));stats={};gains=[];proofs=[];rows={};dispositions=[]
 for t in TABLES:
  cnt=C.Counter();rr=[]
  for m,p in a.execute('select model,payload from '+t+' order by model'):
   r=json.loads(p);ext,prior,changes=tighten(r,typed,missing,models,book);old=r['strict_representative_within_documented_and_recorded_residual_pool'];r['open_external_competitors']=ext;r['open_prior_competitors']=prior;q=classify(r,ex,internal);win=q['strict_recorded_representative'];require(not old or old==win,'strict regression');r.update(strict_representative_within_documented_and_recorded_residual_pool=win,current_recorded_pool_status=q['status']);cnt[q['status']]+=1;cnt['new_strict']+=bool(win and not old);cnt['changed_competitor_rows']+=len(changes)
   if win and not old:gains.append(dict(table=t,model=m,representative=win))
   for p in changes:proofs.append(dict(table=t,model=m,**p))
   rr.append(r);dispositions.append(dict(rank_table=t,**q))
  rows[t]=rr;stats[t]=dict(cnt)
 result=dict(lane=lane,input_sha256=PINS[lane][0],external_sha256=PINS[lane][1],typed_hypotheses=len(typed),source_proofs=sum(len(x['source_proofs']) for x in typed.values()),missing_literals=len(missing),book_caps=len(book),raw_census=census,changed_competitor_rows=len(proofs),stats=stats,global_certified=False,stage_completed=False,production_changed=False,IPM_assignments=0,membership_changes=0)
 if dry:print(canon(result));return result
 require(not out.exists(),'output exists');out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');c.execute('create table stage643_external_POS_frontier_bound(rank_table text,model text,kind text,ordinal integer,payload text not null,primary key(rank_table,model,kind,ordinal)) without rowid')
  for t,rr in rows.items():
   c.executemany('update '+t+' set payload=? where model=?',[(canon(r),r['model']) for r in rr]);gzwrite(d/(t+'.jsonl.gz'),rr)
  for q in dispositions:
   t=q['rank_table'];v={k:x for k,x in q.items() if k!='rank_table'};c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(v),t,q['model']))
  for p in proofs:c.execute('insert into stage643_external_POS_frontier_bound values(?,?,?,?,?)',(p['table'],p['model'],p['kind'],p['ordinal'],canon(p)))
  c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');c.close()
  for n,v in [('proofs',proofs),('book-caps',[v for _,v in sorted(book.items())]),('typed-hypotheses',[v for _,v in sorted(typed.items())]),('missing-literal-caps',[v for _,v in sorted(missing.items())]),('new-representatives',gains),('model-dispositions',dispositions)]:gzwrite(d/(n+'.jsonl.gz'),v)
  result['outputs']={p.name:sha(p) for p in sorted(d.iterdir())};(d/'receipt.json').write_text(canon(result)+'\n');os.replace(d,out)
 a.close();check(base,PINS[lane][0]);print(canon(result));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for n in ('index','external','approved','raw','out'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--lane',choices=PINS,required=True);p.add_argument('--dry-run',action='store_true');a=p.parse_args();run(a.index,a.external,a.approved,a.raw,a.out,a.lane,a.dry_run)
