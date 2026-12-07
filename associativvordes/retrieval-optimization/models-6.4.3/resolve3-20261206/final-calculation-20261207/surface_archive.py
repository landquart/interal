#!/usr/bin/env python3
"""Conservative lexical-head floors from verified original subtitle contributors.
All dictionary readings in both pinned editions must agree; never assign sense IPM.
"""
import argparse,base64,collections as C,gzip,hashlib,json,math,sqlite3,unicodedata,zipfile
from pathlib import Path
from full_scan import sha,canon,gzread,gzwrite,check
from original_caps import rounded,need
from resolve_head_ipm import PINS,POS
from urllib.parse import urlparse,unquote
TARGET='a649354cbb895f1fa2089364f923d2a6d7177ee70b91f5a7a49691150ad277d1'
JOB_SHA='771f44529da3a1f31518e08acd10e85f0f154016063e03e932ad59f36ed75d46'
BASE='86dd50e8fc5a4b472fa3ad39ce297e6c11b48c6662311275f7204cfb7f7348ed'
from archive_pos import archive_rows,records_all,scope_pos
from full_scan import meet
def key(w):return unicodedata.normalize('NFC',w.strip().lower())
def norm(w):return unicodedata.normalize('NFC',w.strip())
def is_alt(s):return bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'})
def lexical(d):return bool(d.get('senses')) and all(not is_alt(s) and (s.get('glosses') or s.get('raw_glosses')) for s in d['senses']) and not set(d.get('tags',[]))&{'form-of','alt-of'}
def plain_form(s):return isinstance(s,str) and s.isalpha()
def forms(d):return {norm(z['form']) for z in d.get('forms',[]) if plain_form(z.get('form')) and not set(z.get('tags',[]))&{'romanization','table-tags','class','canonical','auxiliary','abbreviation','inflection-template','alternative','alternative-form','archaic','obsolete'}}
def read_artifacts(folder,targets):
 h=C.defaultdict(lambda:C.defaultdict(dict));locks={};wanted=json.loads(gzip.decompress(base64.b64decode(targets.read_text().strip(),validate=True)));need(hashlib.sha256(gzip.decompress(base64.b64decode(targets.read_text().strip()))).hexdigest()==TARGET,'target pin');wanted={l:set(ws) for l,ws in wanted.items()}
 for p in sorted(folder.glob('*.zip')):
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));ed=r['edition'];pin=r['source_sha256'];need(ed not in locks and r['status']=='complete_edition_scan' and pin==PINS[ed] and r['prior_pin_match'] and r['target_sha256']==TARGET,'dictionary source pin');g=z.read('records.jsonl.gz');need(hashlib.sha256(g).hexdigest()==r['records_gzip_sha256'],'record archive hash');b=gzip.decompress(g);need(hashlib.sha256(b).hexdigest()==r['record_output_sha256'],'record body hash');n=direct=reverse=last=0
   for row in b.splitlines():
    x=json.loads(row);v=base64.b64decode(x['raw_base64'],validate=True);dig=hashlib.sha256(v).hexdigest();need(dig==x['raw_sha256'] and x['edition']==ed and last<x['line']<=r['counts']['lines'],'raw record identity');last=x['line'];d=json.loads(v);l,w=x['language'],x['word'];need((d['lang_code'],d['word'])==(l,w) and (ed=='en' or l==ed),'record locale');ks=set(x['reverse_form_hits']);need(ks<=wanted[l] and x['normalized_direct']==(key(w) in wanted[l]),'target scope');n+=1;direct+=x['normalized_direct'];reverse+=bool(ks)
    if x['normalized_direct']:ks.add(key(w))
    small=dict(d=d,edition=ed,sha=dig,line=x['line'],source_sha256=pin,forms=forms(d),direct=x['normalized_direct']);
    for k in ks:h[l,k][ed][dig]=small
   need((n,direct,reverse)==(r['counts']['records'],r['counts']['direct'],r['counts']['reverse']),'record census');locks[ed]={**r,'artifact':p.name,'artifact_sha256':sha(p)};print('verified dictionary',ed,n,flush=True)
 need(set(locks)=={'en','de','es','fr','it'},'five pinned editions required');return h,locks

