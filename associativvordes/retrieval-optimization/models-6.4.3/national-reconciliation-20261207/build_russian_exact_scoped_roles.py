#!/usr/bin/env python3
"""Build a documentary scope packet for the ten remaining Russian lexical targets."""
import argparse,base64,collections,json,sqlite3
from pathlib import Path
from urllib.parse import quote
from attach_v12_documentary_evidence import Parse,sha
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require

V=lambda w:'https://lexicography.online/etymology/vasmer/'+quote(w[0])+'/'+quote(w)
DOC={
 'royal-ru':(V('рояль'),('закругление только на одной боковой стороне','королевский')),
 'royal-fr':('https://www.dictionnaire-academie.fr/article/A9R3132-B',('latin regalis','dérivé de rex')),
 'manual-en':('https://ahdictionary.com/word/search.html?q=manual',('small reference book','instructions')),
 'procedure-fr':('https://www.dictionnaire-academie.fr/article/A9P4389',('Dérivé de procéder','justice')),
 'procede-fr':('https://www.dictionnaire-academie.fr/article/A9P4387?history=0',('latin procedere','cedere')),
 'contest-ru':(V('конкурс'),('польск. konkurs','лат. concursus')),
 'motif-ru':(V('мотив'),('motif — то же','motīvus')),
 'motif-fr':('https://www.dictionnaire-academie.fr/article/A9M2924',('latin motivus','relatif au mouvement')),
 'static-ru':('https://ru.wikisource.org/wiki/'+quote('ТСД2/Статика'),('равновесии','стати́ческий')),
 'static-gr':('https://www.greek-language.gr/greekLang/modern_greek/tools/lexica/triantafyllides/search.html?lq='+quote('στατική'),('στατικός','ζυγίσματος')),
 'state-ru':(V('штат'),('государство, правление','лат. status')),
 'course-ru':(V('курс'),('cursus','курс обучения')),
 'composer-ru':(V('композитор'),('Через польск.','лат. соmроsitоr')),
}
LAT={'royal':(41336,'n40874','<etym>rex</etym>'), 'manual':(28376,'n27947','<etym>1. manus</etym>'),
 'procedure':(38891,'n38435','<orth lang="la" extent="full">prō-cēdo</orth>'),
 'contest0':(10336,'n9956','<orth lang="la" extent="full">con-curro</orth>'),
 'contest1':(10342,'n9962','<etym>concurro</etym>'),
 'state':(45768,'n45298','<etym>sto and sisto</etym>'),
 'course':(12425,'n12045','a course, way'),
 'compose0':(10027,'n9647','<orth lang="la" extent="full">com-pōno</orth>'),
 'compose1':(10038,'n9658','<etym>compono</etym>'),
 'fact':(17934,'n17533','>facio</ref>')}
