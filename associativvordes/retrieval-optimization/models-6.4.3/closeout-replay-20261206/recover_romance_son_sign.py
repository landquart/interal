from recover import *
pin={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'}
D0=('prefix:separation:dis','dis-')
R0=('prefix:back:re','re-')
C0=('prefix:together:con','con-')
S0=('latin-pivot:signo','signare_denominative_verb_from_signum')
G0=('late-latin-pivot:signale','-al')
spec={
10929:('es','son',103618,(0,),10928,('latin-pivot:sonor','-or'),'Archived sonority = condition of being sonorous. Latin sonoritas retains earlier sonor formation, already documented under Spanish sonoro.'),
10931:('es','son',48862,(0,),10943,C0,'Archived consonant sound, exact lexicalized noun, not letter or adjective. Latin consonans from consonare with con-.'),
10932:('es','son',107130,(2,),10943,C0,'Musical agreement/being in consonance. The pinned Latin consonantia and Spanish consonar both preserve earlier con- in consonare.'),
10933:('es','son',502502,(0,1),10894,D0,'Exact disagreeable sound or musical dissonance; Latin dissonantia from dissonare, earlier dis- as fixed historical family witness.'),
10934:('es','son',86946,(0,3),10936,R0,'Echo and acoustic resonance each fall under pinned resonantia, from resonare and first re-.'),
10937:('es','son',95621,(0,),10894,D0,'DLE 1a matches nonconsonant adjective, explicitly disonar + -nte. The contemporary pinned slot corroborates the exact meaning, while DLE supplies the missing etymology; older Latin dissonare has dis-.'),
10945:('it','son',466509,(0,),10894,D0,'Exact unpleasant musical sound combination. Treccani expressly derives Late Latin dissonantia from dissonare (dis- + sonare), agreeing with pinned history.'),
10946:('it','son',53909,(0,),10936,R0,'Exact acoustic amplification, not chemical/resonant structures. Pinned resonantia and Treccani risuonare/risonare preserve earlier re-.'),
10948:('it','son',136197,(0,),10935,('historical-romance-diminutive:sonet','-et'),'Exact fourteen-line poem. The pinned Provençal sonet route agrees on historical diminutive -et, preserved as in Spanish soneto.'),
10949:('it','son',460631,(0,),10936,R0,'Exact to sound again; named resonare with explicit re- + sonare, corroborated by Treccani under risuonare/risonare.'),
10950:('it','son',548003,(0,),10894,D0,'Exact adjective one lacking sonic harmony, distinct from inflected participle at adjacent source line. Treccani and pinned derivation point to dissonare (dis- + sonare).'),
10673:('es','sign',67503,(),10632,S0,'Do not transfer narrower library shelfmark slot in pinned extraction. RAE signatura 1a exactly reproduces archived mark made to distinguish an object and supplies Latin signatura; the existing exact historical donor gives earlier signare from signum.'),
10677:('es','sign',67357,(0,),10638,R0,'Exact renounce and transfer an authority reading, not mere resigned acceptance. Pinned resignare, first re-, aligns with same historical witness.'),
10678:('es','sign',891635,(0,),10639,('latin-pivot:insignis','in-'),'Exact honor badge/insignia, distinct from military banners. Latin insignia, neuter plural of insignis, from in- and signum.'),
10679:('es','sign',452874,(0,),10632,S0,'Exact who signs/rubricates, article names signar + -atario. Earlier denominal Latin signare from signum matches previously documented signature donor.'),
10681:('es','sign',None,(),10670,G0,'RAE señalización 1 exactly defines the placement of signs in the source archived English gloss, via señalizar, and RAE señalizar 1 directly derives from señal + -izar. Earlier Latin signale -al preserved.'),
10683:('it','sign',54813,(0,),10657,G0,'Exact signal/sign representation, not an electrical magnitude. Pinned Late Latin signale, nominalized signalis from signum, preserves -al, as French exact witness.'),
10686:('it','sign',None,(),10632,S0,'Treccani segnatura entry identifies signatura older form and expressly traces the signature reading (firma, sottoscrizione) to Medieval Latin signatura from signare. Archived obsolete Russian подпись is this exact sense.'),
10694:('it','sign',1222,(1,),10657,G0,'Exact legal notification reading. Pinned article derives from segnalare; Treccani segnalare defines alert/report through segnale, which attests historical signale before later native formation.'),
10695:('it','sign',548094,(0,),10632,S0,'The pinned association-football goal-scoring action derives from segnare. Historical signare, denominal verb from signum, is older than native nominal -tura; no signature gloss transferred.'),
}
b=Batch(Path(sys.argv[1])); s={lang:source(T/(lang+'.gz'),{z[2] for z in spec.values() if z[0]==lang and z[2]},pin[lang]) for lang in pin}
for n,(lang,fam,line,slots,w,(key,comp),reason) in spec.items():
 wd=b.archive(n)['word']; pr={}
 if line:
  j,h,k=s[lang][line]; assert j['lang_code']==lang and j['word']==wd
  ss={i:j['senses'][i] for i in slots}
  assert all(not (d.get('form_of') or d.get('alt_of')) and d['glosses'] for d in ss.values())
  assert not slots or j.get('etymology_texts') or n==10937
  pr.update(source_edition_sha256=pin[lang],original_line=line,raw_sha256=h,trimmed_raw_sha256=k,lemma=wd,source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={i:a['glosses'] for i,a in ss.items()})
 publisher={'es':'https://dle.rae.es/','it':'https://www.treccani.it/vocabolario/'}[lang]+{10949:'risuonare',10686:'segnatura'}.get(n,wd)
 pr.update(reason=reason,publisher=publisher,intermediate_publisher={10681:'https://dle.rae.es/señalizar',10694:'https://www.treccani.it/vocabolario/segnalare/',10695:'https://www.treccani.it/vocabolario/segnare/'}.get(n))
 b.use(n,fam+':'+lang+':'+key,comp,pr,witness=w)
b.write(sys.argv[2],20)
