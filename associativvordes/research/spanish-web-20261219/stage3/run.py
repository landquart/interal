from data import *
name=sys.argv[1]
if name.startswith('stanza'):
 import torch,stanza
 torch.set_num_threads(2)
 nlp=stanza.Pipeline('es',dir='.',processors={'tokenize':'combined','mwt':'combined','lemma':'combined_nocharlm','pos':'combined_'+name[7:]},package=None,download_method=None,use_gpu=False,verbose=False)
 def run(lines):
  for i in range(0,len(lines),64):
   for doc in nlp.bulk_process(lines[i:i+64]):
    yield [(w.text,w.lemma,w.upos) for s in doc.sentences for w in s.words]
else:
 import spacy
 nlp=spacy.load('es_core_news_lg',exclude=['parser','ner','senter'])
 def run(lines):
  for doc in nlp.pipe(lines,batch_size=64):
   yield [(w.text,w.lemma_,w.pos_) for w in doc if not w.is_space]
list(run(['Esta es una prueba.']))
for db in dbs:
 lines=texts(db);start=time.perf_counter();results=list(run(lines));save(name,db,results,time.perf_counter()-start)
