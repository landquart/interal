"""Fixed-frame Wilson partial-review acceleration, never counts machine labels.
Sample fixed before review; unrevealed labels treated as all negative for lower
bound, all positive for upper. Monotonicity means no repeated-peeking inflation:
event lower bound exceeds true frequency at any step is subset of full sample
Wilson error. Wilson nominal coverage itself is unchanged, as per methodology.
Adaptive order only within fixed sample may use revealed labels.
"""
import json,re,math,numpy as np,hashlib
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
p=Path('/tmp/d427-resume')
cases=[('r75-fr-full.PRIVATE.json','sexe','r81-national-measurements.json','sex/fr'),('r75-es-complete.PRIVATE.json','sexo','r81-national-measurements.json','sex/es'),('r75-it-full.PRIVATE.json','sesso','r81-national-measurements.json','sex/it'),('r78-bnc-expanded.PRIVATE.json','syllable/SUBST','r81-national-measurements.json','syllable/en'),('r78-bnc-expanded.PRIVATE.json','present/VERB','r96-present-national-measurements.json','00772967-v:en'),('r48-es-complete.PRIVATE.json','presentar','r96-present-national-measurements.json','00772967-v:es'),('r66-it-full.PRIVATE.json','presentare','r96-present-national-measurements.json','00772967-v:it'),('r66-it-full.PRIVATE.json','presentare','r96-present-national-measurements.json','00901103-v:it')]
def wi(k,n):
 z=1.96;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;s=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return c-s,c+s
def decision(k,reviewed,n,ipm,T):
 if wi(k,n)[0]*ipm>=T:return 'pass'
 # Negative labels not independently recorded in those receipts; do not infer them.
 return 'abstain'
tot={};details={}
for f,k,lab,l in cases:
 r=json.load(open(p/f))['hits'][k]['sample'];d=json.load(open(p/lab))[l]
 assert hashlib.sha256((p/f).read_bytes()).hexdigest()==d['input_evidence_sha']
 n=d['review_sample'];T=.5 if '-v' in d['proper_scope'][:10] else 3;ipm=d['occurrence_frame']*1e6/d['whole_corpus_N'];Y={i:int(i in d['positive_rows']) for i in range(n)};X=np.array([re.sub(r'<[^>]+>',' TARGET ',i[-1]).lower() for i in r]);results={}
 for method in ('sequential','word','char','nb'):
  seen=[];pending=list(range(n));pc=0;needed=min(k for k in range(n+1) if wi(k,n)[0]*ipm>=T)
  while pending:
   if method!='sequential' and len(seen)>=12 and len(seen)%8==4 and 0<pc<len(seen):
    if method=='char':v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=1)
    else:v=TfidfVectorizer(ngram_range=(1,2))
    m=MultinomialNB(alpha=.1) if method=='nb' else LogisticRegression(C=10,class_weight='balanced',max_iter=1000)
    pipe=make_pipeline(v,m);pipe.fit(X[seen],[Y[i] for i in seen]);probs=pipe.predict_proba(X[pending])[:,1];pending=[pending[j] for j in np.argsort(-probs,kind='stable')]
   i=pending.pop(0);seen.append(i);pc+=Y[i]
   if decision(pc,len(seen),n,ipm,T)!='abstain':break
  outcome=decision(pc,len(seen),n,ipm,T);full=decision(sum(Y.values()),n,n,ipm,T)
  assert outcome==full, (l,method,outcome,full)
  results[method]={'reviews':len(seen),'observed_positive':pc,'outcome':outcome};tot[method]=tot.get(method,0)+len(seen)
 details[l]={'needed_positive':needed,'n':n,'source_sha':d['input_evidence_sha'],'methods':results}
print(json.dumps({'total_full':sum(d['n'] for d in details.values()),'review_counts':tot,'details':details},indent=2))
