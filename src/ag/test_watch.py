"""Offline tests for `ag agy` and `ag watch`. Run: python3 -B -m unittest discover -s src/ag -v"""

import io
import json
import os
from pathlib import Path
import queue
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

import watch

HERE = Path(__file__).resolve().parent
# Stand-in for inotifywait: needs the C locale, reports readiness, prints the given events and
# stays alive (or exits at once when there are none).
FAKE_INOTIFYWAIT = """#!/bin/sh
[ "$LC_ALL" = C ] && [ -z "$WATCH_TEST_FAIL" ] || exit 1
echo 'Watches established.' >&2
[ -n "$WATCH_TEST_EVENTS" ] || exit 0
printf "$WATCH_TEST_EVENTS"
exec sleep 60
"""


class FakeWaiter:
    """Records each wait and runs the next scripted action instead of blocking."""

    stale = False

    def __init__(self, *actions):
        self.actions, self.waits = list(actions), 0

    def wait(self, timeout):
        self.waits += 1
        if not self.actions:
            raise AssertionError("watcher kept waiting with no scripted event left")
        self.actions.pop(0)()

    def close(self):
        pass


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()
        self.cursor_path = self.root / "state" / "cursor"

    def add(self, *names):
        for name in names:
            tmp = self.inbox / f".message.{name}"
            tmp.write_text("From: sample\n\nsample message\n")
            os.replace(tmp, self.inbox / name)

    def cursor(self):
        c = watch.Cursor(str(self.cursor_path), str(self.inbox))
        self.addCleanup(c.close)
        return c

    def run_watch(self, *actions, excludes=(), once=True):
        out, waiter = io.StringIO(), FakeWaiter(*actions)
        c = self.cursor()
        watch.watch(str(self.inbox), c, list(excludes), once, out, arm=lambda inbox: waiter)
        c.close()
        return out.getvalue().splitlines(), waiter.waits


class CursorAndFilterTests(Base):
    def test_backlog_sorted_then_restart_catches_up(self):
        self.add("b.txt", "a.txt", "c.txt")
        self.assertEqual(self.run_watch(), (["a.txt", "b.txt", "c.txt"], 0))
        self.add("d.txt")  # arrived while no watcher ran
        self.assertEqual(self.run_watch(), (["d.txt"], 0))
        mode = stat.S_IMODE(self.cursor_path.stat().st_mode)
        self.assertEqual(mode, 0o600)
        self.assertEqual(sorted(p.name for p in self.cursor_path.parent.iterdir()), ["cursor", "cursor.lock"])

    def test_waits_when_everything_is_seen_or_excluded(self):
        self.add("a.txt", "skip-1.txt", ".hidden.txt", "note.md", ".message.tmp123")
        (self.inbox / "dir.txt").mkdir()
        os.symlink(self.inbox / "a.txt", self.inbox / "link.txt")
        self.assertEqual(self.run_watch(excludes=["skip-*"]), (["a.txt"], 0))
        # Only seen or excluded messages remain: the watcher must block, twice here, until b.txt arrives.
        lines, waits = self.run_watch(lambda: self.add("skip-2.txt"), lambda: self.add("b.txt"),
                                      excludes=["skip-*"])
        self.assertEqual((lines, waits), (["b.txt"], 2))
        # Excluded messages were never marked seen, so dropping the filter yields them.
        self.assertEqual(self.run_watch(), (["skip-1.txt", "skip-2.txt"], 0))

    def test_tied_backdated_and_mid_scan_files_are_not_skipped(self):
        self.add("m.txt")
        self.assertEqual(self.run_watch(), (["m.txt"], 0))
        self.add("a.txt", "z.txt")
        t = (self.inbox / "m.txt").stat().st_mtime
        os.utime(self.inbox / "z.txt", (t, t))       # same mtime as a seen message
        os.utime(self.inbox / "a.txt", (1, 1))       # older than everything seen
        self.assertEqual(self.run_watch(), (["a.txt", "z.txt"], 0))

        real_scan = watch.scan
        def scan_missing_late_file(inbox):  # a file lands just after the directory listing
            names = real_scan(inbox)
            if "late.txt" not in names:
                self.add("late.txt")
            return names
        with mock.patch.object(watch, "scan", scan_missing_late_file):
            self.add("early.txt")
            self.assertEqual(self.run_watch(), (["early.txt"], 0))
            self.assertEqual(self.run_watch(), (["late.txt"], 0))

    def test_continuous_mode_emits_each_batch_and_prunes_deleted(self):
        self.add("a.txt")
        def second():
            (self.inbox / "a.txt").unlink()
            self.add("c.txt", "b.txt")
        def stop():
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.run_watch(second, stop, once=False)
        self.assertEqual(json.loads(self.cursor_path.read_text())["seen"], ["b.txt", "c.txt"])

    def test_failed_print_does_not_advance_cursor(self):
        self.add("a.txt")
        class Broken(io.StringIO):
            def flush(self):
                raise BrokenPipeError
        c = self.cursor()
        with self.assertRaises(BrokenPipeError):
            watch.watch(str(self.inbox), c, [], True, Broken(), arm=lambda inbox: FakeWaiter())
        c.close()
        self.assertFalse(self.cursor_path.exists())
        self.assertEqual(self.run_watch(), (["a.txt"], 0))

    def test_invalid_or_foreign_cursor_is_an_error_not_a_reset(self):
        self.cursor_path.parent.mkdir()
        for text in ("{not json", '{"version": 1, "seen": "a.txt"}', "[]",
                     json.dumps({"version": 1, "inbox": "/elsewhere", "seen": []})):
            with self.subTest(text=text):
                self.cursor_path.write_text(text)
                with self.assertRaises(watch.WatchError):
                    watch.Cursor(str(self.cursor_path), str(self.inbox))
                self.assertEqual(self.cursor_path.read_text(), text)

    def test_concurrent_cursor_use_is_refused(self):
        self.cursor()
        with self.assertRaisesRegex(watch.WatchError, "in use"):
            watch.Cursor(str(self.cursor_path), str(self.inbox))


