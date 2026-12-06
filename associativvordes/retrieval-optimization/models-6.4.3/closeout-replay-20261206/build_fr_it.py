"""Generate exact reviewed Spanish model proofs, no writes to the index."""
import argparse, base64, hashlib, gzip, json, sqlite3
from pathlib import Path
from reopen_classical_model_chains import read_classical

LS_SHA='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32'
OWNER_SHA='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'

def digest_file(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def canon(r): return json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def ro(p): return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def require(cond, reason):
    if not cond: raise ValueError(reason)
def euro(n):return f'et11:membership:{n}'
def native(s):return 's642:membership:'+s

RECIPIENTS=[
    (1313,1312,9983,'rectificación','Acción o efecto de rectificar','rectificatio','rectus-facio','https://dle.rae.es/rectificaci%C3%B3n','Rectificatio expressly analyzed as rectus + facio in L&S; RAE etymon and sole adopted sense agree. The companion reg evidence concerns this same historical noun, not the current fac component.'),
    (1325,1324,7667,'modificación','La acción y el efecto de modificar.','modificatio','modificor','https://dle.rae.es/modificaci%C3%B3n','RAE 1a, not biological 1b; L&S gives direct edge to modificor, and already reviewed exact recipient donor identifies the compound with modus.'),
    (1327,1326,None,'significación','Importance, signification.','significatio','id.','https://dle.rae.es/significaci%C3%B3n','RAE 3 corroborates the exact importance reading. In L&S n44218 id. refers to the same parent as immediately preceding n44217, significantia < significo; RAE donor agrees.'),
    (10672,10671,None,'significación','Importance, signification.','significatio','id.','https://dle.rae.es/significaci%C3%B3n','RAE 3 corroborates the exact importance reading. In L&S n44218 id. refers to the same parent as immediately preceding n44217, significantia < significo; RAE donor agrees. The first element for sign is the compound factitive, not the signi- component of fac.'),
]
CHILDREN=[
    ('3c35fd693a83b8e39cd138d3d43212dbe52dad0ad6edbd7773d39c344cfac29b','1aa43551ddab3bea30bf7fea741f2a84bf5d40a5a10846f99c31c91376630579','dignificante','-nte'),
    ('42f0e2851ace599d4a6dbe56ee303061562b7f17c856ffbf2591c0dbae604b72','c44275439ca505aa6a492dd1c53062f48f9f9c02ca3540f8f7d6be218f163c51','dignificación','-ción'),
    ('b91ffd57cf962b32c0be19f7ad9b1bcfb0efe84e2e366be55c37ff6ca0b0940c','00751073378817d6e88e2b4414049f1cee356a20c07841622f20ea7c60b61d0f','dignificable','-ble'),
]
DIGNMODEL='stage643:model:fac:es:latin-pivot:dignifico'
DIGNCOMP='digni-:lexical_compound'

def run(index,owner,frequency,latin,graph,out):
    require(digest_file(owner)==OWNER_SHA,'owner lock')
    require(digest_file(latin)==LS_SHA,'L&S lock')
    c,b,f=map(ro,(index,owner,frequency))
    heads=read_classical(latin)
    h2=heads['significantia']
    print('significantia',h2)
    require(any(x['entry']=='n44217' and x['stated_parent_keys']==('significo',) for x in h2),'significatio id. antecedent not proven')
    pending={j:json.loads(p) for j,p in f.execute("select scope,payload from pending")}
    def doc(id):
        z=c.execute("select m.lexeme_id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.id=?",(id,)).fetchone()
        require(z,'missing proof witness '+id)
        return dict(zip(('lexeme','sense','family','language','word','model','record'),(*z[:6],json.loads(z[-1]))))
    def identity(id):
        if id.startswith('et11:'):
            r=b.execute('select lexeme_id,sense_id,family,language,word,status,payload from archival_diagnostic where id=?',(id,)).fetchone()
            require(r and r[5]=='derivative_working_only','archival scope not eligible '+id)
            d=json.loads(r[-1]); require(d['source_status']=='confirmed' and d['id']==id,'archival status '+id)
            return (*r[:5],d)
        s=c.execute('select payload from intake_identity where id=?',(id,)).fetchone()
        require(s,'intake scope not found')
        x=json.loads(s[0]); require(x['production'] is False and x['id']==id and x['source_loci'],'intake identity')
        return (*(x[k] for k in ('lexeme_id','sense_id','family','language','word')),x)
    def row(id,mid,comp,proof):
        lex,sense,fam,lang,word,source=identity(id)
        p=pending[id]
        require(not p.get('protected') and (fam,lang,word,lex)==tuple(p[k] for k in ('family','language','word','lexeme')), 'scope drift '+id)
        for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
            require(not c.execute(sql,(id,)).fetchone(), 'closed/protected '+id)
        require(not b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(fam,lang,word)).fetchone(),'owner exclusion '+id)
        x=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone()
        require(x[:2]==(lang,word),'frequency identity')
        y=c.execute('select family,language from model where id=?',(mid,)).fetchone()
        require(y in (None,(fam,lang)),'model scope')
        return dict(p,scope=id,lexeme=lex,sense=sense,documented_model=mid,documented_first_component=comp,
                   authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,
                   frequency_transferred=False,membership_changed=False,frequency_F=list(x[2:]),
                   exact_identity_payload_sha256=digest(canon(source)),proof=proof)
    # Parent acquisition confirms one critical path for each named archived sense;
    # every suffix is then replayed from the exact matched article/locus.
    plans={
      11740:(None,'stage643:model:tempor:it:native-suffix:verb:-izzare','-izzare','https://www.treccani.it/vocabolario/temporizzare/','Treccani explicitly derives the technical sense from the Latin temporal stem tempor- of tempus, not from Italian temporaneo. The pinned recipient article explicitly gives the suffix -izzare and equivalent nominal base tempo. The first lexical formative is -izzare.'),
      12015:(11994,'stage643:model:tex:fr:latin-pivot:textus','-tus:deverbal_action_noun','https://www.cnrtl.fr/etymologie/textuel','TLFi gives medieval Latin textualis from textus; the exact matched archive article also identifies textus with later relational -el. Both preserve the earlier documentary textus nominalization already supported for English textual.'),
      3098:(None,'stage643:model:cre:fr:native-suffix:adjectival:-if','-if','https://www.cnrtl.fr/etymologie/cr%C3%A9atif','TLFi explicitly derives the adjective from the Latin supine creatum of creare with suffix -if, mentioning medieval creativus only for comparison. The exact pinned archive text independently ties it to créer via creatum. The non-lexical supine ending is not counted as derivative before lexical adjectival -if.'),
      3120:(None,'stage643:model:cre:it:native-suffix:adjectival:-ivo','-ivo','https://www.treccani.it/vocabolario/creativo/','Treccani and exact recipient article expressly derive creative from creare. Its explicit Italian adjectival formative is -ivo; no independently named earlier derivation is interposed.'),
      3161:(3159,'stage643:model:cred:fr:latin-pivot:creditum-nominalization','creditum_nominalization','https://www.cnrtl.fr/etymologie/accr%C3%A9diter','TLFi derives the loan through Spanish acreditar and crédito, from Latin creditum. The pinned source instead relates it directly to French crédit. Both retain the same first creditum nominalization, and neither treats later a- as the first root formation.'),
      5337:(5319,'stage643:model:hetero:fr:greek-pivot:heterogenes','genos:lexical_compound','https://www.cnrtl.fr/etymologie/h%C3%A9t%C3%A9rog%C3%A8ne','TLFi and pinned exact recipient both identify the mixed-kind reading as Greek heterogenes transmitted through Latin heterogeneus; pinned article expressly gives heteros plus genos. Same compound independently documented for English heterogeneous.'),
      5850:(5834,'stage643:model:labor:it:prefix:together:con','con-','https://www.treccani.it/vocabolario/collaborare/','Treccani and pinned exact article independently specify late Latin collaborare explicitly as con- + laborare. This is the established same-family branch confirmed for French collaborer.'),
      8366:(8353,'stage643:model:nutr:fr:latin-pivot:nutritio','-tio','https://www.cnrtl.fr/etymologie/nutrition','TLFi confirms exact Latin nutritio loan. The pinned lexical history states nutritio as action noun of nutrire; attached source slot matches the archived organism nutrition sense. Same first -tio already independently witnessed for English nutrition.'),
      8382:(8353,'stage643:model:nutr:it:latin-pivot:nutritio','-tio','https://www.treccani.it/vocabolario/nutrizione/','Treccani explicitly derives Latin nutritio from nutrire, matching archive slot and native source; English nutrition attests the same prior -tio model.'),
    }
    child_publisher={
      'temporizzazione':'https://www.treccani.it/vocabolario/temporizzazione/','textualité':'https://www.cnrtl.fr/definition/textualit%C3%A9',
      'créativité':'https://www.cnrtl.fr/etymologie/cr%C3%A9ativit%C3%A9','creatività':'https://www.treccani.it/vocabolario/creativita/',
      'accréditation':'https://www.cnrtl.fr/etymologie/accr%C3%A9ditation','hétérogénéité':'https://www.cnrtl.fr/definition/h%C3%A9t%C3%A9rog%C3%A9n%C3%A9it%C3%A9',
      'collaboratore':'https://www.treccani.it/vocabolario/collaboratore/','nutritionniste':'https://www.cnrtl.fr/definition/nutritionniste',
      'nutrizionista':'https://www.treccani.it/vocabolario/nutrizionista/',
    }
    edges=list(map(json.loads,gzip.open(graph,'rt')))
    require(digest_file(graph)=='9ab694ecf13b81309b82788d9438a100f94d9b60340dd7ab365f6810a84392ad','graph pin')
    outrows=[];parents={}
    for n,(w,mid,component,url,reason) in plans.items():
        id=euro(n); z=doc(euro(w)) if w else None; require(not z or z['record']['documented_first_component']==component,'canonical component')
        e=next(row['edges'][0] for row in edges if row['edges'][0]['parent']==id)
        source=e['parent_source']; le=identity(id)
        require(all(v['article']['language']==le[3] and v['article']['word']==le[4] and not v['article']['slots'][v['slot']]['form_of'] for v in source),'parent graph identity')
        require(any(le[-1]['gloss'] in v['article']['slots'][v['slot']]['glosses'] for v in source),'parent graph exact gloss')
        outrows.append(row(id,mid,component,dict(publisher=url,reason=reason,exact_parent_sources=source,model_witness=euro(w) if w else None,model_witness_sha256=digest(canon(z['record'])) if z else None,
            latin_source_sha256=LS_SHA,latin_entries=[v for h in {11800:['retentio'],9986:['correctus'],9989:['directio'],4312:['reflexus']}.get(n,[]) for v in heads[h]],graph_packet_sha256=digest_file(graph))))
        parents[id]=(mid,component)
    while True:
        n0=len(outrows)
        for q in edges:
            id=q['id']; e=q['edges'][0]; parent=e['parent']
            if parent not in parents or id in parents: continue
            if len(q['edges'])!=1 or pending[id]['word'] not in child_publisher:continue
            mid,component=parents[parent]; lex,sense,fam,lang,word,source=identity(id)
            a=e['source']; require(all(v['article']['language']==lang and v['article']['word']==word and not v['article']['slots'][v['slot']]['form_of'] for v in a),'child graph identity')
            if 'source_loci' in source:
                raise ValueError('not an archival scope')
            else: require(any(source['gloss'] in v['article']['slots'][v['slot']]['glosses'] for v in a),'child exact archived gloss')
            reasoning='Exact citation and parent ID define a later derivation; the target model keeps the earlier first component.'
            outrows.append(row(id,mid,component,dict(parent_scope=parent,reason=reasoning,publisher=child_publisher[word],later_suffix=e['suffix'],exact_graph_edge=e,graph_packet_sha256=digest_file(graph))))
            parents[id]=(mid,component)
        if len(outrows)==n0:break
    raw=''.join(canon(x)+'\n' for x in sorted(outrows,key=lambda r:r['scope'])).encode()
    out.mkdir(parents=True,exist_ok=False)
    (out/'exact-graph-fr-it-delta.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt=dict(candidate_scopes=len(outrows),new_models=sorted({x['documented_model'] for x in outrows if not c.execute('select 1 from model where id=?',(x['documented_model'],)).fetchone()}),frequency_transfers=0,protected_changes=0,membership_changes=0,
                 baseline_sha256=digest_file(index),owner_sha256=OWNER_SHA,frequency_sha256=digest_file(frequency),latin_sha256=LS_SHA,
                 packet_sha256=digest_file(out/'exact-graph-fr-it-delta.jsonl.gz'),not_global_certification=True)
    (out/'receipt.json').write_text(canon(receipt)+'\n')
    print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('index','owner','frequency','latin','graph','out'):a.add_argument('--'+x,type=Path,required=True)
    run(**vars(a.parse_args()))
