"""Token bucket rate limiter backed by Redis.

Each client owns a bucket of `capacity` tokens that refills at a steady rate. A
request spends one token, and an empty bucket means the request is rejected. The
check runs as one Lua script, so it stays correct across Gunicorn workers.
"""

import math
from dataclasses import dataclass

from .redis import get_redis

_SCRIPT = """
local capacity = tonumber(ARGV[1])
local refill_per_ms = tonumber(ARGV[2])
local clock = redis.call('TIME')
local now = clock[1] * 1000 + math.floor(clock[2] / 1000)

local state = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local tokens = tonumber(state[1]) or capacity
local at = tonumber(state[2]) or now
tokens = math.min(capacity, tokens + math.max(0, now - at) * refill_per_ms)

local allowed = 0
local retry_ms = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
else
  retry_ms = math.ceil((1 - tokens) / refill_per_ms)
end

redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', now)
redis.call('PEXPIRE', KEYS[1], math.ceil(capacity / refill_per_ms) + 1000)
return {allowed, retry_ms}
"""


@dataclass(frozen=True)
class Decision:
    allowed: bool
    retry_after: int  # seconds


class TokenBucket:
    def __init__(self, capacity, refill_per_minute):
        self.capacity = capacity
        self.refill_per_ms = refill_per_minute / 60_000

    def take(self, key):
        allowed, retry_ms = get_redis().eval(
            _SCRIPT, 1, f"bucket:{key}", self.capacity, self.refill_per_ms
        )
        return Decision(bool(allowed), math.ceil(retry_ms / 1000))
