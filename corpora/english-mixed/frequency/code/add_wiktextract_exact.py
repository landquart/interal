#!/usr/bin/env python3
"""Add conservatively vetted, exact English Wiktextract lexical-head support (no POS changes)."""
import argparse,collections,hashlib,json,os,sqlite3
from pathlib import Path
from urllib.parse import quote
import audit_stage5_final as rules
import stage1_build as base

SOURCE='wiktextract-en-2026-10-01'
REFERENCE_URL='https://kaikki.org/dictionary/English/index.html'
GZIP_SHA='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
BASE_SHA='a08364f9a6ff4f20ed3d01920d891793a8ca574b2b31811395e6a477f70712a1'
CONFLICT=('proper','short','short_sense','redirect','auxiliary_usage','unmapped_pos','form','alternate','misspelling')

def integrate(old,proj,rec,out,report):
    if base.strong(old)!=BASE_SHA:raise ValueError('baseline OEWN/UniMorph/EWT snapshot changed')
    if out.exists():raise ValueError('effective evidence exists; preserve a frozen input')
    m=json.loads(rec.read_bytes())
    if m['source']['source_sha256']!=GZIP_SHA or m['sqlite_sha256']!=base.strong(proj) or m['schema']!='kaikki-exact-en-upos-1':raise ValueError('wrong public extraction snapshot')
    wanted=','.join('?'*len(CONFLICT))
    where=' OR '.join("instr(','||e.class||',',?)>0" for _ in CONFLICT)
    query=f"""SELECT h.word,h.upos,h.source_line FROM exact_headwords h
       JOIN ambiguity aa USING(word)
       WHERE aa.upos_count=1 AND NOT EXISTS
       (SELECT 1 FROM entries e WHERE e.word=h.word AND ({where}))
       ORDER BY h.word,h.upos"""
    if len(wanted)!=2*len(CONFLICT)-1:raise RuntimeError('invalid class policy')
    c=sqlite3.connect('file:'+str(old.resolve())+'?mode=ro&immutable=1',uri=True)
    s=sqlite3.connect('file:'+str(proj.resolve())+'?mode=ro&immutable=1',uri=True)
    out.parent.mkdir(exist_ok=True,parents=True);tmp=out.with_suffix('.tmp')
    if tmp.exists():raise ValueError('partial effective evidence already exists')
    d=sqlite3.connect(tmp);c.backup(d);d.execute('pragma synchronous=FULL')
    c.close()
    drop=collections.Counter(); classes=collections.Counter();digest=hashlib.sha256();added=0
    d.execute('create table supplement_provenance (lexeme text, upos text, source_line int, source_url text, primary key (lexeme,upos)) without rowid')
    with d:
        for l,p,id in s.execute(query,tuple(','+token+',' for token in CONFLICT)):
            if l!=rules.key(l) or not rules.lexical_form(l) or p not in rules.LEX or p not in rules.OPEN|{'INTJ','DET','ADP','PRON','PART'}:
                drop['outside_exact_uncased_compatible_lemma_key']+=1;continue
            if len(l)==1 and l not in ('a','i'):
                drop['single_character_without_safe_policy']+=1;continue
            if d.execute("select 1 from headwords where lemma=? and upos=? and layer in ('lexical','function') and evidence_class in ('dictionary_headword','attested_lexical','attested_function') limit 1",(l,p)).fetchone():
                drop['same_pair_already_supported']+=1;continue
            uri='https://en.wiktionary.org/wiki/'+quote(l,safe='')+'#English'
            d.execute('insert into headwords values(?,?,?,?,?,?)',(l,p,SOURCE,uri,'lexical' if p in rules.OPEN else 'function','dictionary_headword'))
            d.execute('insert into supplement_provenance values(?,?,?,?)',(l,p,id,uri))
            digest.update(base.dump([l,p,id,uri]).encode()+b'\n')
            classes[p]+=1;added+=1
    if not added or d.execute('pragma quick_check').fetchone()[0]!='ok':raise ValueError('empty or invalid supplemental dictionary')
    d.close();s.close();tmp.replace(out)
    x={'source_release_url':REFERENCE_URL,'source_archive_sha256':GZIP_SHA,'dictionary_snapshot_projection_sha256':m['sqlite_sha256'],'baseline_evidence_sha256':BASE_SHA,
       'effective_evidence_sha256':base.strong(out),'semantic_lexical_entries_sha256':digest.hexdigest(),'eligible_additional_supported_lemma_pos':added,'additional_support_by_UPOS':dict(classes),'not_duplicated_or_admitted':dict(drop),
       'scope':'Exact lowercase English word + compatible affirmative context POS only; no independent POS/lemmatization corrections or exclusions inferred from dictionary alone.',
       'priority':'Exclude entries having an unresolved name, abbreviation, redirect, auxiliary, form-only, alternate, unsupported mapping or misspelling use. Existing exact evidence retained.',
       'license':{'dataset':'Wiktionary English October 2026 via Kaikki Wiktextract','type':'CC BY-SA 4.0','url':'https://creativecommons.org/licenses/by-sa/4.0/','attribution':'English Wiktionary contributors; adapted from Kaikki.org English structured export and Wiktextract (Tatu Ylonen). No dictionary glosses included.'}}
    base.put_json(report,x);print(base.dump(x),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for f in ('baseline','projection','receipt','out','report'):a.add_argument('--'+f,type=Path,required=True)
    x=a.parse_args();integrate(x.baseline,x.projection,x.receipt,x.out,x.report)

