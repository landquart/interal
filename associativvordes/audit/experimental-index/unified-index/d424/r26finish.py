from r26ru import *
import shutil,itertools
Pout=Path('/tmp/d424-verified-r26.sqlite');assert not Pout.exists();shutil.copyfile('/tmp/d424-final-r25.sqlite',Pout);q=sqlite3.connect(Pout)
q.executescript('create table scoped_chain_r26(id text primary key, generation integer,language text,target_family text,child text,child_pos text,child_scope_ref text,anchor_reading_id text,anchor_word text,anchor_pos text,anchor_scope text,oldest_D423_parent text,retained_native_form text,ordered_lemmas_json text,source_relation text,scope_note text);create table scoped_chain_locator_r26(id text references scoped_chain_r26(id),shard text,child_ordinal integer,parent_ordinal integer,primary key(id,shard,child_ordinal,parent_ordinal));create table scoped_chain_pass_r26(generation integer primary key,seeds integer,raw_formal_witnesses integer,glemm_candidates integer,wn_candidates integer,ruwn_candidates integer,accepted_readings integer);')
root=S;seen=set(seen0);gen=0;allnew=[]
while root:
 gen+=1;g,ct=advance(root,seen);ww=fixed(root,seen);rr=ru_edges(root,seen);bykey={x['key']:x for x in root};chosen=[];claimed=set()
 for x in ww+rr+g:
  child,parent,l=x['child'],x['parent'],x['l'];km=(l,x['fam'],child)
  if km in claimed:continue
  # Explicit row adjudication; generic parent mentions never automatically propagate.
  eng={'misinterpretation':'wrong explanation rather than a new target','nonexistent':'negation of actual existence','reinterpretation':'an explanation from a new viewpoint','overreaction':'an excessive response','counterrevolutionary':'adjective of the political reversal, not an unrelated homograph','valuation':'appraising worth, not a truth assignment','overvaluation':'assigning a value too high relative to the object’s worth','undervaluation':'assigning a value too low relative to the object’s worth'}
  rus={'регулировочный':'предназначенный для наладки, а не любое значение регулирования','посигналить':'некоторое время подавать сигналы','просигналить':'передать сигнал действием','альтруистичность':'свойство человека в смысле бескорыстной заботы'}
  if 'wn' in x and child == 'nonexistent':note=eng[child];ref=x['wn'];ps=x['parent_wn'];rel='PWN30:'+x['ptr']
  elif 'ruwn' in x and child in rus:note=rus[child];ref=x['ruwn'];ps=x['parent_ruwn'];rel='RuWordNet2021 scoped relation; direction from local morphology'
  elif l=='fr' and child=='réactivation' and parent=='réactiver' and x['rid']=='GLeMM2:fr:68860':
   # Specific present-day lexical evidence, alongside the action definition.
   hd=json.load(open('/tmp/r26-heads-fr.json'));h=next(z for z in hd if z[0]==child and z[2]=='en-réactivation-fr-noun-XZ3CH0eD');ref=x['rid']+';'+h[2];ps=bykey[x['seed']]['key'];note='remise en activité de ce qui était auparavant inactif';rel='GLeMM directed definition + Kaikki reading'
  else:continue
  claimed.add(km);old=bykey[x['seed']];assert old['visited']+ [child]==x['visited'] and len(set(x['visited']))==len(x['visited']);assert norm(x['ret']) in norm(child) and norm(x['ret']) in norm(parent);assert not d.execute('select 1 from record_path where language=? and word=? and family=?',(l,child,x['fam'])).fetchone()
  # The exact same v5 ordinal is shared across adjacent hops.
  assert all((sh,p) in old['ad'] or [sh,p] in old['ad'] for sh,c,p in x['ad'])
  key=f"r26:{l}:{x['fam']}:{x['rid']}";q.execute('insert into scoped_chain_r26 values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,gen,l,x['fam'],child,x['pos'],ref,x['seed'],parent,old['pos'],ps,x['base'],x['ret'],json.dumps(x['visited'],ensure_ascii=False),rel,note));q.executemany('insert into scoped_chain_locator_r26 values(?,?,?,?)',[(key,*v) for v in x['ad']])
  ns=dict(key=key,l=l,w=child,pos=x['pos'],fam=x['fam'],ret=x['ret'],base=x['base'],scope=note,ad=[a[:2] for a in x['ad']],visited=x['visited'])
  for ky in ['wn','ruwn']:
   if ky in x:ns[ky]=x[ky]
  chosen.append(ns)
 q.execute('insert into scoped_chain_pass_r26 values(?,?,?,?,?,?,?)',(gen,len(root),ct['formal_witnesses'],len(g),len(ww),len(rr),len(chosen)));print(gen,len(root),dict(ct),len(g),len(ww),len(rr),len(chosen),[s['w'] for s in chosen],flush=True)
 allnew.extend(chosen);seen.update(claimed);root=chosen
q.execute("create table etymology_direction_guard_r26(lang text, intermediate text, candidate text, limitation text, evidence text, primary key(lang,intermediate,candidate))")
q.executemany('insert into etymology_direction_guard_r26 values(?,?,?,?,?)',[
 ('en','valuate','valuation','Not an established English verb-to-noun origin: the noun is a Middle French loan. Random House reports a later back formation for the verb; Kaikki instead analyzes the verb via value + -ate. Neither licenses this proposed noun-from-verb route.','Kaikki en lines 48117,147874; https://www.dictionary.com/browse/valuate'),
 ('en','overreact','overreaction','Source disagreement over immediate parent: Collins gives overreact, frozen native entry gives over- + reaction. No unique ancestral route inferred.','Kaikki en 105829; https://www.collinsdictionary.com/dictionary/english/overreaction'),
 ('en','counterrevolution','counterrevolutionary','counterrevolution + -ary vs counter- + revolutionary; withhold this particular path, not the root membership.','Kaikki en 179479; https://www.dictionary.com/browse/counterrevolutionary'),
 ('en','reinterpret','reinterpretation','Frozen derivation identifies re- + interpretation, not the verb reinterpret as its immediate input.','Kaikki en 222987'),
 ('en','interpretation','misinterpretation','Prefixation and suffixation of misinterpret both explicitly proposed; exact immediate parent not unique.','Kaikki en 140227')
])
assert q.execute('select count(*) from scoped_chain_pass_r26 where accepted_readings=0').fetchone()==(1,)
q.commit();assert q.execute('pragma integrity_check').fetchone()==('ok',) and not q.execute('pragma foreign_key_check').fetchall()
cnt=0;tables=0
for n, in o.execute("select name from sqlite_master where type='table'"):
 tables+=1
 for a,b in itertools.zip_longest(o.execute(f'select * from "{n}"'),q.execute(f'select * from "{n}"')):assert a==b;cnt+=1
print('preserved',tables,cnt,'new',len(allnew))
print('historical matches',[(s['l'],s['w']) for s in allnew if d.execute('select 1 from stage02_route where label_language=? and spelling=?',(s['l'],s['w'])).fetchone()])
q.close();outfile=Path('/tmp/d424-verified-r26.zip')
with zipfile.ZipFile(outfile,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(Pout,'d424-index.sqlite')
print(hashlib.sha256(outfile.read_bytes()).hexdigest(),outfile.stat().st_size)
