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

ROOT = Path(__file__).resolve().parent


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


def run(left,right,owner,frequency,checkpoints):
    checkpoints.mkdir(parents=True,exist_ok=True)
    by_input = {base:(name,packets) for name,(base,packets) in LATE_WAVES.items()}
    require(len(by_input)==len(LATE_WAVES), 'ambiguous reviewed waves for input')
    with (checkpoints/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        pins = {'owner':sha(owner),'frequency':sha(frequency)}
        start = twin_hashes(left,right)['index.sqlite']
        current = start
        seen = {current}
        built,reused = [],[]
        while current in by_input:
            name,packets=by_input[current]
            (source_sha, source_name),=packets
            source=PACK/source_name
            require(sha(source)==source_sha,'reviewed packet digest drift')
            final=checkpoints/(name+'-'+source_sha[:16])
            def check(out):
                return verify(left,out/'first',out/'second',source)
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
                        with (checkpoints/(name+'-'+label+'.log')).open('wb') as log:
                            subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT)
                    with ThreadPoolExecutor(max_workers=2) as workers:
                        list(workers.map(play,('first','second')))
                    receipt=check(wrapper)
                    require(sha(source)==source_sha and pins=={'owner':sha(owner),'frequency':sha(frequency)},
                            'inputs changed while replaying')
                    write_json(wrapper/'validated.json',receipt)
                    wrapper.rename(final)
                built.append(name)
            left,right=final/'first',final/'second'
            current=receipt['replay_sha256']['index.sqlite']
            require(current not in seen,'reviewed replay cycle')
            seen.add(current)
        last={'schema':'stage643-reviewed-late-cycle/1','starting_sha256':start,
              'checkpoint_sha256':current,'checked_inputs':pins,'built_waves':built,
              'reused_waves':reused,'left':str(left),'right':str(right),
              'awaits_new_verified_evidence':True,'stage_completed':False}
        write_json(checkpoints/'latest-validated.json',last)
        return last


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('left','right','owner','frequency','checkpoints'):
        p.add_argument('--'+name,required=True,type=lambda s:Path(s).resolve())
    print(json.dumps(run(**vars(p.parse_args())),sort_keys=True))
