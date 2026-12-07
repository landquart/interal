"""Recover confirmed archived POS for a current exact scope, with full original row lock.
Never consult the independent test projection. Never admit a new membership.
"""
import collections as C, gzip,hashlib,base64,json,zipfile
from full_scan import check,canon
from raw_pos_update import gloss,key
from resolve_head_ipm import require,POS,PINS
from extend_pos import exact_scope_pos
ARCHIVE_SHA='8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'
TARGETS={'58748b4c3c8715453cf8d8be3b20bbf176daba92c4134a0359016eae17fd86dc','a649354cbb895f1fa2089364f923d2a6d7177ee70b91f5a7a49691150ad277d1'}

def archive_rows(p):
 check(p,ARCHIVE_SHA);out={}
 with zipfile.ZipFile(p) as z:
  # Only the development projection. Do not open the held-out validation/test data.
  name='projections/development/source_rows.jsonl';body=z.read(name)
  for b in body.splitlines():
   v=json.loads(b);s=v['membership_id'];require(s not in out,'duplicate archived scope');out[s]=(v,hashlib.sha256(b).hexdigest())
 return out

def records_all(folders,with_reverse=False):
 out=C.defaultdict(dict);locks=[];reverse_hits=C.defaultdict(set)
 for folder in folders:
  seen=set();target=None
  for p in sorted(folder.glob('*.zip')):
   with zipfile.ZipFile(p) as z:
    r=json.loads(z.read('receipt.json'));ed=r['edition'];pin=r['source_sha256'];t=r['target_sha256'];require(t in TARGETS and ed not in seen and pin==PINS[ed] and r['prior_pin_match'] and r['status']=='complete_edition_scan','dictionary lock');require(target is None or t==target,'mixed target');target=t;seen.add(ed);gz=z.read('records.jsonl.gz');require(hashlib.sha256(gz).hexdigest()==r['records_gzip_sha256'],'record gzip lock');raw=gzip.decompress(gz);require(hashlib.sha256(raw).hexdigest()==r['record_output_sha256'],'record lock');n=direct=reverse=last=0
    for b in raw.splitlines():
     x=json.loads(b);n+=1;direct+=x['normalized_direct'];reverse+=bool(x['reverse_form_hits']);require(x['edition']==ed and last<x['line']<=r['counts']['lines'],'line');last=x['line']
     for hit in x['reverse_form_hits']:reverse_hits[x['language'],hit].add((ed,x['line'],x['word'],x['raw_sha256']))
     if not x['normalized_direct']:continue
     l,w=x['language'],x['word'];b=base64.b64decode(x['raw_base64'],validate=True);require(hashlib.sha256(b).hexdigest()==x['raw_sha256'],'raw hash');v=json.loads(b);require((v['lang_code'],v['word'])==(l,w),'head identity');senses=[]
     for i,s in enumerate(v.get('senses',[])):senses.append(dict(slot=i,glosses=sorted(set(map(gloss,s.get('glosses',[])+s.get('raw_glosses',[])))),alt=bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'})))
     q=dict(edition=ed,word=w,pos=v.get('pos'),raw_sha256=x['raw_sha256'],source_sha256=pin,line=x['line'],senses=senses,etymology_number=v.get('etymology_number'),etymology_present=bool(v.get('etymology_text') or v.get('etymology_texts')),alias=bool(set(v.get('tags',[]))&{'form-of','alt-of'}));k=(ed,x['line'],x['raw_sha256']);bucket=out[l,key(w)];require(k not in bucket or bucket[k]==q,'dictionary record mismatch');bucket[k]=q
    require((n,direct,reverse)==(r['counts']['records'],r['counts']['direct'],r['counts']['reverse']),'record census');locks.append(dict(artifact=p.name,target_sha256=t,edition=ed,source_sha256=pin,records_sha256=r['record_output_sha256']))
  require(seen==set(PINS) if target.startswith('58748') else seen==set(PINS)-{'ru'},'edition roster')
 result={k:[v for _,v in sorted(x.items())] for k,x in out.items()}
 return (result,locks,reverse_hits) if with_reverse else (result,locks)

def scope_pos(p,rs,archive):
 q=exact_scope_pos(p,rs);scope=p.get('scope');r=archive.get(scope)
 if not r:return q
 v,h=r;row=v['raw'];pos=row.get('pos');
 if not (pos in POS and row.get('current_status')=='confirmed' and row.get('correction_status')=='retained' and row.get('word')==p.get('word') and row.get('language')==p.get('language') and 'et11:family:'+row.get('family','')==p.get('family') and row.get('sense')==p.get('gloss') and p.get('lexeme')=='et11:lexeme:'+row['id'] and p.get('sense')=='et11:sense:'+row['id']):return q
 if q and q['pos']!=pos:return None
 # Exact archive record is sufficient for archived POS, not for unambiguous lexical-head attribution.
 # Cite a matching pinned article only if it is named by the archive's same-POS or exact gloss references.
 refs=str(row.get('same_pos_refs',''))+' '+str(row.get('matching_gloss_refs',''))+' '+str(row.get('sources',''));found=[x['raw_sha256'] for x in rs if x['word']==p['word'] and x['pos']==pos and not x['alias'] and any(not s['alt'] and s['glosses'] for s in x['senses']) and f"{x['edition']}wiktionary@{x['source_sha256']}:{x['line']}" in refs]
 if q:found+=q['matched_records']
 return dict(pos=pos,gloss=p['gloss'],matched_records=sorted(set(found)),explicit_POS=True,archive_POS_proof=dict(artifact_sha256=ARCHIVE_SHA,source_row_sha256=h,locator=v['locator'],source_row_id=v['id'],raw_POS=pos,matched_article_hashes=sorted(set(found))))
