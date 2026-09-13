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
                github_url,
                str(repository_path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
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

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"Failed to clone repository: {error.stderr}"
        ) from error

    return repository_path