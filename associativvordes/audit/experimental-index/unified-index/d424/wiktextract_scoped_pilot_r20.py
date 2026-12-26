"""Bounded v5/Wiktextract numbered-etymology pilot. No corpus-frequency or semantic membership certification."""
import json,gzip,sqlite3,hashlib,re,collections,os,time,csv
from pathlib import Path
A=Path(os.environ.get('D424_PILOT_OUT','auxiliary'));A.mkdir(parents=True,exist_ok=True);r=Path(os.environ.get('D424_V5_ROOT','/workspace/scratch/61b362d85208/interal641/repo/associativvordes/family-index-v5'));kk=Path(os.environ.get('D424_KAIKKI',str(r.parents[2]/'kaikki')));D=sqlite3.connect(Path(os.environ.get('D424_SQLITE','auxiliary/r19-final.sqlite')).resolve().as_uri()+'?mode=ro',uri=True);langs='de en es fr it ru'.split();buckets=[f'{i:02x}' for i in range(0,256,32)]
guards={p.split('/')[-1][:2]:fid for fid,p in D.execute('select family,source_relpath from donor_witness_guard')};S=collections.Counter();sources={};T=time.monotonic();target=A/'r20-pilot-private.sqlite';assert not target.exists(),'fresh private output directory required';db=sqlite3.connect(target)
db.execute('create table if not exists link(shard text,ordinal integer,family text,lemma_id text,word text,source_lang text,donor text,number integer,entry_pos text,source_line integer,source_row_sha256 text,senses text,donor_discriminator text,kind text,has_word_witness integer,has_other_word_witness integer,other_numbered_heads integer,one_matching_head integer,guard integer,previous_edb integer)')
C={};audit={};family_hash={};POS={'noun','verb','adj','adv','name','prep','pron','conj','num','det','intj','adverb','prefix','suffix'}
types={'inh':'inherited','bor':'borrowed','lbor':'learned_loan','slbor':'semi_learned','der':'derived','inh+':'inherited','bor+':'borrowed','der+':'derived','learned borrowing':'learned_loan','semi-learned borrowing':'semi_learned'}
def edges(o):
 # Root ("ety") first step; stop at the first new operator/hop. Never mine an ancestor in expansion text.
 structured=set();fallback=[];amb=False
 for e in o.get('etymology_templates',[]):
  name=e.get('name','');a=e.get('args',{});lang=o['lang_code']
  if name=='ety' and a.get('1')==lang:
   typ=types.get(a.get('2','').lstrip(':'))
   if typ and a.get('3','').count(':')==1:
    pl,w=a['3'].split(':',1)
    if pl and w and '<' not in w and '>' not in w and not w.startswith('*'):structured.add((pl,w,typ,a.get('id','') or '', 'root-typed'))
  if name in types and a.get('1')==lang and a.get('2') and a.get('3') and not a['3'].startswith('*'):
   fallback.append((a['2'],a['3'],types[name],a.get('id','') or a.get('id1','') or '', 'single-direct-template'))
 if structured:
  if len({x[:2] for x in structured})!=1:return []
  return list(structured)
 txt=o.get('etymology_text','').strip()
 if len(fallback)==1 and re.match(r'^(?:[Ii]nherited from|[Bb]orrowed from|[Ll]earned borrowing from|[Ss]emi-learned borrowing from|[Dd]irectly from|[Ff]rom)\b',txt) and not re.search(r'\b(?:perhaps|probably|possibly|uncertain|disputed|controversial|alternatively|ultimately|cognate)\b|[;?]',txt,re.I) and len(re.findall(r'\bfrom\b',txt,re.I))==1:return fallback
 return []
