# Phase 3: typed values, diffs, and dry-run

**Status:** implemented; offline synthetic adapter fixtures exercised. There is no apply/setattr/mutation API.

Typed declarations support null, boolean, signed 64-bit integer, finite number, bounded string, bounded scalar array, and a reference tuple (`manager`, `tuning_type`, `tuning_id`). Comparisons are type-sensitive; boolean is not an integer. Type-changing replacements and references are reported `not_supported`. The reference representation is retained for future work, but no Sims manager resolution is attempted.

`ReadOnlyAdapter.read_exact(...)` is a read-only protocol with a single exact manager/type/ID/public-attribute request. It returns known typed current data or `unknown`/`not_supported`. `MappingAdapter` is an offline fixture implementation. A dry-run emits a machine-readable plan with current, expected, proposed, conflict/unknown/unsupported status, and `mutations_performed: false`. A `ready_for_review` status only means the explicit fixture/current value equals the expected old value; it does not claim the field is safe or writable in Sims.

The candidate archive also preserves `tuning_patch_library.probe` and adds `tuning_patch_library.counts` and `tuning_patch_library.probe_type <type>`. Counts are one compact line for the five allowlisted manager types. `probe_type` returns at most one identity sample and rejects types outside that exact allowlist.

Run from the repository root:

```powershell
\.venv37\Scripts\python.exe .\tools\tuning_patch_library.py dry-run .\tuning_patch_library\fixtures\patch_minimal.json --current-json .\tuning_patch_library\fixtures\current_values.json
```

Without `--current-json`, target values remain unknown. This CLI is offline and does not introspect live tuning. Exact runtime field access, supported field policy, reference resolution, game-thread behavior, game installation, and in-game execution remain unverified and are outside these phases.

Verification record: 16 offline fixture tests passed under CPython 3.7.5. The root CLI `validate` returned `valid: true`; `dry-run` returned `ready_for_review` for the explicit synthetic integer value and `mutations_performed: false`. Tests cover missing value (`unknown`), stale expected value (`conflict`), reference and type-change (`not_supported`), duplicate and unknown keys, bool/integer mismatch, nonfinite JSON, oversized input, and unsafe/multiple attribute paths. Compact counts and one-sample commands passed synthetic fixture checks; output stays below 250 characters. Archive members all have Sims bytecode magic `420d0d0a`. SHA256: `48f3fbd227ae68c75b04f2dbba73735dc01a3ccd56aeff80c8a3f037960b11c5`.
