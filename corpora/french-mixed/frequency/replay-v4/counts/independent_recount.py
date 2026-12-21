"""Independent corpus replay: separate eligibility, patch fields, exact source-mask search
and aggregate arithmetic. Uses only frozen third-party evidence interfaces in common."""
import argparse, bisect, json, sqlite3, sys, importlib.util, unicodedata as ud
from collections import Counter
from pathlib import Path
from reduce_fr import docs,sha
import mwt_receipts
a=argparse.ArgumentParser()
for k in ('manifest','lock','database','docmask'):a.add_argument('--'+k,type=Path,required=True)
a.add_argument('--partial',action='store_true')
o=a.parse_args()
m=json.loads(o.manifest.read_text())
assert m['stage4_revision']=='V4' and (o.partial or m['complete'])
L=json.loads(o.lock.read_text())
for k in ('policy','patches','context_mask'):assert sha(L[k]['path'])==L[k]['sha256']
policy=json.loads(Path(L['policy']['path']).read_text())
NFC=lambda s:ud.normalize('NFC',s)
canon=lambda s:NFC(s.casefold()) if s else ''
lexical=frozenset('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN SCONJ VERB X'.split())
def alpha(s):return bool(s and any(ud.category(c).startswith('L') for c in s))
D=set()
for k in ('dictionary','dictionary_add'):
 assert sha(policy[k])==policy[k+'_sha256']
 before=len(D);component={(canon(a),canon(b),p) for a,b,p in docs(policy[k])}
 D.update(component);assert len(D)==before+len(component)
guards=[]
for k in ('closed','guarded_r21','right_context_r3','new_r4'):
 code,lock=[Path(policy[k+'_'+x]) for x in ('code','lock')]
 assert sha(code)==policy[k+'_code_sha256'] and sha(lock)==policy[k+'_lock_sha256']
 spec=importlib.util.spec_from_file_location('reference_'+k,code)
 mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod
 old=sys.path[:];sys.path.insert(0,str(code.parent))
 try:spec.loader.exec_module(mod);guards.append(mod.load(lock))
 finally:sys.path[:]=old
def overrides(k):
 arr=list(docs(L[k]['path']))
 def coords(p):return (p['doc_id'],p['sentence_index'],p['token_index'],p['child_index'])
 data={coords(p):p for p in arr}
 assert len(data)==len(arr)
 return data
