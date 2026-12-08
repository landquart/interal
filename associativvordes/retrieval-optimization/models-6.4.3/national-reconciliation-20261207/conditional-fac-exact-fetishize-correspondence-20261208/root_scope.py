"""Experimental, exact source-reading verdicts; does not open or modify approved membership."""
import argparse,collections,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
BASE='c80f7bb91ec2fc474b6516d6c310f9c5a5b4999494578c2958bd31a83a8a8051'
QUEUE='04e808c7e8bc45c80c7ec9fe5938a09e797788ce3a7bd2fc344e1d4a4383cdaa'
METH='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_fetishize_root_scope_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(p,msg):
 if not p:raise ValueError(msg)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
def rows(p):
 with gzip.open(p,'rt')as f:return list(map(json.loads,f))
def pack(rows,p):
 p.write_bytes(gzip.compress((''.join(J(x)+'\n' for x in rows)).encode(),9,mtime=0))
def rankmaps(c):
 mirrors={t:collections.defaultdict(list) for t in ('stage643_model_rank','stage643_working_rank')}
 for t,m,s in c.execute('select rank_table,model,payload from stage643_current_recorded_pool'):
  q=json.loads(s)
  for v in q['recorded_competitors']:
   if v[0]=='external':mirrors[t][q['language'],q['family'],v[1]].append(m)
 archived=collections.defaultdict(list)
 for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
  for m,s in c.execute('select legacy_model,payload from '+t):
   q=json.loads(s)
   if q['lane']!='cond' or q['legacy_model_survives']:continue
   for mt, rr in q['original_rank'].items():
    if not rr:continue
    for v in json.loads(rr[1])['recorded_competitors']:
     if v[0]=='external':
      p=json.loads(rr[1]);archived[p['language'],p['family'],v[1]].append([mt,m])
 return mirrors,archived
def build(base,queue,source,decisions):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong baseline')
 S=json.loads(source.read_text());D=json.loads(decisions.read_text())
 q=rows(queue);req(len(q)==15,'queue extent')
 hit=[];held=[];rest=[]
 with sqlite3.connect(ro(base),uri=True)as c:
  rank,archive=rankmaps(c)
  owner=S['owner_boundary']
  frozen=c.execute("select scope,model_id,reason from suspended_experimental_binding where scope=?",(owner['scope'],)).fetchone()
  req(frozen and list(frozen)==owner['suspended_row'],'owner exclusion missing or superseded')
  req(not c.execute("select 1 from binding where membership_id=?",(owner['scope'],)).fetchone(),'owner-parent binding was restored')
  req(owner['correspondence']=='fet-' and owner['model']=='stage643:model:fac:en:latin-pivot:facticius','wrong established correspondence')
  req(owner['lexeme']=='et11:lexeme:1127' and S['analysis']['parent']=='fetish' and S['analysis']['suffix']=='-ize','wrong derivational route')
  supp={json.loads(r)['census_key'] for r, in c.execute('select payload from stage643_v163_supplementary_review')}
  previous=set()
  for t, in c.execute("select name from sqlite_schema where type='table' and name like 'stage643_conditional_exact_%'"):
   previous.update(i for i, in c.execute('select id from "'+t+'"'))
  for x in q:
   fam=x['family'];ref=x['reference'];src=x['source'];k=x['census_key']+':'+str(src[2])
   d=D.get(k)
   if not d:rest.append(x);continue
   s=S['children'][k]
   req((s['edition'],s['line'],s['slot'],s['raw_sha256'],s['source_sense_id'],s['word']+'\t'+s['pos'],s['glosses'])==(*src,ref,x['slot']['glosses']),'wrong exact source')
   req((d['family'],d['reference'],d['source'])==(fam,ref,src) and d['clause'] in (s.get('etymology') or '').splitlines(),'source relation drift')
   z=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0]);k2=('en',fam,ref)
   req(s.get("explicit_clipping")=={"surface":"evo-","lemma":"evolution"} if s["word"]=="evotard" else not s.get("explicit_clipping"),"unexpected clipped etymon")
   req((z['language'],z['family'],z['reference'])==k2 and z['slots'].count(x['slot'])==1,'wrong old census reading')
   anchors=[]
   for a in d['article_anchors']:
    p=[v for v in S['parents'][a['word']] if (v['edition'],v['line'],v['raw_sha256'])==(src[0],a['line'],a['sha256'])]
    req(len(p)==1 and a['quote'] in (p[0]['etymology'] or '') and p[0]['senses'][a['slot']]['glosses']==a['glosses'],'bad ancestry evidence')
    anchors.append(a)
   req(d['kind'] in ('root_recoverable_only_from_prior_etymon','separate_homographic_root','navig_is_not_nav'),'unsupported verdict')
   r={t:sort for t,p in rank.items() if (sort:=sorted(p[k2]))}
   h=archive[k2]
   already_bound=c.execute('select m.id from membership m join binding b on m.id=b.membership_id where m.family=? and m.language=? and lower(json_extract(m.payload,\'$.word\'))=lower(?)',(fam,'en',s['word'])).fetchall()
   pk=H([*k2,src])
   guarded=(x['source_kind']!='primary' or x['prior_roles'] or z['all_prior_source_roles'] or z['supplementary_slots'] or x['census_key'] in supp
       or x['slot']['status']!='undecided' or x['slot'].get('holds') or x['slot'].get('proofs') or x['slot'].get('model')
       or h or already_bound or pk in previous)
   if guarded or r:
    rest.append(x);held.append(dict(reference=ref,source=src,rank=r,archived=h,existing_binding=already_bound,rank_only=bool(r) and not guarded,reason='Preserve prior role, existing binding or recorded comparator; no scope is retired.'));continue
   ev=dict(census_key=x['census_key'],language='en',family=fam,reference=ref,source=src,source_kind='primary',kind=d['kind'],status='documented_negative_root_scope_only',original_slot_sha256=H(x['slot']),methodology_sha256=METH,condition=d,model=None,membership_admitted=False,membership_changed=False,frequency_changed=False,rank_changed=False)
   hit.append((pk,ev))
 req(len(hit)+len(held)==len(D),'unmatched input proof')
 return sorted(hit),held,rest
def audit(base,out,hit):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  a,b=sc('anchor'),sc('main');req(set(b)-set(a)=={T} and all(b[k]==v for k,v in a.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   cols=c.execute('pragma anchor.table_info("'+t+'")').fetchall()
   order=','.join(str(i+1) for i in range(len(cols)))
   query='select * from {}."'+t+'" order by '+order
   req(all(x==y for x,y in itertools.zip_longest(c.execute(query.format('anchor')),c.execute(query.format('main')))),'altered original table '+t);n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v) for k,v in hit},'altered scope data')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','source','decisions'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,t,q=build(a.base,a.queue,a.source,a.decisions)
 if a.out:
  f=a.out.with_suffix('.tmp');req(h and not a.out.exists() and not f.exists(),'no confirmed scope or output exists')
  shutil.copyfile(a.base,f)
  try:
   with sqlite3.connect(f)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)', [(k,J(v)) for k,v in h])
   f.replace(a.out)
  finally:f.unlink(missing_ok=True)
 if a.remainder:pack(q,a.remainder)
 print(J(dict(applied=[v['reference'] for _,v in h],held=t,remaining=len(q),unchanged_tables=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
