"""Test whether the classic 2009 list can restore exact missing locked RNC counts.

No values are inferred, changed, or used for ranking. Inputs are the native
publisher XZ at ssharoff/ssharoff.github.io@49cd2ac2 and classic CSV mirror
appomsk/russian-words@849f7099. Join only unique exact NFC lowercased heads
with identical s/a/v tags in both sources. Test even a hypothetical single
unknown normalization denominator, allowing the classic list 0.05 IPM
rounding tolerance. Document counts provide an independent comparison.
"""
import collections
import csv
import hashlib
import json
import lzma
import sys
import unicodedata
from decimal import Decimal as D
from pathlib import Path

raw_file, classic_file, out = map(Path, sys.argv[1:])
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(raw_file) == '5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827'
assert sha(classic_file) == 'a3742a5656a54e4ae164e8030769c4242e2ad8f5d73660d8614153e2f3c44f94'
def key(s):
    return unicodedata.normalize('NFC', s.lower())
raw = collections.defaultdict(list)
with lzma.open(raw_file, 'rt', encoding='utf-8') as f:
    for line in f:
        term, n, adjusted, clipped, docs = line.rstrip('\n').split('\t')
        head, _, pos = term.rpartition('_')
        raw[key(head)].append((pos, int(n), int(docs)))
classic = collections.defaultdict(list)
with classic_file.open(encoding='utf-8') as f:
    for row in csv.DictReader(f, delimiter='\t'):
        classic[key(row['Lemma'])].append((row['PoS'], D(row['Freq(ipm)']), int(row['Doc'])))
controls = []
for head in sorted(raw.keys() & classic.keys()):
    if len(raw[head]) != 1 or len(classic[head]) != 1:
        continue
    pos, count, docs = raw[head][0]
    pos2, freq, docs2 = classic[head][0]
    if pos != pos2 or pos not in {'s', 'a', 'v'} or freq <= D('0.05'):
        continue
    numerator = D(count) * 10**6
    low, high = numerator / (freq + D('0.05')), numerator / (freq - D('0.05'))
    controls.append(dict(lemma=head, pos=pos, locked_raw_count=count,
                         locked_document_count=docs, classic_IPM=str(freq),
                         classic_document_count=docs2,
                         required_denominator_min=str(low), required_denominator_max=str(high)))
assert len(controls) > 40000
lo = max(D(c['required_denominator_min']) for c in controls)
hi = min(D(c['required_denominator_max']) for c in controls)
assert lo > hi
by_head = {c['lemma']: c for c in controls}
assert D(by_head['время']['required_denominator_min']) > D(by_head['быть']['required_denominator_max'])
assert by_head['быть']['locked_document_count'] != by_head['быть']['classic_document_count']
result = {
    'checkpoint': 'RNC classic raw-count and document-vector identity test',
    'base': 'a3fefbfe4f8c76d926b5828a91d08cfd8ef5be8d',
    'source_pins': {
        'locked_native': {'url': 'https://github.com/ssharoff/ssharoff.github.io/blob/49cd2ac2ee339bfa6fde4ad170e07d5a1211d419/frqc/ru/rnc-orig.out.lpos-clean2-biwt.tsv.xz',
                          'sha256': sha(raw_file)},
        'classic_candidate': {'url': 'https://github.com/appomsk/russian-words/blob/849f7099e23dfc78dc98427661aa386614ffda0a/russian-freq.csv',
                              'sha256': sha(classic_file)},
    },
    'publisher_method': 'https://ssharoff.github.io/frqc/',
    'exact_unique_head_and_POS_controls': len(controls),
    'equal_document_counts': sum(c['locked_document_count'] == c['classic_document_count'] for c in controls),
    'unequal_document_counts': sum(c['locked_document_count'] != c['classic_document_count'] for c in controls),
    'hypothetical_common_normalization_interval': {'min': str(lo), 'max': str(hi), 'nonempty': False},
    'control_examples': [by_head[h] for h in ['быть', 'год', 'человек', 'время', 'сказать', 'говорить', 'жизнь', 'дело', 'новый', 'работа']],
    'conclusion': 'The 2009 candidate cannot reconstruct the approved RNC raw frequency vector merely by adjusting the normalization denominator; even unambiguous and identically POS-tagged controls fail the identity test. Document counts are independently inconsistent. No candidate values migrated. This does not exclude other unknown versions or establish corpus zero.',
    'remaining_unverified_individual_observations': 736,
    'new_exact_IPM': 0,
    'methodology_changed': False,
    'source_roster_changed': False,
    'membership_changed': False,
    'production_changed': False,
}
out.write_text(json.dumps(result, sort_keys=True, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
