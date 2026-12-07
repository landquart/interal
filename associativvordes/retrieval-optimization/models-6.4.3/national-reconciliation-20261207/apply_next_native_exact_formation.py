#!/usr/bin/env python3
"""Replay named donor and exact compound scopes, without speculative rivals."""
import argparse,base64,collections,json,os,re,shutil,sqlite3,tempfile
from pathlib import Path
from apply_indexed_national_morphology_clusters import (CACHES,de_frozen,en_sense,historical,read_url,same_content)
from integrate_national_competitor_evidence import aligned_source,load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from verify_pinned_national_cache import verify_cache

BASE={'less':'a0e93b38b13b73c07da93df9b3caadce41ba6d7ba9dfaf41a2efb134dcf735d7',
      'cond':'80ba70ccbaf8e86ddb78114847814ee84ce69fe60bfcd0d647269554695a2955'}
FILES={
 'donor':('reviewed-english-v21-direct-donor-competitor-proof.jsonl','7af5d0e6dec979713ca2b7833d2308301fa736643c5ada0350eed38ca7ee84d3'),
 'compound':('reviewed-english-v21-exact-same-sense-compounds-competitor-proof.jsonl','78482d2fb9e8662c23036ee4269c4fe4b60104ea3e1a09c96dde26d169a4fa25'),
 'de':('de-v21-next-exact-morphology-proofs.jsonl','f924150cfcf63a8ee0cd0a5e2d0c7f20598ed5103bd7a5764130ecded0d48bc0'),
 'de_expanded':('de-v21-expanded-original-historical-proofs.jsonl','4d73231bf405ab30390cd1b952c73329802c14c593b46ab56c5e9ea2cc718685'),
 'en_expanded':('reviewed-english-v21-hold-reviewed-branches-competitor-proof.jsonl','92d8cddceb68d6d5523ad2dacc863c6dc166a3b02540a6b4d0feb44702dbef97'),

}
TOKENS={'st':('stabilis','stabil'),'trah':('tractus',),'frag':('fractura',),'scrib':('schrift',),
        'sec':('sector','kreis'),'rup':('corrumpere','rumpere'),'form':('conformis','forma'),
        'mod':('modernus','moderne'),'ag':('actio','actie'),'pat':('patiens',),'reg':('rector','rectoratus'),'simil':('simulare','simulans'),'volu':('révolution','revolutio')}
TABLE='stage643_v22_native_specific_formation'
def direct(d,e):
    if not historical(d,e):return False
    for t in d.get('etymology_templates',[]):
        a=t.get('args',{})
        if a.get('1')!='en':continue
        if t.get('name') in ('bor','lbor','der','inh') and a.get('2')=='la' and a.get('3')==e['historical_pivot']:
            return True
        if t.get('name')=='ety' and a.get('2') in (':bor',':lbor',':der',':inh') and a.get('3')=='la:'+e['historical_pivot']:
            return True
    return False
def compound(d,e):
    h=en_sense(d,e)
    if h is None or h.get('alt_of') or h.get('form_of'):return False
    et=(d.get('etymology_text') or '').rsplit('\n',1)[-1]
    if et!=e['national_edge'] or '+' not in et:return False
    b=e['base']['word']
    actual=[{'name':t['name'],'arguments':t['args']} for t in d.get('etymology_templates',[])]
    for v in e['published_template_local_analysis']:
        if v not in actual:continue
        a=v['arguments']
        if a.get('1')!='en':continue
        if v['name'] not in ('compound','af','affix','suf','suffix','pre','prefix','ety'):continue
        if v['name']=='ety' and a.get('2') not in (':compound',':af',':suffix',':prefix'):continue
        if b in [a.get(k,'').split('<',1)[0] for k in ('2','3','4')]:
            return True
    return False
