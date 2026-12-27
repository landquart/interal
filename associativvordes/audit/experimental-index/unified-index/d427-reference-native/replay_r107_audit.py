"""R107 stage-1 audit replay: deterministic checks on published D427 cards.

Reproduces r107-classifier-audit.json replay block from published inputs only.
No SQLite, no new lexical decisions, no change to settled results.
"""
import json
from pathlib import Path

from associative_candidate_selector import LANGS, TH, frequency, select
from review_candidate_profiles import evaluate
from whole_word_type3 import assess

HERE = Path(__file__).resolve().parent


def published(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def deriv():
    return dict(id='w', national_lexeme_ref='d', etymology_ref='e',
                preserved_base_ref='m', relation_of_meanings_ref='r')


def yes(pos):
    return dict(ref='doc', same_root_form=True, no_extra_lexical_affix=True,
                exact_primary_meaning=True, right_pos=True,
                frequency=dict(mode='scope_bounds', ref='corpus', lower=TH[pos]))


def country(s):
    c = dict(required_pos=['n'], pos_applicability_ref='dictionary',
             operands={'n': {'options': [yes('n')]}}, derivatives=[])
    if s in 'DRX':
        c['operands']['n'] = {'options': [], 'alternatives_exhausted_ref': 'audited'}
    if s == 'D':
        c['derivatives'] = [deriv()]
    if s == 'X':
        c['exhaustive_no_derivative_ref'] = 'attested'
    if s == 'U':
        c['operands'] = {}
    return c


def mkcase(s):
    return dict(target='t', boundary={'state': 'pass', 'proof': 'morph'},
                countries={l: country(v) for l, v in zip(LANGS, s)})


def votes(review):
    return {i['case']['target']: i['whole_word_comparison']['maximum'] for i in review}


def statuses(review):
    return {i['case']['target']: i['result']['status'] for i in review}


def replay():
    r106 = evaluate(published('r106-r19-profiles.json'))
    r104 = evaluate(published('r104-whole-word-cases.json'))
    r105 = evaluate(published('r105-causa-review.json'))
    codex = next(i for i in r106 if i['case']['target'] == '06667317-n')
    colony = next(i for i in r106 if i['case']['target'] == '08374049-n')
    de_max_one = all(v.count('de') <= 1 for v in codex['whole_word_comparison']['votes_by_anchor'].values())
    colony_union = len(set().union(*colony['whole_word_comparison']['votes_by_anchor'].values()))
    cause = json.loads(json.dumps(next(c for c in published('r104-whole-word-cases.json') if c['target'] == '06740402-n')))
    de = next(f for f in cause['whole_word_panel']['forms'] if f['lang'] == 'de')
    de.update(exact_meaning=True, target='07326557-n')
    cf1 = evaluate([cause])[0]['whole_word_comparison']['maximum']
    de['target'] = cause['target']
    cf2 = evaluate([cause])[0]['result']['status']
    mini = dict(target='t3', pos='n', ref='audit', meaning='code of norms', forms=[
        dict(lang='de', word='Kodex', target='t3', pos='n', exact_meaning=True, ref='duden'),
        dict(lang='de', word='Codex', target='t3', pos='n', exact_meaning=True, ref='duden')])
    spell_single = all(v == ['de'] for v in assess(mini, 't3', LANGS)['votes_by_anchor'].values())
    matrix = {s: select(mkcase(s))['status'] for s in
              ('DDDFFF', 'FFFFDU', 'FFFFFF', 'FFFFFU', 'FFFFFX', 'FFFFFR')}
    g1 = mkcase('FFFFDU'); g1['countries']['en']['operands']['n']['options'][0]['frequency']['target'] = 'homonym'
    g1r = select(g1)
    g2 = mkcase('DDDFFF'); g2['countries']['en']['derivatives'][0]['lang'] = 'de'; g2r = select(g2)
    g3 = mkcase('DDDFFF'); g3['countries']['en']['operands']['n']['target'] = 'homonym'; g3r = select(g3)
    g4 = mkcase('FFFFDU'); g4['countries']['en']['operands']['n']['options'][0]['primary_member'] = {'scope': 'another'}; g4r = select(g4)
    g5 = mkcase('DDDFFF'); g5['earlier_type'] = {'type': 3, 'target': 'unrelated', 'exact_scope_ref': 'v'}; g5r = select(g5)
    try:
        q = mkcase('FFFFFF'); del q['countries']['es']; select(q); six = 'no_raise'
    except ValueError:
        six = 'raises'
    try:
        q = mkcase('FFFFFF'); q['countries']['en']['validated_national_certificate'] = {'state': 'nonfull', 'ref': 'x', 'target': 't'}; select(q); cert = 'no_raise'
    except ValueError:
        cert = 'raises'
    return {
        'r106': {'votes': votes(r106), 'statuses': statuses(r106)},
        'r104': {'votes': votes(r104), 'statuses': statuses(r104)},
        'r105': {'causa_votes': r105[0]['whole_word_comparison']['votes_by_anchor']['causa'],
                 'confirmed': r105[0]['whole_word_comparison']['confirmed']},
        'boundary': {'codex_de_max_one_vote_per_anchor': de_max_one,
                     'colony_anchor_lang_union': colony_union,
                     'causa_counterfactual_other_sense_max': cf1,
                     'causa_counterfactual_fifth_vote_status': cf2,
                     'spelling_variants_single_vote': spell_single},
        'profile_matrix': matrix,
        'frequency_guards': {'missing': frequency('n', 'missing', 'x'),
                             'n_2_999': frequency('n', 'lemma_ceiling', 's', ipm=2.999),
                             'v_0_499': frequency('v', 'lemma_ceiling', 's', ipm=0.499),
                             'n_3_0': frequency('n', 'lemma_ceiling', 's', ipm=3),
                             'wilson_n_partial': frequency('n', 'sample', 'x', ipm=4, k=3, n=4, upper=4),
                             'wilson_v_full': frequency('v', 'sample', 'x', ipm=4, k=96, n=96, upper=4)},
        'cross_sense_guards': {'freq_other_target': g1r['countries']['en']['operands']['n'],
                               'freq_other_target_status': g1r['status'],
                               'deriv_other_lang_status': g2r['status'],
                               'exhaustion_other_target': g3r['countries']['en']['state'],
                               'primary_member_other_scope_full': g4r['full'],
                               'earlier_type_other_target': g5r['status']},
        'six_language_enforcement': six,
        'certificate_conflict': cert,
    }


def main():
    audit = published('r107-classifier-audit.json')
    got = replay()
    expected = audit['replay']
    assert got == expected, 'R107 replay diverged from recorded audit'
    assert all(c['status'] == 'verified' for c in audit['checks'])
    print('R107 audit replay OK:', len(audit['checks']), 'checks; replay block reproduced exactly')


if __name__ == '__main__':
    main()
