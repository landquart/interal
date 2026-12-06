"""Preserve the proof grade of prior contextual floors when a finite upper is added."""
import sqlite3,sys,json
from pathlib import Path
from automatic_frequency import digest,dbread,canon
BASE='66f7befd45ad1d22f3879a4a3b6d2a5a150a08d3ebc6ad6d18f767611556f037'
INPUT='da75c954ef699f445fe22cad4693ff479fdd86b7bd70b63424bfcf875fdcd67f'
def run(b,i,o):
    assert digest(b)==BASE and digest(i)==INPUT and not o.exists()
    base=dbread(b);old=dbread(i);c=sqlite3.connect(o);old.backup(c);c.execute('pragma foreign_keys=on');fix=[]
    with c:
        for lex,s,lo,hi,e in base.execute("select lexeme_id,source_id,ipm_lower,ipm_upper,evidence from ipm_lexeme_source where state='verified_exact_contextual_lexical_floor' order by 1,2"):
            state,l,h,raw=old.execute('select state,ipm_lower,ipm_upper,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(lex,s)).fetchone()
            assert l==lo and (hi is None or h<=hi)
            if state=='verified_exact_contextual_lexical_floor':continue
            assert state=='bounded_interval' and hi is None and h is not None
            assert all(p in json.loads(raw)['proofs'] for p in json.loads(e)['proofs'])
            c.execute("update ipm_lexeme_source set state='verified_exact_contextual_lexical_floor' where lexeme_id=? and source_id=?",(lex,s));fix.append({'lexeme':lex,'source':s,'IPM':[l,h]})
    assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
    assert len(fix)==2; c.close();old.close();base.close();o.with_suffix('.json').write_text(canon({'input_index_sha256':INPUT,'output_sha256':digest(o),'preserved_contextual_floor_labels':fix,'frequency_changes':0,'membership_changes':0})+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
