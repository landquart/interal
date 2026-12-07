#!/usr/bin/env python3
"""Verify exact dictionary rows in batch and attach evidence without admission or ranking."""
import argparse, collections, gzip, hashlib, json, os, re, shutil, sqlite3, tempfile
from pathlib import Path
from reconcile_national_formation import canon, digest, require

STATUS='documented_same_first_event_for_exact_dictionary_reading'
# Pinned POS full_scan.MODEL_ALIASES, independently supported by
# audit_latin_model_aliases.py: Latin vērus -> vērāx, 12419 and 12420.
ALIASES={'stage643:model:ver:en:latin-pivot:uerax':'stage643:model:ver:en:latin-pivot:verax'}
def canonical_model(m):
    return ALIASES.get(m,m)
def load(p):
    op=gzip.open if str(p).endswith('.gz') else open
    with op(p,'rt',encoding='utf-8') as f:
        yield from map(json.loads,f)

def aligned_source(entry,r):
    expected_form={'adv':('-ly',),'adj':('-ist',),'noun':('-ness','-er','-ity','-ism','-ist')}
    if entry.get('lang_code')!='en' or entry.get('word')!=r['word'] or entry.get('pos')!=r['pos']:
        return False
    senses=entry.get('senses',[])
    if 'dictionary_sense_slot' in r:
        slot=r['dictionary_sense_slot']
        if type(slot) is not int or not (0<=slot<len(senses)) or sum(s.get('id')==r['dictionary_sense'] for s in senses)!=1:
            return False
    else:
        if len(senses)!=1: return False
        slot=0
    s=senses[slot]
    if s.get('id')!=r['dictionary_sense'] or s.get('glosses')!=r['dictionary_glosses'] or s.get('form_of') or s.get('alt_of'):
        return False
    et=(entry.get('etymology_text') or '').rsplit('\n',1)[-1]
    if et!=r['national_edge']: return False
    base=r['base']['word']
    local=r.get('published_template_local_analysis')
    if local is not None:
        if len(local)!=2 or local.count(base)!=1 or not all(local): return False
        if not re.fullmatch(r'(?:[Ff]rom )?'+re.escape(local[0])+r' \+ '+re.escape(local[1])+r'\.?',et): return False
        for t in entry.get('etymology_templates',[]):
            a=t.get('args',{})
            if t.get('name') in {'compound','affix','af','suffix','suf','prefix','pre','ety'} and a.get('1')=='en' and list(local) in [[a.get('2'),a.get('3')],[a.get('3'),a.get('4')]]:
                return True
        return False
    return any(re.fullmatch(r'(?:[Ff]rom )?'+re.escape(base)+r' \+ '+re.escape(need)+r'\.?',et) is not None
               for need in expected_form.get(r['pos'],()))

def prove_source(dictionary,records):
    h=digest(dictionary)
    grouped=collections.defaultdict(list)
    for r in records:
        require(r['source']['sha256']==h and r['source']['size']==dictionary.stat().st_size,'input source checksum')
        lineno=r['source']['line']
        require(type(lineno) is int and lineno>0,'bad location')
        grouped[lineno].append(r)
    remaining=set(grouped)
    if not remaining: return h
    with gzip.open(dictionary,'rb') as f:
        for i,b in enumerate(f,1):
            if i not in remaining: continue
            entry=json.loads(b); dh=hashlib.sha256(b.rstrip(b'\r\n')).hexdigest()
            for r in grouped[i]:
                require(r['source']['raw_sha256']==dh and aligned_source(entry,r),'unverified source line '+str(i))
            remaining.remove(i)
            if not remaining: break
    require(not remaining,'source offsets past EOF')
    return h

