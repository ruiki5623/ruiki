"""Synthetic SQLite FTS5 retrieval and explicit eligibility checks; no LLM."""
import json
import sqlite3

DOCS = [
    ('scale_cad', 'cad', 'physical_reference', 'scale ratio dimension model length'),
    ('scale_photo', 'photo', 'camera_calibrated', 'scale ratio dimension model length'),
    ('scale_model', 'model', 'physical_reference', 'scale ratio dimension model length'),
    ('contrast_ui', 'ui', 'srgb_profile', 'color contrast luminance profile'),
    ('contrast_photo', 'photo', 'camera_profile', 'color contrast luminance profile'),
    ('feedback_fan', 'fan', 'tachometer_valid', 'feedback control target measured state'),
    ('feedback_software', 'software', 'oracle_available', 'feedback control target measured state'),
    ('rpm_command', 'fan', 'never', 'feedback control target measured state rpm pwm'),
    ('scale_vi', 'cad', 'physical_reference', 'tỉ lệ kích thước mô hình'),
    ('scale_unrelated', 'sales', 'sales_data', 'scale ratio dimension model length'),
]
# Query, caller-supplied domain and validated predicates, expected top result or abstention.
CASES = [
    ('scale ratio', 'cad', {'physical_reference'}, 'scale_cad'),
    ('scale ratio', 'photo', {'camera_calibrated'}, 'scale_photo'),
    ('scale ratio', 'model', {'physical_reference'}, 'scale_model'),
    ('color contrast', 'ui', {'srgb_profile'}, 'contrast_ui'),
    ('color contrast', 'photo', {'camera_profile'}, 'contrast_photo'),
    ('feedback control', 'fan', {'tachometer_valid'}, 'feedback_fan'),
    ('feedback control', 'software', {'oracle_available'}, 'feedback_software'),
    ('ti le', 'cad', {'physical_reference'}, 'scale_vi'),
    ('scale ratio', 'photo', set(), None),
    ('feedback control', 'fan', set(), None),
    ('color contrast', 'cad', {'physical_reference'}, None),
    ('unknown term', 'cad', {'physical_reference'}, None),
]

def main():
    db = sqlite3.connect(':memory:')
    db.execute("CREATE VIRTUAL TABLE skills USING fts5(id UNINDEXED, domain UNINDEXED, guard UNINDEXED, body, tokenize='unicode61 remove_diacritics 2')")
    db.executemany('INSERT INTO skills VALUES(?,?,?,?)', DOCS)
    outcomes = []
    for query, domain, context, expected in CASES:
        rows = db.execute('SELECT id,domain,guard FROM skills WHERE skills MATCH ? ORDER BY bm25(skills), id', (query,)).fetchall()
        raw = rows[0][0] if rows else None
        eligible = [r for r in rows if r[1] == domain and r[2] != 'never' and r[2] in context]
        guarded = eligible[0][0] if eligible else None
        outcomes.append(dict(query=query, domain=domain, expected=expected, raw=raw, guarded=guarded))
    result = dict(sqlite=sqlite3.sqlite_version, documents=len(DOCS), cases=len(CASES), raw_correct=sum(x['raw']==x['expected'] for x in outcomes), guarded_correct=sum(x['guarded']==x['expected'] for x in outcomes), raw_false_accept=sum(x['expected'] is None and x['raw'] is not None for x in outcomes), guarded_false_accept=sum(x['expected'] is None and x['guarded'] is not None for x in outcomes), outcomes=outcomes)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    assert result['guarded_correct'] == len(CASES)
    db.close()

if __name__ == '__main__':
    main()
