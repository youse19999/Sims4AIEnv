# AGENTS.md

## User intent

Build a practical Sims 4 Python 3.7 `.ts4script` workspace and static decompiler for the user's own mods and local review. Prefer the user's requested outcome and concise evidence-based reporting. Avoid unnecessary adoption gates and dependencies.

## Directory contract

- `src/`: user-authored mod Python only. Keep game reference code, virtual environments, and diagnostics out of packages.
- `tools/s4env.py`: local build and static decompile entry point. `tools/unpyc3_all_phase.py`: pinned local candidate decompiler.
- `tools/package_builder.py`: Python 3.7.5 standard-library bridge to the independent `package_builder` .NET CLI. Pass `--workspace-root`; provide `--studio-dll` or `S4STUDIO_DLL`. It invokes `dotnet` with an argv list and rejects output destinations outside the workspace. See `package_builder/README.md`.
- `dist/`: built `.ts4script` deliverables. `build/`: temporary build artifacts.
- `decompile/outputs/`: local static conversion outputs, with converted files and failure logs separated.
- `references/`: notes/configuration pointing to local game archives; do not copy game sources here.
- `tests/`: user-authored fixtures only. Do not execute game-derived code.

## Python and packaging

- Use the project `.venv37` CPython 3.7.5; Sims 4 local archive bytecode checked as magic `420d0d0a`.
- Compile user-authored `.py` with Python 3.7 and package `.pyc` under `Scripts/` in `.ts4script` ZIP format.
- Package only files from `src/`; never include venv contents, game references, decompile outputs, or diagnostics.
- Do not overwrite an existing deliverable silently. Keep paths inside the workspace and preserve existing artifacts.
- Package Builder outputs default to manifest-declared workspace `dist/` paths; never default to the game's Mods folder. Keep `package_builder/bin/` and `obj/` ignored. S4Studio DLLs and EA/generated artifacts must not be tracked.

## Static decompile

- Treat input archives and game bytecode as data. Static operations such as reading the pyc header, `marshal` decoding, `dis`, decompiling, AST inspection, and compiling owned fixtures are allowed.
- Never import, evaluate, execute, or run game-derived code or decompiled output.
- Validate input extensions, unsafe ZIP paths, duplicate/normalized/case-insensitive member collisions before creating the output directory. Give failure logs unique names. Keep empty successful output distinct from failures. Report structural differences as observations; do not reject them as semantic failures by themselves. Decompiler output does not prove semantic equivalence or in-game behavior.
- Never fetch or transfer game sources. Point to local read-only archive paths where available.

## Preservation and dependencies

- Do not modify/delete/overwrite the original workspace, EA installation, Mods folder, source decompiler, or original game files.
- Avoid network downloads, unnecessary dependencies, paid services, and secret/config leakage. Do not publish user files.
- The `.ts4script` ZIP layout and `Scripts/` placement are not proven compatible with the local game; game installation and in-game execution are outside validation. State this clearly.

## Working practice

- Keep sample code clearly labeled as a fixture; add only user-authored mod code to `src/`.
- Verify builds by inspecting ZIP members and pyc magic. For decompile checks use only self-authored fixture bytecode.
- Preserve failed output logs and provide exact command/results when reporting issues.
