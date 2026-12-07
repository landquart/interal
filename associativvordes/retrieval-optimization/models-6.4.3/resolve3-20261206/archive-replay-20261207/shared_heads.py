#!/usr/bin/env python3
"""Intersect existing source-specific frequency bounds only for demonstrably identical lexical heads.
No merge of lexical, membership, sense or model identifiers. No assignment from spelling alone.
"""
import argparse,base64,collections as C,gzip,hashlib,json,math,sqlite3,unicodedata,zipfile
from pathlib import Path
from full_scan import sha,canon,check,recalc,meet,gzwrite
from resolve_head_ipm import require,PINS,POS
PIN='2d7ee6efab6aba4d7533af3335ea0dfe1918aca56e0599f68ac53b0fda47bf61'
TARGET='58748b4c3c8715453cf8d8be3b20bbf176daba92c4134a0359016eae17fd86dc'
def nfc(s):return unicodedata.normalize('NFC',str(s)).strip()
def alt(s):return bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'})
def load_records(folder,wanted):
 out=C.defaultdict(list);locks={}
 for p in sorted(folder.glob('*.zip')):
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));ed=r['edition'];pin=r['source_sha256'];require(ed not in locks and r['status']=='complete_edition_scan' and pin==PINS[ed] and r['prior_pin_match'] and r['target_sha256']==TARGET,'dictionary lock')
   data=z.read('records.jsonl.gz');require(hashlib.sha256(data).hexdigest()==r['records_gzip_sha256'],'gzip lock');raw=gzip.decompress(data);require(hashlib.sha256(raw).hexdigest()==r['record_output_sha256'],'output lock')
   for b in raw.splitlines():
    x=json.loads(b);l,w=x['language'],x['word']
    if not x['normalized_direct'] or (l,w) not in wanted:continue
    b=base64.b64decode(x['raw_base64'],validate=True);require(hashlib.sha256(b).hexdigest()==x['raw_sha256'],'record hash');d=json.loads(b);require((d['lang_code'],d['word'])==(l,w),'record identity')
    if d.get('pos') not in POS or alt(d):continue
    senses={i:sorted({nfc(g) for g in s.get('glosses',[])+s.get('raw_glosses',[]) if g}) for i,s in enumerate(d.get('senses',[])) if not alt(s)}
    senses={i:g for i,g in senses.items() if g}
    if senses:out[l,w].append(dict(edition=ed,source_sha256=pin,raw_sha256=x['raw_sha256'],line=x['line'],word=w,pos=d['pos'],etymology_number=d.get('etymology_number'),etymology_present=bool(d.get('etymology_text') or d.get('etymology_texts')),senses=senses))
   locks[ed]=dict(artifact=p.name,artifact_sha256=sha(p),source_sha256=pin,record_output_sha256=r['record_output_sha256'])
 require(set(locks)==set(PINS),'six edition locks');return out,locks

def selected(p):
 """Only selected loci, never the entire compared-articles inventory."""
 o=C.defaultdict(set);s=p.get('source') or {};s=s if isinstance(s,dict) else {}
 def add(h,slots):
  if isinstance(h,str) and len(h)==64:o[h].update(i for i in slots if type(i)==int)
 add(s.get('raw_sha256'),[s.get('slot')]);d=s.get('dictionary') or {}
 if isinstance(d,dict):add(d.get('raw_sha256'),s.get('literal_or_reviewed_sense_slots') or [])
 a=s.get('reading_alignment') or {}
 if isinstance(a,dict):
  for x in a.get('source_slots',[]):
   if isinstance(x,dict):add(x.get('raw_sha256'),x.get('slots',[]))
 for x in s.get('target_evidence',[]) if isinstance(s.get('target_evidence'),list) else []:
  if isinstance(x,dict):add((x.get('article') or {}).get('raw_sha256'),x.get('slots',[]))
 v=(p.get('proof') or {}).get('exact_authorized_scope_locus')
 if isinstance(v,list) and len(v)==5:add(v[3],[v[4]])
 return o

def scope_matches(p,records):
 g=nfc(p.get('gloss') or '');loc=selected(p);by=C.defaultdict(list)
 for r in records:
  slots=set(loc.get(r['raw_sha256'],set()))&r['senses'].keys();slots|={i for i,gs in r['senses'].items() if g and g in gs}
  if slots:by[r['edition']].append((r,sorted(slots)))
 # An exact gloss alone is acceptable only if it resolves unambiguously to a head in that edition.
 return {ed:xs[0] for ed,xs in by.items() if len(xs)==1}

