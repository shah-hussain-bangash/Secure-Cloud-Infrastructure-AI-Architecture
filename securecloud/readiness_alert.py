"""Single-observer readiness transitions; no delivery, persistence or approval."""

OBSERVATIONS = frozenset({'ready', 'not_ready', 'unreachable', 'unknown'})


class ReadinessAlert:
    def __init__(self, *, fire_after=2, resolve_after=2):
        for value in (fire_after, resolve_after):
            if type(value) is not int or not 1 <= value <= 10:
                raise ValueError('Alert thresholds must be integers from 1 to 10')
        self.fire_after = fire_after
        self.resolve_after = resolve_after
        self._active = False
        self._failures = self._successes = self._samples = 0
        self._opened = self._resolved = 0
        self._state = 'unknown'

    def observe(self, observation):
        if not isinstance(observation, str) or observation not in OBSERVATIONS:
            raise ValueError('Unsupported readiness observation')
        self._samples += 1
        event = None
        if observation == 'unknown':
            self._failures = self._successes = 0
            self._state = 'unknown'  # Preserve active incident until verified recovery.
        elif observation in {'not_ready', 'unreachable'}:
            self._successes = 0
            self._failures += 1
            if self._failures >= self.fire_after and not self._active:
                self._active = True
                self._opened += 1
                event = 'opened'
            self._state = 'firing' if self._active else 'pending'
        else:
            self._failures = 0
            self._successes += 1
            if self._successes >= self.resolve_after:
                if self._active:
                    self._active = False
                    self._resolved += 1
                    event = 'resolved'
                self._state = 'healthy'
            else:
                self._state = 'recovering' if self._active else 'pending'
        return {**self.snapshot(), 'observation': observation, 'transition': event}

    def checkpoint_state(self):
        return {'active': self._active, 'samples': self._samples,
                'opened': self._opened, 'resolved': self._resolved}

    @classmethod
    def from_checkpoint(cls, state, *, fire_after=2, resolve_after=2):
        if not isinstance(state, dict) or set(state) != {'active', 'samples', 'opened', 'resolved'}:
            raise ValueError('Unsupported alert checkpoint state')
        if type(state['active']) is not bool or any(type(state[key]) is not int or not 0 <= state[key] <= 10**9
                for key in ('samples', 'opened', 'resolved')):
            raise ValueError('Invalid alert checkpoint counters')
        if state['opened'] - state['resolved'] != int(state['active']) or state['opened'] + state['resolved'] > state['samples']:
            raise ValueError('Inconsistent alert checkpoint counters')
        alert = cls(fire_after=fire_after, resolve_after=resolve_after)
        if state['samples'] < state['opened'] * fire_after + state['resolved'] * resolve_after:
            raise ValueError('Checkpoint has too few samples for its transitions')
        alert._active = state['active']
        alert._samples = state['samples']
        alert._opened = state['opened']
        alert._resolved = state['resolved']
        # Never carry a pre-restart success/failure streak through an unobserved gap.
        return alert

    def snapshot(self):
        return {'signal': 'local_reference_readiness', 'state': self._state,
                'alert_active': self._active, 'samples': self._samples,
                'consecutive_failures': self._failures, 'consecutive_successes': self._successes,
                'opened': self._opened, 'resolved': self._resolved,
                'fire_after': self.fire_after, 'resolve_after': self.resolve_after,
                'persistent': False, 'notifications_sent': False, 'production_ready': False}
