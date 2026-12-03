import unittest,json
from collections import Counter
from pathlib import Path
from audit_finite_leaders import leaders
class BaselineScreenTest(unittest.TestCase):
    def test_receipt_against_locked_rank(self):
        w=Path(__file__).parent
        r=json.loads((w/'baseline-proposal-frequency-screen-receipt.json').read_text())
        self.assertEqual(len(r['models']),12)
        self.assertEqual([(x['model'],x['leader'],x['verified_floor']) for x in r['models']],[(m,w0,f) for _,_,m,w0,f in leaders(w)])
        n=Counter()
        for x in r['models']:
            self.assertEqual(sum(x['counts'].values()),x['proposal_rows'])
            self.assertIsNone(x['final_representative'])
            n.update(x['counts'])
        self.assertEqual(dict(n),r['counts'])
        self.assertEqual(sum(n.values()),15587)
        self.assertEqual(n['strict_spelling_ceiling_below_floor'],5574)
        self.assertEqual(r['final_representatives'],0)
        self.assertFalse(r['production_changed'])