class BackendTests(Base):
    def fake_inotifywait(self, events, fail=False):
        exe = self.root / "bin" / "inotifywait"
        exe.parent.mkdir(exist_ok=True)
        exe.write_text(FAKE_INOTIFYWAIT)
        exe.chmod(0o755)
        env = {"WATCH_TEST_EVENTS": events, "WATCH_TEST_FAIL": "1" if fail else ""}
        return str(exe), env

    def test_inotifywait_events_wake_and_self_events_go_stale(self):
        for events, stale in (("MOVED_TO\\nCLOSE_WRITE,CLOSE\\n", False),
                              ("MOVE_SELF\\n", True), ("DELETE_SELF\\n", True),
                              ("", True)):  # inotifywait exited
            with self.subTest(events=events):
                exe, env = self.fake_inotifywait(events)
                with mock.patch.dict(os.environ, env):
                    waiter = watch.InotifywaitWaiter(exe, str(self.inbox))
                self.addCleanup(waiter.close)
                start = time.monotonic()
                waiter.wait(60)
                self.assertLess(time.monotonic() - start, 30)
                self.assertEqual(waiter.stale, stale)
                waiter.close()
                self.assertIsNotNone(waiter.proc.returncode)  # reaped

    def test_arm_order_and_sleep_fallback(self):
        exe, env = self.fake_inotifywait("", fail=True)
        module, sentinel = object(), object()
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(watch.shutil, "which", return_value=exe), \
                mock.patch.object(watch, "import_pyinotify", return_value=module), \
                mock.patch.object(watch, "PyinotifyWaiter", return_value=sentinel) as backend:
            self.assertIs(watch.arm(str(self.inbox)), sentinel)  # inotifywait failed to arm
        backend.assert_called_once_with(module, str(self.inbox))

        def sleep(seconds):
            self.assertEqual(seconds, watch.POLL)
            self.assertFalse((self.inbox / "a.txt").exists(), "poll did not rescan the inbox")
            self.add("a.txt")

        out = io.StringIO()
        with mock.patch.object(watch.shutil, "which", return_value=None), \
                mock.patch.object(watch, "import_pyinotify", return_value=None), \
                mock.patch.object(watch.time, "sleep", side_effect=sleep) as slept:
            watch.watch(str(self.inbox), self.cursor(), [], True, out)
        slept.assert_called_once_with(watch.POLL)
        self.assertEqual(out.getvalue(), "a.txt\n")

    def test_missing_inbox_is_polled_until_it_returns(self):
        self.inbox.rmdir()
        def sleep(seconds):
            self.assertEqual(seconds, watch.MISSING_POLL)
            self.inbox.mkdir()
            self.add("a.txt")
        arms = []
        def arm(inbox):
            arms.append(watch.arm(inbox))
            return arms[-1]
        with mock.patch.object(watch.shutil, "which", return_value=None), \
                mock.patch.dict(sys.modules, {"pyinotify": None}), \
                mock.patch.object(watch.time, "sleep", side_effect=sleep) as slept:
            out = io.StringIO()
            watch.watch(str(self.inbox), self.cursor(), [], True, out, arm=arm)
        self.assertEqual((out.getvalue(), slept.call_count), ("a.txt\n", 1))
        self.assertEqual([w.stale for w in arms], [True, False])  # re-armed once the inbox was back

    def check_replaced_inbox(self, backend, exe):
        """Rename the watched inbox away and create a new one: the watcher must follow it promptly."""
        waits = queue.Queue()
        def arm(inbox):  # report each wait, i.e. once the backend is armed and the scan is done
            waiter = watch.arm(inbox)
            real_wait = waiter.wait
            def wait(timeout):
                waits.put(waiter)
                real_wait(timeout)
            waiter.wait = wait
            return waiter
        def next_backend_wait(within=3.0):
            end = time.monotonic() + within
            while True:
                try:
                    waiter = waits.get(timeout=max(0.01, end - time.monotonic()))
                except queue.Empty:
                    self.fail(f"no {backend.__name__} armed and waiting within {within}s")
                if isinstance(waiter, backend):
                    return waiter

        out, cursor = io.StringIO(), self.cursor()
        with mock.patch.object(watch.shutil, "which", return_value=exe):
            thread = threading.Thread(target=watch.watch, daemon=True,
                                      args=(str(self.inbox), cursor, [], True, out, arm))
            thread.start()
            first = next_backend_wait(10)
            self.inbox.rename(self.root / "old-inbox")
            self.inbox.mkdir()
            self.assertIsNot(next_backend_wait(), first)  # re-armed on the new directory
            self.add("sample.txt")
            thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertEqual(out.getvalue(), "sample.txt\n")

    @unittest.skipIf(watch.import_pyinotify() is None, "pyinotify is not installed")
    def test_pyinotify_follows_replaced_inbox(self):
        self.check_replaced_inbox(watch.PyinotifyWaiter, None)

    @unittest.skipIf(shutil.which("inotifywait") is None, "inotifywait is not installed")
    def test_inotifywait_follows_replaced_inbox(self):
        self.check_replaced_inbox(watch.InotifywaitWaiter, shutil.which("inotifywait"))


