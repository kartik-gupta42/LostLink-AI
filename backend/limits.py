from time import monotonic
from threading import Lock
from collections import OrderedDict, deque
from fastapi import HTTPException


class Throttle:
    def __init__(self):
        self.groups = OrderedDict()
        self.lock = Lock()
        self.blocked = 0

    def check(self, key, maximum, seconds=60):
        now = monotonic()
        with self.lock:
            times = self.groups.setdefault(key, deque())
            self.groups.move_to_end(key)
            while len(self.groups) > 4096:
                self.groups.popitem(last=False)
            while times and times[0] <= now - seconds:
                times.popleft()
            if len(times) >= maximum:
                self.blocked += 1
                raise HTTPException(
                    429,
                    "Too many requests. Try again later.",
                    headers={"Retry-After": str(seconds)},
                )
            times.append(now)


throttle = Throttle()
