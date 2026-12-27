"""Integration regressions against the real accepted native model; no actual update, no guessed scope."""
import sqlite3,sys
from incremental_source_impact import collect,delta
c=sqlite3.connect(sys.argv[1]);n=collect(c)
assert c.execute("select phase,count(*) from source30 group by 1 order by 1").fetchall()==[('additional_before_30',5),('new7',7),('stage02',18)]
assert n['total']['all_words']==9939 and n['total']['first_positive_observation']==33 and n['total']['mean_changed_with_unchanged_old_max']==6497
assert delta(c,'de','Splenomegalie')['families']==['candidate:grc:splen:PWN30:05333467-n']
assert delta(c,'de','splenomegalie')['families']==['candidate:grc:splen:PWN30:05333467-n']  # normalized observed corpus key
assert 'candidate:grc:haima:PWN30:05399847-n' in delta(c,'en','haematology')['families']
assert delta(c,'en','__not_a_real_registered_lexeme__')['families']==[]
print('confirmed new7 replay, unchanged-max mean effect, German normalized spelling, linked orthographic variant, unknown key')
