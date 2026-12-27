"""Cross-check every missing interlingual lexical slot against national sources. Specific direct/counter readings are not themselves a frequency or etymology verdict."""
D='https://www.duden.de/rechtschreibung/'
M='https://lexicography.online/explanatory/mas/%D0%BF/%D0%BF%D0%BE%D1%80%D1%8B'
N={
 ('atomus','de'):('Atom',D+'Atom','sense 1a; element as chemical unit, not figurative fragment','candidate_direct_reading'),
 ('pilus','de'):('Haar',D+'Haar_Kopfhaar','collective hair versus individual strand; not a witness for pil-','direct_alternative_not_formal_support'),
 ('aquila','de'):('Adler',D+'Adler','large bird of prey; not a cognate nomination for aquil-','direct_alternative_not_formal_support'),
 ('porus','de'):('Pore',D+'Pore','includes skin but also materials, split senses/uses','candidate_direct_reading_with_scope_limit'),
 ('porus','es'):('poro','https://dle.rae.es/poro','living integument versus material pore','candidate_direct_reading_with_scope_limit'),
 ('porus','ru'):('по́ра',M,'skin sweat pore, not time пора́ or material porosity. Whole unaccented IPM cannot count this sense.','candidate_direct_reading_with_scope_limit'),
 ('ūrīna','de'):('Urin',D+'Urin','urine as excreted liquid','candidate_direct_reading'),
 ('spatium','de'):('Raum',D+'Raum','physical space, not enclosed room. Not evidence of the spat- stem.','direct_alternative_not_formal_support'),
 ('vulva','de'):('Vulva',D+'Vulva','external female genitalia','candidate_direct_reading'),
 ('vulva','ru'):('вульва','https://moldova.unfpa.org/sites/default/files/pub-pdf/cse_facilitators_manual_for_russian_rus.pdf#page=66','Russian national form in an independently documented definition','candidate_direct_reading'),
 ('syllaba','de'):('Silbe',D+'Silbe','unit of sounds: Duden documents historical syllaba > sillaba/silbe. Recoverability requires §26 check, not automatic.','history_documented_form_verdict_separate'),
 ('verbum','es'):('adverbio','https://dle.rae.es/adverbio','sense 1b; lexical item, not class itself (1a). RAE names adverbium, not bare verbum.','nearer_complex_base'),
 ('verbum','ru'):('наречие','RuWordNet:110617-N-143162','part-of-speech concept; exclude the dialect sense 117751-N-143162; not evidence for verb-.','counterreading_pos_class_not_necessarily_item'),
 ('faciō','ru'):('компонент','RuWordNet:107390-N-140482','constituent rather than arithmetic multiplier; not facere','direct_alternative_not_formal_support'),
 ('calamus','de'):('Karamelle',D+'Karamelle','a caramel sweet, not burnt sugar mass Karamell; no equivalence claim for texture/recipe','candidate_direct_reading_with_scope_limit'),
 ('calamus','ru'):('карамель','RuWordNet:5489-N-104672','candy distinct from burnt sugar 144371-N-104672; not necessarily the precise chewy milk/butter sweet. Compare narrower ириска 107740-N-139348.','candidate_direct_reading_with_scope_limit'),
 ('codex','ru'):('кодекс','RuWordNet:2223-N-104928','laws of one jurisdiction/field. Distinguish behavioural code 137831-N-104928, neither reading alone covers all synonyms.','candidate_direct_reading_with_scope_limit'),
 ('moneō','it'):('cripta','https://www.treccani.it/vocabolario/cripta/','documented underground room can be ecclesiastical and not a burial vault. Do not equate every occurrence with vault or count it for mon-.','broader_counterreading_not_equivalent'),
 ('moneō','ru'):('склеп','RuWordNet:122118-N-165844','burial vault; no shared mon- component','direct_alternative_not_formal_support'),
 ('sedeō','ru'):('осадок','RuWordNet:107244-N-145012','substance separated from liquid; not figurative неприятный осадок 138455-N-145012. Narrower than every natural sediment.','candidate_direct_reading_with_scope_limit'),
 ('ops','de'):('Kopie',D+'Kopie','a reproduced physical object; not behaviour imitation','candidate_direct_reading_with_scope_limit')}
