#!/usr/bin/env python3
"""Use already pinned original lines for conservative English extension proofs.

This never accepts mere shared spelling or a source inflection. No rank or index
membership is written; a separate exact guard must replay positive rows.
"""
import argparse,collections,functools,gzip,hashlib,json,re,sqlite3,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b).hexdigest()
DIRECT={
 '-ity': [('adj','noun','(?:the )?(?:state|quality|condition|property) of being {w}')],
 '-er': [('verb','noun','(?:one|(?:someone|something|a person|a thing)) (?:who|that) {w}s')],
 '-able':[('verb','adj','(?:able|capable) to be {w}ed'),('verb','adj','that can be {w}ed')],
 '-ability':[('verb','noun','(?:the )?(?:ability|capacity) to be {w}ed')],
 '-ism':[('noun','noun','(?:the )?(?:practice|principle|doctrine|belief) of {w}')],
 '-less':[('noun','adj','(?:without|lacking|devoid of) (?:any )?{w}')],
 '-ful':[('noun','adj','(?:full of|characteri[sz]ed by) {w}')],
 '-ness':[('adj','noun','(?:the )?(?:state|quality|condition|property) of being {w}')],
 '-ly':[('adj','adv','in (?:an?|the) {w} (?:manner|way)')]}
def plain(v):return ' '.join(v.casefold().split()).strip(' .;:!')
def en_edges(j):
 seen=set();contradiction=False
 for t in j.get('etymology_templates',[]):
  name=t.get('name');a=t.get('args',{})
  if name in {'bor','bor+','inh','back-form','backformation','blend','compound','calque'}:contradiction=True;continue
  if name in {'suffix','suf','affix','af'} and (a.get('1'),set(k for k in a if k.isdecimal()))==('en',{'1','2','3'}):
   st,sf=a['2'],a['3']
  elif name in {'etymon','ety'} and a.get('1')=='en' and a.get('2')==':af' and {k for k in a if k.isdecimal()}=={'1','2','3','4'}:
   st,sf=a['3'],a['4']
  else:continue
  if isinstance(st,str) and isinstance(sf,str) and re.fullmatch(r"[a-z]+(?:[- ][a-z]+)*",st) and sf in DIRECT:
   seen.add((st,sf))
 if len(seen)!=1 or contradiction:return None
 st,sf=next(iter(seen))
 if j['word']!=st+sf[1:]:return None
 return st,sf
def run(cache,census,handoff,dbpath,lane,out):
 counter=collections.Counter(); result=[]
 with sqlite3.connect(cache.resolve().as_uri()+'?mode=ro',uri=True)as cb,sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True)as db:
  ED,=cb.execute("select value from meta where key='edition_sha256'").fetchone();ED=json.loads(ED)
  look={(q['model'],q['ref'],q['rank_ordinal']):q for q in map(json.loads,gzip.open(handoff,'rb'))if q['kind']=='external'}
  @functools.lru_cache(maxsize=1024)
  def decode(line):
   p,=cb.execute('select body_z from raw where line=?',(line,)).fetchone();return json.loads(zlib.decompress(p))
  @functools.lru_cache(maxsize=1024)
  def anchor(st,bpos,model):
   ls=cb.execute('select line,sha256 from raw where word=? and pos=? order by line',(st,bpos)).fetchall()
   if len(ls)!=1:return None
   pl,hh=ls[0];j=decode(pl)
   if len(j['senses'])!=1:return None
   a,=j['senses']
   if a.get('alt_of') or a.get('form_of'):return None
   gs={plain(s)for s in a.get('glosses',[])}
   ql=[]
   for mid,si,p in db.execute('select m.id,m.sense_id,m.payload from binding t join membership m on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where l.word=? and m.language=\'en\' and t.model_id=? order by m.id',(st,model)):
    u=json.loads(p)
    if u.get('authority') in {'exact_confirmed_archive_scope','stage642_admitted_experimental'} and u.get('documented_first_component') and plain(u.get('gloss','')) in gs:
     ql.append(dict(id=mid,sense=si,word=st,pos=bpos,documented_first_component=u['documented_first_component'],
       membership_payload_sha256=sha(p.encode()),original_physical_line=pl,original_line_sha256=hh,original_scope=a.get('id'),original_glosses=a['glosses']))
   return ql[0] if len(ql)==1 else None
  for x in map(json.loads,gzip.open(census,'rb')):
   if x['language']!='en' or x['lane']!=lane:continue
   key=x['model'],x['reference'],x['rank_ordinal'];q=look.get(key)
   if not q:continue
   current={g['reading_key']for g in q['proof_links']}
   for a in x['source_readings']:
    sl=a['slot']
    if sl['id'] in current or a['existing_proof_links'] or sl['alt_of'] or sl['form_of']:continue
    counter['unlinked_exact_readings']+=1
    j=decode(a['physical_line']); idx=sl['slot'];s=j['senses'][idx]
    require((j['word']+'\t'+j['pos'],s.get('id'),s.get('glosses'))==(key[1],sl['id'],sl['glosses']),'exact source meaning cached row drift')
    parse=en_edges(j)
    if not parse:continue
    st,sf=parse; links={u[1].split('#',1)[0]for u in s.get('links',[])if isinstance(u,list)and len(u)==2}
    for bpos,pos,syntax in DIRECT[sf]:
     if j['pos']!=pos or st not in links:continue
     if not any(re.fullmatch(syntax.replace('{w}',re.escape(st)),plain(v)) for v in s.get('glosses',[])):continue
     counter['explicit_narrow_original_suffix_and_exact_gloss']+=1
     b=anchor(st,bpos,key[0])
     if not b:
      counter['base_homonym_or_independent_active_scope_mismatch']+=1;continue
     counter['documentary_candidate_with_exact_active_anchor']+=1
     result.append(dict(lane=lane,language='en',reference=key[1],model=key[0],rank_ordinal=key[2],
       exact_pool_sha256=q['pool_sha256'],exact_rank_row=q,source_edition=ED,source_line=a['physical_line'],source_sha256=a['raw_sha256'],
       source_slot=idx,source_sense=sl['id'],source_glosses=sl['glosses'],literal_formation=a['formation_literal'],
       base=b,classification='exact_new_native_suffix_scope_from_unambiguous_active_historical_base',
       verified_exact_native_suffix=sf,source_scope_only=True,rank_changed=False,membership_admitted=False,frequency_changed=False))
 out.write_text(''.join(canon(x)+'\n'for x in sorted(result,key=lambda z:(z['model'],z['reference'],z['source_line'],z['source_slot']))))
 return dict(lane=lane,counts=dict(counter),receipt_sha256=digest(out),sqlite_sha256=digest(dbpath),frozen_cache_sha256=digest(cache))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('cache','census','handoff','index','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.cache,a.census,a.handoff,a.index,a.lane,a.out)))
