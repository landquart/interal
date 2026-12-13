"""Reconstruct the structural evidence graph of the D419 development scopes."""
import gzip, hashlib, json, re, sqlite3, sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'d418'))
from extract import sha, ro, dump, h
SOURCE='ca1942ea31f7d1bf9e93378b085bff0f423983b4bac06d76e64ecb0863745a39'
PARENT='09c9e873cdf069da8421e287eedd058f5c52f3de2b1c1cc0c447882a9214a285'


def walk(obj,path=''):
    if isinstance(obj,dict):
        yield path,obj
        for key,val in obj.items():
            yield from walk(val,path+'/'+key.replace('~','~0').replace('/','~1'))
    elif isinstance(obj,list):
        for i,val in enumerate(obj):
            yield from walk(val,path+'/'+str(i))


def route_table(name):
    version,kind=name.split('_',1)
    if not re.fullmatch('v1[5-8][0-9]',version):
        raise ValueError(name)
    if kind=='prefix_candidate_id':
        suffix='documented_prefix_candidates'
    elif name=='v156_structural_route_id':
        suffix='serial_suffix_branch_proof'
    elif name=='v158_review_id':
        suffix='exact_ru_review'
    elif version in ('v159','v160'):
        suffix='exact_article_graph'
    elif kind=='route_id':
        suffix='exact_donor_and_scope_proofs'
    else:
        raise ValueError(name)
    return 'stage643_'+version+'_'+suffix


def trace(source,parent):
    if not __debug__ or sha(source)!=SOURCE or sha(parent)!=PARENT:
        raise ValueError('input lock')
    db=sqlite3.connect(ro(source),uri=True)
    q=db.execute
    q('attach ? as dev',(ro(parent),))
    names={x for x, in q("select name from sqlite_master where type='table'")}
    aliases=dict(q('select alias,canonical from dev.model_alias'))
    anchors={i:(f,l,w,lex,s,m,h(raw)) for i,f,l,w,lex,s,m,raw in q("""
        select c.id,c.family,c.language,c.word,c.lexeme,c.sense,c.model,m.payload
        from dev.catalogue c join membership m on m.id=c.id
         and m.lexeme_id=c.lexeme and m.sense_id=c.sense and m.family=c.family and m.language=c.language""")}
    data=dict(formation_record=[],formation_proof=[],formation_anchor=[],earlier_evidence=[],
              formation_route=[],scope_overlay=[],overlay_reference=[])
    cache={}
    for row in q("""select v.*,n.family,n.language,n.source,n.status,n.model from
           stage643_v406_reviewed_scope_formation v join dev.national n
           on n.census_id=v.census_id and n.slot=v.source_slot and n.reference=v.reference
           order by v.census_id,v.source_slot"""):
        k,i,ref,raw,overlay,whole,before,editor,rm,rs,f,lang,source_json,status,model=row
        x=json.loads(raw)
        assert x['source']==json.loads(source_json) and rs==status
        assert model==(None if rs=='owner_excluded_reviewed_scope' else rm or whole)
        cond=x.get('conditional_formation')
        data['formation_record'].append([k,i,x['status'],before,whole,x.get('model'),
                cond.get('model') if cond else None,dump(x['alt_of']) if x['alt_of'] else None,
                dump(x['form_of']) if x['form_of'] else None,h(raw)])
        for j,p in enumerate(x['proofs']):
            assert p['model']==x['model']==whole
            origin=p.get('source',p.get('exact_source'))
            assert origin is None or origin==x['source']
            method=p.get('method') or p.get('witness',{}).get('method')
            data['formation_proof'].append([k,i,j,p['model'],method,int(origin is not None),h(dump(p))])
        for path,item in walk(x):
            if {'scope','lexeme','sense','word','model'}<=item.keys():
                target=item['scope']
                family,language,word,lexeme,sense,canonical,digest=anchors[target]
                assert (family,language)==(item.get('family',family),item.get('language',language))
                assert (word,lexeme,sense)==(item['word'],item['lexeme'],item['sense'])
                assert aliases.get(item['model'],item['model'])==canonical
                assert digest==item.get('sha256',item.get('payload_sha256'))
                data['formation_anchor'].append([k,i,path,target,item['model'],item['first'],digest])
            if {'table','sha256','key'}<=item.keys():
                t=item['table']
                assert t in names and re.fullmatch('stage643_[A-Za-z0-9_]+',t)
                if t not in cache:
                    cache[t]={h(z[-1]):z for z in q('select * from '+t)}
                m,r,key,payload=cache[t][item['sha256']]
                assert m==item.get('model',m) and r==ref and item['key']==key
                prior=json.loads(payload)
                assert prior.get('classification',item['classification'])==item['classification']
                data['earlier_evidence'].append([k,i,path,t,key,m,item['classification'],item['sha256']])
        for name,val in sorted(x.items()):
            if not name.endswith('_id'):
                continue
            t=route_table(name)
            assert t in names
            record=q('select payload from '+t+' where id=?',(val,)).fetchone()[0]
            r=json.loads(record)
            assert r['reference']==ref and r['source']==x['source'] and r['glosses']==x['glosses']
            assert r['family']==f and r['language']==lang
            data['formation_route'].append([k,i,name,t,val,r.get('method'),r.get('reason'),h(record)])
        if overlay:
            o=json.loads(overlay)
            assert (o['census_id'],o['reference'],o['source'])==(k,ref,x['source'])
            assert o.get('raw_glosses',o.get('exact_gloss'))==x['glosses']
            proof=o.get('proof',{})
            analysis=o.get('analysis') or (proof.get('analysis') if isinstance(proof,dict) else None)
            data['scope_overlay'].append([k,i,o['disposition'],o.get('formation'),analysis,h(overlay)])
            for j,(url,locator) in enumerate(o.get('sources',[])):
                data['overlay_reference'].append([k,i,j,url,locator])
    db.close()
    return data


if __name__=='__main__':
    source,parent,out=map(Path,sys.argv[1:])
    data=trace(source,parent)
    raw=dump(data).encode()
    print({k:len(v) for k,v in data.items()},hashlib.sha256(raw).hexdigest())
    with out.open('xb') as f:
        f.write(gzip.compress(raw,mtime=0))
