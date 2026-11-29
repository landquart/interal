import collections, csv, hashlib, json, os, pathlib, shutil, tempfile, unittest, zipfile
from decimal import Decimal
from build import sha, table, calc, split_top, verify, extract
from validate_schema import validate_all
ROOT=pathlib.Path(os.environ.get('ETALON_WORK',pathlib.Path(__file__).resolve().parents[1]))
DB=pathlib.Path(os.environ.get('ETALON_DB',ROOT/'database'))
DOC=pathlib.Path(os.environ.get('ETALON_DOCX',ROOT/'Interal_etalon_140_updated_ipm.docx'))
LOCK=json.loads(pathlib.Path(__file__).with_name('repository-lock.json').read_text())
def load(name):
    with (DB/(name+'.jsonl')).open(encoding='utf-8') as f:return [json.loads(x) for x in f]
class Tests(unittest.TestCase):
    def test_schema_and_references(self):
        self.assertTrue(verify(DB));self.assertGreater(validate_all(DB),100000)
    def test_exact_embedded_records(self):
        imported={r['raw']['id']:r for r in load('source_rows')}
        for name,n in [('registry_ipm_updated.tsv',8842),('removed_ipm_updated.tsv',4398)]:
            original=table(ROOT/'raw'/name);self.assertEqual(len(original),n)
            for i,r in original:
                x=imported.pop(r['id']);self.assertEqual(x['raw'],r);self.assertEqual(x['locator']['row'],i);self.assertEqual(x['locator']['file'],name)
        self.assertFalse(imported)
    def test_exact_frequency_records(self):
        observed={int(x['locator']['row']):x for x in load('frequency_records') if x['raw'] is not None}
        old=table(ROOT/'raw'/'ipm_per_source_updated.tsv');self.assertEqual(len(observed),len(old));self.assertEqual(len(old),34616)
        for i,r in old:self.assertEqual(observed[i]['raw'],r)
        self.assertTrue(all(x['ipm'] is None for x in load('frequency_records') if x['status']=='unavailable'))
    def test_coverage_all_families_languages(self):
        c=json.loads((DB/'coverage.json').read_text());self.assertEqual(len(c),840);self.assertEqual(len({(r['family_id'],r['language']) for r in c}),840)
        self.assertEqual(sum(r['active_count'] for r in c),8842);self.assertEqual(sum(r['visible_count'] for r in c),4854)
    def test_all_roles_and_no_gold_labels(self):
        m=load('memberships');a=[r for r in m if r['status']=='working_included'];self.assertEqual(len(a),8842);self.assertEqual(len(m)-len(a),4398)
        self.assertEqual(collections.Counter(r['role'] for r in a),{'representative':4362,'member':3875,'base':492,'unassigned':113})
        self.assertTrue(all(r['scientific_label'] is None for r in m));self.assertTrue(all(r['gold_label'] is None for r in load('decisions')))
        self.assertTrue(all(r['model_id'] is None for r in a if r['role'] in ('base','unassigned')))
    def test_models(self):
        reps=load('representatives');m=load('memberships');self.assertEqual(len(reps),4362);d={r['id']:r for r in m};self.assertEqual(len({r['model_id'] for r in reps}),4362)
        for r in reps:self.assertEqual(d[r['membership_id']]['model_id'],r['model_id']);self.assertEqual(d[r['membership_id']]['role'],'representative')
    def test_sha_manifest(self):
        checks=json.loads((DB/'SHA256SUMS.json').read_text())
        self.assertEqual(set(checks),{p.name for p in DB.iterdir()}-{'SHA256SUMS.json'})
        for f,v in checks.items():self.assertEqual(sha((DB/f).read_bytes()),v)
    def test_archive_52_files(self):
        man=json.loads((DB/'source_manifest.json').read_text());self.assertEqual(len(man['embedded_files']),52)
        for x in man['embedded_files']:self.assertEqual(sha((ROOT/'raw'/x['name']).read_bytes()),x['sha256'])
    def test_formula_category_order_and_unknown(self):
        import math
        z=calc([{'category':'subtitles','ipm_min':'0','ipm_max':'0'},{'category':'subtitles','ipm_min':'100','ipm_max':'100'},{'category':'web','ipm_min':'0','ipm_max':None}])
        f=100*math.log10(51)/math.log10(301)
        self.assertAlmostEqual(z['F_min'],f*.5);self.assertAlmostEqual(z['F_max'],f*.5+50)
        self.assertEqual(z['categories']['subtitles']['ipm_min'],50)
    def test_semicolon_inside_sense(self):self.assertEqual(list(split_top('arm (оружие; вооружать) (166); x (3)')),['arm (оружие; вооружать) (166)','x (3)'])
    def test_source_lock_rejects_modified_file(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'wrong.docx';p.write_bytes(b'wrong')
            with self.assertRaises(AssertionError):extract(p,pathlib.Path(t),LOCK)
    def test_frequency_conflict_no_false_precision(self):
        r=[x for x in load('frequency_records') if x.get('identity_conflict')];self.assertEqual(len(r),3)
        a=next(x for x in load('frequency_aggregates') if x['membership_id']=='et11:membership:1792');self.assertAlmostEqual(a['recomputed']['F_min'],a['recomputed']['categories']['normative']['F_min']/3);self.assertEqual(a['recomputed']['categories']['subtitles']['F_min'],0);self.assertEqual(a['recomputed']['categories']['web']['F_min'],0);self.assertLess(a['recomputed']['F_min'],a['recomputed']['F_max'])
if __name__=='__main__':unittest.main(verbosity=2)
