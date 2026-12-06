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
    doc_map={}
    for name,tag in (('bnc-exact-independent-document-control-links','document_identity'),
                     ('bnc-all-lexical-word-identical-document-controls','matched_bags')):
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
    for name,content in xml.items():
        require({w:n for w,n in tokens(content).items() if w not in IGNORE}==
                {w:n for w,n in bags[doc_map[name]].items() if w not in IGNORE},
                'full document identity failed: '+name)
    by_doc={x:{m[1].decode():list(TAG.finditer(m[0])) for m in SENT.finditer(content)} for x,content in xml.items()}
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
    print(json.dumps({'whole_document_bags_rechecked':len(docs),
                     'strict_source_contexts':sum(len(q['frozen_xml_offsets']) for q in d['rows']),
                     'approved_original_set_reopened':True,'sense_frequency_claimed':False},sort_keys=True))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
