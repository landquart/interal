#!/usr/bin/env python3
"""Replay physically anchored national morphology clusters; preserve memberships/rank."""
import argparse, base64, json, os, re, shutil, sqlite3, subprocess, tempfile, unicodedata
from pathlib import Path
from attach_v12_documentary_evidence import Parse,sha
from build_pinned_national_source_cache import SOURCE_PINS
from integrate_national_competitor_evidence import load,aligned_source,proof_rows
from reconcile_national_formation import canon,digest,require
from verify_pinned_national_cache import verify_cache

BASE={'less':'77afc0d130e592c10823a21fde1265d8961430094af60c68b7621e9d59388878',
      'cond':'a6a50cea94e07174e6aa256c49adc65e04be5c6652146fd19867332e02c8904f'}
FILES={
 'native_en':('reviewed-english-v18-indexed-shared-first-event-competitor-proof.jsonl','13622cb0770ff1f801d7847374b6da0e6ddd84431fbc88dc92e617c80b8d3bab'),
 'historical_en':('reviewed-english-v18-historical-pivots-competitor-proof.jsonl','d4a6cbb5cb8217270b46371a59d8b3775808d8720c4ce8882bd9d13f5eb7f121'),
 'forms_en':('reviewed-english-v18-form-and-spelling-scope-observations.jsonl','4f816227724cc17d4a1a3921e3e7e0236cf3651307bfdc1b7e052f8371bc0a1e'),
 'native_de':('de-v18-largest-native-clusters-exact-proofs.jsonl','82b283647f7784dd0d62cfd07a0c34efea00ea5ce91970a353da05a819ce3649'),
 'primary_de':('de-v18-sec-struct-primary-clusters-exact-proofs.jsonl','b4c07a7002870d9dd64dd70b3ea6ee53a0b9b8a1cd284297a117b5208745a1e1'),
}
CACHES={'en':'c01bad09b1abb91fcaf065cef9355fdc0d3187fa9471cbac8e23cf55a289d0ac',
        'de':'7f7cd483659a497cb008d2c5210e0aaff288c70028460d4fc9a8886aee8babc7'}
