#!/usr/bin/env python3
"""Stage 5: orthography-aware English headword evidence, separate expected-old patches, accountable occurrence classification.
Outputs positional patches and unreleased forms are private. Public reporting uses aggregate reasons only.
"""
from __future__ import annotations
import argparse,collections,concurrent.futures,hashlib,io,json,multiprocessing as mp,os,re,sqlite3,time,unicodedata
from pathlib import Path
import zstandard as zstd
import stage1_build as b
import english_context_patches as en

LEX=frozenset('ADJ ADP ADV AUX CCONJ DET INTJ NOUN PART PRON SCONJ VERB'.split())
OPEN=frozenset('ADJ ADV NOUN VERB'.split())
POS_PROVIDER=frozenset('NOUN ADJ ADV VERB AUX ADP DET INTJ PART PRON SCONJ CCONJ'.split())
NONREAL=frozenset('PUNCT SYM'.split())
CLOSED=LEX-OPEN
CLITIC=frozenset({"'s"})
PAT=re.compile(r"^[A-Za-z\u00C0-\u024F\u1E00-\u1EFF]+(?:[-'][A-Za-z\u00C0-\u024F\u1E00-\u1EFF]+)*$")
AUX_OVERRIDE_RULES=tuple(sorted({'contract_negation','contract_modal_stem','fixed_aux_clitic','s_been','s_being','d_distinct_participle','d_have_infinitive','possessive_clitic','by_all_no_means'}))
LEXICON=None
WITH_PATCHES=None
ALLOW_DIRECT=frozenset({'dictionary_headword','attested_lexical','attested_function'})
GOOD_MORPH=frozenset({"attested_and_paradigm","paradigm_confirmed_headword"})
CONVENTIONS={'lemma_key':'NFC, lower case, apostrophe and typographic hyphen normalized; UK/US spelling, exotic and word-formation forms not merged',
             'denominator':'all annotated UD word occurrences except PUNCT and SYM; includes names, digits and unknown lexical candidates; never renormalized',
             'numerator':'dictionary-confirmed eligible lemma + POS; excluded names/NUM/X/PUNCT/SYM separated; kept rare and singletons; unknowns not false zeros',
             'pos':'chosen most frequent observed confirmed UPOS; ties report all tied classes; the main JSON uses the dominant UPOS frequency instead of attributing other parts of speech to it; across-POS sum separately kept in TSV',
             'lexicon':'OEWN dictionary heads, exact UD-attested common/function heads, verified inflection evidence and pinned Wiktionary eligible English heads. UniMorph without separate headword evidence does not establish a new headword. Contextual POS/lemma otherwise preserved.',
             'case_policy':'cased dictionary entries alone do not automatically support a lowercase common head; do not aggregate a PROPN occurrence with the common homograph',
             'ambiguity':'no split of senses; ambiguous competing compatible lemmas held out pending context; explicit Typo=Yes with no evidence for the changed surface is held in its own category; ordinary dictionary absence is not a typo'}

def key(x):return unicodedata.normalize('NFC',x).strip().lower().translate(str.maketrans({'’':"'",'‘':"'",'‐':'-','‑':'-'}))
def lexical_form(x):return bool(type(x) is str and (x in CLITIC or (1<=len(x)<=64 and PAT.fullmatch(x))))
def folded(i):return int(hashlib.sha256(('en-mixed-2026-fold\0'+i).encode()).hexdigest()[:16],16)%2

class Evidence:
    def __init__(self,path,extra=None):
        d=sqlite3.connect('file:'+str(path.resolve())+'?mode=ro&immutable=1',uri=True);d.execute('pragma temp_store=memory')
        heads=collections.defaultdict(set);supplement=collections.defaultdict(set);form=collections.defaultdict(set); good=collections.defaultdict(set)
        for l,p,src,lay,cl in d.execute('select lemma,upos,source,layer,evidence_class from headwords'):
            k=key(l)
            if p not in LEX or not lexical_form(k) or cl not in ALLOW_DIRECT:continue
            if lay not in ('lexical','function') and k!='i':continue
            if src=='ewt218' and p in OPEN and len(k)==1 and k not in ('a','i'):continue
            (supplement if src.startswith('wiktextract-en-') else heads)[(k,p)].add(src)
        for f,l,p,src,lay,cl in d.execute('select surface,lemma,upos,source,layer,evidence_class from inflections'):
            a,k=key(f),key(l)
            if p not in LEX or not lexical_form(a) or not lexical_form(k) or (k,p) not in heads or lay not in ('lexical','function'):continue
            if cl in ('attested_lexical','attested_function') or cl in GOOD_MORPH:
                form[(a,p)].add(k)
                if cl in GOOD_MORPH:good[(a,p)].add(k)
        if extra is not None:
            with extra.open() as f:
                for ln in f:
                    if not ln.strip() or ln.startswith('#') or ln.startswith('lemma\t'):continue
                    l,p,u,r=ln.rstrip('\n').split('\t');k=key(l)
                    if p in LEX and lexical_form(k) and 'en.wiktionary.org/' in u and r.isdigit():heads[(k,p)].add('wiktionary')
        self.primary_heads=frozenset(heads)
        for q,sr in supplement.items():heads[q].update(sr)
        self.heads=heads;self.forms=form;self.attested=good

