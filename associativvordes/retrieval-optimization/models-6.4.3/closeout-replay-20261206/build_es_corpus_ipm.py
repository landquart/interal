"""Package vetted CORPES lemma/POS lanes for already bound Spanish lexemes."""
import argparse, collections, gzip, hashlib, json
from decimal import Decimal
from pathlib import Path
from automatic_frequency import canon,digest,dbread
SOURCE='es/corpes_xxi.lemma.cleaned_ipm6.json'
RAW_SHA='16203075050080abd4e5eabe35db5723bc74563707ea62244e48d94ba17d38cb'
RAW_URL='https://www.rae.es/corpes/assets/rae/files/corpes/diccionario_frecuencias_corpes_alfa.tsv'
HOLD={'factura','creciente','internet','mercenario','soledad','reverso','convertir'}
POS={'N':'sustantivo','V':'verbo','A':'adjetivo','R':'adverbio'}
def build(a):
    s=json.loads(a.shortlist.read_text());e=json.loads(a.heads.read_text());lock=json.loads(a.lane_receipt.read_text())
    raw=gzip.decompress(a.lanes.read_bytes())
    if hashlib.sha256(raw).hexdigest()!=lock['pos_scope_sha256'] or lock['original_sha256']!=RAW_SHA:
        raise ValueError('CORPES projected loci failed source lock')
    pinned={r['lexeme_id']:r for r in map(json.loads,raw.splitlines()) if r['lexeme_id'] in s}
    c=dbread(a.index); accepted=[]; rejected={}
    protect={i for i, in c.execute('select id from residual where protected=1')}
    digest_=c.execute('select sha256 from ipm_source where id=?',(SOURCE,)).fetchone()[0]
    for le,r in sorted(s.items()):
        w=r['word'];q=e.get(w);v=pinned[le]
        if w in HOLD:
            rejected[w]='ambiguous lexical identity despite one editorial article';continue
        pos=POS[v['grammatical_code']]
        if not q or q['articleCount']!=1 or len(q['headings'])!=1 or q['headings'][0].split(',')[0]!=w or not any(p==pos for _,p in q['pos']):
            rejected[w]='not exactly one matching Academy head at the required POS';continue
        articles=r['dictionary_hits']; assert {x['edition'] for x in articles}=={'en','es'} and len(articles)==2
        if not all(x['word']==w and x['pos']=={'N':'noun','V':'verb','A':'adj','R':'adv'}[v['grammatical_code']] for x in articles):
            raise ValueError('exact dictionary head drift')
        assert v['word']==w and v['language']=='es' and all(v[k]==r[k] for k in ('lexeme_id','sense_id','archive_id','grammatical_code','exact_POS_loci'))
        assert not v['sense_frequency_asserted'] and v['approved_source_id']==SOURCE and v['source_status']=='reconciled_labeled_lemma_POS'
        value=Decimal(v['positive_lemma_POS_ipm']); assert value>0 and value==sum(Decimal(p[3]) for p in v['exact_POS_loci'])
        if c.execute("select id from ipm_lexeme where language='es' and word=?",(w,)).fetchall()!=[(le,)]:
            raise ValueError('lexical identity no longer unique')
        scopes=c.execute('''select m.id,m.sense_id,m.family,b.model_id,m.payload from membership m join
         binding b on m.id=b.membership_id where m.lexeme_id=? and m.language='es' order by m.id''',(le,)).fetchall()
        aligned=[x for x in scopes if x[1]==v['sense_id']]
        if not aligned or any(x[0] in protect for x in scopes):
            rejected[w]='binding unaligned, or protected hold';continue
        base_n=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='es' and word=?",(SOURCE,w)).fetchone()[0]
        if not base_n or value>Decimal(str(base_n)):raise ValueError('approved lexical lane no longer reconciles')
        refs=[dict(scope=i,sense_locator=s,family=f,model=m,archived_reading=json.loads(payload).get('gloss')) for i,s,f,m,payload in scopes]
        row=dict(language='es',word=w,lexeme=le,source=SOURCE,source_sha256=digest_,IPM=[float(value)]*2,raw_sha256=RAW_SHA,raw_url=RAW_URL,
                 raw_line=min(p[0] for p in v['exact_POS_loci']),raw_loci=v['exact_POS_loci'],raw_pos=v['grammatical_code'],
                 archived_bindings=refs,dictionary_heads=[{k:x[k] for k in ('edition','source_sha256','raw_sha256','line','word','pos','text')} for x in articles],
                 editorial_head=q,scope='verified_lexeme_not_sense',sense_IPM_certified=False,
                 evidence_id=f'stage643-es-corpus-POS:{RAW_SHA}:{le}')
        accepted.append(row)
    a.out.write_bytes(gzip.compress(''.join(canon(x)+'\n' for x in accepted).encode(),mtime=0))
    doc=dict(delta_sha256=digest(a.out),source_index_sha256=digest(a.index),source_lane_sha256=lock['pos_scope_sha256'],
             editorial_reviews_sha256=digest(a.heads),rejected=rejected,points=len(accepted),lexeme_scope=sorted((r['lexeme'],r['word']) for r in accepted))
    a.out.with_suffix('.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    print(json.dumps(doc,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('index','shortlist','heads','lanes','lane-receipt','out'):p.add_argument('--'+x,type=Path,required=True)
    build(p.parse_args())
