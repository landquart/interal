from data import *
import subprocess,threading
fl=['fl/usr/bin/analyzer','-f',os.environ['FREELINGSHARE']+'/config/es.cfg','--flush','--noloc','--nodate','--noquant','--nonumb']
def pos(t):
 for k,v in [('NP','PROPN'),('VA','AUX'),('VS','AUX'),('CC','CCONJ'),('CS','SCONJ'),('N','NOUN'),('V','VERB'),('A','ADJ'),('D','DET'),('P','PRON'),('R','ADV'),('S','ADP'),('Z','NUM'),('F','PUNCT'),('I','INTJ'),('W','NUM')]:
  if t.startswith(k):return v
 return 'X'
marker='zzzzzzlimite'