def classification(t,ev):
    f,l,p,x,m,sp,a,z=t
    if p in NONREAL:return '_',p,'nonword_'+p
    k=key(l)
    if p not in LEX:return '_',p,'outside_'+p
    if l in ('', '_'):return '_',p,'missing_model_lemma'
    if 'Foreign=Yes' in m:return '_',p,'foreign_flag'
    if not lexical_form(k):return '_',p,'not_lexical_key'
    if 'Typo=Yes' in m and key(f)!=k and k not in ev.forms.get((key(f),p),()):return k,p,'orthographic_typo_unresolved'
    if p in OPEN and len(k)==1 and k!='a':return k,p,'ambiguous_one_character'
    have=ev.heads.get((k,p),())
    if not have:return k,p,'unconfirmed_head_or_pos'
    f0=key(f);al=ev.forms.get((f0,p),())
    if f0!=k and al and k not in al:
        # Supplemental headword evidence cannot override or broaden the already frozen morphology.
        if all(src.startswith('wiktextract-en-') for src in have):return k,p,'unconfirmed_head_or_pos'
        return k,p,'unresolved_inflection_conflict'
    return k,p,'observed_dictionary_head'
def noun_nns_witness(t,ev):
    f,l,p,x,m,sp,a,z=t
    if p!='NOUN' or x!='NNS' or 'Foreign=Yes' in m or len(f)<3 or not f.islower() or not f.isalpha():return None
    fk,lk=key(f),key(l)
    morphology_heads=getattr(ev,'primary_heads',ev.heads)
    if (lk,p) in morphology_heads or (fk,p) in morphology_heads:return None
    aa=ev.forms.get((fk,'NOUN'),())
    if len(aa)!=1:return None
    target=next(iter(aa))
    return target if target!=lk and target in ev.attested.get((fk,p),()) and (target,p) in morphology_heads else None

def patches(sent,i,j,ev,enable):
    before=sent;after=list(before); applied=[]
    if enable:
        applied=list(en.proposals(before,doc_id=i,sentence_id=j,enabled=enable))
        after=en.apply_exact_patches(before,applied,doc_id=i,sentence_id=j)
    # Strictly separate frozen context rules from dictionary evidence; only activated after tested representatively.
    if 'plural_dictionary_witness' in enable:
        for j0,t in enumerate(after):
            nl=noun_nns_witness(t,ev)
            if nl is not None:
                after[j0]=list(t);after[j0][1]=nl
                applied.append(dict(doc_id=i,sentence_id=j,token_index=j0+1,form=t[0],start=t[6],end=t[7],expected_old={'lemma':t[1],'upos':t[2]},replace={'lemma':nl,'upos':t[2]},rule='plural_dictionary_witness'))
    return after,applied

def process_one(src,stage5,counts_path,r,identity):
    block=r['block'];sha=r['annotation_sha256']; p=src/f'annotations-{block:04d}.jsonl.zst'
    meta=stage5/f'st5-{block:04d}.json'
    if meta.exists():
        r0=json.loads(meta.read_text())
        if r0['inputs_signature']!=identity or r0['stage4_sha256']!=sha:raise ValueError('bad resumed patch inputs')
        for k in ('patch','counts'):
            pp=(stage5 if k=='patch' else counts_path)/r0[k]['filename'];h=b.strong(pp)
            if r0[k]['sha256']!=h:raise ValueError('bad resumed package')
        return r0
    if b.strong(p)!=sha:raise ValueError('annotation shard content mismatch')
    patch_file=stage5/f'patches-{block:04d}.jsonl.zst';counter_file=counts_path/f'counts-{block:04d}.jsonl.zst'
    tmp=patch_file.with_suffix('.part'); c=collections.Counter();stat=collections.Counter();before=collections.Counter();rules=collections.Counter();per=collections.Counter(); ids=hashlib.sha256();sums=collections.Counter()
    z=zstd.ZstdCompressor(level=7,write_checksum=True)
    with zstd.open(tmp,'wb',cctx=z) as w:
        for d in b.zlines(p):
            k=d['id'];ids.update(k.encode()+b'\n');src0=d['source'];g=d['genre'];fold=folded(k);stat['documents']+=1
            for j,sent in enumerate(d['sentences'],1):
                ret,pt=patches(sent,k,j,LEXICON,WITH_PATCHES)
                for xy in pt:
                    rules[xy['rule']]+=1;w.write(b.dump(xy).encode()+b'\n')
                for i,(t0,t) in enumerate(zip(sent,ret,strict=True),1):
                    l,p0,status=classification(t,LEXICON)
                    n=t0[2] not in NONREAL
                    if n!=(p0 not in NONREAL):raise ValueError('patch changed denominator')
                    c[(src0,g,fold,l,p0,status)]+=1
                    if t0[1:3]!=t[1:3]:
                        a,q,xx=classification(t0,LEXICON);before[(src0,g,fold,a,q,xx)]-=1;before[(src0,g,fold,l,p0,status)]+=1
                    if n:stat['denominator']+=1;per[(src0,g,fold)]+=1
                    stat['tokens']+=1;stat[status]+=1
    if ids.hexdigest()!=r['all_ids_sha256'] or stat['documents']!=r['have_docs'] or stat['tokens']!=r['annotated_tokens']:raise ValueError('patch document/word reconciliation')
    tmp.replace(patch_file)
    alt=counter_file.with_suffix('.part')
    with zstd.open(alt,'wb',cctx=z) as w:
        for k,count in sorted(c.items()):w.write(b.dump([*k,count]).encode()+b'\n')
    alt.replace(counter_file)
    res={'block':block,'inputs_signature':identity,'stage4_sha256':sha,'id_sequence_sha256':ids.hexdigest(),
      'denominator_by_source_genre_fold':[[*kk,v] for kk,v in sorted(per.items())],'post_totals':dict(stat),'count_changes_by_context_rule':dict(rules),
      'total_applied_reversible_changes':sum(rules.values()),'numerator_status_distribution_change':dict(collections.Counter({})),
      'patch':{'filename':patch_file.name,'sha256':b.strong(patch_file)},'counts':{'filename':counter_file.name,'sha256':b.strong(counter_file)},'num_counter_rows':len(c)}
    changes=collections.Counter()
    for (_,_,_,_,_,cl),n in before.items():changes[cl]+=n
    res['numerator_status_distribution_change']={x:v for x,v in changes.items() if v}
    b.put_json(meta,res)
    return res

