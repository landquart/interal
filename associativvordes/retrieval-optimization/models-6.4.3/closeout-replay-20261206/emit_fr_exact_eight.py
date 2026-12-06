"""Reproduce the exact same-source additive POS points for seven already admitted French heads."""
import sys
from pathlib import Path
D='interal643-final/associativvordes/retrieval-optimization/models-6.4.3'
sys.argv=['census.py','interal643-work/replay-161',D]
old=Path('interal643-frequency-replay119'); __file__=str(old/'census.py')
s=(old/'census.py').read_text(); s=s[:s.index('cr=gzip.decompress')] + s[s.index('out={}; metrics='):s.index("(O/'census.json')")]; exec(compile(s,'census.py','exec'))
C=out; lang='fr'; words='enquête assimiler raffinement archaïque sanatorium consonne dissection subséquent'.split(); sys.argv=['lexical.py','fr',*words]
s=(old/'lexical.py').read_text(); s='\n'.join(l for l in s.split('\n') if not l.startswith(('C=','(O/','print('))); exec(compile(s,'lexical.py','exec'))
from urllib.request import urlopen
from urllib.parse import quote
from lxml import html
from stage643_fr_lexical_ipm import PINS,POS,fold
from automatic_frequency import canon
import re,concurrent.futures,hashlib
proofs=out; assert {q['word'] for q in proofs.values()}==set(words)
c=dbread(Path('interal643-work/replay-161/index.sqlite'))
P={'verb':'VERB','noun':'NOUN','adj':'ADJ'}
def get_word(w):
    u='https://www.cnrtl.fr/definition/'+quote(w)+('/adjectif' if w=='pédestre' else '')
    b=urlopen(u,timeout=12).read();d=html.fromstring(b);title=d.xpath('string(//h1)').strip().casefold();assert title==w or (w=='nutritif' and title=='nutritif, nutritive') or (w=='subséquent' and title=='subséquent, subséquente')
    ent=[]
    for h in d.xpath('//h2[contains(concat(" ",normalize-space(@class)," ")," s-entry ")]'):
        t=h.text_content().strip(); root=fold(re.split(r'[, ]',t,maxsplit=1)[0]);assert not re.fullmatch(re.escape(fold(w))+r'\s*\d+',fold(t))
        if root==fold(w):ent.append((t,h.getparent().text_content()[len(h.text_content()):].strip()))
    assert len(ent)==1
    return dict(raw_sha256=hashlib.sha256(b).hexdigest(),head=ent[0][0],pos=ent[0][1],source='TLFi (ATILF/CNRS)',url=u)
with concurrent.futures.ThreadPoolExecutor(5) as pool: articles=dict(zip(words,pool.map(get_word,words)))
final=[]
for i,q in proofs.items():
    w=q['word']; lp=q['leads'][0][0]; expected=P[lp]; e=articles[w]; assert POS[expected][2] in e['pos'].casefold(); assert len(q['proofs'][lp])==2
    refs=[dict(scope=s,sense_locator=t,family=f,model=m,archived_reading=(json.loads(z).get('gloss') or json.loads(z).get('proof',{}).get('archive_gloss'))) for s,t,f,m,z in c.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=? order by m.id',(i,))]
    assert len(refs)==1 and refs[0]['archived_reading']
    for sid,(line,rid,tag,raw) in q['proofs'][lp].items():
        h,url=PINS[sid]; val=Decimal(raw); obs=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='fr' and word=?",(sid,w)).fetchone(); assert obs and val==Decimal(str(obs[0])); pin=c.execute('select sha256 from ipm_source where id=?',(sid,)).fetchone()[0]
        final.append(dict(language='fr',word=w,lexeme=i,source=sid,source_sha256=pin,IPM=[float(val)]*2,archived_bindings=refs,dictionary_heads=q['dictionaries'],editorial_head=e,scope='verified_lexeme_not_sense',sense_IPM_certified=False,raw_sha256=h,raw_url=url,raw_line=line,raw_id=rid,raw_POS=tag,expected_POS=expected,evidence_id=f'stage643-fr-exact-head:{h}:{line}'))
assert len(final)==len({(r['lexeme'],r['source']) for r in final})==16
sys.stdout.buffer.write(gzip.compress(b''.join((canon(r)+'\n').encode() for r in sorted(final,key=lambda a:(a['lexeme'],a['source']))),mtime=0))
