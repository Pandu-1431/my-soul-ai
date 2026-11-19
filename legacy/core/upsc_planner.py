"""Rule-based UPSC study planner for MY SOUL AI."""
from datetime import date
from core.upsc_analytics import analytics_summary


def build_study_plan(db_path=None, today=None, limit=10):
    """Build recommendations from recorded learning data."""
    if (
        not isinstance(limit, int)
        or isinstance(limit, bool)
        or not 1 <= limit <= 50
    ):
        raise ValueError(
            'limit must be an integer from 1 to 50'
        )

    today = today or date.today().isoformat()
    kwargs = {'today': today}

    if db_path is not None:
        kwargs['db_path'] = db_path

    data = analytics_summary(**kwargs)
    tasks = []
    seen = set()

    def add(priority, kind, subject, topic, reason):
        key = (kind, subject, topic)
        if key in seen:
            return

        seen.add(key)
        tasks.append({
            'priority': priority,
            'type': kind,
            'subject': subject,
            'topic': topic,
            'reason': reason
        })

    for item in data['low_confidence_topics']:
        add(
            2, 'focused_study',
            item['subject'], item['topic'],
            'Low confidence: '
            + str(item['confidence']) + '/5'
        )

    for item in data['subjects']:
        accuracy = item.get('accuracy_percent')

        if accuracy is not None and accuracy < 60:
            add(
                3, 'subject_practice',
                item['subject'],
                'Targeted practice',
                'Recorded accuracy below 60%'
            )

    if data['revisions']['overdue']:
        add(
            1, 'revision',
            'All subjects',
            'Overdue revisions',
            str(data['revisions']['overdue'])
            + ' overdue revisions need attention'
        )
    elif data['revisions']['pending']:
        add(
            4, 'revision',
            'All subjects',
            'Scheduled revisions',
            str(data['revisions']['pending'])
            + ' pending revisions'
        )

    if not tasks:
        add(
            5, 'setup',
            'UPSC',
            'Record your first study activity',
            'Not enough recorded learning data '
            'for personalized recommendations'
        )

    tasks.sort(
        key=lambda item: (
            item['priority'],
            item['subject'],
            item['topic']
        )
    )

    return {
        'date': today,
        'tasks': tasks[:limit],
        'personalized': bool(
            data['practice']['attempts']
            or data['topics']['total']
            or data['revisions']['pending']
            or data['revisions']['completed']
        ),
        'summary': {
            'practice_attempts':
                data['practice']['attempts'],
            'topics_tracked':
                data['topics']['total'],
            'pending_revisions':
                data['revisions']['pending'],
            'overdue_revisions':
                data['revisions']['overdue']
        }
    }
