#!/usr/bin/env python3
"""Pin new scoped German/Russian dictionary evidence without admitting candidates."""
import argparse, base64, json, os, shutil, sqlite3, subprocess, tempfile
from pathlib import Path
from attach_v12_documentary_evidence import Parse, D, sha
from build_pinned_national_source_cache import SOURCE_PINS
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require

BASE={'less':'7bf3c68c446f02449011bdb5a5e01f3302ad27d9e53d825f0a6325726e4bd414','cond':'29daa34e188ca5e11dd60dda560b614bceefbb1a06490bf118bff6c1889ba8b8'}
CACHE={'de':'7f7cd483659a497cb008d2c5210e0aaff288c70028460d4fc9a8886aee8babc7','ru':'338dcc165c99e03493a66ca6a1ce6dc8f36b077ae3a8344de086067b26400d61'}
INPUT={'de':'1857a562c6aea7e922081a20ece3026630c1fc2ac7403f78f411991437e020b9','ru':'32e9b424f88a1ff7e85c4928250a43302e5a5c93c6e1ffb8e823d334d2839383'}
TABLE='stage643_v14_documented_national_comparisons'
GER={
 'Hochvakuum': {'vac'}, 'Vakuumkammer': {'vac'}, 'Vakuumfluktuation': {'vac','flu'},
 'vakuumisoliert': {'vac'}, 'vakuumdicht': {'vac'}, 'aktivisch': {'ag'}, 'passivisch': {'pat'},
}
RU={'фактить':'stage643:model:fac:ru:latin-pivot:factum-nominalization','курсиха':'stage643:model:curr:ru:latin-pivot:cursus'}
RU_SPEC={
 'курсиха': ('https://lexicography.online/etymology/vasmer/%D0%BA/%D0%BA%D1%83%D1%80%D1%81',('«курс обучения»','во втором и третьем — через нем. Kurs','от ср.-лат. cursus')),
 'фактить': ('https://ru.wiktionary.org/wiki/%D1%84%D0%B0%D0%BA%D1%82%D0%B8%D1%82%D1%8C',('только фактить',)),
}
TOKENS={
 'lits-technical-data.pdf': ('Der Tank ist vakuumisoliert.',),
 'DBU-Abschlussbericht-AZ-32537-01.pdf': ('nicht vakuumdicht','Druckanstieg'),
 'Skript_Gesamt_BC_2014-05-07.pdf': ('Hochvakuum (HV)','Ultrahochvakuum (UHV)'),
 'Leseprobe_': ('lat. activus entlehnt','viert zu Aktiv (17. Jh.)'),
 'Vakuum': ('substantiviertes Neutrum von lateinisch vacuus',),
 'Fluktuation': ('lateinisch fluctuatio',),
 'fluctuo': ('v. n. [fluctus]',),
 'tonnenschwere-vakuumkammer': ('Vakuumkammer','Teilchenbeschleuniger'),
 'grunwald-cavity-spectroscopy': ('Vakuumfluktuationen','Hohlraummaterialien'),
 'aktivisch': ('das Aktiv betreffend',),
 'passivisch': ('das Passiv betreffend',),
 'Passiv': ('lateinisch (genus) passivum',),
 'Passiv-Passiva-und-Passivit': ('Leideform des Verbs',),
}
def sources(directory,urls):
    found=[]
    for url,tokens in urls:
        n=sha(url.encode()); page=url.partition('#page=')[2]
        f=directory/(n+('.pdf' if page else '.html'))
        raw=f.read_bytes()
        if page:
            t=subprocess.check_output(['pdftotext','-layout','-f',page,'-l',page,str(f),'-']).decode()
        else:
            p=Parse();p.feed(raw.decode());t=' '.join(p.body)
        t=' '.join(t.replace('\u00ad','').split())
        require(all(s in t for s in tokens),'named source anchor missing '+url+' '+repr(tokens))
        found.append(dict(url=url,source_sha256=sha(raw),document_page=int(page) if page else None,
                          literal_tokens_sha256=[sha(x.encode()) for x in tokens]))
    return found
def with_cache(work,lang,rows):
    f=work/'national/sealed-source-cache'/f'{lang}-physical-rows.jsonl.gz'
    require(digest(f)==CACHE[lang],'unverified national-dictionary physical row cache')
    index={c['line']:c for c in load(f)}
    result=[]
    for x in rows:
        c=index[x['line']];b=base64.b64decode(c['raw_base64'],validate=True);j=json.loads(b)
        require(sha(b)==c['raw_sha256']==x['sha256'] and c['source_sha256']==SOURCE_PINS[lang]
                and (j['word'],j['lang_code'],j['pos'])==(x['word'],lang,x['pos']),'frozen sense scope mismatch')
        for s in x['senses']:
            require(any(s['glosses']==q['glosses'] and (not s.get('id') or s['id']==q.get('id')) for q in j['senses']),
                    'frozen gloss differs')
        result.append(dict(language=lang,line=x['line'],source_sha256=SOURCE_PINS[lang],raw_sha256=sha(b),
                           checked_exact_word_pos_and_gloss=True))
    return result
