#!/usr/bin/env python3
"""High-precision proposals for Interal's English frequency pipeline.

Inputs: (FORM, LEMMA, UPOS, XPOS, FEATS, SPACE, START, END) tuples per sentence.
Changes are separate exact expected-old records. Never mutate input or retokenize.
"""
from __future__ import annotations

FORM, LEMMA, UPOS, XPOS, FEATS, SPACE, START, END=range(8)
HOST_PRON=frozenset({'i','you','he','she','it','we','they','who','what','that','there'})
DO_BE_HAVE=frozenset({'do','does','did','am','is','are','was','were','be','have','has','had'})
MODALS=frozenset({'can','could','would','should','will','shall','may','might','must','ought'})
NEG_HOST=MODALS|DO_BE_HAVE|{'ca','wo','sha'}
BES_S_HOST=frozenset({'he','she','it','that','who','what','there'})
HAD_ONLY=frozenset({'been','gone','seen','taken','given','known','gotten','written','spoken','broken','chosen','eaten','driven','stolen','fallen','risen','forgotten'})
SAW_ATTR=frozenset({'circular','reciprocating','coping','jig','miter','mitre','panel','band','table','scroll','hand','hack'})
LEAF_ADJ=frozenset({'green','red','brown','yellow','fallen','dead','autumn','dried','fresh','young'})
LEMMA_BASE_QC={
    'by_all_no_means': ('means','NOUN'),
    'saw_as_tool': ('saw','NOUN'),
    'leaves_as_foliage': ('leaf','NOUN'),
    'saw_witness_object': ('see','VERB'),
}
CORE_RULES=frozenset({'contract_negation','contract_modal_stem','fixed_aux_clitic','s_being','s_been','d_distinct_participle','d_have_infinitive','possessive_clitic','existential_there','lets_hortative'})
LEXICAL_RULES=frozenset(LEMMA_BASE_QC)
RULES=CORE_RULES|LEXICAL_RULES

def clitic(form: str) -> str:
    return form.casefold().replace('\u2019', "'").replace('\u2018', "'").replace('\u02bc', "'")

def attached(left,right) -> bool:
    # Multiword tokens whose analyzer only provides shared span are not treated as exact.
    if left is None or right is None: return False
    if isinstance(left[END],int) and isinstance(right[START],int):
        return left[END]==right[START] and left[START]<left[END] and right[START]<right[END]
    return (left[SPACE] is False or left[SPACE]=='') and bool(left[FORM] and right[FORM])

