"""One physical pass per German source. Aggregate rows are not sense-level IPM."""
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

EXPECTED = {'deu_lemma_rank_word_ipm_corrected.json': 'ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a', 'dlexdb.lemma.cleaned_ipm6.json': '250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4', 'hermit_2018_de_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json': '9a316d6dbba603f5765ff05f088a553aad4a15bd68a9fb70191290ff6e3278d2', 'sorted.de.lemma.unigrams.cleaned_recommended_min100_ipm6.json': '3f2ff24991667137c9b7b656d1572c435e236b15e900b9bd3aefbf36265bd289'}

def run(queue, folder):
    data=Path(queue).read_bytes()
    if hashlib.sha256(data).hexdigest()!='b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015':
        raise ValueError('unexpected physical residual manifest')
    normalize=lambda s:unicodedata.normalize('NFC',s).casefold()
    target={}
    for x in map(json.loads,data.splitlines()):
        if x['language']!='de':continue
        word=x['reference'].split('\t')[0]
        if normalize(word) not in target:target[normalize(word)]={'word':word,'scopes':[],'per_source':{}}
        target[normalize(word)]['scopes'].append(x['scope_key'])
    if len(target)!=6 or sum(len(a['scopes']) for a in target.values())!=7:
        raise ValueError('unexpected residual cardinality')
    source_meta={}
    for path in sorted(Path(folder).glob('*.json')):
        raw=path.read_bytes()
        contents=json.loads(raw)
        digest=hashlib.sha256(raw).hexdigest()
        if EXPECTED.get(path.name)!=digest:raise ValueError('frequency source bytes changed')
        source_meta[path.name]={'sha256':digest,'rows':len(contents)}
        for dst in target.values():dst['per_source'][path.name]=[]
        for rank,rec in contents.items():
            for head,ipm in rec.items():
                key=normalize(head)
                if key in target:
                    target[key]['per_source'][path.name].append({'rank':int(rank),'head':head,'aggregate_IPM':ipm})
    if len(source_meta)!=4:raise ValueError('exactly four complete files required')
    return {'scopes':list(target.values()),'source_meta':source_meta,'typed_ipm_written':0,
            'missing_is_not_zero':True,'exact_rank_dominance_proved':False}

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),sort_keys=True,indent=2,ensure_ascii=False))
