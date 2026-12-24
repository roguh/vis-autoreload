#!/usr/bin/env python3
"""Drive a real vis in a pty with a throwaway config. Takes about 10 seconds.

Usage: python3 test_autoreload.py    (VIS=/path/to/vis to test another build)
"""
import fcntl, os, pty, select, shutil, struct, subprocess, tempfile, termios, time
from concurrent.futures import ThreadPoolExecutor

REPO = os.path.dirname(os.path.abspath(__file__))
VIS = os.environ.get("VIS") or shutil.which("vis")
REQUIRE = "require('vis-autoreload/init')"
IN_INIT = "vis.events.subscribe(vis.events.INIT, function() " + REQUIRE + " end)"
# After each tick, dump what the plugin left in the buffer
SPY = """
vis.events.subscribe(vis.events.PROCESS_RESPONSE, function()
    local f = io.open('%s', 'w')
    f:write(vis.win.selection.pos, '\\n', vis.win.file:content(0, vis.win.file.size))
    f:close()
end)
"""


def ps(*args):
    return subprocess.run(["ps", *args], capture_output=True, text=True).stdout.split()


def session(load, start, keys, keys_after=b"", shell="sh"):
    """Open a file, send keys, append 'hi' on disk, wait, send keys_after, quit."""
    with tempfile.TemporaryDirectory() as d:
        junk, spy = d + "/junk.txt", d + "/spy"
        os.symlink(REPO, d + "/vis-autoreload")
        with open(d + "/visrc.lua", "w") as f:
            f.write("require('vis')\n" + load + SPY % spy)
        with open(junk, "w") as f:
            f.write(start)
        env = dict(os.environ, SHELL=shutil.which(shell), TERM="xterm-256color",
                   XDG_CONFIG_HOME=d, VIS_PATH=d)
        # A parent shell, as in real life: if vis led the session, its exit
        # would hang up the timer and hide a leak.
        pid, fd = pty.fork()
        if pid == 0:
            os.execve("/bin/sh", ["sh", "-c", '"$0" "$1"; sleep 30', VIS, junk], env)
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))

        def pump(seconds):
            end = time.time() + seconds
            while time.time() < end:
                if select.select([fd], [], [], 0.1)[0]:
                    os.read(fd, 65536)

        try:
            pump(1)
            os.write(fd, keys)
            pump(0.5)
            with open(junk, "a") as f:
                f.write("hi\n")
            pump(3)
            vis_pid = ps("--ppid", str(pid), "-o", "pid=")[0]
            timers = ps("--ppid", vis_pid, "-o", "pid=")
            os.write(fd, keys_after)
            pump(0.5)
            pos, buffer = open(spy).read().split("\n", 1)
            os.write(fd, b":q!\r")
            pump(3)
            leaked = [t for t in timers if ps("-p", t, "-o", "stat=")[:1] not in ([], ["Z"])]
            return dict(pos=int(pos), buffer=buffer, disk=open(junk).read(),
                        timers=len(timers), leaked=leaked)
        finally:
            os.close(fd)  # hangs up the session
            os.waitpid(pid, 0)


def check_reload(r):
    assert r["buffer"] == "one\ntwo\nhi\n", r
    assert r["pos"] == 4, r  # cursor stayed on line 2
    assert r["timers"] == 1 and not r["leaked"], r


def check_unsaved(r):
    assert r["buffer"] == "ne\ntwo\n", r


def check_big(r):
    assert "hi" not in r["buffer"], "reloaded a file over the limit"


def check_write(r):
    assert r["disk"] == "one\ntwo\nhi\n", r  # :w must not clobber the other change


BIG = "x" * 79 + "\n"
CASES = {
    "reload, plugin loaded at top level": (check_reload, (REQUIRE, "one\ntwo\n", b"j")),
    "reload, plugin loaded inside INIT": (check_reload, (IN_INIT, "one\ntwo\n", b"j")),
    "unsaved edits are kept": (check_unsaved, (REQUIRE, "one\ntwo\n", b"x")),
    "files over 1MB are skipped": (check_big, (REQUIRE, BIG * 14000, b"j")),
    ":w refuses to overwrite a newer disk copy": (check_write, (REQUIRE, "one\ntwo\n", b"x", b":w\r")),
}
if shutil.which("fish"):
    CASES["reload with SHELL=fish"] = (check_reload, (REQUIRE, "one\ntwo\n", b"j", b"", "fish"))

if __name__ == "__main__":
    assert VIS, "vis not found: install it or set VIS"
    failed = 0
    with ThreadPoolExecutor(len(CASES)) as pool:
        jobs = {n: (check, pool.submit(session, *args)) for n, (check, args) in CASES.items()}
        for name, (check, job) in jobs.items():
            try:
                check(job.result())
                print("ok   ", name)
            except Exception as e:
                failed += 1
                print("FAIL ", name, repr(e)[:400])
    raise SystemExit(failed)
