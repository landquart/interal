#!/usr/bin/env python3
"""One fixed-token POS comparison on locked development slices, no production or acceptance data."""
import argparse,collections,hashlib,importlib.metadata as meta,json,math,resource,time
from pathlib import Path
import annotate_stage4 as base_engine
import stage1_build as base

OFFICIAL_STANZA_TAGGER_MD5='cfd9661c9a7cd8be55a6a8cf0e1d8066'
BASE_TRANSFORMER='google/electra-large-discriminator'

def electra(sentences,x,full_tags=False):
 import torch
 from stanza.models.pos.trainer import Trainer
 from stanza.models.pos.data import Dataset
 from stanza.models.common.doc import Document
 from stanza.models.common.foundation_cache import FoundationCache,BertRecord
 from stanza.models.common.bert_embedding import load_bert
 from stanza.models.common.utils import unsort
 t0=time.monotonic()
 assert hashlib.file_digest(x.electra_tagger.open('rb'),'md5').hexdigest()==OFFICIAL_STANZA_TAGGER_MD5
 check=torch.load(x.electra_tagger,map_location='cpu',weights_only=True)
 assert check['config']['bert_model']==BASE_TRANSFORMER and not check.get('bert_lora') and not any(k.startswith('bert_model.') for k in check['model'])
 del check
 nlp=x.models/'stanza/en'; device='cpu';fc=FoundationCache(local_files_only=True)
 bert,tok=load_bert(str(x.backbone),local_files_only=True)
 fc.bert[BASE_TRANSFORMER]=BertRecord(bert,tok,{})
 pt=fc.load_pretrain(str(nlp/'pretrain/conll17.pt'))
 args={'charlm_forward_file':str(nlp/'forward_charlm/1billion.pt'),'charlm_backward_file':str(nlp/'backward_charlm/1billion.pt')}
 trainer=Trainer(pretrain=pt,model_file=str(x.electra_tagger),device=device,args=args,foundation_cache=fc)
 document=Document([[{'id':i,'text':t[0],'upos':'_','xpos':'_','feats':'_'} for i,t in enumerate(row,1)] for row in sentences]);args=trainer.args
 loader=Dataset(document,args,pt,vocab=trainer.vocab,evaluation=True,sort_during_eval=True).to_length_limited_loader(batch_size=20,maximum_tokens=2500)
 results=[];idx=[]
 with torch.inference_mode():
    for batch in loader:
        idx.extend(batch[-1]);results.extend(trainer.predict(batch))
 res=unsort(results,idx) if full_tags else [[w[0] for w in sent] for sent in unsort(results,idx)]
 assert [len(y) for y in res]==[len(y) for y in sentences]
 assert [[t[0] for t in s] for s in sentences]==[[w.text for w in s.words] for s in document.sentences]
 return res,{'candidate':'Official Stanford combined_electra-large POS, Stanza resource v1.10.0 and fixed Stanza Fast Word sequence','weights_file_sha256':base.strong(x.electra_tagger),
              'backbone_name':BASE_TRANSFORMER,'backbone_sha256_by_file':{f.name:base.strong(f) for f in sorted(x.backbone.iterdir()) if f.is_file()},
              'backbone_hf_revision':x.backbone_revision,'transformers_version':meta.version('transformers'),'candidate_load_and_tag_seconds':round(time.monotonic()-t0,3)}

def spacy(sentences,x):
 import spacy
 from spacy.tokens import Doc
 t0=time.monotonic();nlp=spacy.load('en_core_web_lg',disable=('ner','lemmatizer')); docs=(Doc(nlp.vocab,words=[z[0] for z in row],spaces=[z[5] for z in row],sent_starts=[True]+[False]*(len(row)-1)) for row in sentences)
 tags=[]
 for row,d in zip(sentences,nlp.pipe(docs,batch_size=24),strict=True):
  assert [z[0] for z in row]==[w.text for w in d]
  tags.append([w.pos_ for w in d])
 return tags,{'candidate':'spaCy en_core_web_lg retagging fixed Stanza Fast Word sequence, no lemmatizer','spacy_version':meta.version('spacy'),'spacy_model_version':meta.version('en-core-web-lg'),'candidate_load_and_tag_seconds':round(time.monotonic()-t0,3)}

