"""Verify actual list observations (or their absence) for EVERY source-140 word; extract only missing source records for native insertion."""
import sqlite3,pathlib,sys,json,hashlib,time,unicodedata,collections
db,old,new,out=sys.argv[1:];c=sqlite3.connect(db);st=time.monotonic();M=collections.defaultdict(dict)
# All native entries, all tagged primary words, PLUS every original member of every owner-approved reference family (including non-representative words).
Q="""select distinct m.language,e.word from current_boundary_entry e join current_boundary_model m on m.id=e.model union select h.language,h.word from history h join current_boundary_eligible_family f on f.id=h.family where h.role='primary' union select lang,word from reference140_member union select o.language,o.lemma from candidate_frequency_work_order o join current_boundary_eligible_family f on f.id=o.family_id"""
for l,w in c.execute(Q):
 if w: M[l][w]=1
norm=lambda w:unicodedata.normalize('NFC',w).lower();checked=collections.Counter();gaps=[];diff=[];ambiguity=[]
for sid,l,f,blob,sha in c.execute('select id,language,file,git_blob,sha256 from source30 order by id'):
 p=next(x for x in (pathlib.Path(old)/l/f,pathlib.Path(new)/f) if x.is_file());raw=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blob and hashlib.sha256(raw).hexdigest()==sha
 d=json.loads(raw);del raw;ws=M[l];needed={norm(w) for w in ws};hits=collections.defaultdict(dict)
 for rank,obj in d.items():
  for word,val in obj.items():
   nw=norm(word)
   if nw in needed:
    if word in hits[nw]:assert hits[nw][word][0]==float(val)
    hits[nw][word]=(float(val),int(rank))
 prior={w:(v,o,s) for w,v,o,s in c.execute('select word,ipm,observed_key,state from lexical_ipm where lang=? and source=?',(l,sid))}
 for w in ws:
  variants=hits.get(norm(w),{});v=actual=ordinal=None;mode='not_observed'
  if w in variants:actual=w;mode='exact_spelling'
  elif len(variants)==1:actual=next(iter(variants));mode='unique_normalized_spelling'
  elif variants:ambiguity.append((l,w,sid,len(variants)))
  if actual is not None:v,ordinal=variants[actual]
  if w in prior:
   if prior[w]!=(v,actual,mode):diff.append([l,w,sid,prior[w],[v,actual,mode]])
  else:gaps.append([l,w,sid,v,actual,mode,ordinal])
  checked[mode]+=1
 print(sid,len(ws),flush=True)
d=dict(expected=sum(checked.values()),unique=sum(map(len,M.values())),checked=dict(checked),prior_diff=diff,ambiguous=ambiguity,new=gaps,elapsed_s=round(time.monotonic()-st,3));pathlib.Path(out).write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print({k:v if k not in ('new','prior_diff','ambiguous') else len(v) for k,v in d.items()})