pending=overrides('patches');excluded=overrides('context_mask')
for k in ('technical_mask','technical_metadata','technical_code'):assert sha(policy[k])==policy[k+'_sha256']
tech={}
for id_,h,sp in docs(policy['technical_mask']):tech[id_]=(h,[a for a,_,_ in sp],sp)
dead={x['id']:x for x in json.loads(o.docmask.read_text())}
db=sqlite3.connect(f'file:{o.database}?mode=ro',uri=True)
db.execute('BEGIN')
rows={x[0]:x[1:] for x in db.execute('SELECT * FROM block')}
confirmed=Counter();maybe=Counter();grp_d=Counter();grp_N=Counter();grp_X=Counter();grp_w=Counter();sms=Counter();denoise=Counter();valid_ids=set();applied=0
for b in m['blocks']:
 i=b['index']
 if i not in rows:
  if o.partial:continue
  raise ValueError(f'not counted: {i}')
 root=o.manifest.parent
 mwt=mwt_receipts.load(b,root,policy) if policy.get('mwt_enabled') else {}
 p=root/b['path'];f=root/b['fallback_path']
 assert sha(p)==b['sha256'] and sha(f)==b['fallback_sha256']
 simp_delta={};fall=Counter()
 for z in json.loads(f.read_text()):
  d=z['id'];a,e=z['char_start'],z['char_end'];q=z['eligible_raw_lexical_count']
  fall[d]+=q
  if z['kind']=='nontrivial_parent_normalization':simp_delta[d,a,e]=q
 n=A=W=K=0
 for index,id_,src,genre,H,w,seq in docs(p):
  group=(src,genre)
  if id_ in dead:
   x=dead.pop(id_);assert (i,index,src,w)==(x['block'],x['source_index'],x['source'],x['source_words']);continue
  assert id_ not in valid_ids;valid_ids.add(id_)
  K+=1;W+=w;grp_d[group]+=1;grp_w[group]+=w
  dn=fall[id_];ds=0
  if fall[id_]:maybe[(*group,'','X')]+=fall[id_]
  if id_ in tech:
   h,starts,sp=tech[id_];assert h==H and src=='comere_88milSMS'
  else:starts=sp=()
  for j,sen in enumerate(seq):
   for t,(a,e,ww) in enumerate(sen):
    if (id_,a,e) in simp_delta:continue
    for v,(sf,l,p,f,x,y) in enumerate(ww):
     ix=(id_,j,t,v)
     pr=pending.pop(ix,None);ex=excluded.pop(ix,None)
     receipt=mwt.pop(ix,None)
     if receipt:
      ri,xa,ya,h,rule=receipt
      assert (ri,xa,ya,h)==(index,a,e,H) and genre in mwt_receipts.GENRES and rule in mwt_receipts.PARK and not(pr or ex)
      z,num=mwt_receipts.PARK[rule]
      assert len(ww)==2 and ww[0][:3]==['à','à','ADP'] and ww[1][:3]==[z,'le','DET']
      nxt=sen[t+1]
      assert 1<=nxt[0]-e<=3 and len(nxt[2])==1 and nxt[2][0][2]=='NOUN' and 'Number='+num in (nxt[2][0][3] or '').split('|')
     ok=False
     for repair in (pr,ex):
      if repair is None:continue
      old=repair['old']
      assert i==repair['block'] and (l,p)==(old['lemma'],old['upos'])
      assert all(repair.get(key,val)==val for key,val in [('char_start',x),('char_end',y),('token_char_start',a),('token_char_end',e)])
     if pr:
      rec=pr.get('new',{})
      l=rec.get('lemma') or l; u=rec.get('upos') or p
      ok=pr.get('disposition',pr.get('status'))=='confirmed';applied+=int(ok)
     else:u=p
     eligible=p in lexical and alpha(sf)
     if ex:
      if eligible:denoise[(*group,ex['reason'])]+=1
      continue
     if x is not None and starts:
      near=bisect.bisect_right(starts,x)-1
      if near>=0 and y<=sp[near][1]:
       sms[(*group,sp[near][2],'lexical_removed' if eligible else 'already_ineligible')]+=1
       if eligible:denoise[(*group,'source_sms_placeholder')]+=1
       continue
     if not eligible:
      assert not ok
      continue
     dn+=1
     if not pr:
      exact=(len(ww)==1 and (x,y)==(a,e) and sf==sf.lower()==NFC(sf) and not ({'VerbForm=Part','VerbForm=Ger'} & set((f or '').split('|'))))
      ok=bool(exact and (canon(sf),canon(l),u) in D)
      if not ok:ok=(any(g.admit(sen,t,v) is not None for g in guards) or receipt is not None)
     term=(*group,canon(l) if alpha(l) else '',u)
     if ok:confirmed[term]+=1;ds+=1
     else:maybe[term]+=1
  n+=dn;A+=ds;grp_N[group]+=dn;grp_X[group]+=dn-ds
 assert not mwt
 assert rows.pop(i)==(b['sha256'],K,W,n,A,n-A),(i,n,A)
assert not rows
if not o.partial:assert not(pending or excluded or dead)
def identity(c,table):assert c==Counter({tuple(r[:-1]):r[-1] for r in db.execute('SELECT * FROM '+table)}),table
identity(confirmed,'counts');identity(maybe,'uncertain');identity(sms,'technical');identity(denoise,'exclusions')
g={(s,d):(n,x,k,w) for s,d,n,x,k,w in db.execute('SELECT * FROM denominator')}
assert g=={k:(grp_N[k],grp_X[k],grp_d[k],grp_w[k]) for k in grp_d}
print(json.dumps(dict(V4=True,verified_full=not o.partial,independent_streaming_implementation=True,docs=len(valid_ids),N=sum(grp_N.values()),confirmed=sum(confirmed.values()),unresolved=sum(maybe.values()),exact_overrides_applied=applied,matched_sqlite_tables=['block','counts','uncertain','denominator','technical','exclusions']),indent=2))