class WiringTests(Base):
    def test_ag_agy_shares_the_default_watch_cursor(self):
        inbox = self.root / ".config" / "ag" / "inbox" / "agent"
        inbox.mkdir(parents=True)
        env = {**os.environ, "HOME": str(self.root), "AG_PYTHON": sys.executable}
        for subcommand, name, options in (("watch", "first.txt", []),
                                          ("agy", "next.txt", ["--exclude", "skip-*"])):
            with self.subTest(subcommand=subcommand):
                (inbox / name).write_text("sample\n")
                if options:
                    (inbox / "skip-test.txt").write_text("sample\n")
                done = subprocess.run([str(HERE / "ag"), subcommand, "--once", *options],
                                      env=env, capture_output=True, text=True, timeout=30)
                self.assertEqual((done.returncode, done.stdout, done.stderr), (0, f"{name}\n", ""))
        cursor = json.loads((self.root / ".config" / "ag" / "watch-cursor").read_text())
        self.assertEqual((cursor["inbox"], cursor["seen"]), (str(inbox), ["first.txt", "next.txt"]))

    def test_ag_watch_through_symlink(self):
        """Runs the real ag through a symlink, as installed; checks output, cursor and short errors."""
        cursor = self.cursor_path
        link = self.root / "bin" / "ag"
        link.parent.mkdir()
        link.symlink_to(HERE / "ag")
        env = {**os.environ, "AG_PYTHON": sys.executable}
        args = [str(link), "watch", "--once", "--exclude", "skip-*",
                "--inbox", str(self.inbox), "--cursor-file", str(cursor)]
        def ag(stdout=subprocess.PIPE):
            return subprocess.run(args, env=env,
                                  stdout=stdout, stderr=subprocess.PIPE, text=True, timeout=30)

        self.add("b.txt", "a.txt", "skip-1.txt")
        done = ag()
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "a.txt\nb.txt\n", ""))
        self.assertEqual(stat.S_IMODE(cursor.stat().st_mode), 0o600)

        self.add("c.txt")
        with open("/dev/full", "w") as full:  # every write fails with ENOSPC
            done = ag(stdout=full)
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stderr, r"\Aag watch: [^\n]+\n\Z")  # one short line, no traceback
        self.assertEqual(json.loads(cursor.read_text())["seen"], ["a.txt", "b.txt"])
        self.assertEqual((ag().stdout), "c.txt\n")

        cursor.write_text("{not json")
        done = ag()
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stderr, r"\Aag watch: cannot read cursor [^\n]+\n\Z")

if __name__ == "__main__":
    unittest.main()
