#!/usr/bin/env python3
"""Add version-locked native German dictionary attestations without changing corpus, model, or frequencies."""
import argparse,hashlib,io,json,pathlib,runpy,sys
import zstandard as Z

ROOT=pathlib.Path(__file__).parent
SOURCE='c539cb71172fb65e77c3ecfabbb70e70f41ba351ec3f153828ce4f053504a680'
BASELINE='974c7bb3eababb8cff1bc97b5efd2a6106ce19e54dc749f262b86dd833ad5256'


def native(e,ref,reference_digest,source_meta):
 h=hashlib.sha256(); C=0; base=runpy.run_path(str(ROOT/'de_r7_lexical_projection_experiment.py'))
 assert base['sha'](ref)==reference_digest==source_meta['compiled_cache_sha256']
 with Z.open(ref,'rb') as raw, io.BufferedReader(raw) as z:
  x=next(z);h.update(x);k,q=json.loads(x)
  assert k=='header' and q['source_gzip_sha256']==SOURCE and q['native_German_Wiktionary_dump']=='2026-12-01'
  last=None
  for raw in z:
   h.update(raw);l,p=json.loads(raw); C+=1
   assert isinstance(l,str) and (last is None or last<(l,p));last=l,p
   if p=='proper-possible':e.proper.add(l)
   elif p=='conj-by-independent-UD-only':
    for pos in ('CCONJ','SCONJ'):
     if e.types.get((l,pos),0)&56:e.add(l,pos,base['WD'])
   else:
    assert p in base['POS'];e.add(l,p,base['WD'])
 assert h.hexdigest()==source_meta['canonical_sha256'] and C==q['rows']
 return C


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reference-dir',type=pathlib.Path);p.add_argument('--morphynet',type=pathlib.Path)
 p.add_argument('--archive',type=pathlib.Path);p.add_argument('--receipt',type=pathlib.Path);p.add_argument('--selftest',action='store_true')
 p.add_argument('--native-cache',type=pathlib.Path);p.add_argument('--native-meta',type=pathlib.Path);p.add_argument('--native-meta-sha256')
 p.add_argument('--experimental-output-local-only',type=pathlib.Path);a=p.parse_args()
 f=ROOT/'de_r7_lexical_projection_experiment.py';m=runpy.run_path(str(f));assert m['sha'](f)==BASELINE
 if a.selftest:m['fixture']();return
 assert all((a.reference_dir,a.morphynet,a.archive,a.receipt,a.native_cache,a.native_meta,a.native_meta_sha256))
 assert m['sha'](a.native_meta)==a.native_meta_sha256; q=json.loads(a.native_meta.read_bytes())
 e=m['prepared'](a.reference_dir,a.morphynet); n0=len(e.types); n=native(e,a.native_cache,q['compiled_cache_sha256'],q)
 assert len(e.types)>n0
 y=m['inspect'](e,a.archive,a.receipt,a.experimental_output_local_only)
 print(m['jc'](y|{'native_German_Wiktionary_reference_exact_POs_and_proper_warnings':n,'native_reference_net_increase_in_distinct_witness_pairs':len(e.types)-n0,
   'native_reference_source_gzip_sha256':SOURCE,'native_reference_canonical_sha256':q['canonical_sha256'],
   'independent_reference_does_not_change_any_IPM_or_model_generation':True}).decode(),end='')
if __name__=='__main__':main()
