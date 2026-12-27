"""Re-validate exact PWN lexical pointers independently; route them as evidence leads, never as new families. Do not copy raw dictionary packets to Git."""
import json,gzip,sqlite3,sys,pathlib,shutil,hashlib,time,zipfile,collections
from prepare_shared_candidate_inputs import key
sha=lambda f:hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
SRC='a12d939d1d942e8d5924fc46fea7ea68f62f4aef80c9d5a54857cebc398a0d35'
def parse():
 assert sha('wordnet.zip')=='cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59'
 z=zipfile.ZipFile('wordnet.zip');S={};P=collections.defaultdict(list)
 for n in ('noun','verb','adj','adv'):
  for line in z.read('wordnet/data.'+n).decode().splitlines():
   if not line or not line[0].isdigit():continue
   v=line.split('|')[0].split();p=lambda x:x.replace('s','a');sid=v[0]+'-'+p(v[2]);m=int(v[3],16);S[sid]=[v[4+i*2].replace('_',' ').lower() for i in range(m)];k=4+2*m
   for i in range(int(v[k])):
    rel,o,pos,pair=v[k+1+4*i:k+5+4*i]
    if rel in ('+',chr(92)) and pair!='0000' and pos in ('n','v'):P[sid].append((o+'-'+pos,pair,rel))
 return S,P
def run(src,dst,first,second,ref):
 start=time.monotonic();assert sha(src)==SRC and not pathlib.Path(dst).exists();assert sha(first)=='826f0115ea6c162b532ab870d3e8a8b1b65ba3a7dce3d022aa43a1c6a2e78800' and sha(second)=='22d93cddf123e64857922b10818197203d804145013f10a26817d426e261641f'
 S,P=parse();a=json.load(gzip.open(first))['lexical_derivation'];b=json.load(gzip.open(second))['pointer_and_national_morph'];shutil.copyfile(src,dst);c=sqlite3.connect(dst);c.execute('pragma foreign_keys=on');c.execute('attach ? as exemplar',(ref,))
 c.executescript("""create table selection_alt_exact_lexical(target text,source text,pointer text,child_word_key text,base_word_key text,primary key(target,source,pointer)) without rowid;
 create table selection_alt_national_lookup(target text,source text,lang text,source_row int,child_key text,base_key text,source_stem_key text,requires_independent_national_meaning int check(requires_independent_national_meaning=1),primary key(target,source,lang,source_row)) without rowid;
 create table selection_alt_scope_queue(target text primary key,earlier_scope text,method_gate text,english_edges int,national_routes int) without rowid;""")
 for t,w,s,p in a:
  i,j=int(p[:2],16)-1,int(p[2:],16)-1;assert (t,p,'+') in P[s] and 0<=i<len(S[s]) and 0<=j<len(S[t]) and S[s][i]==w.lower(),(t,w,s,p,S[s][i])
  c.execute('insert into selection_alt_exact_lexical values(?,?,?,?,?)',(t,s,p,key('en',w.removesuffix('(a)').removesuffix('(p)').removesuffix('(ip)')),key('en',S[t][j])))
 for t,l,ch,base,pp,cp,row,s,stem in b:
  assert (s in S and t in S and pp==t[-1] and any(x==t for x,_,rel in P[s])),(t,s,l)
  c.execute('insert or ignore into selection_alt_national_lookup values(?,?,?,?,?,?,?,1)',(t,s,l,row,key(l,ch),key(l,base),key(l,stem)))
 old={r[0] for r in c.execute('select distinct target from selection_expensive_work union select distinct target from candidate_selector_blind_reverse')}
 prev={r[0] for r in c.execute("select distinct target from selection_expensive_work where work like 'exclude_exact_higher_type%' union select distinct target from r59_extended_queue where action='exact_whole_word_type3_stop' union select distinct target from candidate_selector_result where result in ('earlier_type_1','earlier_type_3')")}
 e=dict(c.execute('select target,count(*) from selection_alt_exact_lexical group by 1'));n=dict(c.execute('select target,count(*) from selection_alt_national_lookup group by 1'))
 for t in sorted(set(e)|set(n)):c.execute('insert into selection_alt_scope_queue values(?,?,?,?,?)',(t,'previously_named_or_reverse' if t in old else 'outside_prior_union','stop_exact_previously_substantiated_type' if t in prev else 'resolve_base_and_whole_word_then_primary_before_derivatives',e.get(t,0),n.get(t,0)))
 assert len(a)==60383 and len(b)==38386 and c.execute('select count(*) from unified_index_family_catalog').fetchone()==(171,)
 for tab in ('family','model','entry','history'):assert not c.execute('select * from exemplar.'+tab+' except select * from main.'+tab).fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchone()==('ok',)
 summ=dict(targets=len(set(e)|set(n)),new_targets=len((set(e)|set(n))-old),skip_exact_type=len((set(e)|set(n))&prev),national=sum(n.values()),english=sum(e.values()));c.commit();c.close();print(summ,sha(dst),'seconds',round(time.monotonic()-start,2))
if __name__=='__main__':run(*sys.argv[1:])
