# clot

A personal key-value CLI for local files and SSH servers. Written in [Blood](https://blood-lang.org/) with a command line modeled on [Skate](https://github.com/charmbracelet/skate) v1.

```sh
clot --local set greeting "hello, world"
clot --local get greeting
clot --local list
```

Jump to [8 ways to use clot](#8-ways-to-use-clot) or open [docs/index.html](docs/index.html) in a browser for the offline command reference.

## Install a binary

Choose the macOS arm64 (Apple Silicon) or Linux x86_64 archive. Compare its SHA-256 digest with a trusted copy of the matching entry in `SHA256SUMS`. For example, on macOS:

```sh
shasum -a 256 clot-0.1.0-macos-arm64.tar.gz
tar -xzf clot-0.1.0-macos-arm64.tar.gz
cd clot-0.1.0-macos-arm64
```

On Linux, use `sha256sum` and the `linux-x86_64` filename. From the extracted binary directory:

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 ./clot "$HOME/.local/bin/clot"
export PATH="$HOME/.local/bin:$PATH"
clot --version
```

Add the PATH line to your shell profile if needed. These builds are distributed without publisher signatures or Apple notarization. If you prefer, build from the source archive.

## Build from source

Install [Blood](https://blood-lang.org/) **0.0.23** and Clang 16 or newer. The compiler and `kv` dependency are pinned in `package.blood` and `package.lock`.

```sh
blood pkg fetch
blood test
blood check
blood lint
blood build -o ./clot
python3 tests/smoke.py ./clot
```

Run these commands from the extracted source directory or repository root. Python 3 runs the smoke tests. Install the resulting binary with the same `install` command above.

### Package a release

Put the extracted Blood 0.0.23 toolchain directory first on PATH. Run `python3 scripts/package.py source` to package the source, and `python3 scripts/package.py native` on each target machine to build and test its optimized binary in a temporary directory. Collect the archives in `dist/` and run `(cd dist && shasum -a 256 clot-0.1.0-*.tar.gz > SHA256SUMS)` on macOS.

## 8 ways to use clot

These examples use the selected store. Check it with `clot remote list` before writing. Use sample data and keep secrets elsewhere, since values are stored unencrypted.

### 1. Cross-machine clipboard

Select the same [SSH remote](#ssh-remotes) on both machines. Run the first command on one machine and the second on the other to copy the text to its clipboard.

```sh
clot set clip < notes.txt
clot get clip -c
```

### 2. Shell snippets

Save a command and copy it back for review before running it.

```sh
clot set ports@cmd "lsof -i"
clot get ports@cmd -c
```

### 3. Project configuration

```sh
clot set env@config staging
clot get env@config
```

### 4. AI agent memory

Save a snapshot of your project instructions to retrieve in a later session.

```sh
clot set rules@ai < AGENTS.md
clot get rules@ai
```

### 5. Reusable prompts

```sh
clot set audit@ai < audit.md
clot get audit@ai -c
```

### 6. Automation state

Record the timestamp after a successful backup.

```sh
clot set backup@log "$(date)"
clot get backup@log
```

### 7. Binary files

```sh
clot set logo < logo.png
clot get logo > copy.png
```

### 8. Bookmarks

Open a saved URL with `open` on macOS or `xdg-open` on Linux.

```sh
clot set docs https://blood-lang.org
open "$(clot get docs)"
```

## More CLI examples

```sh
./clot set greeting "hello, world"
./clot get greeting
./clot set "meeting notes@work" "Monday at nine"
./clot list @work
./clot list @work -k
./clot list @work -vr
./clot list @work --delimiter "::"
./clot list-dbs

./clot set avatar < photo.jpg
./clot get avatar > copy.jpg

./clot delete "meeting notes@work"
./clot delete-db @work                 # asks for confirmation
./clot delete-db @work --yes           # no confirmation
```

`get -c` additionally copies the value to the system clipboard using an available platform helper:
`pbcopy` (macOS), `wl-copy` (Wayland), `xclip` or `xsel` (X11), or `clip.exe` (Windows).
Clipboard utilities may treat binary data as text; stdout remains byte-exact when redirected.

## SSH remotes

Install this version of `clot` on both machines. Build for the server's OS and architecture, and put its binary on the noninteractive SSH PATH or in `~/.local/bin`. The server needs a POSIX-compatible shell with no startup messages on stdout. No separate clot daemon is required.

```sh
ssh alex@my-server 'PATH="$PATH:$HOME/.local/bin" clot --local --help'
clot remote add vps ssh://alex@my-server
clot --remote vps set greeting hello
clot --remote vps get greeting

clot remote use vps
clot remote list
clot set config@work < config.json
clot get config@work > restored.json
clot --local list
clot remote use local
```

Use an OpenSSH host alias such as `ssh://my-vps` for custom ports, IPv6, or identity files. SSH handles authentication and host verification. The client stores targets and the saved default under `$XDG_CONFIG_HOME/clot` (normally `~/.config/clot`). Adding a target does not select it. `remote list` marks the saved default with an asterisk.

Selection order is `--local` or `--remote NAME`, then `CLOT_REMOTE`, then the saved default, initially local. Use `CLOT_REMOTE=local` to force local mode from the environment. A failed remote command never retries locally. Use `--local --store DIR` for a specific local store. SSH commands use the server account's own local storage settings, ignoring its remote selection.

Each command opens an SSH session without a pseudo-terminal. Keys and list options appear in the remote command line. Values travel over stdin and stdout. Prefer stdin for values you want to keep out of local shell history. Clipboard operations and deletion prompts run on the client. If a connection drops during a write, check the remote state before retrying.

## Storage location

Precedence: `--store DIR`, `CLOT_STORE`, then platform-specific default.

| Platform | Default |
|---|---|
| Linux | `$XDG_DATA_HOME/clot` or `~/.local/share/clot` |
| macOS | `~/Library/Application Support/clot` |
| Windows | `%LOCALAPPDATA%/clot` when available |

If you already tested the initial `skate-blood` prototype, its Blood KV data can still be opened using `clot --store OLD_DIRECTORY`. The new default directory is separate.

**The on-disk format is not compatible with Go Skate.** Never point this implementation at an existing BadgerDB store intending to read or migrate its data. Export with the original Skate and import explicitly instead. Foreign nonempty directories without a Blood KV CURRENT file are refused.

New store and database directories use private permissions on POSIX (0700, subject to umask). Existing stores are not chmodded; place them in a directory you control. This is not an encrypted secret vault. Blood is pre-alpha and its cryptographic code is unaudited; do not rely on this for production or sensitive secrets.

## Compatibility and decisions

- Case-normalized Unicode keys/database names; database names reject path traversal and separators.
- Binary values from stdin, text arguments, empty values, named databases, persistence across process invocations.
- Raw redirected get output has no synthetic trailing newline. A terminal gets a newline and invalid UTF-8 is replaced by an omission message unless `-b` is used.
- Ordered list output, keys only, values only, reverse, custom delimiter (literal text or `\\t`, `\\n`, `\\r`, `\\\\`). Unlike the Go CLI this does not implement the complete Go escape grammar.
- Aliases for deletion and listing, help/version, and `--` to stop option parsing.
- Database deletion checks the target and asks before removal. All CLI database operations take an advisory store lock so a cooperating CLI cannot delete a DB while another CLI is using it.
- `--yes` is an additional scripting option. There are no fuzzy DB-name suggestions or shell completion generators yet.
- The default path intentionally differs from the original Go Skate to prevent accidental format collisions.
- Lists materialize entries in memory, and a store-wide lock serializes commands. For very large databases, streaming scans and finer-grained locking are useful future improvements.

## Verification

Tested with Blood 0.0.23 on Linux x86-64 and macOS arm64.

- 11 Blood tests (parser, storage reopen/overwrite/delete, ordered scans and foreign-path rejection).
- CLI smoke suite exercising UTF-8, 32 KiB binary stdin/stdout, empty values, cross-process persistence, namespace isolation, list flags, explicit locations, deletion confirmation, path traversal/symlinks, clipboard adapter with a fake helper, and concurrent writers.
- `blood check`, `blood lint`, `blood build`.

The SSH smoke tests run a second CLI via a simulated SSH command and a separate store. Windows is untested. The desktop clipboard is mocked, not tested against a real GUI clipboard. Full crash fault-injection, benchmarking and the original Skate's data migration are outside this first release.

## Layout

- `cli.blood` — parsing and command options
- `remote.blood`, `ssh.blood` — remote configuration and OpenSSH transport
- `store.blood` — database path management and KV operations
- `main.blood` — CLI dispatch and byte-safe output
- `clipboard.blood` — optional platform clipboard adapters
- `*_tests.blood` — native Blood tests
- `tests/smoke.py` — executable-level tests

Original Skate is by Charmbracelet, Inc., under the MIT license. This project is an independent implementation, not an official Charm release.
