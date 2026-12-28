"""Private corpus receipts: out-of-document evaluation only. Never exports contexts."""
import sys,json,re,hashlib,collections,numpy as np,zipfile,os
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline,FeatureUnion
from sklearn.model_selection import GroupKFold
p=Path('/tmp/d427-resume')
cases=[('r75-fr-full.PRIVATE.json','sexe','r81-national-measurements.json','sex/fr','fr'),('r75-es-complete.PRIVATE.json','sexo','r81-national-measurements.json','sex/es','es'),('r75-it-full.PRIVATE.json','sesso','r81-national-measurements.json','sex/it','it'),('r78-bnc-expanded.PRIVATE.json','syllable/SUBST','r81-national-measurements.json','syllable/en','en'),('r78-bnc-expanded.PRIVATE.json','present/VERB','r96-present-national-measurements.json','00772967-v:en','en'),('r48-es-complete.PRIVATE.json','presentar','r96-present-national-measurements.json','00772967-v:es','es'),('r66-it-full.PRIVATE.json','presentare','r96-present-national-measurements.json','00772967-v:it','it')]
out={}
for f,k,lab,l,lang in cases:
 r=json.load(open(p/f))['hits'][k]['sample'];d=json.load(open(p/lab))[l]
 assert hashlib.sha256((p/f).read_bytes()).hexdigest()==d['input_evidence_sha']; y=np.array([i in d['positive_rows'] for i in range(len(r))])
 X=np.array([re.sub(r'<[^>]+>',' TARGET ',i[-1]).lower() for i in r]);groups=np.array([str(i[3] if 'fr-full' in f else i[1] if ('bnc' in f or 'it-full' in f) else i[2]) for i in r])
 result={'n':len(y),'pos':int(sum(y)),'docs':len(set(groups)),'source_sha':d['input_evidence_sha'],'models':{}}
 for name in ['word','char','nb','both']:
  pred=np.full(len(y),np.nan)
  for a,b in GroupKFold(n_splits=4).split(X,y,groups):
   if len(set(y[a]))<2:continue
   if name=='word':v=TfidfVectorizer(ngram_range=(1,2),min_df=1)
   elif name=='char':v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=2)
   elif name=='nb':v=TfidfVectorizer(ngram_range=(1,2))
   else:v=FeatureUnion([('w',TfidfVectorizer(ngram_range=(1,2))),('c',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=2))])
   model=MultinomialNB(alpha=.1) if name=='nb' else LogisticRegression(C=10,class_weight='balanced',max_iter=1000)
   pipe=make_pipeline(v,model);pipe.fit(X[a],y[a]);pred[b]=pipe.predict_proba(X[b])[:,1]
  result['models'][name]={str(t):{'tp':int(sum((pred>=t)&y)),'fp':int(sum((pred>=t)&~y))} for t in (.5,.7,.8,.9)}
  result['models'][name]['top20_tp']=int(sum(y[np.argsort(-np.nan_to_num(pred,nan=-1))[:20]]))
 out[l]=result
print(json.dumps(out,indent=2))
