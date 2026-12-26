# clot

Blood 0.0.23, native CLI using pinned first-party kv. Run `blood guide` and `blood guide std` for language/API rules. Keep CLI compatibility with local Skate v1 as the target, permitting documented safety changes. Do not read or mutate the original Skate's BadgerDB directory.

Inner loop: `blood test`. Finish gate:
```sh
blood check && blood lint && blood build -o ./clot
python3 tests/smoke.py ./clot
```

Prefer typed errors and effects. Persist raw bytes, never roundtrip through text. Preserve the locking and no-follow path checks. Add test coverage for new behaviour.
