"""Small independent negative and reproducibility tests for rollback package application."""
import sqlite3,tempfile,unittest
from contextlib import closing
from pathlib import Path
from replay_national_sqlite_page_delta import write,restore,sha
class Cases(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.base=Path(self.temp.name)
  self.a=self.base/'pre.sqlite'; self.b=self.base/'post.sqlite'
  for fn,n in ((self.a,100),(self.b,92)):
   with closing(sqlite3.connect(fn)) as db:
    db.execute('create table t(a integer primary key, b text)')
    db.executemany('insert into t values(?,?)',[(i,str(i)*130) for i in range(n)])
    db.commit()
 def tearDown(self):self.temp.cleanup()
 def test_positive_replay_and_identical_compression(self):
  u=self.base/'1.gz';v=self.base/'2.gz';o=self.base/'out.sqlite'
  write(self.a,self.b,u);write(self.a,self.b,v)
  self.assertEqual(u.read_bytes(),v.read_bytes())
  r=restore(self.a,u,o,sha(u));self.assertTrue(r['exact_restore_verified']);self.assertEqual(o.read_bytes(),self.b.read_bytes())
 def test_bad_preimage_does_not_create_output(self):
  u=self.base/'1.gz';o=self.base/'out.sqlite'
  write(self.a,self.b,u)
  with self.assertRaises(ValueError):restore(self.b,u,o,sha(u))
  self.assertFalse(o.exists())
 def test_bad_payload_and_no_overwrite(self):
  u=self.base/'1.gz';o=self.base/'out.sqlite'
  write(self.a,self.b,u);s=sha(u);v=u.read_bytes()
  u.write_bytes(v[:30]+bytes([v[30]^1])+v[31:])
  with self.assertRaises(ValueError):restore(self.a,u,o,s)
  self.assertFalse(o.exists())
  u.write_bytes(v);o.write_bytes(b'owner guard')
  with self.assertRaises(ValueError):restore(self.a,u,o,s)
  self.assertEqual(o.read_bytes(),b'owner guard')
if __name__=='__main__':unittest.main()
