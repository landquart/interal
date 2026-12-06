"""Reopen the frozen native FR lexicon at each approved lexical head."""
import gzip
import hashlib
import json
from pathlib import Path
import sys
from restore_stage643_locked_projection import canon, require, sha
from verify_stage643_exact_frequency_increment import rows

def verify(raw, packet):
    expected='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
    require(sha(raw)==expected,'wrong original French dictionary edition')
    wants={}
    entries=rows(packet)
    require(entries,'no reviewed corpus rows')
    for entry in entries:
        require(entry['language']=='fr' and not entry['sense_IPM_certified'],'non-French or sense frequency claim')
        head,=entry['dictionary_heads']
        require(head['source_sha256']==expected and head['word']==entry['word'],'moved dictionary locus')
        l=head['line']
        require(l not in wants or wants[l]==head,'conflicting dictionary line')
        wants[l]=head
    seen={}
    with gzip.open(raw,'rb') as f:
        for i,b in enumerate(f,1):
            if i not in wants: continue
            h=wants[i]
            require(hashlib.sha256(b).hexdigest()==h['raw_line_sha256'],'dictionary row drift')
            a=json.loads(b)
            s=[{'slot':i,'gloss':x.get('glosses',[]),'form_of':x.get('form_of',[])} for i,x in enumerate(a.get('senses',[]))]
            require(a.get('lang_code')=='fr' and (a['word'],a.get('pos'),s)==(h['word'],h['pos'],h['exact_slots']),
                    'wrong gloss slots, word, or part of speech')
            seen[i]=(h['word'],h['raw_line_sha256'])
            if len(seen)==len(wants):break
    require(len(seen)==len(wants)==len({entry['lexeme'] for entry in entries}),'unchecked native lexical head')
    return {'schema':'stage643-fr-native-lexical-source-reopen/1','original_dictionary_sha256':expected,
            'exact_lexical_heads':len(seen),'line_hashes':seen,'packet_sha256':sha(packet),
            'verified_sense_frequencies':0,'catalogue_or_membership_mutations':0}
if __name__=='__main__':
    raw,packet,out=map(Path,sys.argv[1:])
    out.write_text(canon(verify(raw,packet))+'\n')
