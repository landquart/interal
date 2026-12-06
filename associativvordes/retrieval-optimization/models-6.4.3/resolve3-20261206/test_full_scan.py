import json, tempfile, sqlite3, unittest, zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import full_scan as f

class FullScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
        self.root=self.p/'sources';(self.root/'en').mkdir(parents=True)
        self.roster={}
        for name,rows,coverage,cutoff,category in [('full.json',{'1':{'alpha':100},'2':{'beta':10},'3':{'Gamma':5},'4':{'gamma':2}},'full',None,'subtitles'),('cut.json',{'1':{'alpha':80},'2':{'beta':20}},'truncated',2,'normative')]:
            sid='en/'+name;p=self.root/sid;p.write_text(f.canon(rows));self.roster[sid]={'language':'en','category':category,'coverage':coverage,'cutoffIpm':cutoff,'sha256':f.sha(p),'bytes':p.stat().st_size,'records':len(rows)}
        self.db=self.p/'index.sqlite';c=sqlite3.connect(self.db)
        c.executescript('''create table ipm_source(id text primary key,payload text);create table ipm_lexeme(id text primary key,language text,word text,F_lower real,F_upper real,payload text);create table ipm_lexeme_source(lexeme_id text,source_id text,ipm_lower real,ipm_upper real,state text,lexical_point_ipm real,evidence text,primary key(lexeme_id,source_id));create table membership(id text primary key,lexeme_id text,sense_id text,family text,language text);create table model(id text primary key,family text,language text);create table binding(membership_id text primary key,model_id text,F_lower real,F_upper real,typed_frequency int);create table owner_model_resolution(id text primary key);create table residual(id text primary key);create table stage643_working_formation(scope text primary key,payload text);''')
        for s,v in self.roster.items():c.execute('insert into ipm_source values(?,?)',(s,f.canon({'lock':v})))
        c.execute("insert into model values('m','f','en')");c.execute("insert into stage643_working_formation values('s','unchanged')")
        for i,w in [('a','alpha'),('b','beta'),('g','gamma'),('z','absent'),('q','conflict')]:
            ipm={s:([n,n] if i=='a' else [0,None]) for s,n in [('en/full.json',100),('en/cut.json',80)]}
            v={'IPM':ipm,'F':[0,100],'legacy_F_constraints':[],'conflicts':['prior'] if i=='q' else [],'typed_frequency':i=='a'}
            c.execute('insert into ipm_lexeme values(?,?,?,?,?,?)',(i,'en',w,0,100,f.canon(v)))
            for s,z in ipm.items():c.execute('insert into ipm_lexeme_source values(?,?,?,?,?,?,?)',(i,s,*z,'verified_point' if i=='a' else 'unknown_upper',z[0] if i=='a' else None,f.canon({'proofs':[]})))
            c.execute('insert into membership values(?,?,?,?,?)',('s'+i,i,'r'+i,'f','en'))
            if i in ('a','b','z'):c.execute('insert into binding values(?,?,?,?,?)',('s'+i,'m',0,100,int(i=='a')))
        c.commit();c.close()
    def tearDown(self):self.tmp.cleanup()
    def test_acquire_and_reject_corrupt(self):
        cache=self.p/'cache';r=f.acquire_sources(self.db,self.root,cache,fetch=False);self.assertEqual(r,self.roster)
        (cache/'en/full.json').write_text('corrupt');(self.root/'en/full.json').write_text('corrupt')
        with self.assertRaises(FileNotFoundError):f.acquire_sources(self.db,self.root,cache,fetch=False)
    def test_raw_pass_audit_and_replay(self):
        before=f.sha(self.db);d=self.p/'out';r=f.scan_and_assign(self.db,self.root,d,self.roster)
        self.assertEqual(r['counts']['raw_rows_scanned'],6);self.assertEqual(r['counts']['source_observations'],10);self.assertEqual(r['counts']['recalculated_lexemes'],4);self.assertEqual(len(r['conflicts']),1)
        a=f.audit(self.db,d/'index.sqlite',self.roster);self.assertEqual(a['unobserved_pairs'],0)
        with closing(sqlite3.connect(d/'index.sqlite')) as c:
            vals=dict((i,(lo,hi)) for i,lo,hi in c.execute("select lexeme_id,ipm_lower,ipm_upper from ipm_lexeme_source where source_id='en/full.json'"));self.assertEqual(vals,{'a':(100,100),'b':(0,10),'g':(0,None),'z':(0,0),'q':(0,None)})
            self.assertEqual(c.execute("select ipm_upper from ipm_lexeme_source where lexeme_id='z' and source_id='en/cut.json'").fetchone()[0],2)
            obs=json.loads(c.execute("select payload from stage643_ipm_rescan where lexeme_id='g' and source_id='en/full.json'").fetchone()[0]);self.assertEqual(obs['observed_exact_spelling_IPM'],2);self.assertEqual(len(obs['variant_rows']),1)
            freq={i:[lo,hi] for i,lo,hi in c.execute('select id,F_lower,F_upper from ipm_lexeme')}
        p=self.p/'prior.gz';f.gzwrite(p,[{'model':'m','candidates':{'a':[0,100],'b':[0,100],'z':[0,100]}}]);rank=list(f.rerank(p,freq,{'q'}))[0];self.assertEqual(rank['representative_in_bound_pool'],'a');self.assertFalse(rank['global_certified'])
        d2=self.p/'out2';self.assertEqual(f.scan_and_assign(self.db,self.root,d2,self.roster),r);self.assertEqual(f.sha(d/'index.sqlite'),f.sha(d2/'index.sqlite'));self.assertEqual(f.sha(self.db),before)
    def test_rank_ties_and_blocked(self):
        p=self.p/'prior.gz';f.gzwrite(p,[{'model':'m','documented_candidates':[{'lexeme':'a'},{'lexeme':'b'}]}]);self.assertIsNone(list(f.rerank(p,{'a':[20,20],'b':[20,20]},set()))[0]['representative_in_bound_pool']);self.assertIsNone(list(f.rerank(p,{'a':[20,20],'b':[0,10]},{'b'}))[0]['representative_in_bound_pool'])
    def test_unpack_lock(self):
        a=self.p/'a.zip';r=self.p/'r.gz';f.gzwrite(r,[{'model':'m','candidates':{}}]);out=self.p/'unpacked';out.mkdir()
        with zipfile.ZipFile(a,'w') as z:z.write(self.db,'nested/index.sqlite');z.write(r,'nested/r.gz')
        with patch.object(f,'BASE',f.sha(self.db)),patch.object(f,'RANKS',{'r.gz':f.sha(r)}):self.assertEqual(f.sha(f.unpack(a,out)['index.sqlite']),f.sha(self.db))
    def test_end_to_end_archive(self):
        a=self.p/'input.zip'; names=['F-only-representatives.jsonl.gz','working-F-only-representatives.jsonl.gz']; ranks={}
        for name in names:
            p=self.p/name;f.gzwrite(p,[{'model':'m','family':'f','language':'en','candidates':{'a':[0,100],'b':[0,100],'z':[0,100]}}]);ranks[name]=f.sha(p)
        with zipfile.ZipFile(a,'w') as z:
            z.write(self.db,'data/index.sqlite')
            for name in names:z.write(self.p/name,name)
        with patch.object(f,'BASE',f.sha(self.db)),patch.object(f,'RANKS',ranks),patch.object(f,'SOURCE_COUNT',2),patch.object(f,'SOURCE_ROWS',6):
            r=f.run(a,self.p/'complete',self.p/'cache',self.root,fetch=False)
        self.assertTrue(r['full_raw_bytes_rescanned']);self.assertEqual(r['audit']['fresh_observation_rows'],10);self.assertEqual(r['audit']['unobserved_pairs'],0);self.assertEqual(r['rank_counts'][names[0]]['unique'],1);self.assertEqual(len(list(f.gzread(self.p/'complete/all-lexeme-source-IPM.jsonl.gz'))),10)
        self.assertFalse(r['stage_completed']);self.assertEqual(r['global_certified'],0)
    def test_existing_canonical_alias(self):
        with closing(sqlite3.connect(self.db)) as c:
            c.execute("insert into model values('alias','f','en')")
            c.execute("update binding set model_id='alias' where membership_id='sb'")
            c.commit()
        a=self.p/'alias.zip'; names=list(f.RANKS);ranks={}
        with zipfile.ZipFile(a,'w') as z:
            z.write(self.db,'data/index.sqlite')
            for name in names:
                p=self.p/name;f.gzwrite(p,[{'model':'m','family':'f','language':'en','candidates':{'a':[0,100],'b':[0,100],'z':[0,100]}}]);ranks[name]=f.sha(p);z.write(p,name)
        with patch.object(f,'BASE',f.sha(self.db)),patch.object(f,'RANKS',ranks),patch.object(f,'SOURCE_COUNT',2),patch.object(f,'SOURCE_ROWS',6),patch.object(f,'MODEL_ALIASES',{'alias':'m'}):
            r=f.run(a,self.p/'complete',self.p/'cache',self.root,fetch=False)
        self.assertEqual(r['audit']['canonical_model_aliases'],{'alias':'m'})
        self.assertEqual(r['audit']['bound_candidate_pairs_covered'],3)
        with closing(sqlite3.connect(self.p/'complete/index.sqlite')) as c:
            self.assertEqual(c.execute("select model_id from binding where membership_id='sb'").fetchone()[0],'alias')
    def test_spelling_only_observations(self):
        with closing(sqlite3.connect(self.db)) as c:
            c.execute('create table ipm_spelling(language text,word text,source_id text,payload text)')
            s='en/full.json';obs=f.scan_source(self.roster[s],self.root/s,{'not_a_lexeme'})['not_a_lexeme'];obs.pop('source_sha256')
            c.execute('insert into ipm_spelling values(?,?,?,?)',('en','not_a_lexeme',s,f.canon(obs)));c.commit()
        r=f.scan_and_assign(self.db,self.root,self.p/'out',self.roster)
        self.assertEqual(r['counts']['fresh_spelling_observations'],1)
        self.assertEqual(r['counts'].get('raw_spelling_disagreements',0),0)
        with closing(sqlite3.connect(self.p/'out/index.sqlite')) as c:
            self.assertEqual(c.execute('select count(*) from stage643_spelling_rescan').fetchone()[0],1)
    def test_weights(self):
        cfg={'a':{'category':'subtitles'},'b':{'category':'subtitles'},'c':{'category':'normative'}};v,_=f.recalc(cfg,{'a':[10,10],'b':[30,30],'c':[100,100]});self.assertAlmostEqual(v[0],(f.score(20)+f.score(100))/2)
    def test_duplicate_keys(self):
        p=self.root/'en/full.json';p.write_text('{"1":{"alpha":1},"1":{"alpha":2}}');s=dict(self.roster['en/full.json'],sha256=f.sha(p),bytes=p.stat().st_size)
        with self.assertRaisesRegex(ValueError,'duplicate JSON key'):f.scan_source(s,p,{'alpha'})

if __name__=='__main__':unittest.main()
