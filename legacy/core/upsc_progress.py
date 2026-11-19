"""MY SOUL AI — UPSC progress analytics (read-only)."""
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / 'database' / 'mysoul.db'


def progress_summary(db_path=DB):
    """Return progress from recorded practice and revision data."""
    db_path = Path(db_path)
    if not db_path.is_file():
        raise FileNotFoundError(db_path)

    con = sqlite3.connect(
        f'file:{db_path.resolve()}?mode=ro', uri=True
    )
    con.row_factory = sqlite3.Row
    try:
        subjects = [dict(row) for row in con.execute("""
            SELECT subject, COUNT(*) AS attempts,
                   ROUND(100.0 * SUM(score) /
                   NULLIF(SUM(max_score), 0), 1) AS percentage
            FROM upsc_practice
            WHERE score >= 0 AND score <= max_score
            GROUP BY subject
            ORDER BY percentage ASC, subject ASC
        """)]

        topics = [dict(row) for row in con.execute("""
            SELECT status, COUNT(*) AS total
            FROM upsc_topics
            GROUP BY status ORDER BY status
        """)]

        revisions = [dict(row) for row in con.execute("""
            SELECT id, subject, topic, due_date,
                   CASE WHEN due_date < date('now')
                   THEN 1 ELSE 0 END AS overdue
            FROM upsc_revision
            WHERE completed = 0
            ORDER BY due_date ASC, id ASC LIMIT 20
        """)]

        return {
            'subjects': subjects,
            'weak_subjects': [
                s for s in subjects if s['percentage'] < 60
            ],
            'topic_status': topics,
            'pending_revisions': revisions,
            'practice_attempts': sum(
                s['attempts'] for s in subjects
            ),
            'has_practice_data': bool(subjects)
        }
    finally:
        con.close()


if __name__ == '__main__':
    from pprint import pprint
    pprint(progress_summary())