def latin_backup(path):
    require(digest(path)=='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32','Lewis & Short original source changed')
    wanted={5669:('bidental','n5300',('struck by lightning','the offering, bidens')),
            24919:('intervallum','n24506',('between two palisades','interval, distance')),
            47850:('tactus','n47375',('tango','a touching, touch'))}
    ans={}
    with path.open('rb') as f:
        for i,b in enumerate(f,1):
            if i not in wanted:continue
            w,rid,key=wanted[i]; t=re.sub(r'<[^>]+>','',b.decode())
            require(f'id="{rid}"'.encode() in b and all(q in t for q in key),'exact Latin source locus changed')
            ans[w]=dict(url='https://github.com/PerseusDL/lexica/tree/1c34cdf756c63cf37db61bd366d733431dbd7aa0/CTS_XML_TEI/perseus/pdllex/lat/ls',
                        source_sha256='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32',
                        physical_line=i,source_record=rid,raw_sha256=sha(b))
    require(len(ans)==3,'missing pinned backup head')
    return ans
def replay(home,lane,out,exclude,latin):
    latin_refs=latin_backup(latin)
    h=home/'national';p=h/'live-v21'/f'{lane}.sqlite';f=h/'first-cycle';c=h/'sealed-source-cache'
    require(not out.exists() and digest(p)==BASE[lane],'base or output changed')
    raw={}
    for k,(name,sh) in FILES.items():
        v=f/name;require(digest(v)==sh,'exact review packet lock failed');raw[k]=list(load(v))
    raw_en={v['line']:v for v in load(c/'en-physical-rows.jsonl.gz')}
    for e in raw['compound']:
        e['dictionary_sense_slot']=e['source']['slot']
        v=raw_en[e['source']['line']]
        d=json.loads(base64.b64decode(v['raw_base64'],validate=True))
        et=(d.get('etymology_text') or '').rsplit('\n',1)[-1]
        require(et.rstrip('.')==e['national_edge'].rstrip('.'),'explicit compound direction or literal base drift')
        e['national_edge']=et
        e['base']={'word':e['base_attested_same_sense'][lane]['base_word']}
    for k,v in [('donor',direct),('compound',compound)]:
        verify_cache(c/'en-physical-rows.jsonl.gz',CACHES['en'],raw[k],'en',v)
    for e in raw['en_expanded']:
        e['historical_recipient_edge']=e['national_edge']
    def ge(d,e):
        h=en_sense(d,e)
        txt=(d.get('etymology_text') or '').rsplit('\n',1)[-1]
        return h is not None and not h.get('alt_of') and not h.get('form_of') and txt==e['national_edge']
    verify_cache(c/'en-physical-rows.jsonl.gz',CACHES['en'],raw['en_expanded'],'en',ge)
    cp=c/'de-physical-rows.jsonl.gz';require(digest(cp)==CACHES['de'],'invalid German sealed cache')
    cd={a['line']:a for a in load(cp)}
    plus=c/'de-v22-added-physical-rows.jsonl.gz'
    require(digest(plus)=='38a6755c00771e0ad8a670680892235c0add5654f5024b026459c570bf207542','added exact raw template cache changed')
    for r in load(plus):
        require(r['line'] not in cd,'duplicate raw source line conflict')
        cd[r['line']]=r
    no={(x['family'],x['language'],x['word'].casefold()) for path in exclude for x in load(path)}
    held=[];cache={};outrows={}
    def add(key,p,kind):
        require(key not in outrows,'double counting exact proof')
        outrows[key]=p|dict(classification=kind,frequency_changed=False,membership_admitted=False,rank_mutated=False,other_readings_remain_open=True)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        def eq(model,ref,pin,ordinal,edge):
            rs=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(model,)).fetchone()
            require(rs and sha(rs[0].encode())==pin and json.loads(rs[0])['recorded_competitors'][ordinal]==edge and
                    edge[:2]==['external',ref],'exact live pool link drift')
        def base(model,b):
            r=db.execute('''select m.sense_id,b.model_id,m.payload from binding b join membership m
                            on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
            require(r and r[:2]==(b['sense'],model) and sha(r[2].encode())==(b.get('base_hash') or b.get('literal_base_sha256')),'unchanged exact base not joined')
            if 'base_gloss' in b:
                require(json.loads(r[2])['gloss']==b['base_gloss'],'exact prior gloss not joined')
        for k in ('donor','compound'):
            for q in raw[k]:
                if (q['family'],'en',q['word'].casefold()) in no:continue
                for l in q['exact_competitor_links']:
                    if l['projection']!=lane:continue
                    m,ref=l['model'],l['reference']
                    require(m==q['target_model'] and ref==q['word']+'\t'+q['pos'],'bad exact proof link')
                    eq(m,ref,l['pool_sha256'],l['rank_ordinal'],l['row'])
                    if k=='compound':base(m,q['base_attested_same_sense'][lane])
                    else:
                        for b in q['existing_model_component_attestations'][lane]:base(m,b)
                    add((m,ref,q['dictionary_sense']),q,'explicit_direct_donor' if k=='donor' else 'exact_compound_base_same_meaning')
        for q in raw['en_expanded']:
            if (q['family'],'en',q['word'].casefold()) in no:continue
            sources=[]
            for u in q['historical_proof']['primary_sources']:
                if u not in cache:cache[u]=read_url(h/'v22-proof',u)
                j=cache[u]
                token=q['word']
                if token=='stade':token='stadium'
                if j and same_content(j[1],token):sources.append(dict(url=u,source_sha256=j[0]))
            w=q['word']
            if w in latin_refs and (w!='tactus' or q['historical_proof']['chain_logic'].startswith('Classical Latin')):
                sources.append(latin_refs[w])
            if not sources:
                held.append(dict(word=q['word'],model=q['target_model'],reason='scoped primary head evidence not retrieved'));continue
            for l in q['exact_competitor_links']:
                if l['projection']!=lane:continue
                m,ref=l['model'],l['reference']
                require(m==q['target_model'] and ref==q['word']+'\t'+q['pos'],'bad exact proof link')
                eq(m,ref,l['pool_sha256'],l['rank_ordinal'],l['row'])
                for b in q['existing_model_component_attestations'][lane]:base(m,b)
                tag=('exact_reading_incompatible_do_not_remove_homographic_competition' if
                     q['status'].startswith('documented_wrong') else 'exact_reading_historical_chain_verified')
                add((m,ref,q['dictionary_sense']),q|dict(primary_source_proofs=sources),tag)
        for q in raw['de']+raw['de_expanded']:
            if q['lane']!=lane:continue
            if (q['family'],'de',q['word'].casefold()) in no:continue
            m,ref=q['model'],q['exact_typed_reference']
            require(ref==q['word']+'\t'+q['pos'],'exact native reference drift')
            for l in q['pool_locks']:eq(m,ref,q['pool_sha256'],l['source_rank_ordinal'],l['source_rank_record'])
            val=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()[0]
            require(sha(val.encode())==q['confirmed_current_rank_record_sha256'],'German base rank payload changed')
            witness=de_frozen(cd,q)
            require(witness,'frozen word evidence missing')
            refs=[]
            for u in q['shared_base_sources']:
                if u not in cache:cache[u]=read_url(h/'v22-proof',u)
                j=cache[u]
                if j and any(same_content(j[1],t) for t in TOKENS[q['family'].rsplit(':',1)[-1]]): refs.append(dict(url=u,source_sha256=j[0]))
            if not refs:
                held.append(dict(word=q['word'],model=m,reason='missing approved corroborating source body'));continue
            add((m,ref,'de-scoped-native:'+q['word']),q|dict(primary_source_proofs=refs,frozen_proofs=witness),'exact_native_formation_source')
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
    r=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),proof_rows=len(outrows),
           counts=dict(collections.Counter(v['language'] for v in outrows.values())),unresolved=held,
           sources={u:j[0] for u,j in sorted(cache.items()) if j},no_frequency_membership_or_rank_change=True)
    out.with_suffix('.json').write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);p.add_argument('--exclusions',type=Path,nargs='+',required=True)
    p.add_argument('--latin-xml',type=Path,required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.exclusions,a.latin_xml)
