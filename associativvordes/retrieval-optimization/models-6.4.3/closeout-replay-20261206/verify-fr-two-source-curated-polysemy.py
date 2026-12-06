"""Reopen all independent raw loci and verify untyped+scope locks; no application."""
from pathlib import Path
import collections,csv,gzip,hashlib,json,re,sys
from decimal import Decimal as D
from automatic_frequency import canon,digest,dbread
from stage643_fr_lexical_ipm import BOOK,WEB,POS,PINS,rows,read_tlfi
from recover_corpus_pos_strata import read_fr
from fr_polysemy_curated_anchors import branch
idx,lexique,lexik,native_fr,native_en,cache,packet=map(Path,sys.argv[1:])
assert (digest(lexique),digest(lexik))==(PINS[BOOK][0],PINS[WEB][0])
c=dbread(idx); p=list(rows(packet)); words={r['word'] for r in p}; nkeys={(r['lexeme'],r['source']) for r in p}
assert len(nkeys)==len(p)
rws=collections.defaultdict(list)
with lexique.open() as t:
    for n,r in enumerate(csv.DictReader(t,delimiter='\t',quoting=csv.QUOTE_NONE),2):
        if r['lemme'] in words and r['ortho']==r['lemme'] and r['islem']=='1':
            rws[(BOOK,r['lemme'])].append((n,None,r['cgram'],D(r['freqlemlivres'])))
for n,k,w,t,v in read_fr(lexik,words): rws[(WEB,w)].append((n,k,t,v))
witnesses={}
for edition,source in (('fr',native_fr),('en',native_en)):
    dict_rows={}
    for r in p:
        x=next(x for x in r['dictionary_heads'] if x['edition']==edition)
        assert x['line'] not in dict_rows or dict_rows[x['line']]==x
        dict_rows[x['line']]=x
    rawsha=digest(source)
    with gzip.open(source,'rb') as f:
        for i,line in enumerate(f,1):
            if i>max(dict_rows):break
            x=dict_rows.get(i)
            if not x:continue
            assert rawsha==x['source_sha256'] and hashlib.sha256(line).hexdigest()==x['raw_line_sha256']
            d=json.loads(line);assert (d['word'],d['pos'],d['lang_code'])==(x['word'],x['pos'],'fr')
            valid=[dict(slot=k,gloss=s['glosses']) for k,s in enumerate(d.get('senses',[])) if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
            assert valid and valid==x['exact_slots']
            witnesses[(edition,x['word'])]=True
assert len(witnesses)==2*len(words)
co=collections.Counter()
for r in p:
    w,s,i=r['word'],r['source'],r['lexeme']; lo,hi=r['IPM']
    assert (read_tlfi(cache/(w+'.html'),w,r['expected_POS'])|branch(cache/(w+'.html'),w))==r['editorial_head']
    book=POS[r['expected_POS']][0] if s==BOOK else r['expected_POS']
    assert rws[(s,w)]==[(r['raw_line'],r['raw_id'],book,D(str(lo)))]
    assert r['raw_POS']==book and lo==hi
    assert (r['scope'],r['sense_IPM_certified'])==('verified_lexeme_not_sense',False)
    assert c.execute("select observed_ipm from ipm_spelling where source_id=? and language='fr' and word=?",(s,w)).fetchone()==(lo,)
    assert c.execute("select id from ipm_lexeme where language='fr' and word=?",(w,)).fetchall()==[(i,)]
    assert c.execute("select state from ipm_lexeme_source where lexeme_id=? and source_id=?",(i,s)).fetchone()[0]!='verified_point'
    (ref,)=r['archived_bindings']
    assert c.execute('select m.id,m.sense_id,m.family,b.model_id from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?',(i,)).fetchall()==[(ref['scope'],ref['sense_locator'],ref['family'],ref['model'])]
    co[s]+=1
print(canon(dict(schema='strict-fr-lexical-source-verification/1',packet_sha256=digest(packet),exact_source_points=dict(co),lexemes=len(words),no_mutation=True)))
