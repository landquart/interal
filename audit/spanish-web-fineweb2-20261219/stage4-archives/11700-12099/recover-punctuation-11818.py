"""Re-run the unchanged Spanish analyzer with identity lemma only for unlexicalized punctuation."""
import hashlib, unicodedata, torch, stanza, process as p
from pathlib import Path
from check import check
import inspect
i=11818
spec=p.plan()[i]
data=Path(f'tail-inputs/{i:05}.zst').read_bytes()
assert hashlib.sha256(data).hexdigest()==spec[1]
p.save(Path(f'inputs/{i:05}.zst'),data)
torch.set_num_threads(1)
p.torch=torch
assert stanza.__version__=='1.10.1' and torch.__version__=='2.8.0+cpu'
p.nlp=stanza.Pipeline('es',dir='../es3',processors={'tokenize':'combined','mwt':'combined','pos':'combined_nocharlm','lemma':'combined_nocharlm'},package=None,use_gpu=False,download_method=None,verbose=False,pos_batch_size=64,pos_batch_maximum_tokens=1600)
source=inspect.getsource(p.process)
target='                            assert w.text and w.lemma and w.upos'
assert source.count(target)==1
source=source.replace(target,'''                            if not w.lemma:
                                assert w.upos == "PUNCT" and w.text and all(unicodedata.category(c).startswith("P") for c in w.text)
                                recovered.append((idx,base+a,base+b,len(toks)))
                                w.lemma = w.text
'''+target)
p.__dict__['unicodedata']=unicodedata
p.__dict__['recovered']=[]
exec(source,p.__dict__)
print(p.process((i,spec)),flush=True)
rows=check(i,spec)
assert not rows[7] and len(p.recovered)==1
p.save(Path('repair-receipt-11818.json'),p.j.dumps(rows))
p.save(Path('repair-11818-evidence.json'),p.j.dumps({'block':i,'reason':'Stanza empty punctuation lemma (reproduced in bulk and single-document mode); use punctuation surface as identity lemma','events':p.recovered,'input_sha256':spec[1],'output_sha256':rows[1],'gaps':len(rows[7])},option=p.j.OPT_INDENT_2))
print('RECOVERED',i,len(p.recovered),rows[1],flush=True)