def authority(l,w,m):
 """Existing exact authoritative head locator; no new membership inference."""
 if m.get('authority')!='exact_confirmed_archive_scope' or m.get('word')!=w or not m.get('gloss'):return False
 hosts={'en':{'www.merriam-webster.com':'/dictionary/','www.oxfordlearnersdictionaries.com':'/definition/english/','www.etymonline.com':'/word/','www.dictionary.com':'/browse/'},'de':{'www.duden.de':'/rechtschreibung/'},'fr':{'www.cnrtl.fr':('/definition/','/etymologie/'),'usito.usherbrooke.ca':'/définitions/'},'es':{'dle.rae.es':'/'},'it':{'www.treccani.it':'/vocabolario/'}}[l]
 urls=[q.get('source') for q in m.get('evidence_locators',[]) if isinstance(q,dict)];s=m.get('source');
 if isinstance(s,dict):urls += [s.get('publisher')]+s.get('publishers',[])
 for x in urls:
  if not isinstance(x,str):continue
  u=urlparse(x);pre=hosts.get(u.netloc);p=unquote(u.path);pre=(pre,) if isinstance(pre,str) else pre
  if u.scheme=='https' and pre and any(p.startswith(a) for a in pre) and p.rstrip('/').rsplit('/',1)[-1]==w:return True
 return False

def head_for(l,w,ms,h):
 editions={l,'en'};by=h.get((l,key(w)),{});choices={}
 for ed in editions:
  rs=[r for r in by.get(ed,{}).values() if r['d']['word']==w and r['d']['pos'] in POS and lexical(r['d'])]
  # At most one record per lexical POS in each edition; other POS may be
  # disambiguated by an exact archived sense or POS match, never by inference.
  choices[ed]=C.defaultdict(list)
  for r in rs:choices[ed][r['d']['pos']].append(r)
 ps=set.intersection(*(set(choices[ed]) for ed in editions)) if editions else set()
 if not ms:return None
 for m in ms:
  p=m.get('pos');g=norm(str(m.get('gloss','')));j=canon(m);matches=set()
  for ed in editions:
   for pos,rs in choices[ed].items():
    for r in rs:
     d=r['d'];gl={norm(t) for s in d['senses'] for t in s.get('glosses',[])+s.get('raw_glosses',[])}
     if r['sha'] in j or g in gl:matches.add(pos)
  if p in POS:matches=matches&{p} if matches else ({p} if authority(l,w,m) else set())
  if not matches and authority(l,w,m) and all(sum(len(v) for v in choices[e].values())==1 for e in editions):matches=ps
  ps &= matches
 if len(ps)!=1:return None
 pos=next(iter(ps));rs={ed:choices[ed][pos] for ed in editions}
 if any(len(v)!=1 for v in rs.values()):return None
 rs={ed:v[0] for ed,v in rs.items()}
 if not any(r['d'].get('etymology_text') or r['d'].get('etymology_texts') for r in rs.values()):return None
 # Same POS but alternative same-spelling lexical head blocks the identity.
 for ed in editions:
  if any(r['d']['word']==w and r['d']['pos']==pos and lexical(r['d']) and r['sha']!=rs[ed]['sha'] for r in by.get(ed,{}).values()):return None
 return pos,rs

def pure_form(d,w,pos):
 # A form-only article may be linked only by explicit form_of records.
 if d.get('pos')!=pos or not d.get('senses'):return False
 for s in d['senses']:
  f=s.get('form_of',[])
  if s.get('alt_of') or not f or any(x.get('word')!=w for x in f):return False
 return True

def unambiguous(l,w,s,pos,heads,h):
 # Keep the original surface case. All dictionary analyses sharing its
 # normalized spelling are considered competing, including case variants.
 if not plain_form(s):return None
 by=h.get((l,key(s)),{});proof=[]
 for ed,r in sorted(heads.items()):
  rs=by.get(ed,{})
  if not rs:return None
  exact=(norm(s)==norm(w) or norm(s) in r['forms']);seen=False
  for x in rs.values():
   d=x['d'];same=x['sha']==r['sha'];direct=key(d['word'])==key(s);reverse=any(key(q)==key(s) for q in x['forms'])
   if same and (direct or reverse):seen=True
   elif direct and pure_form(d,w,pos):
    if norm(d['word'])==norm(s):exact=True
    seen=True
   else:return None
   proof.append(dict(edition=ed,source_sha256=x['source_sha256'],raw_sha256=x['sha'],line=x['line'],word=d['word'],pos=d['pos']))
  if not exact or not seen:return None
 return proof

