"""Exact editorial decisions for 39 previously skipped owner-confirmed scopes.
Keys are archived membership IDs, not surface words or generalized heuristics.
Models are scoped to family and language; a new binding is not a new membership decision.
"""
# model suffix, first meaningful component, explanatory historical chain, Latin entry IDs, additional verified source URLs
R={
1734:('native-suffix:practice_or_doctrine:-isme','-isme','alter → French altruisme → altruiste (suffix substitution on the existing radical) → Altruist → altruistisch',[],['https://www.cnrtl.fr/definition/altruiste?referer=www.cuteslator.com','https://www.dictionnaire-academie.fr/article/A9A1335']),
2701:('latin-pivot:civitas','-itas','civis → civitas → ciudad → ciudadano',['n8465'],[]),
3205:('prefix:away:de','de-','cresco → decresco → decrementum → decrement',['n12557','n12553'],[]),
3198:('prefix:away:de','de-','cresco → decrescere → Old French descreistre → decrease',['n12557'],[]),
3407:('prefix:across:trans','trans-','dare → tradere → traditio → French extradition → English extradition',['n48671','n48667'],[]),
3441:('prefix:across:trans','trans-','dare → tradere → traditio → extradición',['n48671','n48667'],[]),
3453:('prefix:across:trans','trans-','dare → tradere → traditio → French extradition → estradizione',['n48671','n48667'],[]),
# dandelion uses exact article locator, not archive ID; see separate key below.
'dandelion':('french-pivot:dent-de-lion','lion:lexical_compound','dens leonis → dent de lion → dandelion; de is a connective, not the significant component',[],[]),
3742:('prefix:well:bene','bene:lexical_compound','dicere → benedicere → benedictio → benedizione',['n5170','n5171'],[]),
3739:('prefix:before:prae','prae-','dicere → praedicere → praedictio → predizione',['n37519'],[]),
3745:('latin-pivot:iudex','ius:lexical_compound','ius + dicere → iudex → iudicium → iudiciarius → giudiziario',['n25280','n25293','n25291'],['https://www.treccani.it/vocabolario/giudiziario/']),
3749:('latin-pivot:dictio','dictio_deverbal_action_noun','dicere → dictio → iuris-dictio → giurisdizione; archived exact source and Lewis & Short both identify independently attested dictio as second constituent',['n25386'],['https://www.treccani.it/vocabolario/giurisdizione/']),
3744:('latin-pivot:iudex','ius:lexical_compound','ius + dicere → iudex → iudicium → giudizio',['n25280','n25293'],['https://www.treccani.it/vocabolario/giudizio/']),
5297:('latin-pivot:hereditare','-itare:denominal_verb','heres/heredis → hereditare → Old French heriter → heritable',['n20524'],['https://www.oxfordlearnersdictionaries.com/definition/english/heritable']),
5292:('latin-pivot:hereditare','-itare:denominal_verb','heres/heredis → hereditare → heriter/enheriter → enheritaunce → inheritance; same first component as existing inherit model',['n20524'],['https://www.dictionnaire-academie.fr/article/A9H0543']),
5304:(None,None,'Two different first derivational events remain: archived reading/TLFi via héritier < hereditarius < hereditas; Académie 9 via hériter < hereditare. Retain both alternatives, do not choose on spelling.',['n20522','n20523','n20524'],['https://www.dictionnaire-academie.fr/article/A9H0542','https://www.dictionnaire-academie.fr/article/A9H0544','https://www.dictionnaire-academie.fr/article/A9H0543','https://le-capital-des-mots.fr/dictionnaire/H/h%C3%A9ritage']),
5647:('prefix:toward:ob','ob-','iacere → obicere → obiectio → obiezione',['n31628','n31643'],[]),
6998:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare → commensurabilis → incommensurabilis → inkommensurabel',['n28711','n28717','n9336'],['https://www.cnrtl.fr/definition/incommensurable?referer=www.cuteslator.com']),
6991:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare → commensuratus → commensurate',['n28711','n28717','n9338'],[]),
6988:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → Old French mesure → English measure → measurement',['n28711'],[]),
6994:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare → commensurabilis → incommensurabilis → incommensurable',['n28711','n28717','n9336'],['https://www.cnrtl.fr/definition/incommensurable?referer=www.cuteslator.com']),
6989:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare/mesure → Old French mesurable → measurable; either learned mensurabilis or later -able shares mensura',['n28711','n28712','n28717'],['https://www.cnrtl.fr/definition/Mesurez']),
6990:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → measure/mesurable → measurable → immeasurable; negative prefix later than mensura',['n28711','n28712','n28717'],[]),
7009:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurabilis → mensurable',['n28711','n28712'],[]),
7003:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare → commensurabilis → commensurable',['n28711','n28717','n9336'],['https://www.cnrtl.fr/definition/commensurable']),
7002:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare → mesurer → mesuré → démesuré',['n28711','n28717'],['https://www.cnrtl.fr/definition/Mesurez','https://www.dictionnaire-academie.fr/article/A9D1164']),
7018:('latin-pivot:mensura','-ura:deverbal_action_noun','metiri → mensura → mensurare → commensurabilis → incommensurabilis → incommensurabile',['n28711','n28717','n9336'],[]),
9708:('latin-pivot:quaestio','-tio','quaerere → quaestio → quaestionarius → French questionnaire → English questionnaire',['n39950'],[]),
9700:('latin-pivot:quaesta-nominalization','quaesta_nominalization','quaerere → quaesita → quaesta → Old French queste/quester → English quest (verb); nominalized participle precedes verbal conversion',[],['https://www.oxfordlearnersdictionaries.com/definition/english/quest_2','https://www.dictionary.com/browse/quest']),
9729:('latin-pivot:quaestio','-tio','quaerere → quaestio → quaestionarius → questionnaire',['n39950'],[]),
9727:('prefix:back:re','re-','quaerere → requirere → requerre/requérir → requête',['n41289'],['https://www.cnrtl.fr/etymologie/requ%C3%AAte','https://dictionnaire-academie.fr/article/A9R1995']),
10004:('prefix:di','di-','regere → dirigere → directio → direzione; retain established di model',['n14128','n14111'],['https://www.treccani.it/vocabolario/dirigere_res-bb7e393d-0018-11de-9d89-0016357eee51/']),
10119:('italian-pivot:bancarotta','banca:lexical_compound','rumpere/ruptus → rotto → banca rotta/bancarotta → Bankrott → банкрот → банкротство; same compound component as established bankrupt model',['n42012','n42037'],['https://www.treccani.it/vocabolario/bancarotta/']),
10442:('prefix:apart:dis','dis-','secare → dissecare → dissectio → dissezione',['n14372'],['https://www.treccani.it/vocabolario/dissezione/','https://www.treccani.it/vocabolario/dissecare/']),
2690:('historical-fr-suffix:inhabitant:-ain','-ain','cité → citeain → citoyen; family cit begins at cité, not civis',[],['https://www.cnrtl.fr/etymologie/citoyen']),
3416:('latin-pivot:donator','-ator','donare → donator → Donator; family don, not da',['n14727','n14735'],[]),
3424:('latin-pivot:donatio','-atio','donare → donatio → donation; family don, not da',['n14725','n14735'],[]),
5740:('latin-pivot:iustitia','-itia','iustus → iustitia → Justiz; family just, not jur',['n25422'],[]),
5772:('latin-pivot:iustitia','-itia','iustus → iustitia → justicia; family just, not jur',['n25422'],[]),
}
# Explicit contradictory derivations. AND indexes historical heritage under FEW
# hereditare and DEAF eriter; this is corroboration, not an independent proof of
# the immediate base. Keep the TLFi alternative alive, rather than invent a tie-break.
R[5304]=(None,None,'Preferred historical reading: heres/heredis → hereditare → hériter → héritage (Académie 9; AND indexes early attestations under FEW hereditare 4,410a and DEAF eriter). Competing reading: heres/heredis → hereditas → hereditarius → héritier → héritage (TLFi; archived reading). The source disagreement affects the first formative, so neither branch is certified as unique.',['n20522','n20523','n20524'],['https://www.dictionnaire-academie.fr/article/A9H0542','https://www.dictionnaire-academie.fr/article/A9H0543','https://www.anglo-norman.net/entry/heritage','https://www.cnrtl.fr/etymologie/h%C3%A9ritage','https://www.cnrtl.fr/etymologie/h%C3%A9ritier'])
