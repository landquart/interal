"""Resume only verified stages of the 6.4.3 corpus replay, no production writes."""
import argparse,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from automatic_frequency import digest,canon
PIN={
 'ru-upper':{'index.sqlite':'303743b491c9ec997eb268287921713f579b0ac781c31ccdb5e9a388422fb05e','index.jsonl.gz':'28cf2d47a09f741f00981853c82b032c1744e9c2460decfeb0af04aac51efff0'},
 'ru-rank':{'model-audit.jsonl.gz':'5101528570860d9eb55593e2162c669500865b08bce3fc927687558780ccd6d2'},
 'lemma-upper':{'index.sqlite':'3d7ff3ea431cdb8aa407523d8e464641feb264c363cde4db60ed7b6dca4d28c8','index.jsonl.gz':'c3b4c9bb4c97e09c92e04b2ff0e7cf11831d1c4bfa70cd529e744389e02fe738','collected.jsonl.gz':'286d0cbe80f6145e50bedf6b803bbcdbe3f4b5030ad692363bd3ac664ecbec32'},
 'lemma-rank':{'model-audit.jsonl.gz':'268f45465f4c3b14a42feabe8ef5c0cfd00c0276da60dee15672e415858e3986'},
 'dlex-upper':{'index.sqlite':'da75c954ef699f445fe22cad4693ff479fdd86b7bd70b63424bfcf875fdcd67f','index.jsonl.gz':'b4b665a64e1b767f6d18d1815e78a41023192f5de992a8932ced29e913b59f13'},
 'corpus-final':{'index.sqlite':'a30d438c8be92559da8ca79dfee143c9cc0f3b0074d2223fb1079d52bfef53f9'},
 'corpus-rank':{'model-audit.jsonl.gz':'268f45465f4c3b14a42feabe8ef5c0cfd00c0276da60dee15672e415858e3986','receipt.json':'8f76e9a18bd999d8117c259f30b187f6a92ff85c924102597c1d62380c8bfa1e','heritage-rank-scenarios.json':'d0e59d8531b556b80750a32361998cc9c1ce3b589d47cdbe6993826c86e12c2f','nav-boundary-sensitivity.json':'2f5fedbd1b7be39101584530f31d38a8335216da923b1240b20d994a1b377c66','family-language-top5.jsonl.gz':'793c54965f8e172dd332141773047fc84173d6dfc78fff0999ec43e17a2c01cb'},
 'corpus-scope-audit':{'scope-audit.jsonl.gz':'c9a5479ca9cf8ed5730f656f84c4b77428682c85dd956f2e6d89e56aaf3bffeb'}
}
def run(work,pack,n):
    work=work.resolve();pack=pack.resolve();code=Path(__file__).resolve().parent
    def loc(s):return work/f'{s}-{n}'
    def valid(s,p):return all((p/x).is_file() and digest(p/x)==h for x,h in PIN[s].items())
    def step(s,call):
        dest=loc(s)
        if dest.exists():
            if not valid(s,dest):raise ValueError('invalid existing checkpoint: '+str(dest))
            print('verified resume',dest,flush=True);return
        with tempfile.TemporaryDirectory(dir=work,prefix='.stage643-corpus-') as td:
            tmp=Path(td)/'stage';call(tmp)
            if not valid(s,tmp):raise ValueError('output checkpoint mismatch: '+s)
            os.replace(tmp,dest);print('verified published local checkpoint',dest,flush=True)
    def invoke(script,*args):subprocess.run([sys.executable,str(code/script),*map(str,args)],check=True)
    current=loc('review-final');base=loc('latest-baseline');freq=work/'freq/result/frequency.sqlite';fr=work/'outside-review-2';reuse=work/'reuse-review-2';sources=work/'sources';z=sources/'Interal_locked_frequency.zip';nav=work/'final-hold-1/nav-hold.json'
    def ru(tmp):tmp.mkdir();invoke('mass_ru_original_upper.py',current/'index.sqlite',sources/'original-ru',z,tmp/'index.sqlite')
    step('ru-upper',ru)
    step('ru-rank',lambda t:invoke('replay_ru_original_rank.py',current,base,freq,pack,fr,reuse,loc('ru-upper'),t))
    def lemma(tmp,script,prior):
        tmp.mkdir();invoke(script,'collect',loc(prior)/'index.sqlite',sources/'original-lemma',z,tmp/'collected.jsonl.gz');invoke(script,'apply',loc(prior)/'index.sqlite',tmp/'collected.jsonl.gz',tmp/'index.sqlite')
    step('lemma-upper',lambda t:lemma(t,'mass_original_lemma_upper.py','ru-upper'))
    step('lemma-rank',lambda t:invoke('replay_lemma_original_rank.py',current,base,freq,pack,fr,reuse,loc('ru-upper'),loc('ru-rank'),loc('lemma-upper'),t))
    step('dlex-upper',lambda t:lemma(t,'mass_dlex_folded_upper.py','lemma-upper'))
    def labels(tmp):tmp.mkdir();invoke('preserve_contextual_floor_labels.py',current/'index.sqlite',loc('dlex-upper')/'index.sqlite',tmp/'index.sqlite')
    step('corpus-final',labels)
    step('corpus-rank',lambda t:invoke('replay_final_corpus_audit.py',current,base,freq,pack,fr,reuse,loc('corpus-final'),loc('lemma-rank'),nav,t))
    step('corpus-scope-audit',lambda t:invoke('audit_all_current_scopes.py',current,loc('corpus-final'),loc('corpus-rank'),pack,t))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('work',type=Path);p.add_argument('pack',type=Path);p.add_argument('copy',choices=('1','2'));a=p.parse_args();run(a.work,a.pack,a.copy)
