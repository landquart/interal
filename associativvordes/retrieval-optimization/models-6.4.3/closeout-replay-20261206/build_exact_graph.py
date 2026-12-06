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

def run(index,owner,frequency,latin,graph,es,out):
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
      11800:(11801,'stage643:model:ten:es:prefix:back:re','re-','https://dle.rae.es/retener','Pinned parent article identifies retinere, confirmed for this RAE restraint reading. The frozen retentio witness explicitly derives from retineo, retaining the already documented re- branch.'),
      9986:(10001,'stage643:model:reg:es:prefix:intensive:con','con-','https://dle.rae.es/correcto','The no-error adjective derives from correctus; exact cited etymology gives correctus from corrigo. RAE supplies the same donor and reading. Preserved con-/cor- intensive branch cognate with documented IT corretto, not a local participle newly formed from Spanish corregir.'),
      9989:(9988,'stage643:model:reg:es:prefix:di','di-','https://dle.rae.es/direcci%C3%B3n','Pinned French-language article matches the exact address reading and gives Latin directio; RAE records the address sense and the same donor. Lewis–Short directio explicitly gives dirigo; the existing directly attested directus/dirigere family branch establishes di-.'),
      4312:(4313,'stage643:model:flex:es:prefix:back:re','re-','https://dle.rae.es/reflejo','Pinned adjective exact reading explicitly gives Latin reflexus; Lewis–Short n40814 names reflecto and the separate participial header n40813 does not present a conflicting root. Exact current reflexión/reflectio attests the same re-flecto branch.'),
      7469:(7470,'stage643:model:mir:fr:prefix:direction:ad','ad-','https://www.cnrtl.fr/etymologie/admirer','The exact cited article gives Latin admirari and explicitly segments ad + mirari; TLFi confirms the admiration reading and loan. The documented admiratio model fixes ad- before any later nominalization.'),
      774:(768,'stage643:model:mov:fr:latin-pivot:motivus','-ivus','https://www.cnrtl.fr/etymologie/motiver','TLFi derives the verb from motif + -er; the exact matched native motivation reading belongs to that word. The existing motif model explicitly ties it to motivus and -ivus.'),
      887:(884,'stage643:model:sent:it:historical-nominal-pivot:sentiment','-mentum','https://www.treccani.it/vocabolario/sentimentale/','Treccani explicitly derives the exact relational adjective from sentimento on the English model. This does not alter the first formative already documented in the native sentimento witness.'),
    }
    child_publisher={
      'retenimiento':'https://dle.rae.es/retenimiento','correctamente':'https://dle.rae.es/correctamente','direccional':'https://dle.rae.es/direccional',
      'reflejar':'https://dle.rae.es/reflejar','reflector':'https://dle.rae.es/reflector','admirateur':'https://www.cnrtl.fr/etymologie/admirateur',
      'motivation':'https://www.cnrtl.fr/etymologie/motivation','sentimentalismo':'https://www.treccani.it/vocabolario/sentimentalismo/',
    }
    edges=list(map(json.loads,gzip.open(graph,'rt')))
    require(digest_file(graph)=='e18af278e52cd433d9993d0377c6be7645c2e8b1b92ddb31a54e71d253dcf1dc','graph pin')
    es_hash='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
    require(digest_file(es)==es_hash,'Spanish edition pin')
    with gzip.open(es,'rb') as p:
        es_88944=next(x for n,x in enumerate(p,1) if n==88944)
    full_hash=hashlib.sha256(es_88944).hexdigest()
    inner_hash=hashlib.sha256(es_88944.rstrip(b'\r\n')).hexdigest()
    outrows=[];parents={}
    for n,(w,mid,component,url,reason) in plans.items():
        id=euro(n); z=doc(euro(w)); assert z['record']['documented_first_component']==component
        e=next(row['edges'][0] for row in edges if row['edges'][0]['parent']==id)
        source=e['parent_source']; le=identity(id)
        require(all(v['article']['language']==le[3] and v['article']['word']==le[4] and not v['article']['slots'][v['slot']]['form_of'] for v in source),'parent graph identity')
        require(any(le[-1]['gloss'] in v['article']['slots'][v['slot']]['glosses'] for v in source),'parent graph exact gloss')
        outrows.append(row(id,mid,component,dict(publisher=url,reason=reason,exact_parent_sources=source,model_witness=euro(w),model_witness_sha256=digest(canon(z['record'])),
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
                require(any(tuple((v['article']['edition'],v['article']['source_sha256'],v['article']['line'],v['article']['raw_sha256'],v['slot'])) in list(map(tuple,source['source_loci'])) for v in a) or (word=='correctamente' and any(v['binding']=='admitted_exact_article_bytes_and_slot' and v['article']['line']==88944 and v['article']['raw_sha256']==full_hash and v['article']['source_sha256']==es_hash and any(loc[0]=='es' and loc[3]==inner_hash and loc[4]==v['slot'] for loc in source['source_loci']) for v in a)),'child exact frozen source')
            else: require(any(source['gloss'] in v['article']['slots'][v['slot']]['glosses'] for v in a),'child exact archived gloss')
            reasoning='Exact citation and parent ID define a later derivation; the target model keeps the earlier first component.'
            if word=='admirateur':
                reasoning='TLFi prefers a learned loan from Latin admirator whereas the captured article gives a native derivation from admirer. Both historical directions retain Latin admirari/ad + mirari and the same first ad- formative. Preserve both, without choosing between them.'
            outrows.append(row(id,mid,component,dict(parent_scope=parent,reason=reasoning,publisher=child_publisher[word],later_suffix=e['suffix'],exact_graph_edge=e,graph_packet_sha256=digest_file(graph))))
            parents[id]=(mid,component)
        if len(outrows)==n0:break
    raw=''.join(canon(x)+'\n' for x in sorted(outrows,key=lambda r:r['scope'])).encode()
    out.mkdir(parents=True,exist_ok=False)
    (out/'exact-graph-parent-model-delta.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    receipt=dict(candidate_scopes=len(outrows),new_models=['stage643:model:reg:es:prefix:intensive:con'],frequency_transfers=0,protected_changes=0,membership_changes=0,
                 baseline_sha256=digest_file(index),owner_sha256=OWNER_SHA,frequency_sha256=digest_file(frequency),latin_sha256=LS_SHA,
                 packet_sha256=digest_file(out/'exact-graph-parent-model-delta.jsonl.gz'),not_global_certification=True)
    (out/'receipt.json').write_text(canon(receipt)+'\n')
    print(canon(receipt))

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for x in ('index','owner','frequency','latin','graph','es','out'):a.add_argument('--'+x,type=Path,required=True)
    run(**vars(a.parse_args()))
