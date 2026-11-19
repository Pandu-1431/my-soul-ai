"""Read-only UPSC analytics for MY SOUL AI."""
import sqlite3
from datetime import date
from pathlib import Path

DEFAULT_DB = (
    Path(__file__).resolve().parent.parent
    / 'database' / 'mysoul.db'
)


def analytics_summary(db_path=DEFAULT_DB, today=None):
    """Return study statistics without modifying the database."""
    today = today or date.today().isoformat()

    result = {
        'practice': {
            'attempts': 0,
            'total_score': 0,
            'total_max_score': 0,
            'accuracy_percent': None
        },
        'subjects': [],
        'topics': {
            'total': 0,
            'completed': 0,
            'in_progress': 0,
            'not_started': 0,
            'average_confidence': None
        },
        'revisions': {
            'pending': 0,
            'overdue': 0,
            'completed': 0
        },
        'low_confidence_topics': []
    }

    uri = (
        Path(db_path).resolve().as_uri()
        + '?mode=ro'
    )

    with sqlite3.connect(uri, uri=True) as con:
        row = con.execute(
            'SELECT COUNT(*), '
            'COALESCE(SUM(score),0), '
            'COALESCE(SUM(max_score),0) '
            'FROM upsc_practice'
        ).fetchone()

        count, score, maximum = row

        result['practice'].update(
            attempts=count,
            total_score=score,
            total_max_score=maximum,
            accuracy_percent=(
                round(100 * score / maximum, 2)
                if maximum else None
            )
        )

        for subject, attempts, earned, possible in con.execute(
            'SELECT subject, COUNT(*), '
            'SUM(score), SUM(max_score) '
            'FROM upsc_practice '
            'GROUP BY subject ORDER BY subject'
        ):
            result['subjects'].append({
                'subject': subject,
                'attempts': attempts,
                'accuracy_percent': (
                    round(100 * earned / possible, 2)
                    if possible else None
                )
            })

        row = con.execute(
            'SELECT COUNT(*), '
            'SUM(CASE WHEN status="completed" '
            'THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN status="in_progress" '
            'THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN status="not_started" '
            'THEN 1 ELSE 0 END), '
            'AVG(confidence) '
            'FROM upsc_topics'
        ).fetchone()

        total, completed, ongoing, not_started, confidence = row

        result['topics'].update(
            total=total,
            completed=completed or 0,
            in_progress=ongoing or 0,
            not_started=not_started or 0,
            average_confidence=(
                round(confidence, 2)
                if confidence is not None else None
            )
        )

        row = con.execute(
            'SELECT '
            'SUM(CASE WHEN completed=0 THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN completed=0 AND due_date < ? '
            'THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN completed=1 THEN 1 ELSE 0 END) '
            'FROM upsc_revision',
            (today,)
        ).fetchone()

        result['revisions'].update(
            pending=row[0] or 0,
            overdue=row[1] or 0,
            completed=row[2] or 0
        )

        for subject, topic, confidence in con.execute(
            'SELECT subject, topic, confidence '
            'FROM upsc_topics '
            'WHERE confidence <= 2 '
            'AND status != "completed" '
            'ORDER BY confidence, subject, topic '
            'LIMIT 20'
        ):
            result['low_confidence_topics'].append({
                'subject': subject,
                'topic': topic,
                'confidence': confidence
            })

    return result
