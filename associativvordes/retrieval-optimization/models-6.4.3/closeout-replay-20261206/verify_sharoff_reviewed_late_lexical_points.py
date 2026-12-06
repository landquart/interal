"""Reopen the original tagged corpora, source articles, and exact OpenCorpora forms."""
from collections import defaultdict
import gzip
import json
import hashlib
import lzma
from pathlib import Path
import sys
from restore_stage643_locked_projection import require, ro, sha
from apply_sharoff_ru_ipm import SOURCES, WIKI_SHA, rows


def run(index, raw, wiki, packet):
    records=list(rows(packet))
    expected_points = 1 if sha(packet)=='b3154c4c526b0d07b89b79d6e0c3dd70147039127c64be3f6a6a8f96e1234b67' else 5
    require(len(records)==len({(r['lexeme'],r['source']) for r in records})==expected_points,'wrong evidence inventory')
    require(sha(wiki)==WIKI_SHA,'frozen dictionary checksum mismatch')
    analyzer=raw/'analyzer'
    words=analyzer/'pymorphy3_dicts_ru/data/words.dawg'
    require(sha(words)=='ae4381a9d6e4e636309ac1a242e480a9470a05723f6673d5fcc3fcf293aa8a9e','analyzer source changed')
    sys.path.insert(0,str(analyzer))
    import pymorphy3
    morph=pymorphy3.MorphAnalyzer()
    norm=lambda w:w.casefold().replace('ё','е')
    forms={norm(q['word']) for q in records}
    tagged=defaultdict(list)
    for sid,(digest,_,_) in SOURCES.items():
        p=raw/('rnc.tsv.xz' if sid.startswith('ru/rnc-') else 'ruwac.tsv.xz')
        require(sha(p)==digest,'original Sharoff source checksum mismatch')
        with lzma.open(p,'rt',encoding='utf-8') as f:
            for i,line in enumerate(f,1):
                t,n,*_=line.rstrip('\r\n').split('\t'); w,_,tag=t.rpartition('_')
                if norm(w) in forms: tagged[sid,norm(w)].append([i,w,tag,int(n)])
    loc={r['dictionary']['line']:r for r in records}
    want={}
    with gzip.open(wiki,'rb') as f:
        for i,line in enumerate(f,1):
            if i>max(loc):break
            if i not in loc:continue
            q=loc[i]['dictionary']; data=json.loads(line)
            slots=[[i,s['glosses']] for i,s in enumerate(data['senses']) if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
            marker=bool(data.get('etymology_number') or any('homonym' in j.get('tags',[]) for j in data['senses']))
            require((data['word'],data['lang_code'],data['pos'],hashlib.sha256(line).hexdigest(),
                    len(data.get('etymology_texts',[])),marker,slots)==
                    (q['word'],'ru',q['pos'],q['raw_line_sha256'],1,False,q['exact_sense_slots']),
                    'frozen article disagrees')
            want[i]=dict(slots)
    require(set(want)==set(loc),'missing exact dictionary locus')
    with ro(index) as db:
        for r in records:
            word=r['word']; sid=r['source']; m=r['open_corpora']; ps=[a for a in morph.parse(word) if a.is_known]
            require({(a.normal_form,a.tag.POS) for a in ps}=={(word,m['POS'])} and
                    sorted({str(a.tag) for a in ps})==m['exact_known_tags'],'analyzer part of speech not reproduced')
            actual=tagged[sid,norm(word)]
            checked=sorted(r['raw_lines']+r['excluded_raw_rows'])
            require(actual==r['raw_full_same_case_and_folded_roster']==checked and
                    all(z[2]=='-' for z in r['excluded_raw_rows']),'approved original lexical POS roster changed')
            for n in r['fixed_intake_native_locus_verification']:
                raw_identity=db.execute('select payload from intake_identity where id=?',(n['scope'],)).fetchone()
                a=json.loads(raw_identity[0])
                loc=n['pinned_intake_locus']
                require(loc in a['source_loci'] and loc[1]==r['dictionary']['raw_line_sha256'] and
                        a['sense_id']==n['sense'] and want[r['dictionary']['line']][loc[-1]]==n['slot_gloss'],
                        'frozen input sense marker does not match')
    print(json.dumps({'exact_lexical_POS_points':len(records),'frozen_lexical_heads':len(want),
                     'original_tagged_sources_reopened':2,'sense_points':0},sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