TABLE='stage643_v21_indexed_national_morphology'
NORMS={
    'voc':('lateinisch vocalis','littera vocalis','vocalis'),
    'sal':('salata für: insalata','insalare'),
    'port':('importare','Einfuhr'),
    'ced':('processus','Gerichtsverfahren'),
    'loc':('localis','Lokal'),
    'scrib':('Schrift','scriptum'),
    'sec':('sector','secare'),
    'struct':('structura','Struktur')
}
def nlatin(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn').replace('u','v')
def normalized_head(d,e):
    return (d['lang_code'],d['word'],d['pos'])==(e['language'],e['word'],e['pos'])
def en_sense(d,e):
    k=e['source']['slot'];q=d['senses']
    if not normalized_head(d,e) or not 0<=k<len(q):return None
    h=q[k]
    if h.get('id')!=e['dictionary_sense'] or h.get('glosses')!=e['dictionary_glosses']:return None
    return h
def historical(d,e):
    h=en_sense(d,e);s=e['historical_recipient_edge']
    if h is None or h.get('alt_of') or h.get('form_of'):return False
    return (d.get('etymology_text') or '').splitlines()[-1]==s and bool(re.search(r'(?<!\w)'+re.escape(nlatin(e['historical_pivot']))+r'(?!\w)',nlatin(s)))
def forms(d,e):
    h=en_sense(d,e)
    if h is None:return False
    field='form_of' if e['relation']=='inflection' else 'alt_of'
    return h.get(field)==e['literal_source_relation'] and any(x['word']==e['related_head'] for x in h[field])
def de_frozen(cache,e):
    if not e['frozen_readings']:return []
    require(e['frozen_source']['sha256']==SOURCE_PINS['de'],'German dictionary snapshot changed')
    anchors=[]
    for a in e['frozen_readings']:
        line=a['frozen_head_line']; r=cache[line]; b=base64.b64decode(r['raw_base64'],validate=True)
        require(sha(b)==r['raw_sha256']==a['raw_sha256'] and r['source_sha256']==SOURCE_PINS['de'],'German source line changed')
        d=json.loads(b); require(normalized_head(d,e),'German word/POS drift')
        j=d['senses'][a['slot']]
        require(all(j.get(k)==v for k,v in a['sense'].items()) and not j.get('form_of') and not j.get('alt_of'),
                'German exact source reading differs')
        anchors.append(dict(line=line,slot=a['slot'],raw_sha256=sha(b),source_sha256=r['source_sha256']))
    return anchors
def read_url(sources,u):
    p=sources/(sha(u.encode())+'.raw')
    if not p.is_file():return None
    b=p.read_bytes()
    if b.startswith(b'%PDF'):
        page=u.partition('#page=')[2]
        cmd=['pdftotext']
        if page.isdigit():cmd+=['-f',page,'-l',page]
        try:t=subprocess.check_output([*cmd,'-layout',str(p),'-'],stderr=subprocess.DEVNULL).decode(errors='replace')
        except subprocess.CalledProcessError:
            try:t=subprocess.check_output(['pdftotext','-layout',str(p),'-'],stderr=subprocess.DEVNULL).decode(errors='replace')
            except subprocess.CalledProcessError:return None
    else:
        z=Parse();z.feed(b.decode(errors='replace'));t=' '.join(z.body)
    t=' '.join(t.replace('\u00ad','').split())
    return sha(b),t
def same_content(s,word):
    s=unicodedata.normalize('NFKC',s).casefold()
    return word.casefold() in s or re.sub(r'-\s*','',word.casefold()) in re.sub(r'-\s*','',s)
def get_de_sources(e,src,reads,mem):
    sources=[]
    fam=e['family'].rsplit(':',1)[-1]
    require(fam in NORMS,'unknown base evidence family')
    for u in e['shared_base_sources']:
        if u not in mem:mem[u]=read_url(src,u)
        q=mem[u]
        if q and any(same_content(q[1],x) for x in NORMS[fam]):
            sources.append(dict(url=u,source_sha256=q[0],proves='shared source locus'))
    if not sources:return None
    if not reads:
        heads=[]
        for u in e['additional_exact_source_locators']:
            if u not in mem:mem[u]=read_url(src,u)
            q=mem[u]
            if q and same_content(q[1],e['word']):heads.append(dict(url=u,source_sha256=q[0],proves='exact scoped head locus'))
        if not heads:return None
        sources.extend(heads)
    return sources

def replay(home,lane,out,exclude_files):
    h=home/'national'; p=h/'live-v20'/f'{lane}.sqlite'
    require(not out.exists() and digest(p)==BASE[lane],'base or output changed')
    f=h/'first-cycle'; c=h/'sealed-source-cache'
    raws={}
    for k,(name,sha0) in FILES.items():
        path=f/name;require(digest(path)==sha0,'reviewed morphology packet changed: '+name);raws[k]=list(load(path))
    # Preserve different readings: no source-based negative spreading.
    for e in raws['native_en']:e['dictionary_sense_slot']=e['source']['slot']
    et={l:[] for l in ('native_en','historical_en','forms_en')}
    # Native notes must reproduce the published source statement exactly;
    # normalizations here do not create or alter any etymology.
    raw_en={v['line']:v for v in load(c/'en-physical-rows.jsonl.gz')}
    withheld=[]
    for e in raws['native_en']:
        v=raw_en.get(e['source']['line'])
        if v:
            d=json.loads(base64.b64decode(v['raw_base64'],validate=True))
            e['national_edge']=(d.get('etymology_text') or '').rsplit('\n',1)[-1]
        if v and aligned_source(d,e):et['native_en'].append(e)
        else:withheld.append(dict(word=e['word'],kind='native_en',reason='no exact frozen template match'))
    for e in raws['historical_en']:
        if e['word']=='modificate' and 'Back-formation' in e['historical_recipient_edge']:
            withheld.append(dict(word=e['word'],sense=e['dictionary_sense'],kind='historical_en',
                          reason='comparison to Romance forms is not the English donor link; actual route needs modification')) 
            continue
        et['historical_en'].append(e)
    et['forms_en']=raws['forms_en']
    for k,validate in [('native_en',aligned_source),('historical_en',historical),('forms_en',forms)]:
        verify_cache(c/'en-physical-rows.jsonl.gz',CACHES['en'],et[k],'en',validate)
    require(digest(c/'de-physical-rows.jsonl.gz')==CACHES['de'],'invalid German sealed cache')
    cache={q['line']:q for q in load(c/'de-physical-rows.jsonl.gz')}
    oldq=home/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
    q=list(load(oldq))
    published_old={(v['family'],v['language'],v['word'].casefold()) for x in exclude_files for v in load(x)}
    original={(x['model'],x['reference'],sha(canon(x).encode())) for x in q if x['kind']=='external'}
    outrows={}; sources={}
    def append(k,e,source,kind):
        require(k not in outrows,'double counted exact evidence')
        outrows[k]=e|dict(classification=kind,provenance=source,frequency_changed=False,membership_admitted=False,
                          rank_mutated=False,other_readings_remain_open=True)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        native=proof_rows(db,et['native_en'],q,lane,published_old)
        for k,r in native.items():
            l=next(x for x in r['exact_competitor_links'] if x['projection']==lane and x['reference']==k[1] and x['model']==k[0])
            val=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(k[0],)).fetchone()[0]
            rs=json.loads(val)['recorded_competitors']
            require(sha(val.encode())==l['pool_sha256'] and rs[l['source_rank_ordinal']]==l['source_rank_record']
                    and l['source_rank_record'][:2]==['external',k[1]],'native ENG comparison changed')
            append(k,r,r['source'],'same_first_event_native_template')
        for kind in ('historical_en','forms_en'):
            for r in et[kind]:
                if (r['family'],'en',r['word'].casefold()) in published_old:continue
                for l in r['exact_competitor_links']:
                    if l['projection']!=lane:continue
                    m,ref=l['model'],l['reference']
                    require(ref==r['word']+'\t'+r['pos'] and m==r['target_model'],'English relation scope mismatch')
                    val=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
                    comp=json.loads(val)
                    require(sha(val.encode())==l['pool_sha256'] and comp['recorded_competitors'][l['rank_ordinal']]==l['row']
                            and l['row'][:2]==['external',ref],'exact English pool row changed')
                    if kind=='historical_en':
                        for j in r['existing_model_component_attestations'][lane]:
                            row=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                                              on b.membership_id=m.id where m.id=?''',(j['scope'],)).fetchone()
                            require(row and row[:2]==(j['sense'],m) and sha(row[2].encode())==j['base_hash'],'first-event basis drift')
                    append((m,ref,r['dictionary_sense']),r,r['source'],
                           'documented_named_historical_pivot' if kind=='historical_en' else 'scoped_form_of_or_alternate_spelling')
        for k in ('native_de','primary_de'):
            for x in raws[k]:
                if x['lane']!=lane:continue
                if (x['family'],'de',x['word'].casefold()) in published_old:continue
                m,ref=x['model'],x['exact_typed_reference']
                require(ref==x['word']+'\t'+x['pos'] and (m,ref,x['worklist_digest']) in original,'German typed original relation mismatch')
                val=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
                rank=json.loads(val)
                require(sha(val.encode())==x['confirmed_current_rank_record_sha256'] and
                        any(z[0]==ref for z in rank['open_external_competitors']),'German proof-scoped comparison changed')
                if x['word']=='Bindevokal':
                    withheld.append(dict(word=x['word'],mode=m,kind=k,
                        reason='selected frozen slot names the stem vowel; the offered explanation defines a distinct linking use'))
                    continue
                fr=de_frozen(cache,x)
                src=get_de_sources(x,h/'v21-proof',fr,sources)
                if src is None:
                    withheld.append(dict(word=x['word'],mode=m,kind=k,reason='complete frozen plus external dictionary/locus not retrieved'))
                    continue
                tag=('culinary_base_confirmed_first_prefix_still_subject_to_distinct_donor_routes' if x['family']=='et11:family:sal'
                     else 'compound_base_and_exact_scope_observed')
                append((m,ref,'de-scoped-native:'+x['word']),x,dict(frozen=fr,primary=src),tag)
    require(outrows,'no scoped evidence')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?)',[(*k,canon(outrows[k])) for k in sorted(outrows)])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    import collections
    stats=collections.Counter((v['language'],v['classification']) for v in outrows.values())
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),predecessor_queue_sha256=digest(oldq),
               counts={':'.join(k):v for k,v in sorted(stats.items())},held=withheld,
               checked_source_hashes={u:v[0] for u,v in sorted(sources.items()) if v},
               membership_or_rank_changes=0,all_prior_exclusions_unchanged=True)
    out.with_suffix('.json').write_text(canon(result)+'\n')
    print(canon(result))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);p.add_argument('--exclusions',type=Path,nargs='+',required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.exclusions)
