import copy
import unittest
from preview_stage643_formation_delta import calc
from prioritize_verified_latin_pivot_reuse import make_queue

class Stage643IncrementalPreviewTests(unittest.TestCase):
    def fixtures(self):
        scope=dict(family="et11:family:curr",language="en",word="sample",lexeme="x",sense="y",
            authority="exact_confirmed_archive_scope",documented_model=None,frequency_F=None,role="member")
        proof={k:scope[k] for k in ("family","language","word","lexeme","sense")}
        proof.update(archive_id="a",production_changed=False,no_membership_or_frequency_transferred=True,
            reference=[["source","locator"]],stable_model="stage643:model:curr:en:latin-pivot:source",first_component="x")
        g=dict(old_model="g",first_actual_blocker="earliest_model_documentation_needed",scopes_awaiting_current_formative_proof=["a"])
        return [g],{"a":scope},{"a"},[proof]

    def test_group_only_moves_after_last_scope(self):
        g,s,p,e=self.fixtures()
        self.assertEqual(calc(g,s,p,e)["whole_transition_groups"],["g"])
        g[0]["scopes_awaiting_current_formative_proof"].append("b")
        self.assertEqual(calc(g,s,p,e)["partially_updated_groups"],{"g":["b"]})

    def test_never_consumes_protected_or_changes_lexemes(self):
        g,s,p,e=self.fixtures()
        with self.assertRaises(ValueError):calc(g,s,set(),e)
        bad=copy.deepcopy(e);bad[0]["sense"]="unrelated"
        with self.assertRaises(ValueError):calc(g,s,p,bad)

    def test_reuse_requires_the_cited_named_pivot_not_another_family_or_mention(self):
        _,s,_,_=self.fixtures()
        origin=dict(s["a"],scope="verified",documented_model="stage643:model:curr:en:latin-pivot:source",
                    evidence_locators=[["n1","pin1","n2","pin2"]])
        a=dict(word="sample",lexeme="x",sense="y",native_locus=["publisher",1,0,"hash"],archived_pos="noun",
               classical_chain=[dict(entry="n1",byte_sha256="pin1")])
        r=dict(s["a"],scope="a")
        index={"source":[dict(entry="n1",byte_sha256="pin1",stated_parent_keys=["other"],documentary_etymon_text="other")]}
        self.assertEqual(make_queue([origin],[(a,r)],{"a":"g"},index)[0][0]["scope"],"a")
        wrong=copy.deepcopy(a);wrong["classical_chain"]=[dict(entry="n2",byte_sha256="pin2")]
        self.assertEqual(make_queue([origin],[(wrong,r)],{"a":"g"},index)[0],[])
        self.assertEqual(make_queue([dict(origin,family="et11:family:inter")],[(a,r)],{"a":"g"},index)[0],[])
