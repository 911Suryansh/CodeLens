from urllib.parse import urlparse
import requests

def parse_github_url(url):
    parsed = urlparse(url)

    if parsed.scheme != "https":
        raise ValueError("GitHub URL must use HTTPS")

    if parsed.netloc != "github.com":
        raise ValueError("URL must be a GitHub repository")

    path = parsed.path.strip("/")
    parts = path.split("/")

    if len(parts) != 2:
        raise ValueError("URL must contain owner and repository name")

    owner = parts[0]
    name = parts[1]

    if name.endswith(".git"):
        name = name[:-4]

    return {
        "owner": owner,
        "name": name,
    }

def get_repository_metadata(owner, name):
    url = f"https://api.github.com/repos/{owner}/{name}"

    response = requests.get(url, timeout=10)

    if response.status_code == 404:
        raise ValueError("GitHub repository not found")

    if response.status_code != 200:
        raise ValueError("Failed to fetch GitHub repository metadata")

    data = response.json()

    default_branch = data["default_branch"]

    branch_url = (
        f"https://api.github.com/repos/"
        f"{owner}/{name}/branches/{default_branch}"
    )

    branch_response = requests.get(branch_url, timeout=10)

    if branch_response.status_code != 200:
        raise ValueError("Failed to fetch GitHub branch metadata")

    branch_data = branch_response.json()

    return {
        "default_branch": default_branch,
        "commit_sha": branch_data["commit"]["sha"],
    }   
    