def baserecord(db,base,lane):
    r=db.execute('''select m.sense_id,i.word,b.model_id,m.payload from binding b join membership m
                    on b.membership_id=m.id join lexical_identity i on m.lexeme_id=i.id where m.id=?''',(base['id'],)).fetchone()
    require(r and tuple(r[:3])==(base['sense'],base['word'],base['model'])
            and sha(r[3].encode())==base['membership_payload_sha256'][lane],'approved base record drift')
    return dict(scope=base['id'],model=base['model'],source_sha256=sha(r[3].encode()),inheritance_limited_to_first_formative=True)

def run(work,lane,out):
    base=work/'national'; prev=base/'live-v13'/f'{lane}.sqlite'
    q=work/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
    require(digest(prev)==BASE[lane] and not out.exists(),'unexpected base or output exists')
    queue={}
    for x in load(q):
        if x['kind']!='external' or x['language'] not in INPUT or not x['reference'] or '\t' not in x['reference']:continue
        queue.setdefault((x['model'],x['reference']),[]).append(x)
    merged={}
    with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
        for lang,fname in [('de','de-vacuum-suffix-exact-proof.json'),('ru','ru-v7-external-remaining-evidence.json')]:
            f=base/'first-cycle'/fname;require(digest(f)==INPUT[lang],'reviewed input packet drift')
            doc=json.loads(f.read_bytes())
            for x in (doc['records'] if lang=='de' else doc):
                w=x['word']
                if w not in (GER if lang=='de' else RU):continue
                links=[y for y in (x['typed_exact_comparison_links'] if lang=='de' else x['exact_competitor_links'])
                       if y['lane']==lane]
                if not links:continue
                if lang=='de':
                    anchors=[(u,next(t for s,t in sorted(TOKENS.items(),key=lambda z:-len(z[0])) if s in u.rstrip('/').rsplit('/',1)[1])) for u in x['source_anchors']]
                    original=x['frozen_head']
                else:
                    anchors=[RU_SPEC[w]]
                    original=x['frozen_heads']
                src=sources(base/'v14-proof',anchors)
                if original:
                    cc=with_cache(work,lang,original)
                else:
                    cc=[]
                for l in links:
                    m,ref=l['model'],l['reference']
                    if lang=='de':
                        fam=m.split(':')[2]
                        require(fam in GER[w],'DE family outside reviewed exact first-formative scopes')
                        for_b=[b for b in x['verified_archive_base'] if b['model']==m]
                        require(len(for_b)==1,'DE base context not pinned')
                        bp=baserecord(db,for_b[0],lane)
                    else:
                        require(m==RU[w] and len(original)==1,'Russian distinct base scope crossed')
                        if w=='фактить':
                            b=db.execute("select b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id='et11:membership:1390'").fetchone()
                            require(b and b[0]==m and 'истинное событие' in json.loads(b[1])['gloss'],'factum verified source scope lost')
                            bp=dict(scope='et11:membership:1390',model=m,source_sha256=sha(b[1].encode()),inheritance_limited_to_first_formative=True)
                        else:
                            bp=dict(independent_academic_kurs_route=True,nautical_scope_3317_not_used=True,
                                    first_formative='historical cursus through German Kurs',typed_IPM_not_transferred=True)
                    require(ref.partition('\t')[0]==w,'imprecise typed reference')
                    o=[v for v in queue.get((m,ref),[]) if v['language']==lang and
                        sha(canon(v).encode())==l['record_sha256'] and
                        any(a.get('word')==w for a in v['possible_origins'])]
                    require(len(o)==1,'original typed link not independently identified')
                    a=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
                    edge=[z for z in json.loads(a[0])['recorded_competitors'] if z[0]=='external' and z[1]==ref]
                    require(len(edge)==1 and edge[0][-1]==o[0]['F_upper'],'current typed competition differs')
                    rec=dict(word=w,language=lang,exact_reference=ref,model_scope=m,source_proofs=src,frozen_source_proofs=cc,
                             base_proof=bp,original_comparison_sha256=l['record_sha256'],current_pool_sha256=sha(a[0].encode()),
                             current_edge=edge[0],rank_changed=False,membership_unchanged=True,frequency_unchanged=True,
                             lexical_identity_joined=False,other_readings_held=True)
                    key=(m,ref,'typed-locus:'+lang+':'+w)
                    require(key not in merged,'duplicate proof link')
                    merged[key]=rec
    require(len(merged)==(10 if lane=='less' else 7),'unexpected exact typed evidence count')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(prev,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(merged[k])) for k in sorted(merged)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),input_packets=INPUT,queue_sha256=digest(q),
                proof_count=len(merged),proven_scope=[merged[k] for k in sorted(merged)],changes_outside_documentary_ledger=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args()
    r=run(a.root,a.lane,a.out/f'{a.lane}.sqlite')
    (a.out/f'{a.lane}.json').write_text(canon(r)+'\n')
    print(canon({k:v for k,v in r.items() if k!='proven_scope'}))