def find_groups(db,folder):
 group=C.defaultdict(list);ms=C.defaultdict(list);payload={};cfg={s:json.loads(p)['lock'] for s,p in db.execute('select id,payload from ipm_source')}
 for i,l,w,p in db.execute('select id,language,word,payload from ipm_lexeme'):group[l,w].append(i);payload[i]=json.loads(p)
 for i,s,p in db.execute('select lexeme_id,id,payload from membership order by id'):ms[i].append((s,json.loads(p)))
 wanted={k for k,v in group.items() if len(v)>1 and any(ms[i] for i in v)};records,locks=load_records(folder,wanted);out=[];held=[];stats=C.Counter()
 for k in sorted(wanted):
  rs=records[k];maps={}
  for i in group[k]:
   if not ms[i] or payload[i].get('conflicts') or payload[i].get('sense_IPM_certified'):continue
   mm=[(s,scope_matches(p,rs)) for s,p in ms[i]]
   # Every recorded sense of an ID must be mapped to the same exact lexical head within the edition.
   eds=set.intersection(*(set(m) for _,m in mm))
   maps[i]={ed:dict(head=mm[0][1][ed][0],scopes=[dict(scope=s,slots=m[ed][1]) for s,m in mm]) for ed in eds if len({m[ed][0]['raw_sha256'] for s,m in mm})==1}
  by=C.defaultdict(list)
  for i,mp in maps.items():
   for ed,d in mp.items():by[ed,d['head']['raw_sha256']].append(i)
  seen=set()
  for (ed,h),ids in sorted(by.items()):
   ids=tuple(sorted(ids))
   if len(ids)<2 or ids in seen:continue
   seen.add(ids)
   # Hold links when any other shared edition identifies different lexical heads.
   if any(len({maps[i][e]['head']['raw_sha256'] for i in ids if e in maps[i]})>1 for e in PINS):stats['contradictory_edition']+=1;continue
   # Require positive etymology evidence on the shared article or identical sense slots in all IDs.
   head=maps[ids[0]][ed]['head'];slots=[set(t for s in maps[i][ed]['scopes'] for t in s['slots']) for i in ids]
   if not head['etymology_present'] and not set.intersection(*slots):stats['no_common_sense_or_etymology']+=1;continue
   ivs={i:payload[i]['IPM'] for i in ids};common={};changes=[]
   try:
    for s in ivs[ids[0]]:
     v=ivs[ids[0]][s]
     for i in ids[1:]:v=meet(v,ivs[i][s])
     common[s]=v
    for i in ids:
     f,_=recalc({s:cfg[s] for s in common},common);f=meet(f,payload[i]['F']);
     for _,iv in payload[i].get('legacy_F_constraints',[]):f=meet(f,iv)
     for s,z in common.items():
      if z!=ivs[i][s]:changes.append(dict(lexeme=i,source=s,prior_IPM=ivs[i][s],IPM=z,source_sha256=cfg[s]['sha256']))
   except ValueError as ex:held.append(dict(language=k[0],word=k[1],ids=ids,head=head,reason=str(ex)));continue
   out.append(dict(language=k[0],word=k[1],ids=ids,head=head,scope_loci={i:maps[i][ed]['scopes'] for i in ids},source_intersection=common,changes=changes,conditional_only=True))
 return out,held,locks,dict(stats)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--dictionary-artifacts',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();check(a.index,PIN);a.out.mkdir(exist_ok=False);c=sqlite3.connect(a.index.resolve().as_uri()+'?mode=ro',uri=True);g,h,l,s=find_groups(c,a.dictionary_artifacts);gzwrite(a.out/'head-equivalences.jsonl.gz',g);gzwrite(a.out/'held.jsonl.gz',h);r=dict(input_index_sha256=PIN,locks=l,counts=dict(groups=len(g),groups_with_changes=sum(bool(x['changes']) for x in g),proposed_changes=sum(len(x['changes']) for x in g),held=len(h)),stats=s,conditional_only=True,outputs={x.name:sha(x) for x in a.out.iterdir()});(a.out/'receipt.json').write_text(canon(r)+'\n');print(canon(r))
