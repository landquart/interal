import json,sqlite3,sys,unittest
from pathlib import Path
from apply import *
import importlib.util
def old_tool():
 p=Path(__file__).resolve().parents[1]/'v125-batch-owner-split'/'apply.py';s=importlib.util.spec_from_file_location('v125',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'inputs'/'pos'))
from recorded_pool import classify
O='stage643:model:test:en:prefix:old'
N='stage643:model:test:en:latin:child'
class Split(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:')
  self.c.execute('pragma foreign_keys=on')
  self.c.executescript('''create table model(id text primary key,family text,language text,payload text);
  create table membership(id text primary key,sense_id text,lexeme_id text,family text,language text,payload text);
  create table ipm_lexeme(id text primary key,word text,F_lower real,F_upper real,language text,payload text);
  create table binding(membership_id text primary key references membership(id),model_id text references model(id),F_lower real,F_upper real,typed_frequency int);
  create table suspended_experimental_binding(scope text,model_id text);
  create table stage643_model_rank(model text primary key,payload text);
  create table stage643_working_rank(model text primary key,payload text);
  create table stage643_current_recorded_pool(rank_table text,model text,payload text,primary key(rank_table,model));''')
  c=self.c;c.execute('insert into model values (?,?,?,?)',(O,'f','en','{}'))
  r=dict(model=O,family='f',language='en',documented_candidates=[],documented_representative='x',possible_documented_representatives=['x'],open_external_competitors=[['v\tnoun',40],['v\tadj',40]],open_internal_competitors=[],open_prior_competitors=[['old','z',40]],new_or_changed_model_competitor_coverage_requires_recheck=False,global_certified=False,**{KEY:'x'})
  self.jobs=[]
  for i,(l,f) in enumerate([('x',[50,55]),('y',[34,34]),('x',[50,55])]):
   s,si=f'm{i}',f's{i}'
   p=canon(dict(documented_model=O,untouched='witness'))
   c.execute('insert into membership values (?,?,?,?,?,?)',(s,si,l,'f','en',p))
   c.execute('insert or ignore into ipm_lexeme values (?,?,?,?,?,?)',(l,l,*f,'en','unchanged'))
   c.execute('insert into binding values (?,?,?,?,?)',(s,O,*f,1))
   self.jobs.append(dict(scope=s,sense=si,lexeme=l,word=l,language='en',old_model=O,new_model=N,expected_F=f,branch='suffix',proof_sha256='1'*64,expected_membership_sha256=sha(p)))
  for v in candidates(load_roster(c,O,'f','en').values()):
   r['documented_candidates'].append(dict(v))
  q=classify(r,{('en','v'):{'F_upper':40}}, {})
  q['recorded_competitors'][0][-1]=30 # A per-POS exact cap must survive, even when spellings coincide.
  for t in RANK:
   c.execute(f'insert into {t} values (?,?)',(O,canon(r)))
   c.execute('insert into stage643_current_recorded_pool values (?,?,?)',(t,O,canon(q)))
  self.original_q=q;self.c.commit()
 def apply(self,n=1):
  return execute(self.c,dict(schema=SCHEMA,lanes={'cond':self.jobs[:n],'less':[]}), 'cond','0'*64,classify)
 def pool(self,m):return json.loads(one(self.c,'select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,RANK[0]))[0])
 def test_survivor(self):
  got=self.apply();self.assertEqual(got['model_changes'],dict(added=1,archived=0,survived=1))
  self.assertEqual(self.pool(O)['recorded_competitors'],self.original_q['recorded_competitors'])
  self.assertEqual(self.pool(N)['recorded_competitors'],[])
  self.assertIsNone(self.pool(O)['strict_recorded_representative']);self.assertIsNone(self.pool(N)['strict_recorded_representative'])
  a=json.loads(one(self.c,f'select payload from {V2_LEDGER}')[0]);self.assertEqual(a['exact_scope_routing'],{'m0':N,'m1':O,'m2':O})
  self.assertEqual(self.pool(O)['documented_representative'],'x') # another sense of x stays.
  self.assertEqual(self.c.execute('select distinct payload from ipm_lexeme').fetchall(),[('unchanged',)])
 def test_vacated_and_equal(self):
  d=self.apply(3);self.assertEqual(d['model_changes']['archived'],1)
  self.assertEqual(self.pool(N)['recorded_competitors'],[])
  j=json.loads(one(self.c,f'select payload from {V2_LEDGER}')[0])
  self.assertEqual(json.loads(j['original_rank'][RANK[0]][1])['recorded_competitors'],self.original_q['recorded_competitors'])
  self.assertEqual(self.c.execute('select id from model').fetchall(),[(N,)])
 def test_bad_packet_is_atomic(self):
  self.jobs[1]['expected_F']=[33,34]
  before=list(self.c.iterdump())
  with self.assertRaises(ValueError):self.apply(2)
  self.assertEqual(list(self.c.iterdump()),before)
 def test_collision_atomic(self):
  self.c.execute('insert into model values (?,?,?,?)',(N,'f','en','{}'));self.c.commit()
  before=list(self.c.iterdump())
  with self.assertRaises(ValueError):self.apply()
  self.assertEqual(list(self.c.iterdump()),before)
 def test_sql_failure_rolls_back_after_writes(self):
  self.c.execute("create trigger avoid_move before update on binding begin select raise(abort,'invalid move'); end");self.c.commit()
  before=list(self.c.iterdump())
  with self.assertRaises(sqlite3.IntegrityError):self.apply()
  self.assertEqual(list(self.c.iterdump()),before)
 def test_suspended_rows_stay_on_survivor(self):
  self.c.execute("insert into suspended_experimental_binding values ('protected',?)",(O,));self.c.commit()
  self.apply()
  self.assertEqual(self.c.execute('select * from suspended_experimental_binding').fetchall(),[('protected',O)])
  jj=json.loads(one(self.c,f'select payload from {V2_LEDGER}')[0]);self.assertEqual(jj['suspended_scope_locks_kept_on_legacy'],['protected'])
 def test_cannot_vacate_parent_with_suspended_scope(self):
  self.c.execute("insert into suspended_experimental_binding values ('protected',?)",(O,));self.c.commit()
  before=list(self.c.iterdump())
  with self.assertRaisesRegex(ValueError,'vacated model retains protected'):self.apply(3)
  self.assertEqual(list(self.c.iterdump()),before)
 def test_cannot_move_same_suspended_exact_scope(self):
  self.c.execute("insert into suspended_experimental_binding values ('m0',?)",(O,));self.c.commit()
  before=list(self.c.iterdump())
  with self.assertRaisesRegex(ValueError,'suspended exact scope cannot transfer'):self.apply(1)
  self.assertEqual(list(self.c.iterdump()),before)
 def test_new_revisions_keep_previous_scope_and_old_ledger_immutable(self):
  v125=old_tool()
  v125.execute(self.c,dict(schema=SCHEMA,lanes={'cond':self.jobs[:1],'less':[]}), 'cond','a'*64,classify)
  original=list(self.c.execute(f'select * from {LEDGER}')); first_routes=list(self.c.execute(f'select * from {ROUTES}'))
  for i,name in ((1,'newer'),(2,'last')):
   x=dict(self.jobs[i],new_model=N+name)
   got=execute(self.c,dict(schema=SCHEMA,lanes={'cond':[x],'less':[]}), 'cond',str(i)*64,classify,125+i)
   self.assertEqual(got['historical_exact_routes'],i+1)
   self.assertEqual(got['historical_model_events'],i+1)
  self.assertEqual(list(self.c.execute(f'select * from {LEDGER}')),original)
  self.assertEqual(list(self.c.execute(f'select * from {ROUTES}')),first_routes)
  self.assertEqual(self.pool(N)['documented_representative'],'x')
  self.assertEqual(self.c.execute('select count(*) from model where id=?',(O,)).fetchone()[0],0)
 def test_v2_scope_replay_and_existing_child_fail_closed(self):
  self.apply()
  for x in [self.jobs[0],self.jobs[1]]:
   before=list(self.c.iterdump())
   with self.assertRaises((ValueError,sqlite3.IntegrityError)):
    execute(self.c,dict(schema=SCHEMA,lanes={'cond':[x],'less':[]}), 'cond','2'*64,classify,127)
   self.assertEqual(list(self.c.iterdump()),before)
 def test_audit_catches_stale_predecessor_remerge(self):
  self.apply();self.c.execute('update binding set model_id=? where membership_id=?',(O,'m0'))
  with self.assertRaisesRegex(ValueError,'owner route was remerged'):audit_history(self.c)
if __name__=='__main__':unittest.main()