def start(evd,extra,rules):
    global LEXICON, WITH_PATCHES
    LEXICON=Evidence(evd,extra);WITH_PATCHES=frozenset(rules)

def cli():
    p=argparse.ArgumentParser()
    p.add_argument('--annotations',type=Path,required=True);p.add_argument('--patches',type=Path,required=True);p.add_argument('--counts',type=Path,required=True)
    p.add_argument('--lexicon',type=Path,required=True);p.add_argument('--extra-heads',type=Path);p.add_argument('--workers',type=int,default=2);p.add_argument('--watch',action='store_true');p.add_argument('--required-blocks',type=int);p.add_argument('--rules',nargs='*',default=[])
    x=p.parse_args();a=x.annotations;out=x.patches;x.counts.mkdir(exist_ok=True,parents=True);out.mkdir(exist_ok=True,parents=True)
    if not set(x.rules)<=set(AUX_OVERRIDE_RULES)|{'plural_dictionary_witness'}:raise ValueError('rule must be explicitly tested and selected')
    if x.watch and not x.required_blocks:raise ValueError('watch needs exact expected end')
    lock={'lexicon_sha256':b.strong(x.lexicon),'extra_lexicon_sha256':b.strong(x.extra_heads) if x.extra_heads else None,'rules':sorted(x.rules),
       'implementation_sha256':{Path(__file__).name:b.strong(Path(__file__)),Path(en.__file__).name:b.strong(Path(en.__file__))},
       'annotation_signature':json.loads((a/'engine-lock.json').read_text())['content_signature'],'policies':CONVENTIONS}
    l=b.HASH(b.dump(lock).encode())
    b.put_json(out/'stage5-lock.json',dict(lock,signature=l))
    done={}
    with concurrent.futures.ProcessPoolExecutor(x.workers,initializer=start,initargs=(x.lexicon,x.extra_heads,x.rules),mp_context=mp.get_context('fork')) as pool:
        while True:
            pending=[]
            for pp in sorted(a.glob('annotations-*.json')):
                r=json.loads(pp.read_text())
                if r['block'] in done:continue
                if r['signature']!=lock['annotation_signature']:raise ValueError('annotation configurations mixed')
                pending.append(r)
            fs={pool.submit(process_one,a,out,x.counts,r,l):r['block'] for r in pending}
            for f in concurrent.futures.as_completed(fs):
                q=f.result();k=q['block'];done[k]=q
                print(b.dump({'stage':5,'block':k,'ready':len(done),'total':x.required_blocks,'adjustments':q['total_applied_reversible_changes'],'den':q['post_totals']['denominator']}),flush=True)
            if not x.watch or len(done)==x.required_blocks:break
            if len(done)>x.required_blocks:raise ValueError('unapproved extra blocks')
            time.sleep(20)
    if x.required_blocks and len(done)!=x.required_blocks:raise ValueError('stage not closed')
    c=collections.Counter();rr=collections.Counter()
    for r in done.values():c.update(r['post_totals']);rr.update(r['count_changes_by_context_rule'])
    b.put_json(out/'stage5-manifest.json',dict(stage=5,inputs=lock,signature=l,blocks=len(done),totals=c,context_patch_counts=rr,blocks_sha256={i:{'counts':z['counts']['sha256'],'patch':z['patch']['sha256'],'annotation':z['stage4_sha256']} for i,z in sorted(done.items())}))
if __name__=='__main__':cli()
