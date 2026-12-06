#!/usr/bin/env python3
"""Apply a reviewed exact-ID extension after the locked frequency replay."""
import argparse
import gzip
import json
import tempfile
from pathlib import Path

from apply_stage643_verified_increment import payload_sha, run, rows
from restore_stage643_locked_projection import canon, require, ro, sha

BASELINE = 'ed693d6b573c4cf498de6a72e0c62ed35ad3bc62c7b38e73a9b8a820e8b247ca'
PACK = Path(__file__).with_name('closeout-replay-20261206')
BATCHES = [('29f67031f232feb06e4eef7180b2360c31ae89da692d59d12ab390cfc0193b9e',
            'es-reglaje-regional-exact-201.jsonl.gz')]

LATE_WAVES = {
    'reglaje': (BASELINE, BATCHES),
    'empanizado': ('5af022c98bd8646fdba3f9a103b6d8d9ee62a91b0767cf79bbdc229ad6f5bad3',
                   [('9246465dcf20c14caa48002d4d3370a13037fe5f985ab213758fb2e28bdfbdb4',
                     'es-pan-empanizado-exact-202.jsonl.gz')]),
    'judiciaire': ('75294b3cd86da27f24efd566285a9a3475c1c3d42b6c9521e20e777ff4642cf6',
                   [('7b07242b85432501b14fd75c5bb72cd48ccf0c8249ecc6abd02263a3e52b5617',
                     'fr-judiciaire-exact-5685.jsonl.gz')]),
    'manufactura': ('1692b43667327c0aacf011162cb2e08be9dac79c1cef61fcea2d50a7003f1d30',
                    [('cc2f610434aed1031ca56622eff5410b7800ac86299cc87fc0b00d6bc29d8115',
                      'es-manufactura-exact-process-82.jsonl.gz')]),
    'grada': ('f379bc9669f8bd66f708a814141109a5fbe947524577cbb75d6d03919997a995',
              [('a4612c168c59948a2b4877c35d7ace9ab6511e1abc6e1d838f3b0c99863b38e0',
                'es-grada-nautical-exact-slot4.jsonl.gz')]),
    'sensorial': ('7d522123edd21607be6188f6d7978007925f442dee70fcf6853ff5f3c372ccf6',
                  [('ce03e1d944c944c61f3af4dbad455f74b9cb910f828206114ff8c3e02c51d06f',
                    'es-sensorial-exact-868.jsonl.gz')]),
    'fondeo': ('cacf4a39c3a6e7b08c042187a0ed3ff65c012a24d7b85858d1c4a6c36119f102',
               [('42a134d1c6a8acb9e5e041845762d71a461b0c9d6376103172932603352db21b',
                 'es-fondeo-anchor-exact-slot0.jsonl.gz')]),
    'refineria': ('f875a4831f4a74ab65a0deb1759ad58cc0a4c135d4a71f550639f1ee6dee599e',
                  [('dc63b0a2c6f0340b22c53bd8629fd70bd829bfb2d31ef5dbeb150de24626c9f5',
                    'es-refineria-exact-slot0.jsonl.gz')]),
    'es-convergence': ('bf9a18183ec2007ab36f53b7ff7a68ccf631ed27440829340f719939aab872e8',
                  [('f46cdb529e6b90221277ec14a56b5febdb4fa7a9c99c171c9728f768b32186ba',
                    'es-sequito-insolvencia-exact-convergence.jsonl.gz')]),
    'es-memorial': ('82f19ad19317c2994993d54e066cb66fcbf6352cac6514e3e16126996186849b',
                    [('6941e848bd2a5e33be9cf9a80cabb9b7da219aa462cafba0297e59818c6d84ff',
                      'es-memorial-6968-exact-both-roles-review.jsonl.gz')]),
    'fr-luminescent': ('28f38343be7febba8e93d619da73264729ad1e8c765da09c6217e6c8d8b06458',
                       [('2440ac4691bb4fccbccf015a0c67e7999841b928afda3ce809c32c236fb3f199',
                         'fr-luminescent-6736-exact-recipient-adjective-convergence.jsonl.gz')]),
    'es-dignatario': ('a8ad9f9a6ad32dbb66557187ae67063b5690fcd86f07d40fc00535efdb2c9750',
                      [('5a665e58406f3eddf20a8ca4c175dccf70ff2cd67c6c23537a0d87b3db3c5c52',
                        'es-dignatario-3788-original-1811-parallel-first-convergence.jsonl.gz')]),
    'es-reglaje-graphic': ('25ebdcfe857efc6ea0f2b2bd72432697b6a37407d4e0e4009b9fd43ec2b8aadb',
                         [('ff414a963d15004cdc9804740caa946f5b4965a560697bba9b476d52671df5ff',
                           'es-reglaje-two-graphic-few-verified.jsonl.gz')]),
    'es-conversacion-thll': ('95135058cf40f795291324a4831475eacc433c0bbe5014831c2f0c196fbe0562',
                            [('822cbf02e487cd62f2dc1a1ee90bff7a0638a65709df9fb4f875030c114d23fc',
                              'es-conversacion-12533-thll-verified.jsonl.gz')]),
}