def proposals(tokens, *, doc_id, sentence_id=None, enabled=CORE_RULES, include_confirmations=False):
    """Stable token_index is one-based INSIDE the provided sentence; preserve doc/sent IDs."""
    n=len(tokens); low=[clitic(t[FORM]) for t in tokens]
    for i, t in enumerate(tokens):
        if len(t)!=8: raise ValueError(f'bad token tuple at {i+1}')
        l=low[i-1] if i>0 else None; r=low[i+1] if i+1<n else None
        l2=low[i-2] if i>=2 else None; r2=low[i+2] if i+2<n else None
        lt=tokens[i-1] if i>0 else None; rt=tokens[i+1] if i+1<n else None
        current=low[i]; tag=t[XPOS]; nt=rt[XPOS] if rt else None
        linked=attached(lt,t)
        rule=None; target=None
        if current=="n't" and l in NEG_HOST and linked:
            rule,target='contract_negation',('not','PART')
        elif current in ('ca','wo','sha') and r=="n't" and attached(t,rt):
            rule,target='contract_modal_stem',({'ca':'can','wo':'will','sha':'shall'}[current],'AUX')
        elif linked and current in ("'m","'re","'ll") and l in HOST_PRON:
            # Distinct spellings with an attached, existing pronoun host. No repair of segmentation.
            rule,target='fixed_aux_clitic',({"'m":'be',"'re":'be',"'ll":'will'}[current],'AUX')
        elif linked and current=="'ve" and l in (HOST_PRON|MODALS) and nt=='VBN':
            rule,target='fixed_aux_clitic',('have','AUX')
        elif linked and current=="'s" and l in BES_S_HOST and r=='being' and nt=='VBG':
            rule,target='s_being',('be','AUX')
        elif linked and current=="'s" and l in BES_S_HOST and r=='been' and nt=='VBN':
            rule,target='s_been',('have','AUX')
        elif linked and current=="'d" and l in HOST_PRON and r in HAD_ONLY and nt=='VBN':
            rule,target='d_distinct_participle',('have','AUX')
        elif linked and current=="'d" and l in HOST_PRON and r=='have' and nt=='VB' and i+2<n and tokens[i+2][XPOS]=='VBN':
            rule,target='d_have_infinitive',('would','AUX')
        elif linked and tag=='POS' and lt[UPOS] in ('NOUN','PROPN') and (current=="'s" or (current=="'" and l.endswith('s') and rt and (rt[UPOS] in ('NOUN','PROPN') or (rt[UPOS]=='ADJ' and i+2<n and tokens[i+2][UPOS]=='NOUN')))):
            # Independent apostrophe case follows the Penn possessive decision, not a naked quote.
            rule,target='possessive_clitic',("'s",'PART')
        elif current=='there' and tag=='EX' and r in {'is','are','was','were','has','have','had','seems','appears',"'s","'re"} and rt[UPOS] in {'AUX','VERB'} and i+2<n and tokens[i+2][UPOS] in {'DET','PRON','NUM','NOUN','ADJ','AUX','PART'}:
            rule,target='existential_there',('there','PRON')
        elif current=="'s" and linked and l=='let' and i<=1 and rt and rt[XPOS]=='VB':
            rule,target='lets_hortative',('we','PRON')
        elif current=='leaves' and ((l in LEAF_ADJ and l2 in {'the','these','those','some','many','several'}) or (l in {'these','those','several'} and r in {'are','were','have','fall','fell'})):
            rule,target='leaves_as_foliage',('leaf','NOUN')
        elif current=='saw' and l in SAW_ATTR and l2 in {'a','the','this','that','his','her','my','your','their'}:
            rule,target='saw_as_tool',('saw','NOUN')
        elif current=='saw' and l in {'i','he','she','we','they'} and r in {'him','them','us','it','me'} and nt=='PRP':
            rule,target='saw_witness_object',('see','VERB')
        elif current=='means' and l in {'all','no','any'} and l2=='by':
            rule,target='by_all_no_means',LEMMA_BASE_QC['by_all_no_means']

        if rule is None or rule not in enabled or target is None: continue
        if target==(t[LEMMA],t[UPOS]) and not include_confirmations: continue
        yield {
            'doc_id':doc_id,
            'sentence_id':sentence_id,
            'token_index':i+1,
            'form':t[FORM],
            'start':t[START],
            'end':t[END],
            'expected_old':{'lemma':t[LEMMA],'upos':t[UPOS]},
            'replace':{'lemma':target[0],'upos':target[1]},
            'rule':rule,
        }

def apply_exact_patches(tokens, patches, *, doc_id, sentence_id=None):
    """Return copy with an already-approved set; reject stale, conflicting or foreign patches."""
    result=list(tokens); seen=set()
    for change in patches:
        index=change['token_index']-1
        if not (0<=index<len(tokens)) or index in seen or change['doc_id']!=doc_id or change['sentence_id']!=sentence_id:
            raise ValueError(f'wrong, overlapping, or foreign patch at {index+1}')
        t=tokens[index]
        expected=change['expected_old'];target=change['replace']
        if (t[FORM],t[START],t[END],t[LEMMA],t[UPOS]) != (change['form'],change['start'],change['end'],expected['lemma'],expected['upos']):
            raise ValueError(f'stale patch at {index+1}')
        result[index]=tuple(t[:LEMMA])+(target['lemma'],target['upos'])+tuple(t[XPOS:])
        seen.add(index)
    return result
