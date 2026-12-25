"""How fast we ask one site: at most 5 requests a second (the user, 2026-12-25) over at most 5 connections, all through one limiter. The rate is
halved, and stays so for the run, at a 429, a 503, a timeout or a clear rise in the time of a reply. A refusal (401, 403) ends the run: it is final."""
import collections, statistics, threading, time, urllib.error, urllib.request

MOST = 5  # connections at once, and requests a second


class Refused(SystemExit):
    pass


class Site:
    def __init__(self, a_second=MOST, watch=True):
        self.gap, self.lock, self.next, self.stop, self.watch = 1 / a_second, threading.Lock(), 0.0, threading.Event(), watch
        self.usual, self.lately, self.sent, self.began = [], collections.deque(maxlen=25), 0, time.time()

    def slower(self, why, wait=0.0):
        with self.lock:
            self.gap, self.next = min(8, self.gap * 2), time.time() + wait
            self.lately.clear()
        print(time.strftime("%H:%M"), f"SLOWER, now {1 / self.gap:.2f} a second:", why, flush=True)

    def turn(self):
        with self.lock:
            at = self.next = max(time.time(), self.next + self.gap)
            self.sent += 1
        if self.stop.wait(max(0, at - time.time())):
            raise Refused("stopped")

    def timed(self, took):
        with self.lock:
            (self.usual if len(self.usual) < 50 else self.lately).append(took)
            risen = self.watch and len(self.lately) == 25 and statistics.median(self.lately) > max(1.0, 3 * statistics.median(self.usual))
        if risen:
            self.slower(f"a reply takes {statistics.median(self.lately):.1f} s, {statistics.median(self.usual):.1f} s at first")

    def ask(self, url, body=None, headers=(), timeout=90):
        """The bytes at an address, or None when the site says there is no such page (404)."""
        for wait in (0, 30, 120, 600):
            if self.stop.wait(wait):
                raise Refused("stopped")
            self.turn()
            t = time.time()
            try:
                with urllib.request.urlopen(urllib.request.Request(url, body, {"User-Agent": "research-client", **dict(headers)}), timeout=timeout) as r:
                    data = r.read()
                self.timed(time.time() - t)
                return data
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code in (401, 403):
                    self.stop.set()
                    raise Refused(f"REFUSED {e.code} {url}")
                if e.code in (429, 503):
                    after = e.headers.get("Retry-After", "")
                    self.slower(f"{e.code} {url}", float(after) if after.isdigit() else 30)
                else:
                    print("retry", e.code, url, flush=True)
            except OSError as e:  # a timeout, a dropped connection
                self.slower(f"{e} {url}")
        self.stop.set()
        raise Refused(f"gave up on {url}")

    def speed(self):
        return f"{self.sent} requests, {self.sent / max(1, time.time() - self.began):.1f} a second"


if __name__ == "__main__":
    s, t = Site(50), time.time()
    for _ in range(11):
        s.turn()
    assert 0.19 < time.time() - t < 0.4
    s = Site(5)
    for x in [0.1] * 50 + [0.1] * 25 + [2.0] * 13:
        s.timed(x)
    assert s.gap == 0.4, "a clear rise in reply time halves the rate once"
