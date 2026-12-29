import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, quote


SUPPORTED_EXTENSIONS = (".py", ".js", ".jsx", ".java")
MAX_FILES = 10
MAX_FILE_SIZE = 200_000


# Folders that should not be included in code reviews.
IGNORED_FOLDERS = {
    "docs",
    "tests",
    "test",
    "examples",
    "example",
    ".github",
    "build",
    "dist",
    "__pycache__",
    "node_modules",
    "venv",
    ".venv",
}


# Configuration and generated files that should be skipped.
IGNORED_FILES = {
    "setup.py",
    "conf.py",
    "__version__.py",
}


def github_request(url):
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "AI-Code-Review-Assistant",
        },
    )

    with urlopen(request, timeout=20) as response:
        return response.read()


def import_repository(repo_url):
    """
    Fetch up to 10 supported source files from a public GitHub repository.
    Excludes documentation, tests, examples, and configuration files.
    """

    parsed = urlsplit(repo_url.strip())

    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() not in ("github.com", "www.github.com")
    ):
        raise ValueError("Enter a valid public GitHub repository URL.")

    parts = parsed.path.strip("/").split("/")

    if len(parts) != 2 or any(not part for part in parts):
        raise ValueError(
            "Use this format: https://github.com/owner/repository"
        )

    owner, repo = parts

    if repo.endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo:
        raise ValueError("Invalid GitHub repository URL.")

    try:
        repo_data = json.loads(
            github_request(
                f"https://api.github.com/repos/{quote(owner)}/{quote(repo)}"
            )
        )

        branch = repo_data["default_branch"]

        tree_data = json.loads(
            github_request(
                f"https://api.github.com/repos/{quote(owner)}/{quote(repo)}"
                f"/git/trees/{quote(branch, safe='')}?recursive=1"
            )
        )

        if tree_data.get("truncated"):
            raise ValueError(
                "This repository is too large to import completely."
            )

        files = {}

        for item in tree_data.get("tree", []):
            path = item.get("path", "")

            if not path:
                continue

            path_parts = path.lower().split("/")
            filename = path_parts[-1]

            # Only import actual files.
            if item.get("type") != "blob":
                continue

            # Skip unwanted folders.
            if any(
                folder in IGNORED_FOLDERS
                for folder in path_parts[:-1]
            ):
                continue

            # Skip unwanted configuration files.
            if filename in IGNORED_FILES:
                continue

            # Only accept supported programming languages.
            if not path.lower().endswith(SUPPORTED_EXTENSIONS):
                continue

            # Skip files that are too large.
            if item.get("size", MAX_FILE_SIZE + 1) > MAX_FILE_SIZE:
                continue

            raw_url = (
                f"https://raw.githubusercontent.com/"
                f"{quote(owner)}/{quote(repo)}/"
                f"{quote(branch, safe='')}/{quote(path, safe='/')}"
            )

            content = github_request(raw_url).decode(
                "utf-8",
                errors="replace",
            )

            files[path] = content

            if len(files) >= MAX_FILES:
                break

        if not files:
            raise ValueError(
                "No supported source files were found in this repository."
            )

        return files

    except HTTPError as exc:
        if exc.code == 404:
            raise ValueError(
                "Repository not found or it is private."
            ) from exc

        if exc.code == 403:
            raise ValueError(
                "GitHub API rate limit reached. Please try again later."
            ) from exc

        raise ValueError(
            f"GitHub returned an error: HTTP {exc.code}"
        ) from exc

    except (URLError, TimeoutError) as exc:
        raise ValueError(
            "Could not connect to GitHub. Check your internet connection."
        ) from exc

    except (KeyError, json.JSONDecodeError) as exc:
        raise ValueError(
            "Could not read the GitHub repository information."
        ) from exc