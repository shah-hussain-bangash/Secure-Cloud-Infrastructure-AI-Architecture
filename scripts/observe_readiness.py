"""Finite loopback-only readiness observer. Emits no notifications or credentials."""
import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
from http.client import HTTPException
import json
import math
import os
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, ProxyHandler, HTTPRedirectHandler, build_opener

from securecloud.readiness_alert import ReadinessAlert
from scripts.readiness_checkpoint import checkpoint

MAX_BODY = 65536


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def validated_origin(origin):
    try:
        parsed = urlsplit(origin)
        valid = (parsed.scheme == 'http' and parsed.hostname == '127.0.0.1'
                 and parsed.username is None and parsed.password is None
                 and parsed.path in ('', '/') and not parsed.query and not parsed.fragment
                 and parsed.port is not None and 1024 <= parsed.port <= 65535)
    except ValueError:
        valid = False
    if not valid:
        raise ValueError('Use an explicit http://127.0.0.1:<port> origin, port 1024-65535')
    return 'http://127.0.0.1:' + str(parsed.port)


def probe(origin, *, token=None, timeout=8):
    origin = validated_origin(origin)
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0.1 <= timeout <= 10:
        raise ValueError('Probe timeout must be 0.1-10 seconds')
    result = {'observation': 'unknown', 'reason': 'invalid_response', 'status': None, 'request_id': None, 'failed_checks': []}
    headers = {'Accept': 'application/json'}
    if token is not None:
        if not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9._~-]{1,16384}', token):
            raise ValueError('Invalid token file content')
        headers['Authorization'] = 'Bearer ' + token
    opener = build_opener(ProxyHandler({}), NoRedirect())
    response = None
    try:
        try:
            response = opener.open(Request(origin + '/api/operations/readiness', headers=headers), timeout=timeout)
        except HTTPError as error:
            response = error
        status = result['status'] = response.code
        identifier = response.headers.get('X-Request-ID', '')
        if re.fullmatch(r'[a-f0-9]{32}', identifier):
            result['request_id'] = identifier
        if status in (401, 403):
            return {**result, 'reason': 'access_denied'}
        if status not in (200, 503):
            return {**result, 'reason': 'unexpected_http_status'}
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY or result['request_id'] is None:
            return result
        def unique(pairs):
            value = {}
            for key, item in pairs:
                if key in value: raise ValueError('Duplicate response field')
                value[key] = item
            return value
        data = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(data, dict) or data.get('classification') != 'local_reference_readiness':
            return result
        checks = data.get('checks')
        if not isinstance(checks, dict) or set(checks) != {'database_query', 'required_tables', 'reference_environment'}:
            return result
        if not all(type(v) is bool for v in checks.values()) or type(data.get('ready_for_local_reference')) is not bool:
            return result
        ready = data['ready_for_local_reference']
        if ready != all(checks.values()) or status != (200 if ready else 503):
            return result
        return {**result, 'observation': 'ready' if ready else 'not_ready', 'reason': 'validated_readiness',
                'failed_checks': sorted(key for key, passed in checks.items() if not passed)}
    except (URLError, OSError, TimeoutError):
        return {**result, 'observation': 'unreachable', 'reason': 'transport_unavailable'}
    except (ValueError, UnicodeError, HTTPException):
        return result
    finally:
        if response is not None: response.close()


def read_token(path):
    if path is None: return None
    if os.name == 'posix' and path.stat().st_mode & 0o077:
        raise ValueError('Token file must have owner-only permissions')
    with path.open(encoding='utf-8') as source:
        raw = source.read(16386)
    if len(raw) > 16385:
        raise ValueError('Invalid token file content')
    token = raw.strip()
    if not re.fullmatch(r'[A-Za-z0-9._~-]{1,16384}', token):
        raise ValueError('Invalid token file content')
    return token


def observe(origin, *, samples, interval, timeout=8, token=None, fire_after=2, resolve_after=2, state_file=None):
    origin = validated_origin(origin)
    if type(samples) is not int or not 1 <= samples <= 120:
        raise ValueError('Use 1-120 samples')
    if type(interval) not in (int, float) or not math.isfinite(interval) or not 0.5 <= interval <= 60:
        raise ValueError('Use a sampling interval of 0.5-60 seconds')
    alert = ReadinessAlert(fire_after=fire_after, resolve_after=resolve_after)
    context = checkpoint(state_file, origin=origin, fire_after=fire_after, resolve_after=resolve_after) if state_file else nullcontext(None)
    with context as store:
        saved, recent = store.load() if store else (None, [])
        if saved is not None:
            alert = ReadinessAlert.from_checkpoint(saved, fire_after=fire_after, resolve_after=resolve_after)
        rows = []
        seen_ids = set(recent)
        completed = False
        committed = saved is not None
        try:
            for index in range(samples):
                sample = probe(origin, token=token, timeout=timeout)
                identifier = sample.get('request_id')
                if identifier is not None:
                    if identifier in seen_ids:
                        sample = {**sample, 'observation': 'unknown', 'reason': 'repeated_request_id', 'failed_checks': []}
                    else:
                        recent.append(identifier); seen_ids.add(identifier)
                        if len(recent) > 120: seen_ids.remove(recent.pop(0))
                result = alert.observe(sample['observation'])
                if store:
                    store.save(alert.checkpoint_state(), recent)
                    committed = True
                rows.append({'observed_at': datetime.now(timezone.utc).isoformat(), **sample,
                             **result, 'persistent': store is not None})
                if index + 1 < samples: sleep(interval)
            completed = True
        except KeyboardInterrupt:
            pass
        return {'classification': 'local_readiness_alert_observation', 'completed': completed,
                'loopback_only': True, 'observations': rows,
                'final': {**alert.snapshot(), 'persistent': store is not None},
                'checkpoint_resumed': saved is not None, 'checkpoint_committed': committed,
                'interval_seconds': interval, 'probe_timeout_seconds': timeout,
                'scope': 'Finite single-observer samples; optional local checkpoint only. No continuous coverage, notification delivery, SLO or release approval.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin', required=True)
    parser.add_argument('--samples', type=int, default=5)
    parser.add_argument('--interval', type=float, default=1)
    parser.add_argument('--timeout', type=float, default=8)
    parser.add_argument('--fire-after', type=int, default=2)
    parser.add_argument('--resolve-after', type=int, default=2)
    parser.add_argument('--token-file', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--state-file', type=Path)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Use a new private output path')
    try:
        if args.state_file and args.output.resolve() in {args.state_file.resolve(), Path(str(args.state_file) + '.lock').resolve()}:
            raise ValueError('Journal and checkpoint paths must be different')
        token = read_token(args.token_file)
        # Probe target validation precedes any HTTP operation; creation is exclusive.
        validated_origin(args.origin)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w') as target:
            report = observe(args.origin, samples=args.samples, interval=args.interval,
                timeout=args.timeout, token=token, fire_after=args.fire_after, resolve_after=args.resolve_after, state_file=args.state_file)
            json.dump(report, target, indent=2)
        print(json.dumps({'completed': report['completed'], **report['final']}))
        return 0 if report['completed'] and report['final']['state'] == 'healthy' else 2
    except (OSError, ValueError):
        parser.exit(1, 'Observer failed; verify local target, credentials, limits and private output path. No response content is published.\n')


if __name__ == '__main__':
    raise SystemExit(main())
