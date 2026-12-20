#!/usr/bin/env python3
"""Stage 3 release metrics: recovered historical facts vs independent replay artifacts."""
import argparse,hashlib,json
from pathlib import Path
import stage1_build as base

def pull(d,n):
 p=d/n
 return {'file_sha256':base.strong(p),'report':json.loads(p.read_bytes())}

def assemble(d,o):
 names=('pilot-stanza-fast.json','pilot-stanza-char.json','pilot-stanza-mixed.json','pilot-spacy-lg.json')
 pilots={n:pull(d,n) for n in names}
 ext0=pull(d,'stage3-external-ud-recovered.json')
 ext1=pull(d,'stage3-external-udpipe-r219-replay.json')
 spacy=next((x for x in sorted(d.glob('stage3-external-spacy*-replay.json'))),None)
 if spacy is None:raise ValueError('missing recovered spaCy replay')
 ext2=pull(d,spacy.name)
 report={'stage':3,'engine_selected':'Stanza 1.10.1 English combined_nocharlm with fixed tokenization/MWT rules and separately verified exact contextual corrections',
  'four_required_configurations_checked':True,'in_domain_pilots':pilots,'external_ud_metrics':{'pinned_stanza_historical':ext0,'udpipe_fixed_model_replayed':ext1,'spacy_lg_fixed_model_replayed':ext2},
  'paired_charlm_development_replayed':pull(d,'charlm-in-domain-dev.json'),'model_provenance':pull(d,'models-lock.json'),
  'method_limits':['r2.19 EWT and GUM are externally annotated diagnostics; older treebank family material can appear in the model provider training sets.',
                   'The 96 broad pilot and 120 stress contexts have independent model judges, not a human gold standard. The final acceptance sample was not used for choosing the configuration.',
                   'Do not compare strict raw alignment recall against token-conditioned lemma/UPOS percentages.',
                   'Fast was retained for saturated operation: CharLM gained four, regressed three and improved strict joint correctness by one among 158 labelled tokens on the independent stress slice; strict lemma correctness fell by one.'],
  'acceptance_certification_claimed_here':False}
 base.put_json(o,report);print(base.dump({'stage':3,'four_required_analyzer_configurations_compared':True,'summary_sha256':base.strong(o)}),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('evidence',type=Path);a.add_argument('out',type=Path);x=a.parse_args();assemble(x.evidence,x.out)

