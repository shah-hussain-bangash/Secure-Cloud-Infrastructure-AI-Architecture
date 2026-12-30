"""Opt-in, content-free request events. Correlation IDs never grant authority."""
from datetime import datetime, timezone
import json
import logging
import os
from threading import Lock

from .operations import METHODS

LOGGER = logging.getLogger('securecloud.requests')
CONFIG_LOCK = Lock()


def request_logging_enabled():
    value = os.environ.get('SECURECLOUD_API_LOGGING', 'false')
    if value not in {'true', 'false'}:
        raise ValueError('SECURECLOUD_API_LOGGING must be true or false')
    enabled = value == 'true'
    if enabled:
        with CONFIG_LOCK:
            if not LOGGER.handlers:
                handler = logging.StreamHandler()  # stderr; API/CLI stdout stays usable
                handler.setFormatter(logging.Formatter('%(message)s'))
                LOGGER.addHandler(handler)
                LOGGER.setLevel(logging.INFO)
                LOGGER.propagate = False
    return enabled


def emit_request_event(*, enabled, request_id, route, declared_routes, method, status, duration_ms, response_headers):
    if not enabled:
        return False
    event = {'event': 'api_response_headers' if response_headers else 'api_pre_header_failure',
             'observed_at': datetime.now(timezone.utc).isoformat(), 'request_id': request_id,
             'route_template': route if route in declared_routes else 'unresolved',
             'method': method if method in METHODS else 'OTHER',
             'status': status, 'header_duration_ms': round(duration_ms, 3)}
    # No raw paths, queries, headers, payloads, actors or exception details.
    try:
        LOGGER.log(logging.ERROR if status >= 500 else logging.INFO,
                   json.dumps(event, separators=(',', ':'), allow_nan=False))
        return True
    except Exception:
        # A broken logging sink must not turn a successful operation into a retry.
        # There is no durable queue, retry, or delivery guarantee here.
        return False
