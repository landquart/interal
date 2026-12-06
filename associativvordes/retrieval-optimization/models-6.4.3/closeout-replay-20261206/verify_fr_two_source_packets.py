"""Reproduce packet raw loci, POS, exact-profile and publisher selection guards from supplied source files."""
import collections,csv,gzip,hashlib,json,re,sys
from decimal import Decimal as D
from pathlib import Path
from automatic_frequency import canon,digest,dbread
from stage643_fr_lexical_ipm import BOOK,WEB,POS,PINS,fold,rows
from recover_corpus_pos_strata import read_fr

def verify(paths):
    index,owner,lexique,lexik,native_fr,native_en,packet = paths
    c=dbread(index); o=dbread(owner)
    items=list(rows(packet)); headsets=dict((r['word'],r['expected_POS']) for r in items)
    assert len(items)==28 and len(headsets)==14 and len({(r['lexeme'],r['source']) for r in items})==28
    assert {r['source'] for r in items}=={BOOK,WEB}
    assert [digest(lexique),digest(lexik)]==[PINS[BOOK][0],PINS[WEB][0]]
    plain=collections.defaultdict(list); tagged=collections.defaultdict(list)
    with lexique.open() as t:
        for i,r in enumerate(csv.DictReader(t,delimiter='\t',quoting=csv.QUOTE_NONE),2):
            w=r['lemme']
            if w in headsets and r['ortho']==w and r['islem']=='1':
                plain[w].append((i,None,r['cgram'],D(r['freqlemlivres'])))
    for i,k,w,t,v in read_fr(lexik,set(headsets)):tagged[w].append((i,k,t,v))
    rx=re.compile(rb'"word":\s*"('+b'|'.join(re.escape(w.encode()) for w in sorted(headsets))+rb')"')
    raw_identity=collections.defaultdict(list)
    for edition,s,expected in [
        ('fr',native_fr,'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'),
        ('en',native_en,'224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7')
    ]:
        assert digest(s)==expected
        with gzip.open(s,'rb') as f:
            for n,line in enumerate(f,1):
                if not rx.search(line):continue
                q=json.loads(line); w=q['word']
                if q.get('lang_code')!='fr' or w not in headsets or q.get('pos')!=POS[headsets[w]][1]:continue
                ss=[k for k,x in enumerate(q.get('senses',[])) if x.get('glosses') and not x.get('form_of') and not x.get('alt_of')]
                if not ss:continue
                raw_identity[w].append(dict(word=w,line=n,pos=q['pos'],raw_line_sha256=hashlib.sha256(line).hexdigest(),
                  source_sha256=expected,edition=edition,etymology_number=q.get('etymology_number'),exact_slots=ss))
    sum_types=collections.Counter()
    for x in items:
        w=x['word']; sid=x['source']; p=headsets[w]; i=x['lexeme']; refs=x['archived_bindings']
        assert len(refs)==1 and x['language']=='fr' and not x['sense_IPM_certified']
        assert raw_identity[w]==x['dictionary_heads'] and {z['edition'] for z in raw_identity[w]}=={'fr','en'} and len(raw_identity[w])==2
        e=x['editorial_head'];assert (fold(e['head'].split(',')[0])==fold(w) and POS[p][2] in e['pos'].casefold()
           and e['source']=='TLFi (ATILF/CNRS)' and e['url'].startswith('https://www.cnrtl.fr/definition/') and len(e['raw_sha256'])==64)
        candidate=(plain if sid==BOOK else tagged)[w]
        assert len(candidate)==1
        n,k,t,v=candidate[0];assert (n,k,t)==(x['raw_line'],x['raw_id'],x['raw_POS']) and t==(POS[p][0] if sid==BOOK else p)
        assert v==D(str(x['IPM'][0]))==D(str(x['IPM'][1]))
        assert c.execute("select observed_ipm from ipm_spelling where source_id=? and language='fr' and word=?",(sid,w)).fetchone()==(float(v),)
        assert c.execute("select sha256 from ipm_source where id=?",(sid,)).fetchone()==(x['source_sha256'],)
        z=refs[0]; hit=c.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(i,)).fetchall()
        assert len(hit)==1 and hit[0][:4]==(z['scope'],z['sense_locator'],z['family'],z['model'])
        a,=o.execute('select payload from archival_diagnostic where id=?',(z['scope'],)).fetchone();a=json.loads(a)
        assert (a['id'],a['sense_id'],a['family_id'],a['lexeme_id'],a['word'],a['gloss'])==(z['scope'],z['sense_locator'],z['family'],i,w,z['archived_reading'])
        payload=json.loads(hit[0][4]);assert z['archived_reading']==(payload.get('gloss') or payload.get('proof',{}).get('archive_gloss'))
        assert not c.execute("select 1 from residual where protected=1 and id=?",(z['scope'],)).fetchone()
        sum_types[sid]+=1
    return dict(schema='stage643-fr-dual-corpus-lexical-points-verifier/1',packet_sha256=digest(packet),exact_source_points=dict(sum_types),
                lexemes=len(headsets),no_new_membership=True,no_sense_frequency=True,editorial_article_sources_separately_locked=True)

if __name__=='__main__':
    print(canon(verify(list(map(Path,sys.argv[1:])))))