def proof_rows(c,records,queues,lane,exclusions):
    orig=collections.defaultdict(list)
    for q in queues:
        orig[q['model'],q['reference']].append(q)
    out={}
    for r in records:
        require(r['status']==STATUS and r['language']=='en','unsupported evidence rule')
        b=r['base']; word=r['word']; fam=r['family']
        if (fam,'en',word.casefold()) in exclusions:
            continue
        m=c.execute("""select m.language,m.family,m.sense_id,i.word,b.model_id,m.payload from membership m
                       join lexical_identity i on m.lexeme_id=i.id join binding b on m.id=b.membership_id where m.id=?""",(b['id'],)).fetchone()
        require(m and tuple(m[:5])==('en',fam,b['sense'],b['word'],r['target_model']) and
                b['model']==r['target_model'],'missing exact active base '+b['id'])
        p=json.loads(m[-1])
        require(hashlib.sha256(m[-1].encode()).hexdigest()==b['membership_payload_sha256'][lane] and
                p.get('documented_first_component')==b['first_component'] and p.get('gloss')==b['gloss'],
                'inexact predecessor proof '+b['id'])
        for li in r['exact_competitor_links']:
            if li['projection']!=lane: continue
            # Only the existing exact Latin alias is allowed. Check that the
            # canonical rank already includes this base; don't rewrite IDs.
            if li['model']!=r['target_model']:
                if canonical_model(li['model'])!=canonical_model(r['target_model']): continue
                rank=c.execute('select payload from stage643_model_rank where model=?',(canonical_model(li['model']),)).fetchone()
                require(rank and any(x['word']==b['word'] for x in json.loads(rank[0])['documented_candidates']),
                        'missing alias witness in canonical rank')
            ref=li['reference']; expected=word+'\t'+r['pos']
            require(ref==expected,'POS or spelling conflict '+ref)
            q=[v for v in orig[li['model'],ref] if v['kind']=='external' and v['family']==fam and
                v['language']=='en' and any(o.get('word')==word for o in v['possible_origins'])]
            require(len(q)==1,'ambiguous or missing exact queue edge '+ref)
            item=r|{'verified_queue_link':q[0], 'admitted':False, 'frequency_changed':False,
                    'other_senses_excluded_or_decided':False}
            k=li['model'],ref,r['dictionary_sense']
            require(k not in out,'duplicate exact evidence link')
            out[k]=item
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('database',type=Path);p.add_argument('lane',choices=['less','cond'])
    p.add_argument('packet',type=Path);p.add_argument('queue',type=Path)
    p.add_argument('dictionary',type=Path);p.add_argument('receipt',type=Path)
    p.add_argument('--exclusions',type=Path,nargs='+',required=True)
    p.add_argument('--apply',type=Path);p.add_argument('--append',action='store_true')
    p.add_argument('--pinned-english-cache',type=Path);p.add_argument('--cache-sha');a=p.parse_args()
    records=list(load(a.packet))
    cache=None
    if a.pinned_english_cache:
        require(a.cache_sha,'cache hash required')
        from verify_pinned_national_cache import verify_cache
        cache=verify_cache(a.pinned_english_cache,a.cache_sha,records,'en',aligned_source)
        src=cache['source_sha256']
    else:
        src=prove_source(a.dictionary,records)
    exclusions={(q['family'],q['language'],q['word'].casefold()) for f in a.exclusions for q in load(f)}
    queues=list(load(a.queue))
    with sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True) as db:
        rows=proof_rows(db,records,queues,a.lane,exclusions)
    result={'dictionary_sha256':src,'database_input_sha256':digest(a.database),
            'proof_packet_sha256':digest(a.packet),'queue_sha256':digest(a.queue),'lane':a.lane,
            'exact_evidence_links':len(rows),'unique_heads':len({v['word'] for v in rows.values()}),
            'unique_senses':len({v['dictionary_sense'] for v in rows.values()}),
            'memberships_changed':0,'ranks_changed':0,'frequencies_changed':0}
    if cache: result['pinned_documentary_cache']=cache
    if a.apply:
        require(not a.apply.exists(),'output exists')
        with tempfile.TemporaryDirectory(dir=a.apply.parent) as tmp:
            dst=Path(tmp)/'index.sqlite'
            shutil.copyfile(a.database,dst)
            with sqlite3.connect(dst) as c:
                c.execute('begin immediate')
                existing=c.execute("select 1 from sqlite_schema where name='stage643_national_competitor_evidence'").fetchone()
                require((existing is not None)==a.append,'explicit append mode required for pre-existing evidence')
                if not a.append:
                    c.execute('create table stage643_national_competitor_evidence(model text,reference text,sense text,payload text not null,primary key(model,reference,sense)) without rowid')
                c.executemany('insert into stage643_national_competitor_evidence values(?,?,?,?)',
                              [(*k,canon(rows[k])) for k in sorted(rows)])
                c.commit()
                require(c.execute('pragma quick_check').fetchall()==[('ok',)],'invalid output')
            os.replace(dst,a.apply)
        result['database_output_sha256']=digest(a.apply)
    a.receipt.write_text(canon(result)+'\n')

if __name__=='__main__': main()
