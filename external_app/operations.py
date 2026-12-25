"""Phase 7 safety boundary: validation and mock ACK only, no game mutation."""
import time
import collections

ALLOWED_OPERATIONS = frozenset(('overlay.ping',))


class OperationGate:
    def __init__(self, max_age_seconds=10.0):
        self.max_age_seconds = max_age_seconds
        self._seen = set()
        self._seen_order = collections.deque()

    def validate(self, request, current_zone_id, current_sim_id, now=None):
        now = time.time() if now is None else now
        if not isinstance(request, dict): return False, 'invalid_request'
        request_id = request.get('id')
        if not isinstance(request_id, str) or not request_id: return False, 'invalid_id'
        if request_id in self._seen: return False, 'duplicate_request'
        action = request.get('action')
        if action not in ALLOWED_OPERATIONS: return False, 'operation_not_allowed'
        try: age = now - float(request.get('created_at', 0))
        except (TypeError, ValueError): return False, 'invalid_timestamp'
        if age < 0: return False, 'future_request'
        if age > self.max_age_seconds:
            return False, 'expired_request'
        if str(request.get('zone_id')) != str(current_zone_id): return False, 'stale_zone'
        if str(request.get('sim_id')) != str(current_sim_id): return False, 'stale_sim'
        self._seen.add(request_id)
        self._seen_order.append(request_id)
        if len(self._seen_order) > 1024:
            self._seen.discard(self._seen_order.popleft())
        return True, 'validated_mock_only'
