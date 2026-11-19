"""UPSC learning record API handlers."""
from starlette.responses import JSONResponse
from core.upsc_records import (
    record_practice, update_topic,
    schedule_revision, complete_revision
)
import asyncio


async def read_data(request):
    try:
        data = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ValueError('Invalid JSON') from None
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    return data


async def practice_api(request):
    try:
        d = await read_data(request)
        result = await asyncio.to_thread(
            record_practice,
            d.get('subject'), d.get('topic'),
            d.get('exam_type'), d.get('score'),
            d.get('max_score'), d.get('feedback', '')
        )
        return JSONResponse(
            {'saved': True, 'id': result},
            status_code=201
        )
    except (ValueError, TypeError) as e:
        return JSONResponse(
            {'error': str(e)}, status_code=400
        )
    except Exception:
        return JSONResponse(
            {'error': 'Unable to save practice'},
            status_code=500
        )


async def topic_api(request):
    try:
        d = await read_data(request)
        await asyncio.to_thread(
            update_topic,
            d.get('subject'), d.get('topic'),
            d.get('status'), d.get('confidence', 0)
        )
        return JSONResponse({'saved': True})
    except (ValueError, TypeError) as e:
        return JSONResponse(
            {'error': str(e)}, status_code=400
        )
    except Exception:
        return JSONResponse(
            {'error': 'Unable to update topic'},
            status_code=500
        )


async def revision_api(request):
    try:
        d = await read_data(request)
        result = await asyncio.to_thread(
            schedule_revision,
            d.get('subject'), d.get('topic'),
            d.get('due_date')
        )
        return JSONResponse(
            {'saved': True, 'id': result},
            status_code=201
        )
    except (ValueError, TypeError) as e:
        return JSONResponse(
            {'error': str(e)}, status_code=400
        )
    except Exception:
        return JSONResponse(
            {'error': 'Unable to schedule revision'},
            status_code=500
        )


async def complete_revision_api(request):
    try:
        revision_id = int(
            request.path_params['revision_id']
        )
        completed = await asyncio.to_thread(
            complete_revision, revision_id
        )
        if not completed:
            return JSONResponse(
                {'error': 'Pending revision not found'},
                status_code=404
            )
        return JSONResponse({'completed': True})
    except (ValueError, TypeError):
        return JSONResponse(
            {'error': 'Invalid revision ID'},
            status_code=400
        )
    except Exception:
        return JSONResponse(
            {'error': 'Unable to complete revision'},
            status_code=500
        )
