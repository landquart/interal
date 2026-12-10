"""Small read-only negative controls for exact recorded competition."""
import copy,json,sys
from pathlib import Path
from compile import ro,verify,T,A
locks=json.loads(Path(__file__).with_name('locks.json').read_text())
models=locks['models']; raw=locks['source_witnesses']
with ro(sys.argv[1]) as db:
    assert len(verify(db,models,raw)['models'])==10
    for model,change in (
        ('jac:de:latin-pivot:proiectio', lambda p:p['routes']['projektieren\tverb'].__setitem__('upper',25.87393749203577)),
        ('ced:de:latin-pivot:processio', lambda p:p['routes'].pop('stoffwechselprozess\tnoun')),
        ('reg:de:latin-pivot:directio', lambda p:p['routes']['generaldirektor\tnoun'].__setitem__('separate_destination','stage643:model:reg:de:latin-pivot:directio')),
        ('fac:de:latin-pivot:perfectio', lambda p:p['archive'][T[0]].__setitem__(A[0],'0'*64)),
        ('struct:de:latin-pivot:constructivus', lambda p:p['events'].pop()),
    ):
        changed=copy.deepcopy(models);change(changed['stage643:model:'+model])
        try:verify(db,changed,raw)
        except (ValueError,KeyError):pass
        else:raise AssertionError(model)
print('5 negative guards passed')
