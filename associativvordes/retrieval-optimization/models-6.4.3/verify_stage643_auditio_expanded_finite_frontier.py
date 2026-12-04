"""Finite two-language source inventory for auditio spellings and exact etymology cues."""
import argparse, gzip, hashlib, json, math, re, sqlite3, unicodedata as U
from pathlib import Path
from collections import Counter, defaultdict

BASE='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
HEAD='5a198f696117e87462e5fb062bb91faa4d5dd56f'
REG='d051d75873793cecaa5f912da2672ec30f39138651e207b4e91fe2f741d1fe45'
CFG='d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
OLD={'localized-auditio-model-horizon':'2ad347c975fa8f8b71b7bd2bfcd7b6fd03f375714876ffa8eb69c3c07584f4a5',
     'auditio-approved-morphology-horizon':'c40b07c06bbf3ec4731ddea7e31deb1e88af9599526078a3ea2b12c76d4e030d'}
DICS={'es-native':('206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1',1019825),
'it-native':('075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80',805088),
'es-supplement':('b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427',814137),
'it-supplement':('edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63',624122)}
ANCHORS={'es':('audición','et11:membership:695',19.11716006676182),
         'it':('audizione','et11:membership:710',30.72016257383991)}
CUE=re.compile(r'(?<!\w)(?:auditio(?:nem|nis)?|audition|audicion|audizion[ei])(?!\w)')
STEMS={'es':re.compile('audicion'), 'it':re.compile('audizion')}
WEIGHT={'normative':.3,'subtitles':.3,'web':.3,'mixed':.1}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def verify(path,key):
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=key:
            raise ValueError(f'wrong immutable artifact: {path.name}')

def zl(path,key):
    raw=gzip.decompress(path.read_bytes())
    if digest(raw)!=key:
        raise ValueError(f'wrong raw export: {path.name}')
    return [json.loads(line) for line in raw.splitlines()]

def fold(txt):
    return ''.join(c for c in U.normalize('NFD',txt.casefold()) if not U.category(c).startswith('M'))

def target_spell(lang,txt):
    return bool(STEMS[lang].search(fold(txt)))

def upper_from_hits(word,hits,src):
    if any(w!=word for _,w,_ in hits):
        return None
    if hits:
        return math.fsum(v for _,_,v in hits)
    if src['coverage']=='full':
        return 0
    if src['coverage']=='truncated':
        return src.get('cutoffIpm')
    return None

def f_upper(obs,sources):
    by=defaultdict(list)
    for k,v in obs.items():
        by[sources[k]['category']].append(v)
    weighted=0
    tot=math.fsum(WEIGHT[k] for k in by)
    for k,vals in by.items():
        hi=None if None in vals else math.fsum(vals)/len(vals)
        val=100 if hi is None else min(100,100*math.log1p(hi)/math.log(301))
        weighted+=WEIGHT[k]/tot*val
    return min(weighted,100)

def scan_dict(path,kind,dict_hits):
    lang=kind[:2]
    h,c=DICS[kind]; verify(path,h); i=0
    with gzip.open(path,'rb') as f:
        for i,b in enumerate(f,1):
            # All matching forms/cues must include ASCII 'aud' in the pinned texts.
            if b'aud' not in b.lower():
                continue
            q=json.loads(b); w=q.get('word')
            if q.get('lang_code')!=lang or q.get('pos') not in ('noun','adv','adj','verb') or not w:
                continue
            t=q.get('etymology_text') or q.get('etymology_texts') or []
            t=' '.join(t) if isinstance(t,list) else t
            cues=sorted(set(CUE.findall(fold(t))))
            if not cues and not target_spell(lang,w):
                continue
            slots=[j for j,s in enumerate(q.get('senses',[])) if s.get('glosses') and not s.get('alt_of') and not s.get('form_of')]
            relations=sorted(set((field,tgt.get('word','')) for slot in q.get('senses',[]) for field in ('alt_of','form_of')
                for tgt in slot.get(field,[]) if isinstance(tgt,dict) and tgt.get('word')))
            dict_hits[lang,w].append(dict(edition=kind,line=i,raw_sha256=digest(b),pos=q['pos'],
                 independent_lexical_slots=slots,explicit_surface_relations=relations,exact_etymology_cues=cues,spelling_pattern=target_spell(lang,w)))
    if c is not None and c!=i:
        raise ValueError('incomplete pinned dictionary scan')
    return {'sha256':h,'lines':i}

