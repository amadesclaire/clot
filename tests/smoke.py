"""CLI-level compatibility and binary-safety checks; no external test deps."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

binary = str(Path(sys.argv[1] if len(sys.argv) > 1 else "./clot").resolve())

with tempfile.TemporaryDirectory(prefix="clot-test-") as tmp:
    root = Path(tmp) / "data"
    env = {**os.environ, "CLOT_STORE": str(root)}

    def run(*args, data=None, status=0):
        p = subprocess.run([binary, *args], input=data, capture_output=True,
                           env=env, timeout=30)
        assert p.returncode == status, (args, p.returncode, p.stdout, p.stderr)
        return p.stdout

    assert b"personal key-value store" in run("--help")
    assert run("--version") == b"clot 0.1.0\n"
    assert run("list-dbs") == b""
    run("set", "Kitty", "meow")
    assert run("get", "KITTY") == b"meow"
    run("set", "KITTY", "purr")
    assert run("get", "kitty") == b"purr"
    run("set", "猫咪", "喵")
    assert run("get", "猫咪") == "喵".encode()
    data = bytes(range(256)) * 128
    run("set", "image@Binary", data=data)
    assert run("get", "IMAGE@binary") == data
    run("set", "empty", data=b"")
    assert run("get", "empty") == b""
    run("set", "a@work", "1")
    run("set", "z@work", "2")
    assert run("ls", "@work") == b"a\t1\nz\t2\n"
    assert run("list", "@work", "-kr") == b"z\na\n"
    assert run("list", "@work", "-v") == b"1\n2\n"
    assert run("list", "@work", "-d", "::") == b"a::1\nz::2\n"
    assert run("list", "@work", "--delimiter=\\n") == b"a\n1\nz\n2\n"
    assert run("list-dbs") == b"@binary\n@default\n@work\n"
    run("rm", "a@work")
    run("get", "a@work", status=1)
    run("delete-db", "@work", data=b"n\n")
    assert run("list", "@work", "-k") == b"z\n"
    run("rm-db", "@work", data=b"y\n")
    assert run("list-dbs") == b"@binary\n@default\n"
    run("delete-db", "@binary", "-y")
    assert run("list-dbs") == b"@default\n"
    run("set", "bad@../outside", "no", status=2)
    assert not (root.parent / "outside").exists()
    other = Path(tmp) / "other"
    run("--store", str(other), "set", "kitty", "different")
    assert run("get", "kitty", "--store", str(other)) == b"different"
    assert run("get", "kitty") == b"purr"
    foreign = root / "foreign"
    foreign.mkdir()
    (foreign / "MANIFEST").write_text("leave me alone")
    run("get", "a@foreign", status=2)
    run("delete-db", "@foreign", "-y", status=2)
    assert (foreign / "MANIFEST").read_text() == "leave me alone"
    (root / "linked").symlink_to(other / "default", target_is_directory=True)
    run("delete-db", "@linked", "-y", status=2)
    assert run("get", "kitty", "--store", str(other)) == b"different"
    run("set", "--", "-k", "-v")
    assert run("get", "--", "-k") == b"-v"
    # Fake the Wayland clipboard command: verify exact bytes without a real desktop.
    if sys.platform.startswith("linux"):
        helpers = Path(tmp) / "helpers"
        helpers.mkdir()
        clipboard = Path(tmp) / "clipboard"
        fake = helpers / "wl-copy"
        fake.write_text('#!/bin/sh\ncat > "$FAKE_CLIPBOARD"\n')
        fake.chmod(0o755)
        env["WAYLAND_DISPLAY"] = "test"
        env["PATH"] = str(helpers) + ":" + env["PATH"]
        env["FAKE_CLIPBOARD"] = str(clipboard)
        assert run("get", "kitty", "-c") == b"purr"
        assert clipboard.read_bytes() == b"purr"
    # Writer contention: both writes must persist; no lost updates.
    p1 = subprocess.Popen([binary, "set", "parallel-a", "1"], env=env)
    p2 = subprocess.Popen([binary, "set", "parallel-b", "2"], env=env)
    assert p1.wait(timeout=30) == p2.wait(timeout=30) == 0
    assert run("get", "parallel-a") == b"1"
    assert run("get", "parallel-b") == b"2"
    print("CLI smoke tests passed")
