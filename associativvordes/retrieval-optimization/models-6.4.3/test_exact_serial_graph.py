import unittest
from build_graph import native_suffix
from bind_direct_archive_formations import derive
from propagate_confirmed_suffix_models import exact_suffix,ES_PIN

class SerialGraphTest(unittest.TestCase):
    def article(self,text='De ejemplo y el sufijo -ista.',templates=(),links=(('ejemplo','ejemplo#Español'),)):
        return dict(language='es',word='ejemplista',text=[text],templates=list(templates),links=list(links))
    def test_explicit_local(self):
        self.assertEqual(native_suffix(self.article(),derive),('ejemplo','-ista'))
    def test_no_link(self):
        self.assertIsNone(native_suffix(self.article(links=()),derive))
    def test_uncertain(self):
        self.assertIsNone(native_suffix(self.article('Posiblemente de ejemplo y el sufijo -ista.'),derive))
    def test_foreign_donor(self):
        self.assertIsNone(native_suffix(self.article(templates=[dict(name='bor',args={'1':'es','2':'fr','3':'exemple'})]),derive))
    def test_competing_suffix(self):
        self.assertIsNone(native_suffix(self.article(templates=[dict(name='suffix',args={'1':'es','2':'ejemplo','3':'-ismo'})]),derive))
    def test_prefix_conflict(self):
        self.assertIsNone(native_suffix(self.article(templates=[dict(name='prefix',args={'1':'es','2':'re-','3':'ejemplo'})]),derive))
    def test_three_parts(self):
        self.assertIsNone(native_suffix(self.article('Suffix formation',templates=[dict(name='suffix',args={'1':'es','2':'ejemplo','3':'-ista','4':'-mente'})]),derive))
    def test_exact_intake(self):
        p='ejemplo';w='ejemplista';h='a'*64
        r=dict(candidate_route=dict(construction='De '+p,key=['es',p],method='affix',pin=ES_PIN,language='es',word=w,link=[p,p+'#Español'],raw_sha256=h),etymology_texts=['De ejemplo y el sufijo -ista.'],source_locus=['es',h,1,h,0],review_rule='retained_national_base_explicit_native_formation',edition_role='pinned_supplement_not_replacement')
        self.assertEqual(exact_suffix(r,p,w),'-ista')
        r['candidate_route']['pin']='bad';self.assertIsNone(exact_suffix(r,p,w))
if __name__=='__main__':unittest.main()
