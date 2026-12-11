"""Measure the dedicated Linux runner during one HTTP delivery or mandatory stage."""
import math
from pathlib import Path
import shutil
import threading
import time


def linux_sample(volume):
    # Scope includes SQL Server in Docker and services started outside the measured process.
    rss = 0
    for path in Path("/proc").glob("[0-9]*/status"):
        try:
            for line in path.read_text(encoding="ascii", errors="replace").splitlines():
                if line.startswith("VmRSS:"):
                    value, unit = line.split()[1:]
                    if unit != "kB":
                        raise ValueError("Unexpected Linux VmRSS unit")
                    rss += int(value) * 1024
                    break
        except (FileNotFoundError, ProcessLookupError):
            continue  # exited between enumeration and reading
    if rss <= 0:
        raise ValueError("Runner RSS unavailable")
    return rss, shutil.disk_usage(volume).used


class ResourceWindow:
    """Peak sampled aggregate VmRSS and filesystem usage, including the starting sample."""
    def __init__(self, volume, sample=linux_sample):
        self.volume = volume
        self.sample = sample
        self.stop = threading.Event()
        self.error = None
        self.samples = 0
        self.rss = self.disk = 0

    def observe(self):
        rss, disk = self.sample(self.volume)
        if min(rss, disk) <= 0:
            raise ValueError("Missing resource sample")
        self.rss, self.disk = max(self.rss, rss), max(self.disk, disk)
        self.samples += 1

    def background(self):
        try:
            while not self.stop.wait(0.25):
                self.observe()
        except Exception as exc:
            self.error = exc

    def __enter__(self):
        self.start = time.monotonic_ns()
        self.observe()
        self.thread = threading.Thread(target=self.background)
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.stop.set()
        self.thread.join()
        self.end = time.monotonic_ns()
        if exc is None:
            if self.error is not None:
                raise self.error
            self.observe()

    def receipt(self, rows):
        end = getattr(self,"end",None)
        if end is None:
            end = time.monotonic_ns()
        ms = max(1, math.ceil((end - self.start) / 1_000_000))
        return dict(rows=rows, elapsedMs=ms, rowsPerSecond=rows*1000/ms,
                    rssBytes=self.rss, diskBytes=self.disk, samples=self.samples,
                    resourceScope="HOST_SUM_PROCESS_RSS_AND_VOLUME_USED")