REV={
 'рояль':(2406,0,('royal-ru','royal-fr'),('royal',),'same_historical_model_substantivization_instrument_deformation_unadjudicated'),
 'мануал':(442363,0,('manual-en',),('manual',),'documented_english_technical_recipient_loan_via_manualis_no_admission'),
 'процедура':(6927,0,('procedure-fr','procede-fr'),('procedure',),'literal_russian_donor_and_french_derivative_keep_untyped_origin_open'),
 'конкурс':(10283,0,('contest-ru',),('contest0','contest1'),'polish_donor_probable_latin_prefix_same_model_for_exact_competition_reading'),
 'мотив':(11274,(0,1,2),('motif-ru','motif-fr'),(),'alternative_german_and_french_donors_share_motivus_not_frequency_or_sense_merge'),
 'статический':(233061,0,('static-ru','static-gr'),(),'static_mechanics_recipient_suffix_greek_pivot_not_other_modern_domains'),
 'штат':(891,(0,1),('state-ru',),('state',),'status_substantive_same_historical_branch_initial_consonants_admissibility_open'),
 'курсовой':(233293,0,('course-ru',),('course',),'exact_native_suffix_from_course_deep_pivot_intermediate_donor_depends_on_reading'),
 'композитор':(8049,0,('composer-ru',),('compose0','compose1'),'historical_recipient_routes_converge_compono_no_untyped_inventory_closure'),
 'фактить':(441211,0,(),('fact',),'recipient_verb_documented_but_source_factus_does_not_prove_exact_factum_nominalization_selector'),
}
def build(home,latin,out):
    h=home/'national'; p=h/'v29-proof'; cache=h/'sealed-source-cache/ru-physical-rows.jsonl.gz'
    require(digest(cache)=='338dcc165c99e03493a66ca6a1ce6dc8f36b077ae3a8344de086067b26400d61','frozen Russian cache mismatch')
    require(digest(latin)=='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32','classical source edition drift')
    # Provenance uses original raw lines with their original LF.
    ln={v[0]:k for k,v in LAT.items()}; lc={}
    with latin.open('rb') as f:
        for i,b in enumerate(f,1):
            if i not in ln:continue
            n=ln[i]; _,j,pin=LAT[n]; s=b.decode()
            require(f'id="{j}"' in s and pin in s,'Latin source scope drift')
            lc[n]=dict(line=i,entry_id=j,raw_sha256=sha(b))
    for k in LAT:require(k in lc,'missing Latin location')
    docs={}
    for k,(u,lex) in DOC.items():
        a=p/'ru-raw'/f'{k}.html'; o=Parse();b=a.read_bytes();o.feed(b.decode())
        t=' '.join(' '.join(o.body).split())
        require(all(x in t for x in lex),'source exact clause drift: '+k)
        docs[k]=dict(url=u,raw_sha256=sha(b),matched_terms=lex)
    raw={x['line']:x for x in load(cache)}
    work={q['word']:q for q in load(h/'active-handoff-v26/prioritized-national-worklist.jsonl.gz') if q['language']=='ru' and q['needs_first_locus']}
    rows=[];stats=collections.Counter()
    for lane in ('less','cond'):
        idx=h/'live-v28'/f'{lane}.sqlite'
        with sqlite3.connect(idx.resolve().as_uri()+'?mode=ro',uri=True) as db:
            for w,(li,slots,sources,clas,kind) in sorted(REV.items()):
                x=raw[li]; b=base64.b64decode(x['raw_base64'],validate=True); z=json.loads(b)
                require(sha(b)==x['raw_sha256'] and z['word']==w and z['lang_code']=='ru' and z.get('etymology_text'),'exact Russian source morphism missing')
                pos=z['pos']; et=z['etymology_text']
                groups=[q for q in work[w]['links'] if q['lane']==lane and q['status']=='needs_exact_documentary_work']
                for slot in ((slots,) if isinstance(slots,int) else slots):
                    r=z['senses'][slot]
                    require(not r.get('alt_of') and not r.get('form_of') and r.get('glosses'),'exact sense missing')
                    for q in groups:
                        if q['kind'] not in ('external','prior:outside_open'):continue
                        m=q['model']; family=q['family']
                        ps=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
                        v=json.loads(ps)['recorded_competitors']
                        refs=[(i,k) for i,k in enumerate(v) if k[:2]==[q['kind'],q['reference']]]
                        require(len(refs)==1,'ambiguous existing rank slot')
                        rows.append(dict(language='ru',model=m,lane=lane,word=w,pos=pos,family=family,
                             source=dict(line=li,sha256=x['source_sha256'],raw_sha256=x['raw_sha256'],slot=slot),
                             dictionary_etymology=et,dictionary_gloss=r['glosses'],dictionary_sense=r.get('id'),
                             latin_sources={i:lc[i] for i in clas},modern_sources={i:docs[i] for i in sources},
                             classification=kind,worklist_join=q['record_sha256'],rank_ordinal=refs[0][0],
                             rank_context=refs[0][1],pool_sha256=sha(ps.encode()),
                             frequency_changed=False,membership_admitted=False,rank_mutated=False,other_readings_remain_open=True))
                        stats[lane]+=1
    out.write_text(''.join(canon(r)+'\n' for r in rows))
    print(canon(dict(proof_rows=dict(stats),sha256=digest(out))))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('home','latin','out'):p.add_argument('--'+x,type=Path,required=True)
    a=p.parse_args();build(a.home,a.latin,a.out)
