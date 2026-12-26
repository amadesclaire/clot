"""Package the source or a native release build from a clean copy."""
import hashlib
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = re.search(r'version: "([^"]+)"', (root / "package.blood").read_text())[1]
base = f"clot-{version}"
dist = root / "dist"
common = ["README.md", "LICENSE", "docs/index.html"]
sources = common + [
    "cli.blood", "cli_tests.blood", "clipboard.blood", "main.blood",
    "package.blood", "package.lock", "remote.blood", "ssh.blood",
    "store.blood", "store_tests.blood", "scripts/package.py", "tests/smoke.py",
    ".gitignore", ".gitattributes",
]


def archive(folder, name, files):
    dist.mkdir(exist_ok=True)
    target = dist / f"{name}.tar.gz"
    with tarfile.open(target, "w:gz") as tar:
        for item in files:
            path = folder / item
            if not path.is_file() or path.is_symlink():
                raise ValueError(item)
            info = tar.gettarinfo(str(path), arcname=f"{name}/{item}")
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = 0o755 if item == "clot" else 0o644
            with path.open("rb") as f:
                tar.addfile(info, f)
    print(hashlib.sha256(target.read_bytes()).hexdigest(), target.name, sep="  ")


def native(work):
    system = {"Darwin": "macos", "Linux": "linux"}[platform.system()]
    arch = platform.machine().replace("aarch64", "arm64")
    for item in sources:
        (work / item).parent.mkdir(exist_ok=True)
        shutil.copyfile(root / item, work / item)

    def run(*cmd):
        subprocess.run(cmd, cwd=work, check=True)

    run("blood", "pkg", "fetch")
    if (work / "package.lock").read_bytes() != (root / "package.lock").read_bytes():
        raise ValueError("Dependency lock changed during fetch")
    for verb in ("test", "check", "lint"):
        run("blood", verb)
    run("blood", "build", "--release", "-o", "./clot")
    run(sys.executable, "tests/smoke.py", "./clot")
    if subprocess.check_output(["./clot", "--version"], cwd=work).strip() != f"clot {version}".encode():
        raise ValueError("Binary version mismatch")
    toolchain = Path(shutil.which("blood")).resolve().parent
    if not subprocess.check_output([toolchain / "blood", "-V"], cwd=work).startswith(b"blood 0.0.23 "):
        raise ValueError("Put Blood 0.0.23 first on PATH for release notices")
    files = common + ["clot"]
    (work / "licenses").mkdir()
    for notice in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
        shutil.copyfile(toolchain / notice, work / "licenses" / notice)
        files.append(f"licenses/{notice}")
    archive(work, f"{base}-{system}-{arch}", files)


if __name__ == "__main__":
    if sys.argv[1:] == ["source"]:
        archive(root, f"{base}-source", sources)
    elif sys.argv[1:] == ["native"]:
        with tempfile.TemporaryDirectory(prefix="clot-release-") as tmp:
            native(Path(tmp))
    else:
        sys.exit("Usage: python3 scripts/package.py source|native")
