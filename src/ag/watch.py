#!/usr/bin/env python3
"""Print new inbox message basenames, one per line, and remember them in a cursor.

Used by `ag agy` and `ag watch`. Standard library only (Python 3.9+). Uses inotifywait or
pyinotify when available to block until something changes, and falls back to
sleeping between scans.
"""

import argparse
import contextlib
import fcntl
import fnmatch
import json
import logging
import os
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import warnings

RESCAN = 60.0  # event backends still rescan this often, so a missed event costs a bounded delay
POLL = 2.0     # sleep fallback interval
MISSING_POLL = 0.5  # while the inbox is absent, e.g. being replaced
ARM_TIMEOUT = 5.0
VERSION = 1
RESET_HINT = "; move it aside to start over, which prints every current message again"


class WatchError(Exception):
    pass


def scan(inbox):
    """Eligible message basenames: visible regular *.txt files with single-line names."""
    try:
        entries = list(os.scandir(inbox))
    except FileNotFoundError:
        return set()
    return {e.name for e in entries
            if e.name.endswith(".txt") and not e.name.startswith(".")
            and "\n" not in e.name and "\r" not in e.name
            and e.is_file(follow_symlinks=False)}


class Cursor:
    """Per-basename record of emitted messages, saved atomically with mode 0600.

    A sidecar lock file keeps two watchers from sharing one cursor.
    """

    def __init__(self, path, inbox):
        self.path, self.inbox = os.path.abspath(path), inbox
        os.makedirs(os.path.dirname(self.path), mode=0o700, exist_ok=True)
        fd = os.open(self.path + ".lock", os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
        self.lock = os.fdopen(fd, "r+")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            raise WatchError(f"cursor {self.path} is in use by another watcher") from None
        try:
            self.seen = self._load()
        except BaseException:
            self.lock.close()
            raise

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return set()
        except (OSError, ValueError) as e:
            raise WatchError(f"cannot read cursor {self.path}: {e}{RESET_HINT}") from None
        if (not isinstance(data, dict) or data.get("version") != VERSION
                or not isinstance(data.get("seen"), list)
                or not all(isinstance(n, str) for n in data["seen"])):
            raise WatchError(f"cursor {self.path} is not a valid version {VERSION} cursor{RESET_HINT}")
        if data.get("inbox") != self.inbox:
            raise WatchError(f"cursor {self.path} belongs to inbox {data.get('inbox')!r}")
        return set(data["seen"])

    def save(self, seen):
        data = json.dumps({"version": VERSION, "inbox": self.inbox, "seen": sorted(seen)})
        fd, tmp = tempfile.mkstemp(prefix=".cursor.", dir=os.path.dirname(self.path))  # mode 0600
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data + "\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise
        self.seen = set(seen)

    def close(self):
        self.lock.close()


class SleepWaiter:
    stale = False

    def __init__(self, missing=False):
        self.stale = missing  # inbox did not exist; try to arm events again next round

    def wait(self, timeout):
        time.sleep(min(timeout, MISSING_POLL if self.stale else POLL))

    def close(self):
        pass


# Both event backends also report the inbox itself being moved or deleted (and pyinotify the
# watch going away). The kernel watch follows the old directory, so the waiter then goes stale
# and is re-armed on whatever directory is now at the inbox path.
class InotifywaitWaiter:
    def __init__(self, exe, inbox):
        self.stale = False
        self.proc = subprocess.Popen(
            [exe, "-m", "-e", "moved_to", "-e", "close_write", "-e", "move_self", "-e", "delete_self",
             "--format", "%e", inbox],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={**os.environ, "LC_ALL": "C"})  # the readiness line below must not be translated
        deadline, err = time.monotonic() + ARM_TIMEOUT, b""
        try:
            while b"Watches established" not in err:
                left = deadline - time.monotonic()
                if left <= 0 or not select.select([self.proc.stderr], [], [], left)[0]:
                    raise WatchError("inotifywait did not start")
                chunk = os.read(self.proc.stderr.fileno(), 4096)
                if not chunk:
                    raise WatchError("inotifywait exited")
                err += chunk
        except BaseException:
            self.close()
            raise

    def wait(self, timeout):
        pipes = [self.proc.stdout, self.proc.stderr]
        for pipe in select.select(pipes, [], [], timeout)[0]:
            data = os.read(pipe.fileno(), 65536)
            if not data or (pipe is self.proc.stdout and b"_SELF" in data):
                self.stale = True
                return

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.proc.stdout.close()
        self.proc.stderr.close()


class PyinotifyWaiter:
    def __init__(self, pyinotify, inbox):
        self.stale = False
        gone = pyinotify.IN_MOVE_SELF | pyinotify.IN_DELETE_SELF | pyinotify.IN_IGNORED
        wm = pyinotify.WatchManager()
        wm.add_watch(inbox, pyinotify.IN_MOVED_TO | pyinotify.IN_CLOSE_WRITE | gone, quiet=False)

        def note(event):
            if event.mask & gone:
                self.stale = True
        self.notifier = pyinotify.Notifier(wm, default_proc_fun=note)

    def wait(self, timeout):
        if self.notifier.check_events(int(timeout * 1000)):
            self.notifier.read_events()
            self.notifier.process_events()

    def close(self):
        self.notifier.stop()


def import_pyinotify():
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import pyinotify
        pyinotify.log.setLevel(logging.CRITICAL)  # it logs an error when the inbox moves; we re-arm
        return pyinotify
    except Exception:  # missing or broken on this Python
        return None


def arm(inbox):
    """Start watching before the scan so a message arriving in between still wakes us."""
    if not os.path.isdir(inbox):
        return SleepWaiter(missing=True)
    exe = shutil.which("inotifywait")
    if exe:
        with contextlib.suppress(OSError, WatchError):
            return InotifywaitWaiter(exe, inbox)
    pyinotify = import_pyinotify()
    if pyinotify:
        with contextlib.suppress(Exception):
            return PyinotifyWaiter(pyinotify, inbox)
    return SleepWaiter()


def watch(inbox, cursor, excludes, once, out, arm=arm, handle=None, limit=None):
    """Pass each new sorted batch to handle (default: print it to out), then save the cursor.

    The cursor advances only after handle returns; if it raises, the batch stays pending.
    """
    def emit(batch):
        out.write("".join(n + "\n" for n in batch))
        out.flush()
    handle = handle or emit
    seen, waiter = cursor.seen, None
    try:
        while True:
            if waiter is None or waiter.stale:
                if waiter:
                    waiter.close()
                waiter = arm(inbox)
            names = scan(inbox)
            batch = sorted(n for n in names - seen
                           if not any(fnmatch.fnmatchcase(n, g) for g in excludes))[:limit]
            if batch:
                handle(batch)
                # Only after the handler succeeded; forget files that have left the inbox.
                seen = (seen & names) | set(batch)
                stops = {signal.SIGINT, signal.SIGTERM, signal.SIGHUP}
                mask = signal.pthread_sigmask(signal.SIG_BLOCK, stops)  # stop after saving, not during
                try:
                    cursor.save(seen)
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK, mask)
                if once:
                    return
            else:
                waiter.wait(RESCAN)
    finally:
        if waiter:
            waiter.close()


