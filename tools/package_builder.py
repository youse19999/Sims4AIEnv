#!/usr/bin/env python
"""Python 3.7 bridge to the independent PackageBuilder .NET CLI."""
from __future__ import print_function

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def within(path, root):
    """Return an absolute destination, rejecting paths outside root."""
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = root / candidate
    candidate = candidate.resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ValueError("output path is outside workspace root: {}".format(candidate))
    return candidate


def destinations(command, root):
    """Find CLI destinations whose parent or existing file may be touched."""
    verb = command[0].lower() if command else ""
    if verb == "build" and len(command) == 2:
        manifest_path = within(command[1], root)
        with manifest_path.open("r", encoding="utf-8-sig") as stream:
            manifest = json.load(stream)
        if not isinstance(manifest.get("output"), str):
            raise ValueError("build manifest must declare a string output path")
        return [within(manifest["output"], root)]
    if verb == "create" and len(command) == 2:
        return [within(command[1], root)]
    if verb == "extract" and len(command) == 6:
        return [within(command[5], root)]
    if verb in ("add-xml", "remove") and len(command) in (6, 7):
        return [within(command[-1], root)]
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-root", required=True,
                        help="explicit project root; relative CLI paths resolve here")
    parser.add_argument("--studio-dll", default=os.environ.get("S4STUDIO_DLL"),
                        help="local S4Studio.dll (defaults to S4STUDIO_DLL)")
    parser.add_argument("--cli-dll", help="override the built PackageBuilder.dll path")
    parser.add_argument("--result-json", help="write captured process result JSON here")
    options, command = parser.parse_known_args(argv)
    if command and command[0] == "--":
        command = command[1:]
    try:
        root = Path(options.workspace_root).resolve()
        if not root.is_dir():
            raise ValueError("workspace root is not a directory: {}".format(root))
        cli = Path(options.cli_dll) if options.cli_dll else root / "package_builder" / "bin" / "Debug" / "net6.0-windows" / "PackageBuilder.dll"
        if not cli.is_absolute():
            cli = root / cli
        cli = cli.resolve()
        if not cli.is_file():
            raise ValueError("PackageBuilder.dll not found: {} (build it with dotnet first)".format(cli))
        if not options.studio_dll:
            raise ValueError("set --studio-dll or S4STUDIO_DLL to the existing local S4Studio.dll")
        studio = Path(options.studio_dll).resolve()
        if not studio.is_file():
            raise ValueError("S4Studio.dll not found: {}".format(studio))
        output_paths = destinations(command, root)
        result_path = within(options.result_json, root) if options.result_json else None
        if result_path and result_path in output_paths:
            raise ValueError("result JSON path must differ from CLI output path")
        if result_path and result_path.exists():
            raise ValueError("refusing to overwrite result JSON: {}".format(result_path))
        env = os.environ.copy()
        env["S4STUDIO_DLL"] = str(studio)
        argv_list = ["dotnet", str(cli)] + command
        started = time.time()
        completed = subprocess.run(argv_list, cwd=str(root), env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   shell=False)
        sys.stdout.buffer.write(completed.stdout)
        sys.stdout.buffer.flush()
        sys.stderr.buffer.write(completed.stderr)
        sys.stderr.buffer.flush()
        if result_path:
            result_path.parent.mkdir(parents=True, exist_ok=True)
            record = {
                "argv": argv_list,
                "cwd": str(root),
                "duration_seconds": round(time.time() - started, 3),
                "exit_code": completed.returncode,
                "stdout": completed.stdout.decode("utf-8", "replace"),
                "stderr": completed.stderr.decode("utf-8", "replace"),
            }
            # Preserve no-overwrite for the optional record too.
            with result_path.open("x", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        return completed.returncode
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print("package_builder bridge: {}".format(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