def run(work,replay,base,repo,original,supplement,out):
    verify(base,BASE)
    cfg=repo/'frequency-stage-4.7/source-lock.json'; verify(cfg,CFG)
    sources={x['id']:x for x in json.loads(cfg.read_text())['sources'] if x['language'] in ANCHORS}
    previous=set()
    for name,pin in OLD.items():
        previous.update((r['language'],r['word']) for r in zl(work/(name+'.jsonl.gz'),pin))
    chosen=zl(replay/'working-model-registry.jsonl.gz',REG)
    for l,(word,sid,floor) in ANCHORS.items():
        anchor,=[r for r in chosen if r['model']==f'stage643:model:aud:{l}:latin-pivot:auditio']
        inc=anchor['working_representative']; state=anchor['current_observed_frontier']
        if (inc['word'],inc['scope'],inc['F'][0])!=(word,sid,floor) or state['global_inventory_certified']:
            raise ValueError('pinned incumbent or acceptance state drift')
    # No protected package is opened. Query only the development structural records.
    with sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        dev=set(db.execute("SELECT language,word FROM archival_diagnostic WHERE split='development' AND family='et11:family:aud' AND language IN ('es','it')"))
    dictionary_hits=defaultdict(list); dicts={}
    for l in ANCHORS:
        for kind,p in (('native',original/(l+'-native.gz')),('supplement',supplement/(l+'.gz'))):
            d=l+'-'+kind; dicts[d]=scan_dict(p,d,dictionary_hits)
    candidates=previous|{(l,w) for l,w in dev if target_spell(l,w)}|set(dictionary_hits)
    freq=defaultdict(lambda:defaultdict(list)); source_scans={}
    for sid,src in sources.items():
        file=repo/'frequency lists'/sid
        verify(file,src['sha256']); l=src['language']; data=json.loads(file.read_bytes())
        if len(data)!=src['records']:
            raise ValueError('incomplete locked list')
        option=set(fold(w) for la,w in candidates if la==l)
        for rank,rec in data.items():
            (w,value),=rec.items()
            if not(rank.isdigit() and isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0):
                raise ValueError('unexpected frequency row')
            k=fold(w)
            if k in option or target_spell(l,w):
                freq[sid][k].append([rank,w,value])
                if target_spell(l,w):
                    candidates.add((l,w))
        source_scans[sid]={'sha256':src['sha256'],'rows':len(data)}
    report=[]
    different={
      ('it','esaudizione'):{
        'assessment':'documented_separate_exauditio_and_exaudire_branch',
        'latin_noun':'exauditio',
        'latin_base_verb':'exaudire',
        'source_noun':'https://tlio.ovi.cnr.it/voci/018616.htm',
        'source_verb':'https://www.treccani.it/vocabolario/esaudire/',
        'not_a_membership_or_model_assignment':True,
      }
    }
    for l,w in sorted(candidates-previous):
        hits={k:freq[k].get(fold(w),[]) for k,s in sources.items() if s['language']==l}
        hi={k:upper_from_hits(w,r,sources[k]) for k,r in hits.items()}
        fu=f_upper(hi,sources); floor=ANCHORS[l][2]
        locs=dictionary_hits[l,w]
        scope=('documented_distinct_historical_branch' if (l,w) in different and any(x['independent_lexical_slots'] for x in locs)
               else 'independent_lexical_head_needs_editorial_confirmation' if any(x['independent_lexical_slots'] for x in locs)
               else 'only_explicit_surface_relations_in_pinned_dictionaries' if locs and all(x['explicit_surface_relations'] for x in locs)
               else 'corpus_route_without_dictionary_lexical_head')
        report.append(dict(language=l,word=w,presence_in_development_archive=(l,w) in dev,
          source_route_status=scope,documented_distinct_branch=different.get((l,w)),
          source_surface_relation_exclusivity_is_finite=True,
          dictionary_locators=dictionary_hits[l,w],frozen_corpus_matches=hits,per_source_spelling_upper=hi,
          F_upper_spelling_only=fu,incumbent_F_floor=floor,
          strictly_below_only_for_exact_spelling=fu<floor,lexical_head_or_membership_assigned=False))
    result=dict(schema='stage643-auditio-expanded-finite-source-horizon/1',head=HEAD,current_registry_raw_sha256=REG,
        prior_source_domains_and_raw_sha256=OLD,prior_candidates=len(previous),dictionary_scans=dicts,source_scans=source_scans,
        new_source_spellings=len(report),new_counts_by_language=dict(Counter(r['language'] for r in report)),
        new_documented_lexical_locator_count=sum(any(x['independent_lexical_slots'] for x in r['dictionary_locators']) for r in report),
        bounded_strictly_below_incumbent_spelling_only=sum(r['strictly_below_only_for_exact_spelling'] for r in report),
        details_by_new_source_route_status=dict(Counter(r['source_route_status'] for r in report)),
        still_not_lower_bounded_at_spelling_level=sum(not r['strictly_below_only_for_exact_spelling'] for r in report),
        newly_proven_members=0,newly_certified_lexical_intervals=0,
        complete_only_for_pinned_file_query_not_global_inventory=True,
        global_representatives_certified=0,independent_labels_read=False,production_changed=False,rows=report)
    b=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    out.write_bytes(gzip.compress(b,mtime=0))
    print({k:v for k,v in result.items() if k not in ('rows','dictionary_scans','source_scans')},digest(b),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('work','replay','base','repo','original','supplement','out'):
        p.add_argument('--'+n,type=Path,required=True)
    run(**vars(p.parse_args()))
