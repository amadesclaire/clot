# clot

A small, independent, Blood-native implementation of the [Skate](https://github.com/charmbracelet/skate) v1 local personal key-value CLI.

The application uses Blood's first-party [kv](https://github.com/anomalyco/blood/tree/v0.0.23/pkg/kv) package instead of BadgerDB. It delegates persistent storage, locking, checksummed WAL frames and ordered scans to the engine. The CLI, routing, output encoding and database management are written in Blood.

## Build

Install [Blood](https://blood-lang.org/) **0.0.23** and Clang 16 or newer. The compiler and `kv` dependency are pinned in `package.blood` and `package.lock`.

```sh
blood pkg fetch
blood test
blood check
blood lint
blood build -o ./clot
python3 tests/smoke.py ./clot
```

Install the compiled `clot` somewhere on your PATH if desired.

## Examples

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

Built and executed on Linux x86-64 with Blood 0.0.23 and Clang 19.1.7.

- 10 Blood tests (parser, storage reopen/overwrite/delete, ordered scans and foreign-path rejection).
- CLI smoke suite exercising UTF-8, 32 KiB binary stdin/stdout, empty values, cross-process persistence, namespace isolation, list flags, explicit locations, deletion confirmation, path traversal/symlinks, clipboard adapter with a fake helper, and concurrent writers.
- `blood check`, `blood lint`, `blood build`.

No macOS or Windows native build was tested here. The desktop clipboard is mocked, not tested against a real GUI clipboard. Full crash fault-injection, benchmarking and the original Skate's data migration are outside this first release.

## Layout

- `cli.blood` — parsing and command options
- `store.blood` — database path management and KV operations
- `main.blood` — CLI dispatch and byte-safe output
- `clipboard.blood` — optional platform clipboard adapters
- `*_tests.blood` — native Blood tests
- `tests/smoke.py` — executable-level tests

Original Skate is by Charmbracelet, Inc., under the MIT license. This project is an independent implementation, not an official Charm release.
