"""Regression tests for the installed pipeline package."""

import shutil
import subprocess
import sys
from pathlib import Path


def test_installed_script_permissions(tmp_path):
    """Installed pipeline scripts retain their source executable bits."""
    root = Path(__file__).resolve().parents[1]
    source = tmp_path / "source"
    shutil.copytree(
        root,
        source,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "build", "*.egg-info"),
    )
    target = tmp_path / "installed"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-deps",
            "--no-build-isolation",
            "--target",
            str(target),
            str(source),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    flowcell_script = Path(
        "modules/local/fc_lane/resources/usr/bin/get_flowcell_lanes.py"
    )
    scripts = [
        flowcell_script,
        Path("main.py"),
        *(
            path.relative_to(root)
            for path in (root / "bin").iterdir()
            if path.is_file()
        ),
        *(
            path.relative_to(root)
            for path in (root / "modules").glob("**/resources/usr/bin/*")
            if path.is_file()
        ),
    ]
    assert (root / flowcell_script).stat().st_mode & 0o111
    for script in scripts:
        assert (target / "renee" / script).stat().st_mode & 0o111 == (
            root / script
        ).stat().st_mode & 0o111, str(script)

    result = subprocess.run(
        [str(target / "renee" / flowcell_script), "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Usage:" in result.stderr
