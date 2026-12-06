"""Reopen paired BNC originals, their entire document bags and every counted POS location."""
import collections
import gzip
import hashlib
from html import unescape
import json
import lzma
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from restore_stage643_locked_projection import require, sha
from replay_bnc_identical_document_bags import tokens
from replay_bnc_document_control_links import CONTROL_1, CONTROL_2
from read_public_bnc_xml_tagged_profiles import ATTR

HERE=Path(__file__).resolve().parent.parent
TAG=re.compile(rb'<w\b(?P<attrs>[^>]*)>(?P<lit>[^<]*)</w>')
SENT=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S)
IGNORE={b'amp',b'apos',b'doc',b'quot'}


def run(raw,packet):
    d=json.loads(gzip.decompress(packet.read_bytes()))
    pins=d['pins']
    for name in ('bnc-clean2.num','bnc-doc.num.xz','en_lookup.gz','edition.zip'):
        require(sha(raw/name)==pins[name],'original source checksum changed: '+name)
    partial='control_tier' in pins
    require(not partial or pins['control_tier']=='exact_disjoint_original_document_controls_plus_target_count_not_whole_bags',
            'unreviewed document-control tier')
    require(not partial or all(q['proof_lane']=='paired_original_document_independent_controls_and_exact_target_literal_count_not_full_bag' for q in d['rows']),
            'old control tier confused with complete bag evidence')
    doc_map={}
    for name,tag in (('bnc-exact-independent-document-control-links','document_identity'),
                     ('bnc-all-lexical-word-identical-document-controls','matched_bags')):
        if partial and tag=='matched_bags':
            continue
        original=gzip.decompress((HERE/(name+'.jsonl.gz')).read_bytes())
        require(hashlib.sha256(original).hexdigest()==pins[tag],'identity controls changed')
        xs=map(json.loads,original.splitlines())
        if tag=='document_identity':
            doc_map={q['document']:q['legacy_length_not_identity'] for q in xs if q['raw_has_two_independent_control_matches']}
        else:
            doc_map={q['document']:doc_map[q['document']] for q in xs if q['fully_matching_word_multiset']}
    lookup=json.loads(gzip.decompress((raw/'en_lookup.gz').read_bytes()))
    raw_words=collections.defaultdict(list)
    targets={q['word'] for q in d['rows']}
    for i,line in enumerate((raw/'bnc-clean2.num').open(),1):
        word,n,*_=line.rstrip().split('\t')
        l=lookup.get(word,word)
        if l in targets:
            raw_words[l].append([i,word,int(n)])
    docs={z[0] for q in d['rows'] for z in q['frozen_xml_offsets']}
    keep={doc_map[x] for x in docs}
    bags=collections.defaultdict(dict)
    ledger={}
    needs={z[6] for q in d['rows'] for z in q['frozen_xml_offsets']}
    with lzma.open(raw/'bnc-doc.num.xz','rb') as f:
        for i,line in enumerate(f,1):
            word,n,di=line.rstrip().split(); di=int(di)
            if di in keep:
                require(word not in bags[di],'duplicate document token aggregate')
                bags[di][word]=int(n)
                if i in needs:
                    ledger[i]=(di,word,int(n))
    with ZipFile(raw/'edition.zip') as ar:
        xml={name:ar.read(name) for name in docs}
    groups=[{s.encode() for s in g} for g in (CONTROL_1,CONTROL_2)]
    ctr=set.union(*groups)
    cpat=rb'<w\b[^>]*>\s*('+b'|'.join(sorted(ctr))+rb')\s*</w>'
    for name,content in xml.items():
        if partial:
            actual=collections.Counter(w.lower() for w in re.findall(cpat,content,re.I))
            old=bags[doc_map[name]]
            require(all(actual[w]==old.get(w,0) for w in ctr),'two literal document control blocks failed: '+name)
            require(min(sum(actual[w]>0 for w in g) for g in groups)>=10 and sum(actual[w]>0 for w in ctr)>=22,
                    'independent control count insufficient')
        else:
            require({w:n for w,n in tokens(content).items() if w not in IGNORE}==
                    {w:n for w,n in bags[doc_map[name]].items() if w not in IGNORE},
                    'full document identity failed: '+name)
    by_doc={x:{m[1].decode():list(TAG.finditer(m[0])) for m in SENT.finditer(content)} for x,content in xml.items()}
    literal=({doc:collections.Counter(unescape(m['lit'].decode()).strip().casefold()
                for ss in content.values() for m in ss) for doc,content in by_doc.items()} if partial else {})
    for q in d['rows']:
        require(raw_words[q['word']]==q['raw_contributors'],'approved spelling contributors drift')
        for doc,hh,sent,ordinal,word,c5,lineno,count in q['frozen_xml_offsets']:
            require(hashlib.sha256(xml[doc]).hexdigest()==hh,'exact XML bytes disagree')
            m=by_doc[doc][sent][ordinal-1]
            attr={k.decode():v.decode() for k,v in ATTR.findall(m['attrs'])}
            require(unescape(m['lit'].decode()).strip().casefold()==word and attr.get('hw')==q['word'] and
                    attr.get('pos')==q['source_pos'] and attr.get('c5')==c5 and '-' not in c5 and c5!='NP0',
                    'typed contextual location mismatch')
            require(ledger[lineno]==(doc_map[doc],word.encode(),count),'original ledger location mismatch')
            if partial:
                require(literal[doc][word]==count,'exact target wordform count disagrees')
    print(json.dumps({'whole_document_bags_rechecked':0 if partial else len(docs),
                     'docs_rechecked_on_exact_disjoint_literal_controls':len(docs) if partial else 0,
                     'strict_source_contexts':sum(len(q['frozen_xml_offsets']) for q in d['rows']),
                     'approved_original_set_reopened':True,'sense_frequency_claimed':False},sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
