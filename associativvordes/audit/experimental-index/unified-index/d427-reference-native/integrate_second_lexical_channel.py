"""Adds frozen retrieval provenance, NOT another family catalogue. Verify two-hop lexical slots and never promote a matching quote alone to a root."""
import pathlib,sqlite3,sys,gzip,json,hashlib,shutil,collections,time,zipfile
from prepare_shared_candidate_inputs import key
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
def graph():
 assert sha('wordnet.zip')=='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59';z=zipfile.ZipFile('wordnet.zip');G=collections.defaultdict(set);S={};edges=[]
 for p,n in zip('nvar',('noun','verb','adj','adv')):
  for x in z.read('wordnet/data.'+n).decode().splitlines():
   if not x[:8].isdigit():continue
   v=x.split('|')[0].split();s=v[0]+'-'+p;m=int(v[3],16);S[s]=[v[4+i*2].replace('_',' ').lower() for i in range(m)];k=4+2*m
   for i in range(int(v[k])):
    r,o,a,b=v[k+1+4*i:k+5+4*i]
    if r in ('+',chr(92)) and b!='0000':edges.append((s,int(b[:2],16)-1,o+'-'+a.replace('s','a'),int(b[2:],16)-1))
 for s,i,t,j in edges:
  if s in S and t in S and 0<=i<len(S[s]) and 0<=j<len(S[t]):G[s,i].add((t,j));G[t,j].add((s,i))
 return S,G
def run(src,dst,hist,paths,quotes):
 assert not pathlib.Path(dst).exists() and sha(src)=='4e109166e2f110bc04f4009a5ea5c8296f590f9e9f04592c08254944e4c7c806'
 assert sha(paths)=='73c7b48d023554af08540d7114ea2c49bd503ced1ecd0407d6d5a6a8f6f012b9' and sha(quotes)=='1ecf9226acd52fa5d2d3693ba86f83a855f8f45a1636aeb6626fdd896593f12b'
 S,G=graph();p=json.load(gzip.open(paths))['2'];q=json.load(gzip.open(quotes))['quoted_gloss_confirmed_pointer'];shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(hist,))
 c.executescript("""create table selection_alt_two_hop(target text,source text,start_slot int,middle text,middle_slot int,target_slot int,source_word_key text,primary key(target,source,start_slot,source_word_key)) without rowid;
 create table selection_alt_etym_quote(packet_row int primary key,target text,lang text,source_key text,edition text,source_line int,etym_number int,donor_lang text,donor_key text,child_synset text) without rowid;
 create table selection_alt_second_scope(target text primary key,already_in_first_alt int,method_gate text,two_hop_routes int,exact_pointer_quotes int) without rowid;""")
 for t,w,s,i,steps in p:
  st=[tuple(k) for k in steps];assert len(st)==3 and len(set(st))==3 and st[0]==(s,i) and st[2][0]==t and st[1] in G[st[0]] and st[2] in G[st[1]] and S[s][i]==w.lower()
  c.execute('insert into selection_alt_two_hop values(?,?,?,?,?,?,?)',(t,s,i,*st[1],st[2][1],key('en',w)))
 for ix,(t,l,w,ed,row,n,ol,ow,ch) in enumerate(q):
  assert t in S and ch in S and row>0 and n>=0 and ol in ('la','grc','en','fr','de','it','ru','es') and any(v[0]==t for i in range(len(S[ch])) for v in G.get((ch,i),())) 
  c.execute('insert into selection_alt_etym_quote values(?,?,?,?,?,?,?,?,?,?)',(ix,t,l,key(l,w),ed,row,n,ol,key(ol,ow),ch))
 a=dict(c.execute('select target,count(*) from selection_alt_two_hop group by 1'));b=dict(c.execute('select target,count(*) from selection_alt_etym_quote group by 1'));first=set(x[0] for x in c.execute('select target from selection_alt_scope_queue'));old=set(x[0] for x in c.execute('select target from selection_expensive_work union select target from candidate_selector_blind_reverse'));blocked=set(x[0] for x in c.execute("select target from selection_alt_scope_queue where method_gate='stop_exact_previously_substantiated_type' union select target from candidate_selector_result where result like 'earlier_type_%'"))
 for t in sorted(set(a)|set(b)):c.execute('insert into selection_alt_second_scope values(?,?,?,?,?)',(t,int(t in first),'stop_already_substantiated_type' if t in blocked else 'resolve_base_and_scope_then_primary_before_derivatives',a.get(t,0),b.get(t,0)))
 assert (sum(a.values()),sum(b.values()))==(26794,875) and c.execute('select count(*) from unified_index_family_catalog').fetchone()==(172,)
 for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
 c.commit();c.close();print(len(set(a)|set(b)),len((set(a)|set(b))-first-old),len((set(a)|set(b))&blocked),sha(dst))
if __name__=='__main__':run(*sys.argv[1:])
