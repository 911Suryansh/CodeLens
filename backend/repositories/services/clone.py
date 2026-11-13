import shutil
import subprocess
import tempfile
from pathlib import Path


def clone_repository(github_url, commit_sha):
    temp_dir = tempfile.mkdtemp(prefix="codelens-")
    repository_path = Path(temp_dir) / "repository"

    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                github_url,
                str(repository_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )

        subprocess.run(
            [
                "git",
                "-C",
                str(repository_path),
                "fetch",
                "--depth",
                "1",
                "origin",
                commit_sha,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )

        subprocess.run(
            [
                "git",
                "-C",
                str(repository_path),
                "checkout",
                commit_sha,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )

    except Exception as error:
        shutil.rmtree(temp_dir, ignore_errors=True)

        details = getattr(error, "stderr", None) or str(error)

        raise RuntimeError(
            f"Failed to clone repository: {details}"
        ) from error

    return repository_path