def main(argv=None):
    prog = "ag agy" if os.environ.get("AG_WATCH_COMMAND") == "agy" else "ag watch"
    p = argparse.ArgumentParser(prog=prog, usage=(
        "%(prog)s [--once] [--exclude GLOB]... [--cursor-file PATH] [--inbox DIR]"), description=(
        "Print the basenames of new inbox messages, sorted, one per line. "
        "A message counts as seen once it has been printed."))
    p.add_argument("--once", action="store_true", help="wait for one nonempty batch, print it and exit")
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                   help="skip basenames matching GLOB (repeatable); they stay unseen")
    p.add_argument("--cursor-file", required=True, metavar="PATH", help="where seen basenames persist")
    p.add_argument("--inbox", required=True, metavar="DIR", help="message directory to watch")
    args = p.parse_args(argv)

    def stop(signum, frame):
        raise SystemExit(128 + signum)
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, stop)
    try:
        cursor = Cursor(args.cursor_file, os.path.abspath(args.inbox))
        try:
            watch(cursor.inbox, cursor, args.exclude, args.once, sys.stdout)
        finally:
            cursor.close()
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        status = 141
    except (WatchError, OSError) as e:  # inbox or cursor access, or writing the output
        print(f"{prog}: {e}", file=sys.stderr)
        status = 1
    else:
        return 0
    # A batch that failed to print is still buffered; drop it so the exit flush cannot fail again.
    with contextlib.suppress(OSError), open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), sys.stdout.fileno())
    return status


if __name__ == "__main__":
    sys.exit(main())