def run(index,jobs,targets,artifacts,preimages,approved,out,other,archive):
 check(index,BASE);check(jobs,JOB_SHA);out.mkdir(exist_ok=False,parents=True);c=sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True);h,locks=read_artifacts(artifacts,targets);direct,_=records_all([other,artifacts]);ar=archive_rows(archive);shared={i for i, in c.execute("select lexeme_id from stage643_shared_head_identity")};members=C.defaultdict(list);groups=C.defaultdict(list);stats=C.Counter();cfg={s:json.loads(p)['lock'] for s,p in c.execute('select id,payload from ipm_source')};alllex={i:(l,w) for i,l,w in c.execute('select id,language,word from ipm_lexeme')}
 for i,(l,w) in alllex.items():groups[l,key(w)].append(i)
 for i,p in c.execute('select distinct m.lexeme_id,m.payload from membership m join binding b on m.id=b.membership_id order by 1,2'):
  p=json.loads(p);l,w=alllex[i];q=scope_pos(p,direct.get((l,key(w)),[]),ar)
  if q:p={**p,'pos':q['pos'],'recovered_scope_POS':q}
  members[i].append(p)
 head_cache={};ap={};pre={};source_proofs={x['source']:x for x in json.loads((preimages/'receipt.json').read_text())['sources']};outrows=[];held=[]
 def gethead(i):
  if i not in head_cache:
   l,w=alllex[i];head_cache[i]=head_for(l,w,members[i],h)
  return head_cache[i]
 for j in gzread(jobs):
  i,w,l,s=j['lexeme'],j['word'],j['language'],j['source'];need(alllex[i]==(l,w),'lexeme id');need(s in source_proofs and cfg[s]['language']==l,'source');p=source_proofs[s]['proof'];need((j['den'],j['preimage_sha256'],j['preimage_file'])==(p['normalizer'],p['preimages_sha256'],p['preimages_file']),'preimage pin');
  if s not in ap:
   check(approved/s,cfg[s]['sha256'],cfg[s]['bytes']);ap[s]={w:v for group in json.loads((approved/s).read_bytes()).values() for w,v in group.items()};f=preimages/j['preimage_file'];check(f,j['preimage_sha256']);rs={}
   for x in gzread(f):
    for row in x['rows']:
     n,surf,k,nc=row
     if n in rs:need(rs[n]==row,'preimage duplicated with mismatch')
     rs[n]=row
   pre[s]=rs
  rows=j['rows'];need(all(pre[s].get(z[0])==z and z[2]==key(w) for z in rows) and len({z[0] for z in rows})==len(rows),'preimage row identity');need(j['approved_IPM']==ap[s][key(w)]==rounded(sum(z[3] for z in rows),j['den']),'exact approved mass');old=c.execute('select ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone();need(meet(list(old),j['prior_IPM'])==list(old),'prior interval');
  if i in shared or old[0]==old[1]:continue
  head=gethead(i)
  if head is None:stats['head_not_identified']+=1;continue
  pos,rs=head;other=[gethead(k) for k in groups[l,key(w)] if k!=i];signature=lambda q:(q[0],tuple(sorted((ed,v['sha']) for ed,v in q[1].items()))) if q else None
  if any(signature(q)!=signature(head) for q in other):stats['competing_index_head']+=1;continue
  proofs=[];cnt=0
  for n,surf,k,nc in rows:
   d=unambiguous(l,w,surf,pos,rs,h)
   if d is not None:proofs.append(dict(row=[n,surf,k,nc],readings=d));cnt+=nc
  lower=cnt*10**12//j['den']/10**6
  if lower<=old[0]:stats['no_stronger_lower']+=1;continue
  if old[1] is not None and lower>old[1]:held.append(dict(lexeme=i,source=s,reason='old upper',proposed=lower,prior=list(old)));stats['held_conflict']+=1;continue
  outrows.append(dict(lexeme=i,word=w,language=l,source=s,source_sha256=cfg[s]['sha256'],prior_IPM=list(old),IPM_lower=lower,approved_IPM=j['approved_IPM'],original_count=cnt,den=j['den'],raw_preimage_sha256=j['preimage_sha256'],all_contributors=rows,unambiguous_contributors=proofs,head={ed:{'raw_sha256':v['sha'],'line':v['line'],'source_sha256':v['source_sha256'],'word':w,'pos':pos} for ed,v in rs.items()},scope='dictionary-supported lexical head lower; not token-level POS or sense',sense_IPM_certified=False));stats['new_lower']+=1
 gzwrite(out/'surface-floors.jsonl.gz',outrows);gzwrite(out/'held-conflicts.jsonl.gz',held);r=dict(schema='stage643-original-subtitle-surface-floors/1',input_index_sha256=sha(index),target_sha256=TARGET,jobs_sha256=JOB_SHA,dictionaries=locks,source_proofs=source_proofs,counts=dict(stats),output_sha256=sha(out/'surface-floors.jsonl.gz'),held_sha256=sha(out/'held-conflicts.jsonl.gz'),scope='conditional on complete pinned dictionary inventories; no contextual sense allocation',production_changed=False);(out/'receipt.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':
 p=argparse.ArgumentParser();
 for k in ('index','jobs','targets','artifacts','preimages','approved','out','other','archive'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.index,a.jobs,a.targets,a.artifacts,a.preimages,a.approved,a.out,a.other,a.archive)
