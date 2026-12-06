"""One exact lexical frequency without a new or forced derivational binding."""
import hashlib
import json
from restore_stage643_locked_projection import LOCK,canon,require,ro,sha

PACKET_PIN='95dd70f41884667c79eda02560239ab0ef6a62f5865f9a10795ad1c9b7a439e5'
SCOPE='et11:membership:6743'

def verify_pending(db,owner,packet,row):
    require(owner is not None and sha(owner)==LOCK['owner_base'] and sha(packet)==PACKET_PIN,
            'unreviewed unbound lexical frequency or owner index')
    s,=row['archived_bindings']
    require((s['scope'],s['model'],row['lexeme'],row['word'],row['raw_pos'])==
            (SCOPE,None,'et11:lexeme:6743','luminiscencia','N') and row['pending_morphology_not_changed']
            and not row['sense_IPM_certified'],'pending lexical scope changed')
    require(not db.execute('select 1 from membership where id=?',(SCOPE,)).fetchone()
            and not db.execute('select 1 from owner_model_resolution where scope=?',(SCOPE,)).fetchone()
            and not db.execute('select 1 from residual where id=? and protected=1',(SCOPE,)).fetchone(),
            'pending scope already bound or protected')
    with ro(owner) as old:
        status,body=old.execute('select status,payload from archival_diagnostic where id=?',(SCOPE,)).fetchone()
    a=json.loads(body)
    require(status=='derivative_working_only' and a['source_status']=='confirmed'
        and (a['lexeme_id'],a['sense_id'],a['family_id'],a['gloss'])==
            (row['lexeme'],s['sense_locator'],s['family'],s['archived_reading'])
        and hashlib.sha256(canon(a).encode()).hexdigest()==row['exact_pending_morphology_archive_payload_sha256'],
        'unconfirmed or changed original pending scope')
