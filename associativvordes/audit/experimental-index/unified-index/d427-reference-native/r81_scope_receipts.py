"""Reproduce checked lexical senses from pinned private corpora. Public receipts contain only sample addresses hashed, row numbers and rates, never raw texts."""
import pathlib,json,hashlib,sys
from associative_candidate_selector import wilson
def rec(f,w,indices,meaning):
 x=json.load(open(f));v=x['hits'][w];s=v['sample'];assert len(s)==96 and all(r[0]==i for i,r in enumerate(s)) and len(indices)==len(set(indices));M,N=v['M'],x['N'];score=M*1e6/N*wilson(len(indices),len(s))[0]
 hash=lambda b:hashlib.sha256(b).hexdigest()
 return dict(lemma=w,proper_scope=meaning,occurrence_frame=M,whole_corpus_N=N,review_sample=len(s),positive_rows=sorted(indices),address_sha=hash(json.dumps([r[1:-1] for r in s],ensure_ascii=False,separators=(',',':')).encode()),input_evidence_sha=hash(pathlib.Path(f).read_bytes()),lower=score)
def base():
 meanings='05006898-n: sex as property; not sexual activity, a group of people of one sex, genital anatomy or sexual preference.'
 return {'syllable/en':rec('r78-bnc-expanded.PRIVATE.json','syllable/SUBST',[i for i in range(96) if i not in (2,4,23,44,49,60,69,91)],'06304671-n: speech-sound unit, including its metric and phonological occurrence; abstained on avian call and idiom.'),'sex/fr':rec('r75-fr-full.PRIVATE.json','sexe',[0,1,2,3,6,8,10,11,12,16,19,20,23,31,32,33,35,37,48,49,58,60,63,64,66,68,69,73,76,77,80,81,82,83,84,90,93,94,95],meanings),'sex/es':rec('r75-es-complete.PRIVATE.json','sexo',[2,4,30,86,87],meanings),'sex/it':rec('r75-it-full.PRIVATE.json','sesso',[3,6,9,12,31,50,53,72,81,86,87,91,92],meanings)}
if __name__=='__main__':
 p=base();print([(k,round(v['lower'],4)) for k,v in p.items()]);pathlib.Path('r81-national-measurements.json').write_text(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
