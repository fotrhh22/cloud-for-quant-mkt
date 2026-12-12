"""Resume Bio generation with separate delayed retry queues and durable progress."""
import argparse
import concurrent.futures
import heapq
import json
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from generate_faculty_profiles import MODEL, ROOT, generate, select_inputs, write_json


def classify(error):
    text = str(error)
    if 'Gemini HTTP 503;' in text:
        return 'http_503'
    if isinstance(error, ValueError):
        return 'validation'
    if any(f'Gemini HTTP {status};' in text for status in (400, 401, 403, 404)) or 'GEMINI_API_KEY missing' in text:
        return 'configuration'
    return 'other'


def complete(folder):
    p = folder / 'profile-bio.json'
    if not p.exists():
        return False
    try:
        d = json.loads(p.read_text())['bio']
        return bool(d.get('text_en') and d.get('text_ko') and d.get('sources'))
    except (KeyError, ValueError):
        return False


def run(inputs, output, workers=4, delays=(30, 90, 180, 300), model=MODEL):
    output.mkdir(parents=True, exist_ok=True)
    ids = {c['bio']['faculty_id']: c for c in inputs}
    names = {i: c['bio']['faculty_name'] for i, c in ids.items()}
    statuses = {i: 'saved' if complete(output / i) else 'pending' for i in ids}
    initial = sum(s == 'saved' for s in statuses.values())
    attempts = {i: 0 for i in ids}
    history_path = output / 'bio-batch-errors.json'
    history = json.loads(history_path.read_text()) if history_path.exists() else []
    previous = output / 'run-bio.json'
    if not history and previous.exists():
        for r in json.loads(previous.read_text()).get('results', []):
            if r.get('status') == 'failed':
                history.append({'faculty_id': r['faculty_id'], 'name': r.get('name'),
                                'category': 'http_503' if 'HTTP 503;' in r.get('error', '') else 'other',
                                'error': r.get('error', 'previous failure'), 'attempt': 0,
                                'prior_run': True, 'retry_after_seconds': None})
    queue = [(time.monotonic(), n, i) for n, i in enumerate(ids) if statuses[i] != 'saved']
    heapq.heapify(queue)
    serial = len(ids)
    active = {}
    started = datetime.now(ZoneInfo('Asia/Seoul')).isoformat()
    abort = False

    def checkpoint(finished=False):
        counts = {s: sum(v == s for v in statuses.values()) for s in set(statuses.values())}
        write_json(output / 'bio-batch-state.json', {
            'started_at': started, 'updated_at': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
            'status': 'finished' if finished else 'running', 'model': model, 'total': len(ids),
            'previously_saved': initial, 'counts': counts, 'workers': workers, 'retry_delays_seconds': list(delays),
            'results': [{'faculty_id': i, 'name': names[i], 'status': statuses[i], 'attempts_this_run': attempts[i]} for i in ids]})
        write_json(history_path, history)
        for category, filename in [('http_503', 'bio-503-errors.json'), ('other', 'bio-other-errors.json')]:
            rows = [r for r in history if (r['category'] == 'http_503') == (category == 'http_503')]
            write_json(output / filename, [dict(r, current_status=statuses.get(r['faculty_id'], 'unknown')) for r in rows])

    checkpoint()
    print(json.dumps({'total': len(ids), 'previously_saved': initial, 'remaining': len(queue), 'workers': workers}), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        while queue or active:
            while queue and len(active) < workers and queue[0][0] <= time.monotonic() and not abort:
                _, _, faculty_id = heapq.heappop(queue)
                attempts[faculty_id] += 1
                statuses[faculty_id] = 'running'
                future = pool.submit(generate, ids[faculty_id], output, model, 'bio', False)
                active[future] = faculty_id
            if not active:
                if abort:
                    break
                time.sleep(min(5, max(0, queue[0][0] - time.monotonic())))
                continue
            done, _ = concurrent.futures.wait(active, timeout=5, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                faculty_id = active.pop(future)
                try:
                    future.result()
                    statuses[faculty_id] = 'saved'
                except (ValueError, RuntimeError, OSError) as error:
                    category = classify(error)
                    safe = str(error) if isinstance(error, RuntimeError) else type(error).__name__
                    # Only failed requests/stages are retried; successful stages stay cached.
                    used = attempts[faculty_id]
                    retry = (category == 'http_503' and used <= len(delays)) or (category == 'validation' and used == 1)
                    delay = delays[used - 1] if retry and category == 'http_503' else (30 if retry else None)
                    event = {'faculty_id': faculty_id, 'name': names[faculty_id], 'category': category,
                             'error': safe, 'attempt': used, 'at': datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
                             'retry_after_seconds': delay}
                    history.append(event)
                    if retry:
                        statuses[faculty_id] = 'waiting_retry'
                        serial += 1
                        heapq.heappush(queue, (time.monotonic() + delay, serial, faculty_id))
                    else:
                        statuses[faculty_id] = 'failed'
                    if category == 'configuration':
                        abort = True
                    print(json.dumps(event, ensure_ascii=False), flush=True)
            if done:
                checkpoint()
                print(json.dumps({'saved': sum(s == 'saved' for s in statuses.values()),
                                  'failed': sum(s == 'failed' for s in statuses.values()),
                                  'waiting_retry': sum(s == 'waiting_retry' for s in statuses.values()),
                                  'pending': sum(s == 'pending' for s in statuses.values())}), flush=True)
            if abort:
                queue.clear()
                for i in statuses:
                    if statuses[i] in ('pending', 'waiting_retry'):
                        statuses[i] = 'blocked_configuration'
    checkpoint(True)
    return statuses


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers', type=int, choices=range(1, 9), default=4)
    p.add_argument('--output', type=Path, default=ROOT / 'data/faculty_profiles')
    args = p.parse_args()
    inputs = select_inputs(SimpleNamespace(all=True, faculty_id=None, name=None,
                                          as_of=datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat()))
    statuses = run(inputs, args.output, args.workers)
    if any(s != 'saved' for s in statuses.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
