-- Run in SQLite with interal.sqlite open and the recovered D414 file named source.sqlite.
ATTACH DATABASE 'file:source.sqlite?mode=ro' AS source;
CREATE TEMP VIEW entry_source AS
 SELECT e.id, e.model, e.lexeme, e.sense, m.payload AS membership_record,
        s.payload AS archived_sense_record
 FROM main.entry e JOIN source.membership m ON e.id=m.id
 AND e.lexeme=m.lexeme_id AND e.sense=m.sense_id
 JOIN source.d414_sense_input s ON s.id=e.id AND s.model=e.model;