for l in langs:
 demand=collections.defaultdict(list);A1=collections.Counter();C[l]=A1
 for b in sorted(set(buckets)|set(guards)):
  samp=b in buckets;fr=(r/'families'/(b+'.json.gz')).read_bytes();family_hash[b]=hashlib.sha256(fr).hexdigest();fs=json.loads(gzip.decompress(fr));path=f'members/{l}/{b}.json.gz';raw=(r/path).read_bytes();m= D.execute('select N,base_blob,route_order_sha256,overlay,live_blob from v5_evidence_shard where path=?',(path,)).fetchone()
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() in (m[1],m[4])
  from struct import iter_unpack
  tags=dict(iter_unpack('<IB',m[3]));extra={v[0] for v in D.execute('select ordinal from supplementary_direct_source where shard=?',(path,))}
  off=0;h=hashlib.sha256()
  for fid,rs in json.loads(gzip.decompress(raw)).items():
   for x in rs:h.update((fid+'\t'+x['lemma_id']+'\n').encode())
   if not samp and guards.get(b)!=fid:off+=len(rs);continue
   control=guards.get(b)==fid;A1['v5_ordinary_examined' if samp else 'guard_examined']+=len(rs);fam=fs[fid];anc=collections.defaultdict(set)
   for ev in fam.get('relation_evidence',[]):
    if ev.get('depth')==1 and ev.get('mergeAllowed') and not ev.get('reviewRequired') and ev.get('sourceLang') and ev.get('term') and ev.get('relationType') in ('direct_descendant','inherited_form','borrowed_form'):
     anc[ev['sourceLang'],ev['term']].add((ev.get('language'),ev.get('word')))
   if not anc:off+=len(rs);continue
   for j,x in enumerate(rs,off):
    if tags.get(j,0)&1:continue
    w=x['word'];A1['anchor_eligible_supplemental' if control else 'anchor_eligible_regular']+=1;demand[w].append((path,j,fid,x['lemma_id'],anc,control,int(bool(tags.get(j,0)&2 or j in extra))))
   off+=len(rs)
  assert off==m[0] and h.hexdigest()==m[2]
 src=kk/(l+'.gz');sources[l]=hashlib.file_digest(src.open('rb'),'sha256').hexdigest();entries=collections.defaultdict(list)
 # The JSON word is not necessarily the first field. Cheap exact decoding of all matched headers, no parsing/retention of the whole dictionary content.
 rx=re.compile(rb'"word"\s*:\s*"([^"\\]*)"')
 for ln,line in enumerate(gzip.open(src,'rb'),1):
  hits=rx.findall(line)
  if not any(v.decode(errors='replace') in demand for v in hits):continue
  o=json.loads(line);w=o['word']
  if w not in demand or o.get('lang_code')!=l:continue
  sn=[s['id'] for s in o.get('senses',[]) if s.get('id') and s.get('glosses') and not s.get('form_of') and not s.get('alt_of') and not({'obsolete','archaic','no-gloss','form-of','error-unrecognized-form'}&set(s.get('tags',[])))]
  no=o.get('etymology_number');ee=edges(o);entries[w].append((no,o.get('pos'),ln,hashlib.sha256(line).hexdigest(),sn,ee))
 A1['dictionary_heads']=len(entries)
 for w,as_ in demand.items():
  sections=entries.get(w,[]);allnums={z[0] for z in sections if z[0] is not None}
  for path,j,fid,lid,anc,ctrl,edb in as_:
   out=[]
   for num,pos,ln,digest,sids,ee in sections:
    if not sids:continue
    for sl,don,typ,di,kind in ee:
     evs=anc.get((sl,don))
     if not evs:continue
     matching={n for n,p,line,h,ss,es in sections if ss and any(e[0:2]==(sl,don) for e in es)}
     same=(l,w) in evs;other=bool(evs-{(l,w)});unique=len(matching)==1 and None not in matching
     out.append((path,j,fid,lid,w,sl,don,num,pos,ln,digest,json.dumps(sids),di,kind,int(same),int(other),len(allnums),int(unique),int(ctrl),int(edb)))
   if out:db.executemany('insert into link values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',out)
 db.commit();print(l,dict(A1),db.execute('select count(distinct shard||":"||ordinal) from link where shard like ?',('members/'+l+'/%',)).fetchone(),round(time.monotonic()-T),flush=True)
(A/'r20-pilot-summary.json').write_text(json.dumps({'source_sha':sources,'v5_family_shard_sha256':family_hash,'input_counts':C,'seconds':round(time.monotonic()-T,2),'ordinary_buckets':buckets}));print('DONE',flush=True)
