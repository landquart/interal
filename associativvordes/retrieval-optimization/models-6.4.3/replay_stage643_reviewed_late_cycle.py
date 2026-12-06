"""Advance exact checkpoint twins through available reviewed packets, without re-running history."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import subprocess
import tempfile

from replay_stage643_after_frequency import LATE_WAVES, PACK
from restore_stage643_locked_projection import require, sha
from verify_stage643_post_frequency_delta import FILES, verify
from verify_stage643_exact_frequency_increment import verify as verify_frequency

ROOT = Path(__file__).resolve().parent

FREQUENCY_WAVES = {
    'cd8ff696ca0dd9c59cb5a356052b0f36a2143bc1c850c24c875c06d5bd1d3fd6':
        ('fr-four-source-lexical', [('5d7253fb724bf2f05566ab3fa758fb65b4ea6f7ceb5c1f1805db965be32329e7',
                                    'fr-fondeo-four-lexical-head-source-points.jsonl.gz')]),
    '0f5e978693e3d4e02264b0645f70f0a5dc5f17c77ac60b57d9d994a68405c742':
        ('fr-eight-source-lexical', [('ec3e1a2100ed89e9599a970bad43262cd9849fa6860a9294ad5e85f50c487c95',
                                     'fr-eight-lexical-frequencies-and-pos-subtotals.jsonl.gz')]),
    '185d69932568baba02d7d309e8da0b41cda5cbab84337d8d367a40ae8ed56483':
        ('bnc-five-source-contextual', [('b213446803422b2f9843c443aa0b5e54a0744e02b83e68d7de0bdac009cd0e7f',
                                        'bnc-five-exact-original-context-floors.json.gz')]),
    'c827c7efcccaeca749ecbe950286d675c8be111c59a6ae295c046a9b53d4a8a5':
        ('bnc-ten-source-contextual', [('ebb0e39c35425dc9314c20ad09668b8a7409a2011bd4bb00fb8b7446b20b4483',
                                       'bnc-ten-exact-original-context-floors.json.gz')]),
    'a15251471474691e0895ae462f7e535266463b3dc31f8d5450dbd90f6b12fe1e':
        ('corpes-eight-source-lexical', [('8cf4475d64953f04d97a54033935414e0c3c8aaed72fda25889e4daa2899d5d6',
                                         'es-corpes-eight-exact-lexical-points.jsonl.gz')]),
    '4ef60a74f30a010a06c89c960b49e0cf9e8cfa4dbcb7fdb4c35a7c15fdfc32a9':
        ('bnc-thirteen-source-contextual', [('6aaadd445b012da31172675b9b7c795c1da03cd3ea1fa67c93bce17f91f0a804',
                                            'bnc-thirteen-exact-original-context-floors.json.gz')]),
    'b590d3f1a914b35ab6a40458d2cd72645d2a2fc15207423bce086881cd3488fc':
        ('sharoff-five-source-lexical', [('9fe18c15cf8a8d1d44e84ddd494fe4efebb840d56f70e05e758a6fd9f4cd47ea',
                                          'ru-five-exact-sharoff-lexical-points.jsonl.gz')]),
    'eb360b33f3cf992f6cdf166cc1968f8eec413163172558282717f5971a91a729':
        ('bnc-21-source-contextual', [('c934ad86070802a90e8fa6476a9a5782ed6d25ff248ea168471126b39dcd2c9b',
                                      'bnc-21-exact-approved-target-context-floors.json.gz')]),
    '0eadb3c03196e7119af04b960a879469b354f39834cc4efd794a6b64a20b2812':
        ('bnc-35-source-contextual', [('c82c90fcaa736fcd4cbea71e4407e8b140e81f9fe994ec522aec2c08d9efc7dd',
                                      'bnc-35-exact-approved-target-context-floors.json.gz')]),
    'a6f3924aed4eb4eea3d4823400656f2e88e0a3aa0b05530ba3227bc41fbcc3bb':
        ('dlex-eight-source-lexical', [('13d320cdfcb683f674edb3cd23d0d78529921b866be1c548a3c826cfa9166e44',
                                       'de-dlex-eight-exact-lexical-points.jsonl.gz')]),
    '4c64a5d807a75d3ca6f3cdcc50ff7879d68d4259fc89c85dd63623ce4ac39f48':
        ('itwac-degnamente-contextual', [('9213eaa2ac330cd32591ddedd3fea30b8a5322e8ea026e07b48c6425b6a5b2dd',
                                        'it-degnamente-exact-contextual-floor.jsonl.gz')]),
    '6f9665c00a97fff4af8cd85964d0da755ab5dd201e38b2b99b707ca282999933':
        ('bnc-37-source-contextual', [('0892343a449c21e86c2d27038a3d87bcf066789c9ac65deba81c6b276a9ffc29',
                                      'bnc-37-exact-approved-target-context-floors.json.gz')]),
    'b6ad8ff8307cd29a93961b17645651a953fc3c51976603a55e8659183d20425c':
        ('bnc-extra-five-source-contextual', [('20dbb78d4ef1efae1a3390e03c98fba735f8b69ab2c319b07da2484dc15b1106',
                                      'bnc-5-extra-exact-approved-target-context-floors.json.gz')]),
    '2ff5797de13ce6392ff57909c968dfa6dc739451e3326469df8542cf3c60fe57':
        ('bnc-extra-seven-source-contextual', [('0a193be5ad7d528b855b20d73d68bc2ae478b4063b26b5aedc38340dda27aa2d',
                                      'bnc-7-extra-exact-approved-target-context-floors.json.gz')]),
    '4af00eb2efa0d7d21b934d7a82adf2a3c8ee017caa6abbd44a1f18062833c716':
        ('fr-late-eight-source-lexical', [('a9beec3991d337bf79462ca41d1249dc2a6f14e014c1ebbf87824a850c6041eb',
                                      'fr-late-eight-exact-lexical-and-pos-points.jsonl.gz')]),
    '2bc86303f244698f214414f7176b494b6fc3e3b6c565f6443530ecdf850fe6fc':
        ('fr-late-sixteen-source-lexical', [('f8dfa993d971f9a179aafd502871be4200a174595f81f6d0298532dd913b6afe',
                                      'fr-late-sixteen-exact-lexical-and-pos-points.jsonl.gz')]),
    '481b9cc7de51fc94df3adc1c9792e5ce9981c95cf779d881cef009fc735ea8b8':
        ('corpes-late-nine-source-lexical', [('347baa38a50732f19ded21c796115afb70312df69e72f2e695af4276377d51b5',
                                      'es-corpes-late-nine-exact-lexical-points.jsonl.gz')]),
    '1a2ec622757a35b65444834a78b02ca7ceff00ca51d99c8973935640a0de1eda':
        ('sharoff-late-manual-source-lexical', [('b3154c4c526b0d07b89b79d6e0c3dd70147039127c64be3f6a6a8f96e1234b67',
                                      'ru-sharoff-late-manual-exact-lexical-point.jsonl.gz')]),
    '4e98ac1fc1e0303379e8b851c3fe367a78cc51a4055e5e42f1431138ba23a17f':
        ('corpes-luminiscencia-source-lexical', [('95dd70f41884667c79eda02560239ab0ef6a62f5865f9a10795ad1c9b7a439e5',
                                                'es-corpes-luminiscencia-pending-exact-lexical-point.jsonl.gz')]),
    'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad':
        ('corpes-dignatario-source-lexical', [('c25074577ace8e9c18cecaa8173a22a91eb743caa3e1061186ac855a922f2fcd',
                                              'es-corpes-dignatario-exact-lexical-point.jsonl.gz')]),
    '17cf31eb3f5f29749d4da4e754f42e470909fcdc9c37e60a534f77b57ce1ebaa':
        ('corpes-batch-eleven-source-lexical', [('7bad5e6612145114b68c17ebf82abb16d4d13ecb842a595830e60eb9cfafb031',
                                                'es-corpes-batch-eleven-exact-lexical-points.jsonl.gz')]),
    '4e16b6368a12799b5cf00ee23d6ea76c1dcba023cdadf102821ae2b8b1551db0':
        ('corpes-batch-25-source-lexical', [('6c4357e29e6ef4f9ace83fca65208ecfc05ae50706f6510bb01a702269830233',
                                            'es-corpes-batch-25-exact-lexical-points.jsonl.gz')]),
    '48af367d0fcb146fe102dde0b79050f95fab169c1ce0e67229c914b8b0850b7c':
        ('corpes-batch-40-source-lexical', [('9b2af80661055b5ff5765714a1090df00b1124346d37216dafcf42c7a9b31238',
                                            'es-corpes-batch-40-exact-lexical-points.jsonl.gz')]),
    '81e646ebbc028721f546ba43f5ddd524628625f6ade6dc77d5fdec8aa5ef40eb':
        ('corpes-batch-four-40-source-lexical', [('1de9549c4ab96912da142cfe39a13e98c11efb601021f434051dbcd69460bfac',
                                                 'es-corpes-batch-four-40-exact-lexical-points.jsonl.gz')]),
    '59e6da170358b8325f713a5ab95cea1a939ca4f2bf92cfd248b60652e0622cb0':
        ('corpes-batch-five-16-source-lexical', [('f5cfcc87f8cdc6f3cd2c3c57fb0ca3523cb6c639488db4db98111a93fedfaae2',
                                                 'es-corpes-batch-five-16-exact-lexical-points.jsonl.gz')]),
    '96d718b6daf3863a138abbff023450bf264da339a200ff7ab98a5fb1cfd1a8c2':
        ('dlex-late-21-source-lexical', [('dfd75cc73d299ec3d445f7625aa0517272ce1f4cb2a6fac06578c243287ddcf7',
                                          'de-dlex-late-21-exact-lexical-points.jsonl.gz')]),
    '0ae1e30597f4c43e3936e7d892ead9b02f1ed178aacc9ea7a15eb7118f9a9d38':
        ('corpes-conversacion-source-lexical', [('f491b9929c927ff3c2a9c7531136a1c77c6865ab890791ba732c6dd82afb98c4',
                                                'es-corpes-conversacion-exact-lexical-point.jsonl.gz')]),
    'cfc4be36730782404ed657aaae2d8effc9391f2f2d045adddc7f1e782966c7e3':
        ('fr-bulk-83-source-lexical', [('fed5bc0b6b25257a2f9d83f60662cbf670a92beb3f71cbe076b31fe18bccb277',
                                        'fr-bulk-83-exact-lexical-points.jsonl.gz')]),
    'a67342064647089a10c76aacc055a491327d201f6ab4604e97fdb01fb2ee5ab7':
        ('fr-strict-18-source-lexical', [('f18b678cae136229aa7143a480df42d919ca00ebd760782cabbb9e9c5223aa8e',
                                          'fr-strict-18-exact-lexical-points.jsonl.gz')]),
    '094c4de1fc8051760528951dbd95028ab560e8db03f0766d886be341003b0416':
        ('corpes-two-specialist-source-lexical', [('6609e6910ce8dcdba8f955c4e87b6f632a880c0fedd529104835966c3233f0e7',
                                                   'es-corpes-two-specialist-exact-lexical-points.jsonl.gz')]),
}


def read(path):
    return json.loads(path.read_text())


def twin_hashes(left, right):
    result={name:sha(left/name) for name in FILES}
    require(all(sha(right/name)==digest for name,digest in result.items()), 'prior replay twins differ')
    for rd in (left,right):
        require(read(rd/'rank/receipt.json')['inputs']['index']==result['index.sqlite'], 'rank/index drift')
        require(read(rd/'plan/plan.json')['index_sha256']==result['index.sqlite'], 'plan/index drift')
    return result


def write_json(path, data):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as fd:
        json.dump(data,fd,sort_keys=True,ensure_ascii=False,indent=2)
        fd.write('\n')
        fd.flush()
        os.fsync(fd.fileno())
    os.replace(fd.name,path)


IT_DON_ROLE_ANCHOR = '2ff5797de13ce6392ff57909c968dfa6dc739451e3326469df8542cf3c60fe57'
IT_DON_ROLE_GATE = 'b6c706e93d58517044c9dcac5954a2d457b421493b7d2b0e43c87a2477a15c7c'


def resume_rank_only_role(left,right,owner,frequency,checkpoints):
    # This approved rank-only step cannot be identified by a new SQLite digest.
    # Pin its rank and plan separately so the next I/O wave cannot lose the
    # documented negative result for the precise Italian DON role.
    expected=read(PACK/'exact-it-don-role-dual-replay.json')
    require(expected['role_gate_sha256']==IT_DON_ROLE_GATE
            and expected['replay_sha256']['index.sqlite']==IT_DON_ROLE_ANCHOR,
            'exact rank-role receipt anchor drift')
    baseline=twin_hashes(left,right)

    def verify(a,b):
        got=twin_hashes(a,b)
        require(got['index.sqlite']==baseline['index.sqlite']
                and got['remaining.jsonl.gz']==baseline['remaining.jsonl.gz']
                and got['receipt.json']==baseline['receipt.json'],
                'rank-only replay changed catalogue bytes or SQLite receipt')
        require(got==(expected['replay_sha256'] | {'receipt.json':baseline['receipt.json']}),
                'rank-only validated outputs differ from the approved receipt')

    before=read(left/'rank/receipt.json')['inputs']['inherited_role_gate']
    if before==IT_DON_ROLE_GATE:
        verify(left,right)
        return left,right,'input_already_reviewed'
    require(before==sha(PACK/'exact-inherited-role-methodology-review.json.gz'),
            'unknown predecessor for exact Italian rank-only role')
    final=checkpoints/('it-don-role-rank-only-'+IT_DON_ROLE_GATE[:16])
    if final.exists():
        verify(final/'first',final/'second')
        return final/'first',final/'second','reused'
    with tempfile.TemporaryDirectory(prefix='.stage643-late-role-',dir=checkpoints) as tmp:
        wrapper=Path(tmp)/'twin';wrapper.mkdir()
        def play(label):
            args=['bash',str(ROOT/'replay_stage643_exact_it_don_role.sh'),
                  str(left if label=='first' else right),str(owner),str(frequency),str(wrapper/label)]
            with (checkpoints/('it-don-role-rank-only-'+label+'.log')).open('wb') as log:
                subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
        with ThreadPoolExecutor(max_workers=2) as workers:
            list(workers.map(play,('first','second')))
        verify(wrapper/'first',wrapper/'second')
        wrapper.rename(final)
    return final/'first',final/'second','built'


FR_OUTSIDE_ALIAS_ANCHOR = 'a8ad9f9a6ad32dbb66557187ae67063b5690fcd86f07d40fc00535efdb2c9750'
FR_OUTSIDE_ALIAS_PREVIOUS_PIN = '6a4295025566bebe1bff1786809c0fdf3c2bc72a81f9eef10420a93bd41c36c0'
FR_OUTSIDE_ALIAS_PIN = '401a49ff3faac7134789e438909eded57dabda047a318245f9593c727316401c'


def resume_rank_only_fr_outside_alias(left,right,owner,frequency,checkpoints,fr_outside_native):
    expected=read(PACK/'exact-fr-two-outside-aliases-dual-replay.json')
    require(expected['alias_packet_sha256']==FR_OUTSIDE_ALIAS_PIN
            and expected['replay_sha256']['index.sqlite']==FR_OUTSIDE_ALIAS_ANCHOR,
            'exact outside rank receipt anchor drift')
    baseline=twin_hashes(left,right)

    def verify(a,b):
        got=twin_hashes(a,b)
        require(all(got[k]==baseline[k] for k in ('index.sqlite','receipt.json','remaining.jsonl.gz')),
                'outside lexical alias mutated the catalogue or a source receipt')
        require(got==expected['replay_sha256'],'outside alias outputs differ from exact replay')

    prior=read(left/'rank/receipt.json')['inputs'].get('outside_grammatical_alias')
    if prior==FR_OUTSIDE_ALIAS_PIN:
        verify(left,right)
        return left,right,'input_already_reviewed'
    require(prior in (None,FR_OUTSIDE_ALIAS_PREVIOUS_PIN),'unrecognized prior exterior grammar package')
    final=checkpoints/('fr-outside-nouns-rank-only-'+FR_OUTSIDE_ALIAS_PIN[:16])
    if final.exists():
        verify(final/'first',final/'second')
        return final/'first',final/'second','reused'
    if not fr_outside_native:
        return left,right,'requires_frozen_native_dictionary'
    with tempfile.TemporaryDirectory(prefix='.stage643-late-alias-',dir=checkpoints) as tmp:
        wrapper=Path(tmp)/'twin';wrapper.mkdir()
        def play(label):
            args=['bash',str(ROOT/'replay_stage643_exact_fr_outside_noun_alias.sh'),
                  str(left if label=='first' else right),str(owner),str(frequency),
                  str(fr_outside_native),str(wrapper/label),str(PACK/'fr-two-outside-noun-canonical-aliases.jsonl.gz')]
            with (checkpoints/('fr-outside-nouns-rank-only-'+label+'.log')).open('wb') as log:
                subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
        with ThreadPoolExecutor(max_workers=2) as workers:
            list(workers.map(play,('first','second')))
        verify(wrapper/'first',wrapper/'second')
        wrapper.rename(final)
    return final/'first',final/'second','built'


ES_NEGARSE_ROLE_GATE = '2d36cd85fed179dcdb00a7be200ff4697fbabb7c7e4b665d9d0819afb39da5ca'


def resume_rank_only_es_negarse(left,right,owner,frequency,checkpoints):
    expected=read(PACK/'exact-es-negarse-role-dual-replay.json')
    require(expected['role_gate_sha256']==ES_NEGARSE_ROLE_GATE
            and expected['replay_sha256']['index.sqlite']==FR_OUTSIDE_ALIAS_ANCHOR,
            'exact NEG pronominal rank receipt anchor drift')
    baseline=twin_hashes(left,right)

    def verify(a,b):
        got=twin_hashes(a,b)
        require(all(got[k]==baseline[k] for k in ('index.sqlite','receipt.json','remaining.jsonl.gz')),
                'Spanish exact pronominal role mutated the catalogue or a source receipt')
        require(got==expected['replay_sha256'],'Spanish exact pronominal role outputs differ')
    p=read(left/'rank/receipt.json')['inputs']
    require(p.get('outside_grammatical_alias')==FR_OUTSIDE_ALIAS_PIN
            and p.get('inherited_role_gate') in (IT_DON_ROLE_GATE, ES_NEGARSE_ROLE_GATE),
            'Spanish exact pronominal phase lost an earlier reviewed rank input')
    if p.get('inherited_role_gate')==ES_NEGARSE_ROLE_GATE:
        verify(left,right)
        return left,right,'input_already_reviewed'
    final=checkpoints/('es-negarse-role-rank-only-'+ES_NEGARSE_ROLE_GATE[:16])
    if final.exists():
        verify(final/'first',final/'second')
        return final/'first',final/'second','reused'
    with tempfile.TemporaryDirectory(prefix='.stage643-late-es-negarse-',dir=checkpoints) as tmp:
        wrapper=Path(tmp)/'twin';wrapper.mkdir()
        def play(label):
            args=['bash',str(ROOT/'replay_stage643_exact_es_negarse_role.sh'),
                  str(left if label=='first' else right),str(owner),str(frequency),str(wrapper/label)]
            with (checkpoints/('es-negarse-rank-only-'+label+'.log')).open('wb') as log:
                subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
        with ThreadPoolExecutor(max_workers=2) as workers:
            list(workers.map(play,('first','second')))
        verify(wrapper/'first',wrapper/'second')
        wrapper.rename(final)
    return final/'first',final/'second','built'


PON_ROLE_ANCHOR = '094c4de1fc8051760528951dbd95028ab560e8db03f0766d886be341003b0416'
PON_ROLE_GATE = '62dc689dff275b9de27a20098af9d549160bd96dc72a80ee52ea6883e5fe2f36'


def resume_rank_only_es_ponerla(left,right,owner,frequency,checkpoints):
    expected=read(PACK/'exact-es-ponerla-role-dual-replay.json')
    require(expected['role_gate_sha256']==PON_ROLE_GATE
            and expected['replay_sha256']['index.sqlite']==PON_ROLE_ANCHOR,
            'exact PON clitic rank receipt anchor drift')
    baseline=twin_hashes(left,right)

    def verify(a,b):
        got=twin_hashes(a,b)
        require(all(got[k]==baseline[k] for k in ('index.sqlite','receipt.json','remaining.jsonl.gz')),
                'Spanish exact idiom changed the catalogue or a source receipt')
        require(got==expected['replay_sha256'],'Spanish exact idiom rank outputs differ')
    p=read(left/'rank/receipt.json')['inputs']
    require(p.get('outside_grammatical_alias')==FR_OUTSIDE_ALIAS_PIN
            and p.get('late_outside_source_ceiling')==FR_OUTSIDE_BOOK_PIN
            and p.get('inherited_role_gate') in (ES_NEGARSE_ROLE_GATE,PON_ROLE_GATE),
            'Spanish exact idiom phase lost an earlier reviewed rank input')
    if p.get('inherited_role_gate')==PON_ROLE_GATE:
        verify(left,right)
        return left,right,'input_already_reviewed'
    require(baseline['rank/receipt.json']==expected['input_rank_receipt_sha256'],'exact PON rank input drift')
    final=checkpoints/('es-ponerla-role-rank-only-'+PON_ROLE_GATE[:16])
    if final.exists():
        verify(final/'first',final/'second')
        return final/'first',final/'second','reused'
    with tempfile.TemporaryDirectory(prefix='.stage643-late-es-ponerla-',dir=checkpoints) as tmp:
        wrapper=Path(tmp)/'twin';wrapper.mkdir()
        def play(label):
            args=['bash',str(ROOT/'replay_stage643_exact_es_ponerla_role.sh'),
                  str(left if label=='first' else right),str(owner),str(frequency),str(wrapper/label)]
            with (checkpoints/('es-ponerla-rank-only-'+label+'.log')).open('wb') as log:
                subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
        with ThreadPoolExecutor(max_workers=2) as workers:
            list(workers.map(play,('first','second')))
        verify(wrapper/'first',wrapper/'second')
        wrapper.rename(final)
    return final/'first',final/'second','built'


FR_OUTSIDE_BOOK_PIN = 'bc0a6422b5300a87ccc08f361c39fabee4b07cbd2afb3d84559c9a8fe4caf218'


def resume_rank_only_fr_book_ceiling(left,right,owner,frequency,checkpoints,books,fr_outside_native):
    expected=read(PACK/'exact-fr-puritaine-outside-upper-dual-replay.json')
    require(expected['proof_packet_sha256']==FR_OUTSIDE_BOOK_PIN
            and expected['replay_sha256']['index.sqlite']==FR_OUTSIDE_ALIAS_ANCHOR,
            'exact outside book upper receipt anchor drift')
    baseline=twin_hashes(left,right)

    def verify(a,b):
        got=twin_hashes(a,b)
        require(all(got[k]==baseline[k] for k in ('index.sqlite','receipt.json','remaining.jsonl.gz')),
                'new exterior book upper mutated catalogue or source records')
        require(got==expected['replay_sha256'],'outside book upper differs from exact replay')
    p=read(left/'rank/receipt.json')['inputs']
    require(p.get('outside_grammatical_alias')==FR_OUTSIDE_ALIAS_PIN
            and p.get('inherited_role_gate')==ES_NEGARSE_ROLE_GATE,
            'new exterior book upper lost an earlier reviewed rank input')
    prior=p.get('late_outside_source_ceiling')
    if prior==FR_OUTSIDE_BOOK_PIN:
        verify(left,right)
        return left,right,'input_already_reviewed'
    require(prior is None,'unrecognized prior exterior corpus ceiling packet')
    final=checkpoints/('fr-puritaine-book-upper-rank-only-'+FR_OUTSIDE_BOOK_PIN[:16])
    if final.exists():
        verify(final/'first',final/'second')
        return final/'first',final/'second','reused'
    if not (books and fr_outside_native):
        return left,right,'requires_frozen_book_and_native_sources'
    with tempfile.TemporaryDirectory(prefix='.stage643-late-book-upper-',dir=checkpoints) as tmp:
        wrapper=Path(tmp)/'twin';wrapper.mkdir()
        def play(label):
            args=['bash',str(ROOT/'replay_stage643_exact_fr_outside_book_ceiling.sh'),
                  str(left if label=='first' else right),str(owner),str(frequency),
                  str(books),str(fr_outside_native),str(wrapper/label)]
            with (checkpoints/('fr-puritaine-book-upper-rank-only-'+label+'.log')).open('wb') as log:
                subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
        with ThreadPoolExecutor(max_workers=2) as workers:
            list(workers.map(play,('first','second')))
        verify(wrapper/'first',wrapper/'second')
        wrapper.rename(final)
    return final/'first',final/'second','built'


def run(left,right,owner,frequency,checkpoints,books=None,wiki=None,bnc_originals=None,es_native=None,es_global=None,ru_originals=None,ru_wiki=None,de_native=None,de_global=None,it_originals=None,fr_outside_native=None):
    checkpoints.mkdir(parents=True,exist_ok=True)
    by_input = {base:(name,packets) for name,(base,packets) in LATE_WAVES.items()}
    require(len(by_input)==len(LATE_WAVES), 'ambiguous reviewed waves for input')
    require(not (set(FREQUENCY_WAVES)&set(by_input)), 'two waves consume the same index')
    by_input.update(FREQUENCY_WAVES)
    with (checkpoints/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        def inputs():
            return {'owner':sha(owner),'frequency':sha(frequency)} | {
                name:sha(path) for name,path in [('books',books),('wiki',wiki),('es_native',es_native),('es_global',es_global),('ru_wiki',ru_wiki),('de_native',de_native),('de_global',de_global),('fr_outside_native',fr_outside_native)] if path} | (
                    {name:sha(bnc_originals/name) for name in ('bnc-clean2.num','bnc-doc.num.xz','en_lookup.gz','edition.zip')}
                    if bnc_originals else {}) | ({name:sha(ru_originals/name) for name in ('rnc.tsv.xz','ruwac.tsv.xz','analyzer/pymorphy3_dicts_ru/data/words.dawg')} if ru_originals else {}) | ({name:sha(it_originals/name) for name in ('unigram.7z','probes.json','corpus.json')} if it_originals else {})
        pins = inputs()
        start = twin_hashes(left,right)['index.sqlite']
        current = start
        seen = {current}
        built,reused = [],[]
        rank_only_waves = {}
        blocked = None
        while current in by_input or current in (IT_DON_ROLE_ANCHOR,FR_OUTSIDE_ALIAS_ANCHOR,PON_ROLE_ANCHOR):
            if current==PON_ROLE_ANCHOR:
                left,right,state=resume_rank_only_es_ponerla(left,right,owner,frequency,checkpoints)
                rank_only_waves['es-ponerla-role']=state
            if current==IT_DON_ROLE_ANCHOR:
                left,right,state=resume_rank_only_role(left,right,owner,frequency,checkpoints)
                rank_only_waves['it-don-role']=state
            if current==FR_OUTSIDE_ALIAS_ANCHOR:
                if read(left/'rank/receipt.json')['inputs'].get('inherited_role_gate')!=ES_NEGARSE_ROLE_GATE:
                    left,right,state=resume_rank_only_fr_outside_alias(left,right,owner,frequency,checkpoints,fr_outside_native)
                    rank_only_waves['fr-outside-noun-aliases']=state
                    if state=='requires_frozen_native_dictionary':
                        blocked={'wave':'fr-outside-noun-aliases','reason':'original French dictionary required for first rank-only validation'}
                        break
                if read(left/'rank/receipt.json')['inputs'].get('late_outside_source_ceiling')!=FR_OUTSIDE_BOOK_PIN:
                    left,right,state=resume_rank_only_es_negarse(left,right,owner,frequency,checkpoints)
                    rank_only_waves['es-negarse-role']=state
                left,right,state=resume_rank_only_fr_book_ceiling(left,right,owner,frequency,checkpoints,books,fr_outside_native)
                rank_only_waves['fr-puritaine-book-upper']=state
                if state=='requires_frozen_book_and_native_sources':
                    blocked={'wave':'fr-puritaine-book-upper','reason':'original French book frequencies and dictionary required for first rank-only validation'}
                    break
            if current not in by_input:
                break
            name,packets=by_input[current]
            lexical = current in FREQUENCY_WAVES
            bnc=name in ('bnc-five-source-contextual','bnc-ten-source-contextual','bnc-thirteen-source-contextual','bnc-21-source-contextual','bnc-35-source-contextual','bnc-37-source-contextual','bnc-extra-five-source-contextual','bnc-extra-seven-source-contextual')
            corpes=name in ('corpes-eight-source-lexical','corpes-late-nine-source-lexical','corpes-luminiscencia-source-lexical','corpes-dignatario-source-lexical','corpes-batch-eleven-source-lexical','corpes-batch-25-source-lexical','corpes-batch-40-source-lexical','corpes-batch-four-40-source-lexical','corpes-batch-five-16-source-lexical','corpes-conversacion-source-lexical','corpes-two-specialist-source-lexical')
            sharoff=name in ('sharoff-five-source-lexical','sharoff-late-manual-source-lexical')
            dlex=name in ('dlex-eight-source-lexical','dlex-late-21-source-lexical')
            itwac=name=='itwac-degnamente-contextual'
            if itwac and not it_originals:
                blocked={'wave':name,'reason':'exact original itWaC archive and decoded concordance proof required'}
                break
            if dlex and not (de_native and de_global):
                blocked={'wave':name,'reason':'exact German dictionary carrier paths required'}
                break
            if sharoff and not (ru_originals and ru_wiki):
                blocked={'wave':name,'reason':'exact Russian tagged originals and dictionary carrier required'}
                break
            if corpes and not (es_native and es_global):
                blocked={'wave':name,'reason':'exact Spanish dictionary carrier paths required'}
                break
            if bnc and not bnc_originals:
                blocked={'wave':name,'reason':'exact BNC original files required'}
                break
            if lexical and not bnc and not corpes and not sharoff and not dlex and not itwac and not (books and wiki):
                blocked={'wave':name,'reason':'exact original Lexique and Lexik paths required'}
                break
            (source_sha, source_name),=packets
            source=PACK/source_name
            require(sha(source)==source_sha,'reviewed packet digest drift')
            final=checkpoints/(name+'-'+source_sha[:16])
            def check(out):
                checker=verify_frequency if lexical else verify
                return checker(left,out/'first',out/'second',source)
            if final.exists():
                receipt=check(final)
                require(read(final/'validated.json')==receipt,'cached verification changed')
                reused.append(name)
            else:
                with tempfile.TemporaryDirectory(prefix='.stage643-late-',dir=checkpoints) as tmp:
                    wrapper=Path(tmp)/'checkpoint'
                    wrapper.mkdir()
                    def play(label):
                        args=['bash',str(ROOT/'replay_stage643_after_frequency.sh'),
                              str(left if label=='first' else right),str(owner),str(frequency),
                              str(wrapper/label),name]
                        if bnc:
                            args=['bash',str(ROOT/'replay_stage643_exact_bnc_floor_increment.sh'),
                                  str(left if label=='first' else right),str(owner),str(frequency),
                                  str(bnc_originals),str(source),source_sha,str(wrapper/label)]
                        elif itwac:
                            args=['bash',str(ROOT/'replay_stage643_exact_itwac_floor_increment.sh'),
                                  str(left if label=='first' else right),str(owner),str(frequency),
                                  str(it_originals),str(source),source_sha,str(wrapper/label)]
                        elif dlex:
                            args=['bash',str(ROOT/'replay_stage643_exact_dlex_frequency_increment.sh'),
                                  str(left if label=='first' else right),str(owner),str(frequency),
                                  str(de_native),str(de_global),str(source),source_sha,str(wrapper/label)]
                        elif sharoff:
                            args=['bash',str(ROOT/'replay_stage643_exact_sharoff_frequency_increment.sh'),
                                  str(left if label=='first' else right),str(owner),str(frequency),
                                  str(ru_originals),str(ru_wiki),str(source),source_sha,str(wrapper/label)]
                        elif corpes:
                            args=['bash',str(ROOT/'replay_stage643_exact_corpes_frequency_increment.sh'),
                                  str(left if label=='first' else right),str(owner),str(frequency),
                                  str(es_native),str(es_global),str(source),source_sha,str(wrapper/label)]
                        elif lexical:
                            args=['bash',str(ROOT/'replay_stage643_exact_fr_frequency_increment.sh'),
                                  str(left if label=='first' else right),str(owner),str(frequency),
                                  str(books),str(wiki),'combined' if name in ('fr-eight-source-lexical','fr-late-eight-source-lexical','fr-late-sixteen-source-lexical') else 'full',str(source),source_sha,current,str(wrapper/label)]
                        with (checkpoints/(name+'-'+label+'.log')).open('wb') as log:
                            subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
                    with ThreadPoolExecutor(max_workers=2) as workers:
                        list(workers.map(play,('first','second')))
                    receipt=check(wrapper)
                    require(sha(source)==source_sha and pins==inputs(),
                            'inputs changed while replaying')
                    write_json(wrapper/'validated.json',receipt)
                    wrapper.rename(final)
                built.append(name)
            left,right=final/'first',final/'second'
            current=(receipt['output_sha256'] if lexical else receipt['replay_sha256'])['index.sqlite']
            require(current not in seen,'reviewed replay cycle')
            seen.add(current)
        last={'schema':'stage643-reviewed-late-cycle/1','starting_sha256':start,
              'checkpoint_sha256':current,'checked_inputs':pins,'built_waves':built,
              'reused_waves':reused,'rank_only_waves':rank_only_waves,'left':str(left),'right':str(right),
              'awaits_new_verified_evidence':blocked is None,'blocked_next_wave':blocked,
              'stage_completed':False}
        write_json(checkpoints/'latest-validated.json',last)
        return last


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('left','right','owner','frequency','checkpoints'):
        p.add_argument('--'+name,required=True,type=lambda s:Path(s).resolve())
    for name in ('books','wiki','bnc-originals','es-native','es-global','ru-originals','ru-wiki','de-native','de-global','it-originals','fr-outside-native'):
        p.add_argument('--'+name,type=lambda s:Path(s).resolve())
    print(json.dumps(run(**vars(p.parse_args())),sort_keys=True))
