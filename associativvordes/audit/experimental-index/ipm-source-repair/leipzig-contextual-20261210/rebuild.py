#!/usr/bin/env python3
"""Rebuild Leipzig German lemma IPM from the original sentence corpus.

This is a new reproducible EXPERIMENTAL annotation of the same original corpus,
not the unrecovered June 2026 stemmer, not an independent frequency source,
not a sense allocation, and not an authorized production replacement.
No source frequency is copied from the old list to a new lemma.
"""
import argparse,collections as C,decimal,gzip,hashlib,io,json,math,os,platform,sys,tarfile,unicodedata
from pathlib import Path
from importlib.metadata import version
import spacy
from spacy.tokens import Doc
D=decimal.Decimal; Q=D('.000001')
RAW='ea90ece2b164b47f5f9916d6d14a748b9ad87ab15111036b8710acc009d09505'
WORDS='b3f172d9ce14752852e0eaefa4c472efe73a710725c0a9bac7ad7073cf22cb3c'
APPROVED='ff4cc4c96a64f4b66496b028c723527b6d54f749be30c46b8370af3425f7632a'
STEM='deu_mixed-typical_2011_1M'
UD_COMMIT='02f0333fe0a87d4faa83a6352ad5b2b4a1c8b991'
MODEL='de_core_news_sm'
def need(v,msg):
    if not v:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def J(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def norm(s):return unicodedata.normalize('NFC',s)
def eligible(s):return norm(s).isalpha()
def ipm(n,den):
    return (D(n)*D(1000000)/D(den)).quantize(Q,rounding=decimal.ROUND_HALF_UP)
def write_json(p,x):p.write_text(J(x)+'\n',encoding='utf-8')
def gzlines(p,rows):
    with p.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in rows:g.write((J(x)+'\n').encode('utf-8'))
def ud_sentences(path):
    sent=[]
    with path.open(encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                if sent:yield sent;sent=[]
                continue
            if line.startswith('#'):continue
            r=line.rstrip('\r\n').split('\t')
            if len(r)==10 and r[0].isdigit():
                sent.append((r[1],r[2],r[3]))
        if sent:yield sent
def eval_ud(nlp,path):
    total=C.Counter();correct=C.Counter();by=C.defaultdict(C.Counter);byok=C.defaultdict(C.Counter)
    examples=[]
    for gold,doc in zip(ud_sentences(path),nlp.pipe((Doc(nlp.vocab,words=[z[0] for z in g]) for g in ud_sentences(path)),batch_size=128),strict=True):
        need(len(doc)==len(gold),'UD pretokenized alignment')
        for (w,lem,pos),t in zip(gold,doc,strict=True):
            if not eligible(w) or lem=='_' or pos=='_':continue
            pred=norm(t.lemma_); ref=norm(lem)
            flags={'lemma_case_sensitive':pred==ref,'lemma_lowercase':pred.lower()==ref.lower(),'upos':t.pos_==pos,
                   'joint_lemma_lowercase_upos':pred.lower()==ref.lower() and t.pos_==pos}
            for k,ok in flags.items():
                total[k]+=1;correct[k]+=int(ok);by[pos][k]+=1;byok[pos][k]+=int(ok)
            if not flags['lemma_lowercase'] and len(examples)<60:examples.append([w,lem,pos,t.lemma_,t.pos_])
    need(total['lemma_lowercase']>10000,'UD test census unexpectedly small')
    def scores(c,t):return {k:dict(correct=c[k],total=n,accuracy=c[k]/n) for k,n in sorted(t.items())}
    return dict(commit=UD_COMMIT,file_sha256=sha(path),scope='public UD test diagnostic; overlap with model training not excluded; no tuning',
                overall=scores(correct,total),by_gold_upos={k:scores(byok[k],v) for k,v in sorted(by.items())},error_examples=examples)
def smoke(nlp):
    gold=[('Heute arbeitet sie.','Heute','heute'),('Allerdings ist das anders.','Allerdings','allerdings'),
          ('Er findet das Buch.','findet','finden'),('Wir waren dort.','waren','sein'),
          ('Die Kinder werden älter.','werden','werden'),('Die Verletzungen heilen.','Verletzungen','Verletzung'),
          ('Sie ist besonders vorsichtig.','besonders','besonders')]
    def once():
        out=[]
        for (s,w,lemma),d in zip(gold,nlp.pipe((x[0] for x in gold),batch_size=16),strict=True):
            t,=(t for t in d if t.text==w)
            out.append(dict(sentence=s,form=w,expected=lemma,predicted=t.lemma_,upos=t.pos_,pass_=norm(t.lemma_).lower()==lemma.lower()))
        return out
    a=once();need(a==once(),'nondeterministic smoke run')
    return a
def read_inputs(a):
    need(sha(a.original)==RAW and sha(a.approved)==APPROVED,'original corpus/old approved SHA lock')
    surfaces=C.Counter(); whitespace=C.Counter()
    words_hash=None;sentence_hash=None;rows=0;sentence_rows=0;seen=set()
    # Read safe named members directly, never extract the publisher archive.
    with tarfile.open(a.original,'r:gz') as t:
        members={m.name:m for m in t.getmembers() if m.isfile()}
        w=STEM+'/'+STEM+'-words.txt';s=STEM+'/'+STEM+'-sentences.txt'
        need(w in members and s in members,'original word and sentence inventory')
        raw=t.extractfile(w).read();words_hash=hashlib.sha256(raw).hexdigest()
        need(words_hash==WORDS,'published word inventory lock')
        for line in raw.decode('utf-8').split('\n'):
            if not line:continue
            i,form,n=line.split('\t');n=int(n);need(n>0,'publisher count')
            surfaces[form]+=n;rows+=1
        need((rows,sum(surfaces.values()))==(510064,7883994),'original word inventory census')
        h=hashlib.sha256()
        with t.extractfile(s) as f,a.sentences.open('w',encoding='utf-8',newline='\n') as g:
            for b in f:
                h.update(b);line=b.decode('utf-8').rstrip('\r\n')
                i,sep,txt=line.partition('\t')
                need(sep and i.isdigit() and i not in seen and txt,'sentence identity')
                seen.add(i);sentence_rows+=1
                whitespace.update(txt.split());g.write(txt+'\n')
        sentence_hash=h.hexdigest()
    # The publisher's 1M label is a sampling designation, not an exact
    # record count assertion. The original archive is SHA-pinned, every
    # physical record was parsed with a unique ID, and the member is hashed.
    print('LEIPZIG_NATIVE_CENSUS',J(dict(rows=sentence_rows,sentences_sha256=sentence_hash,word_rows=rows,word_mass=sum(surfaces.values()))),flush=True)
    need(sentence_rows==len(seen) and sentence_rows>0,'complete native sentence member census')
    intersection=sum((surfaces&whitespace).values());delta=sum((surfaces-whitespace).values())+sum((whitespace-surfaces).values())
    old=json.loads(a.approved.read_bytes(),parse_float=D)
    old_by={w:v for r in old.values() for w,v in r.items()}
    need(len(old)==len(old_by)==356443,'old approved list census')
    old_den=6434732
    old_counts={w:int((D(v)*old_den/1000000).quantize(D('1'),rounding=decimal.ROUND_HALF_UP)) for w,v in old_by.items()}
    need(sum(old_counts.values())==old_den and all(ipm(n,old_den)==old_by[w] for w,n in old_counts.items()),'old approved integer scale')
    return surfaces,whitespace,old_by,dict(archive_sha256=RAW,words_sha256=words_hash,sentences_sha256=sentence_hash,
        publisher_word_rows=rows,publisher_token_mass=sum(surfaces.values()),sentence_rows=sentence_rows,
        whitespace_token_mass=sum(whitespace.values()),whitespace_native_intersection=intersection,whitespace_native_L1=delta,
        old_approved_sha256=APPROVED,old_denominator=old_den,old_lemma_keys=len(old))
def run(a):
    need(not a.out.exists(),'output exists')
    a.out.mkdir(parents=True)
    a.sentences=a.out.parent/'leipzig-sentences.txt'
    need(not a.sentences.exists(),'scratch sentences file exists')
    raw,ws,old,meta=read_inputs(a)
    nlp=spacy.load(MODEL,exclude=['parser','ner','senter'])
    need(version('spacy')=='3.8.7' and nlp.meta['version']=='3.8.0','model/runtime version lock')
    need('lemmatizer' in nlp.pipe_names,'lemmatizer unavailable')
    nlp.max_length=4_000_000
    smoke_results=smoke(nlp);ud=eval_ud(nlp,a.ud)
    # Use contextual native sentences, preserve the original document lines.
    # No lowercasing before contextual analysis; lowercase only the legacy
    # aggregate, and keep the typed case-sensitive counts separately.
    # Alphabetic tokens are the eligible token units, consistent with the
    # approved list's alphabetic-key convention. No removal of rare lemmas.
    # New tokenizer's denominator is measured, not reused from the old stemmer.
    typed=C.Counter();trans=C.Counter();unresolved=C.Counter();alltok=C.Counter();eligible_forms=C.Counter()
    sample=[]
    n_sent=0;den=0;total_tokens=0;excluded=C.Counter()
    with a.sentences.open(encoding='utf-8') as f:
        for doc in nlp.pipe((x.rstrip('\n') for x in f),batch_size=256,n_process=1):
            n_sent+=1
            for t in doc:
                if t.is_space:continue
                total_tokens+=1
                if not eligible(t.text):
                    kind='punctuation' if t.is_punct else 'numeric' if t.like_num else 'other_nonalphabetic'
                    excluded[kind]+=1
                    continue
                den+=1;surface=norm(t.text);eligible_forms[surface]+=1;pos=t.pos_ or 'X';lem=norm(t.lemma_)
                if not lem or not eligible(lem) or pos=='X':
                    unresolved[(surface,pos,lem)]+=1
                    continue
                typed[(lem,pos)]+=1;trans[(surface,lem,pos)]+=1
            if n_sent%100000==0:print('LEIPZIG_PROGRESS',n_sent,den,flush=True)
    need(n_sent==meta['sentence_rows'] and den>0,'complete context annotation')
    need(sum(typed.values())+sum(unresolved.values())==den and sum(trans.values())==sum(typed.values()),'no token loss or duplicate assignment')
    need(total_tokens==den+sum(excluded.values()),'eligible/excluded conservation')
    # One event can contribute to one predicted lemma and POS only.
    flat=C.Counter()
    for (lem,pos),n in typed.items():flat[lem.lower()]+=n
    need(sum(flat.values())==sum(typed.values()),'flat aggregation conservation')
    # No invented frequency for unresolved tokens. Exact counts here are
    # counts of model annotations, not human-gold semantic frequencies.
    order=sorted(flat.items(),key=lambda z:(-z[1],z[0]))
    with (a.out/'deu_lemma_rank_word_ipm_contextual_experimental.json').open('w',encoding='utf-8') as f:
        f.write('{\n')
        for j,(w,n) in enumerate(order,1):
            f.write(json.dumps(str(j))+':{'+json.dumps(w,ensure_ascii=False)+':'+str(ipm(n,den))+'}'+(',' if j<len(order) else '')+'\n')
        f.write('}\n')
    gzlines(a.out/'typed-lemma-counts.jsonl.gz',(dict(lemma=l,upos=p,count=n,IPM=str(ipm(n,den))) for (l,p),n in sorted(typed.items())))
    gzlines(a.out/'surface-lemma-assignment-counts.jsonl.gz',(dict(form=w,lemma=l,upos=p,count=n) for (w,l,p),n in sorted(trans.items())))
    gzlines(a.out/'unresolved-token-counts.jsonl.gz',(dict(form=w,upos=p,proposed_lemma=l,count=n) for (w,p,l),n in sorted(unresolved.items())))
    gzlines(a.out/'eligible-surface-counts.jsonl.gz',(dict(form=w,count=n) for w,n in sorted(eligible_forms.items())))
    # Read-only comparison with all actual canonical German lexeme identities.
    import sqlite3
    c=sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',('de/deu_lemma_rank_word_ipm_corrected.json',)).fetchone()==(APPROVED,),'canonical source identity')
    rows=[];by=C.Counter()
    for i,w,lo,hi in c.execute("SELECT lexeme_id,word,ipm_lower,ipm_upper FROM ipm_lexeme_source WHERE source_id='de/deu_lemma_rank_word_ipm_corrected.json' ORDER BY lexeme_id"):
        k=norm(w).lower();n=flat.get(k,0)
        # The exact typed counts are retained in the separate file. Legacy
        # lowercased homograph totals are explicitly diagnostic only.
        row=dict(lexeme=i,word=w,old_IPM=[lo,hi],annotated_lowercase_head_count=n,
                 annotated_lowercase_head_IPM=str(ipm(n,den)),source_replacement_authorized=False,
                 sense_IPM_certified=False,annotation_absence_not_gold_zero=(n==0))
        rows.append(row)
        if hi is None:
            by['prior_unbounded']+=1
            by['prior_unbounded_with_positive_model_annotation']+=bool(n)
        if n:by['canonical_rows_with_positive_annotation']+=1
    write_json(a.out/'canonical-comparison.json',rows)
    watch='heute heut allerdings allerding besonders besonder finden find findet sein werden werd verletzung verletz groß gross'.split()
    controls={w:dict(old_IPM=str(old[w]) if w in old else None,contextual_count=flat.get(w,0),contextual_IPM=str(ipm(flat.get(w,0),den))) for w in watch}
    dep=json.loads(a.environment.read_text())
    res=dict(source=STEM,source_metadata=meta,spacy_version=version('spacy'),model_name=MODEL,model_meta=nlp.meta,
        enabled_pipeline=nlp.pipe_names,python=platform.python_version(),environment=dep,ud_diagnostic=ud,smoke=smoke_results,
        annotation_denominator=den,total_token_count=total_tokens,excluded_by_kind=dict(excluded),
        predicted_lemma_tokens=sum(typed.values()),unresolved_eligible_tokens=sum(unresolved.values()),typed_lemma_keys=len(typed),flat_lemma_keys=len(flat),
        rounded_IPM_total=str(sum((ipm(n,den) for n in flat.values()),D(0))),canonical_comparison=dict(by),
        control_comparison=controls,model_annotations_not_gold=True,sense_IPM_certified=False,
        historical_transform_reproduced=False,source_replacement_authorized=False,production_changed=False,global_certified=False,complete=False)
    write_json(a.out/'receipt.json',res)
    a.sentences.unlink()
    print('LEIPZIG_RECEIPT',J({k:v for k,v in res.items() if k not in ('model_meta','environment','ud_diagnostic','smoke')}),flush=True)
    print('LEIPZIG_UD',J(ud['overall']),flush=True)
    print('LEIPZIG_SMOKE',J(smoke_results),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('original','approved','ud','base','environment','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
