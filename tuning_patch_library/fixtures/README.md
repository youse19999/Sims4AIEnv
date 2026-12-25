# Phase 1 fixture

Synthetic-only fixture description. A fake manager may expose a dictionary of `(fake_key, fake_tuning)` entries, including one ordinary class and one object whose class name is `TuningBlueprint`. The expected probe contract is: report count, emit at most three identity samples per manager and fifteen total, identify the representation shape, and never emit arbitrary fields or values. No EA tuning record, game XML, save data, package resource, or copied game code belongs here.