def probability(g,l):
 n=g+l
 if not n:return 1.
 return min(1.,2.*sum(math.comb(n,i) for i in range(min(g,l)+1))/2**n)

def main():
 p=argparse.ArgumentParser();p.add_argument('dev',type=Path);p.add_argument('models',type=Path);p.add_argument('out',type=Path);p.add_argument('--candidate',choices=('electra','spacy'),required=True);p.add_argument('--electra-tagger',type=Path);p.add_argument('--backbone',type=Path);p.add_argument('--backbone-revision');x=p.parse_args()
 ref={}; packets={}; gold={}
 for n in range(1,4):
    for p0,t in ((x.dev/f'dev-{n}.json',packets),(x.dev/f'dev-{n}-gold.json',gold)):
      ref[p0.name]=base.strong(p0)
      for j in json.loads(p0.read_bytes()):t[j['case']]=j
 assert set(packets)==set(gold) and len(gold)==120
 items=[dict(id=k,text=d['text'],words=base.wordcount(d['text']),sha256=base.HASH(d['text'].encode()),genre=d['genre'],source='dev-only',license='private-context') for k,d in sorted(packets.items())];t0=time.monotonic()
 base_engine.init('stanza-fast',x.models);docs=list(base_engine.generated(items,batch_cap=6000));base_engine.NLP=None
 flat=[s for r in docs for s in r['sentences']];res,method=(electra if x.candidate=='electra' else spacy)(flat,x);it=iter(res);c=collections.defaultdict(collections.Counter)
 for r in docs:
    k=r['id'];d=packets[k];g=gold[k];m={(t[6],t[7]):(t[2],p) for s in r['sentences'] for t,p in zip(s,next(it),strict=True)}
    for j in g['annotations']:
     p0,p1=m.get((j['a'],j['b']),(None,None));want=j['upos'];b=p0==want;a=p1==want
     scopes=['ALL','stress:'+d['stress'],'genre:'+d['genre']]
     if d['stress'] in ('homograph','medial_caps'):scopes.append('prespecified_ambiguity_and_caps')
     for cat in scopes:
       z=c[cat];z['positions']+=1;z['base_pos_correct']+=int(b);z['candidate_pos_correct']+=int(a);z['gains']+=int(a and not b);z['regressions']+=int(b and not a);z['no_span_alignment']+=int(p0 is None);z['different_POS']+=int(p0!=p1)
 try:next(it);raise ValueError('unused POS results')
 except StopIteration:pass
 f=c['ALL'];a=c['prespecified_ambiguity_and_caps'];pvalue=probability(f['gains'],f['regressions']);pilot=bool(f['gains']-f['regressions']>=7 and a['gains']-a['regressions']>=4 and pvalue<=0.05)
 result={'same_word_forms_and_offsets':True,'no_sentence_retokenization':True,'baseline_lemma_not_recomputed':True,'candidate':method,'pinned_stanza_fast_version':meta.version('stanza'),
         'gold_is_model_judged':True,'new_acceptance_test_not_performed':True,'blind_800_frames_not_read':True,'input_dev_packet_hashes':ref,'dev_contexts':len(docs),
         'per_scope':dict(c),'mcnemar_exact_two_sided_all':round(pvalue,6),'minimum_candidate_screen_not_acceptance':'>=7 net POS changes over all 158 opportunity labels, >=4 net on preset homograph or medial capitalization slices, two-sided exact discordance p<=0.05; scope targeted larger pilot only, not automatic promotion',
         'screen_eligible_for_larger_independent_pilot':pilot,'all_cpu_seconds_elapsed':round(time.monotonic()-t0,3),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
 base.put_json(x.out,result);print(base.dump({k:v for k,v in result.items() if k not in ('per_scope','input_dev_packet_hashes')}));print(base.dump({k:v for k,v in c.items() if not k.startswith('genre:')}))
if __name__=='__main__':main()
