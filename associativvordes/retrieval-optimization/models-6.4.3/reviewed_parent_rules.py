"""Reading-specific review of exact source records and already established model keys.
No rule derives a model from the spelling. The source must contain the quoted
historical wording; a prior model witness of the same family is mandatory.
"""
# scope: (family, language, word, model tail, precise citation text, review rationale)
PARENT_RULES={
1326:('fac','es','significar','latin-pivot:significo','лат. signum','The cited Latin signum + facere compound is the same historical first compound documented for significare; later suffixes are not separate first models.'),
4453:('form','es','informar','prefix:direction:in','Latin īnfōrmāre','The exact donor and tree establish Latin in- and forma/formo. The independently documented informare/inform prefix key applies to this loan.'),
789:('mov','es','emoción','prefix:out:ex','compuesto de e-','The exact article states emotio from emotus/emovere, with e- as ex- and movere. The first prefix is explicit.'),
9187:('pon','es','componer','prefix:together:con','лат. componere','The cited etymology explicitly gives cum (co-/com-/con-) plus ponere. Same documented prefix as compositor.'),
1329:('fac','es','verificar','latin-pivot:verifico','Medieval Latin vērificāre','The source explicitly connects verus and -fico to the medieval Latin compound. The first lexical component is the already established veri-.'),
3787:('dign','es','dignificar','latin-pivot:dignifico','Del latín dignificāre','Exact donor dignificare; the previously documented English dignifico factitive key establishes its compound, not the later native infinitive.'),
4628:('fund','es','profundo','prefix:forward:pro','лат. profundus','The cited Latin source explicitly states pro + fundus. The first prefix is established in the other national models.'),
11802:('ten','es','detener','prefix:away:de','infinitivo activo de presente de dētineō','The precise donor detinere is explicitly tied to detineo; the earlier detentio/detención branch establishes the de- prefix.'),
2501:('ced','es','preceder','prefix:before:prae','Latin praecēdō','The exact etymological tree explicitly gives prae- + cedo before the recipient. This is the before-prefix model, not pro-.'),
1312:('fac','es','rectificar','latin-pivot:rectifico','Latin rēctificāre','The exact tree gives rectus and -fico in Latin before Spanish borrowing. Reuse the attested recti- compound model.'),
10858:('solu','es','disolver','prefix:separation:dis','compuesto por el sufijo dis-','The article identifies dis- and solvo; dis- precedes the root despite the source calling it a suffix. The separation prefix is already established.'),
12640:('viv','es','vivificar','latin-pivot:vivifico','Del latín vivificāre','The precise Latin donor matches the independently established vivificare compound on vivus; the verb belongs to that historical first-formative model.'),
9990:('reg','es','erecto','prefix:out:ex','Del latín erectus','The inherited/learned erectus branch continues erigere, ex + regere. The same historical erectus/erigere model is documented for erect and eretto.'),
5395:('homo','fr','homogène','greek-pivot:homogenes','ὁμογενής','The exact Greek compound is identified as homos + genos, through Latin homogeneus. The established homogenes model is a lexical compound.'),
873:('sent','es','sentimental','historical-nominal-pivot:sentiment','De sentimiento y el sufijo -al','The article explicitly gives sentimiento + -al; the documented historical sentimiento model precedes this later relational suffix.'),
12844:('volu','es','involución','prefix:direction:in','Del latín involutio','The archived chain explicitly gives involutio from involvere (in + volvere). The source donor agrees with this historical prefix.'),
419:('inter','es','intervención','latin-pivot:intervenio','Latin interventiōnem','The exact source tree gives inter- and venio before interventio; the first lexical component matches the established intervenio model.'),
1328:('fac','es','significativo','latin-pivot:significo','Latin significatīvus','The cited historical significativus and explicit surface analysis significar + -ivo both preserve the earlier signi- compound; -ivo is later.'),
5414:('homo','es','homosexual','native-compound:sexual','From homo- + sexual','The exact local formation names homo- and sexual; the second meaningful lexical component matches the documented compound model.'),
5844:('labor','es','colaboración','prefix:together:con','From colaborar + -ción','The exact tree explicitly identifies Latin con-, labor/laboro and collaborare before local colaboración. The action suffix is subsequent.'),
5219:('grat','es','gratificar','latin-pivot:gratifico','Latin gratificārī','Exact tree gives gratus and -fico, the documented first compound, with subsequent verb transport.'),
4313:('flex','es','reflexión','prefix:back:re','Del latín reflectio','The cited archived chain reflectio <- reflectere confirms the already established re- model in the flex family.'),
1318:('fac','es','gratificar','latin-pivot:gratifico','Latin gratificārī','The same explicitly attested Latin compound has grati- as the lexical component for the fac family; not the grat family model.'),
412:('inter','es','interpretar','latin-pivot:interpres','este del latín interpres','The article names interpretari from interpres. Reuse the established interpres compound, not the later verb ending.'),
9284:('port','es','transportar','prefix:across:trans','Latin trānsportāre','The precise tree explicitly identifies trans- and porto in Latin before the loan. The prior trans- key is established.'),
12393:('val','es','prevalecer','prefix:before:prae','Del latín praevalescere','The archived chain identifies praevalescere from praevalere and prae + valere. The existing prefix key applies.'),
12269:('tribu','es','distribuir','prefix:separation:dis','Del latín distribuĕre','The exact Latin donor is the documented dis + tribuere branch; the existing distribution model is the same first prefix.'),
}
# These exact donor leads were independently matched to their source reading.
# Retain mismatched archived glosses and competing historical analyses as holds.
DONOR_APPROVED={10101,11023,2487,3700,5210,5645,6060,865,9738,9974}
PIVOT_APPROVED={10739,10749}
# Only unambiguously lexical derivational (not inflectional) suffixes on a
# frozen base role. These are exact source cases, not a suffix heuristic.
DIRECT_RULES={
 ('mer','medir','medición','-ción'):('deverbal_action','-ción'),
 ('voc','voz','vocero','-ero'):('denominal_agent','-ero'),
 ('cogn','conocer','conocedor','-dor'):('deverbal_agent','-dor'),
 ('mor','morir','morición','-ción'):('deverbal_action','-ción'),
}
# Additional exact 6.4.2 base cases: the direct lexical formation is in the
# already reviewed source packet and no new membership decision is made.
DIRECT_RULES.update({
 ('aper','abierto','abiertamente','-mente'):('adverbial_manner','-mente'),
 ('curr','correr','corredero','-dero'):('deverbal_instrument_place','-dero'),
 ('curr','correr','correlón','-ón'):('deverbal_habitual','-ón'),
 ('dic','decir','decidor','-dor'):('deverbal_agent','-dor'),
 ('fund','fondo','fondear','-ear'):('denominal_verb','-ear'),
 ('fund','fondo','fondista','-ista'):('denominal_person','-ista'),
 ('hered','heredar','heredable','-ble'):('deverbal_possibility','-ble'),
 ('manu','mano','manaza','-aza'):('denominal_augmentative','-aza'),
 ('manu','mano','manito','-ito'):('denominal_diminutive','-ito'),
 ('mov','mover','movedor','-dor'):('deverbal_agent','-dor'),
 ('pon','poner','ponible','-ible'):('deverbal_possibility','-ible'),
 ('salv','salvo','salvamente','-mente'):('adverbial_manner','-mente'),
 ('salv','salvo','salvedad','-edad'):('denominal_abstract','-edad'),
 ('san','sano','sanote','-ote'):('adjectival_augmentative','-ote'),
 ('sequ','seguir','seguidor','-dor'):('deverbal_agent','-dor'),
 ('sol','solo','solear','-ear'):('denominal_verb','-ear'),
 ('ten','tener','tenedor','-dor'):('deverbal_agent_instrument','-dor'),
 ('tend','tender','tendedero','-dero'):('deverbal_instrument_place','-dero'),
 ('vert','verso','versear','-ear'):('denominal_verb','-ear'),
 ('viv','vivo','viveza','-eza'):('adjectival_quality','-eza'),
})
