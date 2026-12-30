"""Runner for the composite action; keep GitHub inputs out of shell source."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(manifest, report, workspace, output=None):
    root = Path(workspace).resolve()
    if Path(report).is_absolute() or Path(manifest).is_absolute():
        raise ValueError("Action paths must be relative to the calling workspace.")
    path = (root / report).resolve()
    if not path.is_relative_to(root) or path == root or path == (root / manifest).resolve():
        raise ValueError("Report must be a different file within the calling workspace.")
    if any(c in path.relative_to(root).as_posix() for c in "\r\n"):
        raise ValueError("Report path cannot contain line breaks.")
    if path.exists():
        raise ValueError("Report file already exists; choose a new output path.")
    manifest_path = (root / manifest).resolve()
    if not manifest_path.is_relative_to(root):
        raise ValueError("Manifest must be within the calling workspace.")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write atomically; never leave an empty report after an invalid manifest.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            code = subprocess.run(
                [sys.executable, str(Path(__file__).with_name("audit.py")),
                 "--manifest", str(manifest_path)],
                stdout=stream, cwd=root, check=False).returncode
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        if temporary.stat().st_size:
            # Hard-link with exclusive destination creation, avoiding an overwrite.
            os.link(temporary, path)
            if output:
                with open(output, "a", encoding="utf-8") as handle:
                    handle.write(f"report={path.relative_to(root).as_posix()}\n")
        return code
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()
    try:
        return run(args.manifest, args.report, os.environ.get("GITHUB_WORKSPACE", os.getcwd()),
                   os.environ.get("GITHUB_OUTPUT"))
    except (OSError, ValueError) as error:
        print(f"Action failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
