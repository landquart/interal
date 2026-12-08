"""One exact scan by pinned edition and article row, using byte prefilter for parent heads."""
import argparse,gzip,hashlib,json,re
from collections import defaultdict
from pathlib import Path
EDITION='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
def source_bundle(p,q,parents):
 wanted=defaultdict(list)
 with gzip.open(q,'rt')as f:
  for a in map(json.loads,f):wanted[a['source'][1]].append(a)
 assert sum(map(len,wanted.values()))==298
 pat=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(re.escape(x.encode()) for x in sorted(parents))+rb')"')
 with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==EDITION
 out={'parents':defaultdict(list),'children':{}}
 with gzip.open(p,'rb') as f:
  for i,s in enumerate(f,1):
   if i not in wanted and not pat.search(s):continue
   a=json.loads(s)
   name=a.get('word');parent=name in parents and a.get('lang_code')=='en' and a.get('pos') in ('verb','adj','noun')
   if i not in wanted and not parent:continue
   h=hashlib.sha256(s.rstrip(b'\r\n')).hexdigest()
   e={'edition':EDITION,'line':i,'raw_sha256':h,'word':name,'pos':a['pos'],'etymology':a.get('etymology_text'),'templates':a.get('etymology_templates')}
   if parent:out['parents'][name].append(e | {'senses':[{k:b.get(k) for k in ('id','glosses','form_of','alt_of')}for b in a['senses']]})
   for w in wanted.get(i,[]):
    s=w['source']; j=a['senses'][s[2]]
    assert s[0]==EDITION and h==s[3] and j.get('id')==s[4] and j['glosses']==w['slot']['glosses'] and name+'\t'+a['pos']==w['reference']
    out['children'][w['census_key']+':'+str(s[2])]=e | {'slot':s[2],'source_sense_id':s[4],'glosses':j['glosses']}
 assert len(out['children'])==298 and set(out['parents'])==parents
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('archive','queue','plan','output'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 targets={s.split('\t',1)[0] for s in a.plan.read_text().splitlines() if s.strip()}
 a.output.write_text(json.dumps(source_bundle(a.archive,a.queue,targets),ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
