"""Export uncertain language segments with readable text, independently replaying preprocessing."""
import sys,csv,orjson as js
from pathlib import Path
src,w,out=map(Path,sys.argv[1:])
sys.argv=sys.argv[:3]
import prep
class Segments:
    def __init__(self,pattern):
        self.pattern=pattern
    def split(self,s):
        self.current=self.pattern.split(s)
        return self.current
prep.breaks=Segments(prep.breaks)
def marked(path):
    for line in open(path,'rb'):
        ident,marks=js.loads(line)
        yield ident,marks
todo=dict(marked(out/'review.jsonl'))
texts={}
with open(out/'corpus.jsonl','rb') as f:
    for line in f:
        ident=line.split(b'"',4)[3].decode()
        if ident in todo:
            texts[ident]=js.loads(line)['text']
with open(out/'review.tsv','w',encoding='utf-8',newline='') as target,open(src/'corpus.jsonl','rb') as f:
    writer=csv.writer(target,delimiter='\t',lineterminator='\n')
    writer.writerow(['id','segment','top_language','score','retained_verbatim','fragment'])
    for line in f:
        ident=line.split(b'"',4)[3].decode()
        if ident not in todo:continue
        row=js.loads(line)
        processed,_=prep.process(row)
        marks=todo.pop(ident)
        assert js.loads(processed)[3][2]==marks
        for j,lang,score in marks:
            t=' '.join(prep.breaks.current[j].split())
            writer.writerow([ident,j,lang,score,int(t in texts[ident]),t])
assert not todo
