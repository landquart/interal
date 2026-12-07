import gzip,json,tempfile,unittest
from pathlib import Path
from apply_exact_witness_search_priority import run,canon,sha
class PriorityChecks(unittest.TestCase):
 def stage(self,root,equality=False):
  o=root/'export';p=root/'proof';a=root/'result';p.mkdir();o.mkdir()
  def write(path,rows):
   path.write_bytes(gzip.compress(''.join(canon(x)+'\n'for x in rows).encode(),mtime=0))
   return sha(path.read_bytes())
  m='stage643:model:st:en:latin-pivot:status';f='st';r='example\tnoun'
  links=[]
  safe=[];hashes={}
  for l in ('less','cond'):
   d=o/l;d.mkdir()
   rows=[]
   for j in (0,1):
    row=dict(lane=l,model=m,language='en',kind='external',ref=r,rank_ordinal=j,pool_sha256=f'pool:{l}',
             confirmed_F_floor=None,comparator_can_affect_representative=True,current_F_upper=2+j)
    rows.append(row)
    if j==0:safe.append(dict(lane=l,model=m,language='en',kind='external',reference=r,rank_ordinal=j,exact_pool_sha256=f'pool:{l}',
      exact_export_row_sha256=sha(canon(row).encode()),no_sole_representative_certified=True,no_membership_omitted=True,comparison_record_kept=True,
      documented_witness='lexeme:known',comparison_F_upper=2,witness_F_lower=2 if equality else 3))
   name=f'{l}-exact-recorded-competition.jsonl.gz'
   hashes[l]={name:write(d/name,rows)}
   links.append(dict(lane=l,model=m,family=f,kind='external',reference=r,ceiling=3,representative_floor=None,status='needs_exact_documentary_work'))
  work='prioritized-national-worklist.jsonl.gz';wk=write(o/work,[dict(language='en',word='example',lookup_pos='noun',needs_first_locus=True,links=links)])
  for v in hashes.values():v[work]=wk
  ph=write(p/'witness-prioritized-rank-only-comparisons.jsonl.gz',safe)
  rp=p/'witness-prioritized-rank-only-receipt.json';rp.write_text(canon(dict(output_sha256=ph,inputs=hashes)))
  return o,rp,a
 def test_never_defer_ambiguous_envelope_if_one_slot_is_open(self):
  with tempfile.TemporaryDirectory() as d:
   o,p,a=self.stage(Path(d));run(o,p,a)
   x,=map(json.loads,gzip.open(a/'search-priority-with-full-inventory.jsonl.gz','rb'))
   self.assertTrue(x['full_morphology_work_is_preserved'])
   self.assertFalse(x['can_defer_representative_search'])
   self.assertGreater(x['guarded_rank_work_priority'],0)
   rows=list(map(json.loads,gzip.open(a/'rank-only-work-queue.jsonl.gz','rb')))
   self.assertEqual(len(rows),4)
   self.assertEqual(sum(r['gate']=='defer_for_representative_only' for r in rows),2)
 def test_equal_frequency_bound_is_not_strict(self):
  with tempfile.TemporaryDirectory() as d:
   o,p,a=self.stage(Path(d),equality=True)
   with self.assertRaises(AssertionError):run(o,p,a)
   self.assertFalse(a.exists())
if __name__=='__main__':unittest.main()