def apply(index, owner, queue, out, wave='reglaje'):
    baseline, batches = LATE_WAVES[wave]
    require(sha(index) == baseline, 'post-frequency baseline digest mismatch')
    batch = []
    with ro(index) as frozen, ro(owner) as authority:
        for digest, name in batches:
            path = PACK / name
            require(sha(path) == digest, 'unreviewed late proof packet')
            for item in rows(path):
                data = frozen.execute('select payload from intake_identity where id=?', (item['scope'],)).fetchone()
                exact = json.loads(data[0]) if data is not None else None
                if exact is not None:
                    require(payload_sha(exact) == item['exact_identity_payload_sha256'], 'late intake digest mismatch')
                require(not any(authority.execute(sql, params).fetchone() for sql, params in (
                    ('select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status=? and e.language=? and e.word=?',
                     ('excluded', item['language'], item['word'])),
                    ('select 1 from batch_owner_review where scope_id=?', (item['scope'],)),
                    ('select 1 from catalog_owner_decision_history where id=?', (item['scope'],)))),
                    'owner boundary for late ordinary scope')
                locus = item['proof']['exact_authorized_scope_locus']
                if isinstance(locus, dict):
                    original = authority.execute('select status,payload from archival_diagnostic where id=?',
                                                 (item['scope'],)).fetchone()
                    require(original and original[0] == 'derivative_working_only', 'late archive scope not admitted')
                    archive = json.loads(original[1])
                    require(locus == archive['locator'] and item['proof']['archive_gloss'] == archive['gloss']
                            and (archive['lexeme_id'], archive['sense_id'], archive['family_id'])
                            == (item['lexeme'], item['sense'], item['family']), 'frozen archive locus mismatch')
                    if exact is None:
                        require(payload_sha(archive) == item['exact_identity_payload_sha256'],
                                'late archive identity digest mismatch')
                else:
                    require(exact is not None and locus in exact['source_loci'], 'frozen sense locus mismatch')
            batch.append((digest, path))
    require(not out.exists(), 'cannot overwrite existing output')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / 'result'
        input_path = Path(tmp) / 'input.json'
        input_path.write_text(json.dumps({'sha256': baseline}))
        run(index, input_path, owner, queue, batch, staged)
        receipt = json.loads((staged / 'receipt.json').read_text())
        applied = set(receipt['new_scope_ids'])
        old = rows(queue)
        new = [r for r in old if r['id'] not in applied]
        require(len(old) - len(new) == len(applied), 'unexpected queue identity drift')
        (staged / 'remaining.jsonl.gz').write_bytes(gzip.compress((''.join(canon(row)+chr(10) for row in new)).encode(), mtime=0))
        staged.rename(out)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('index', 'owner', 'queue', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--wave', choices=LATE_WAVES, default='reglaje')
    apply(**vars(parser.parse_args()))
