#!/usr/bin/env python3
"""Publish only a bounded screenshot from a verified same-repository PR run."""

import base64
import io
import json
import os
import re
import struct
import subprocess
import zipfile
import zlib


MAX_IMAGE_BYTES = 1_000_000
MAX_ARCHIVE_BYTES = 5_000_000
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def api(endpoint, *, method="GET", data=None):
    command = [
        "gh", "api", "--method", method,
        "-H", "Accept: application/vnd.github+json",
        "-H", "X-GitHub-Api-Version: 2026-03-10",
        endpoint,
    ]
    if data is not None:
        command.extend(["--input", "-"])
    return subprocess.run(
        command, input=None if data is None else json.dumps(data).encode(),
        stdout=subprocess.PIPE, check=True,
    ).stdout


def api_json(endpoint, **kwargs):
    return json.loads(api(endpoint, **kwargs))


def target_run(event, repository):
    run = event["workflow_run"]
    pulls = run.get("pull_requests", [])
    sha = run.get("head_sha", "")
    if (
        run.get("path") != ".github/workflows/tree-screenshot.yml"
        or run.get("event") != "pull_request"
        or run.get("conclusion") != "success"
        or run.get("head_repository", {}).get("full_name") != repository
        or not re.fullmatch(r"[0-9a-f]{40}", sha)
        or len(pulls) != 1
        or not isinstance(run.get("head_repository", {}).get("id"), int)
        or pulls[0].get("head", {}).get("repo", {}).get("id") != run["head_repository"]["id"]
        or pulls[0].get("head", {}).get("sha") != sha
        or not isinstance(pulls[0].get("number"), int)
        or pulls[0]["number"] < 1
        or not isinstance(run.get("id"), int)
        or not isinstance(run.get("run_attempt"), int)
        or run["run_attempt"] < 1
    ):
        return None
    return pulls[0]["number"], sha, run["id"], run["run_attempt"]


def eligible_pull(pull, repository, sha):
    return (
        pull.get("state") == "open"
        and (pull.get("head", {}).get("repo") or {}).get("full_name") == repository
        and (pull.get("base", {}).get("repo") or {}).get("full_name") == repository
        and pull.get("head", {}).get("sha") == sha
        and pull.get("user", {}).get("type") == "User"
        and pull.get("author_association") in {"OWNER", "MEMBER", "COLLABORATOR"}
    )


def read_screenshot(archive):
    if len(archive) > MAX_ARCHIVE_BYTES:
        raise ValueError("Screenshot archive is too large")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        entries = zipped.infolist()
        if len(entries) != 1 or entries[0].filename != "tree-usage.png":
            raise ValueError("Screenshot archive must contain only tree-usage.png")
        if entries[0].file_size > MAX_IMAGE_BYTES:
            raise ValueError("Screenshot is too large")
        image = zipped.read(entries[0])
    if not image.startswith(PNG_SIGNATURE):
        raise ValueError("Screenshot is not a 1280x800 PNG")
    position = len(PNG_SIGNATURE)
    chunks = []
    compressed = bytearray()
    seen_header = False
    seen_end = False
    while position < len(image):
        if position + 12 > len(image):
            raise ValueError("Truncated PNG chunk")
        length = struct.unpack_from(">I", image, position)[0]
        end = position + 12 + length
        if end > len(image):
            raise ValueError("Truncated PNG data")
        kind = image[position + 4:position + 8]
        payload = image[position + 8:position + 8 + length]
        crc = struct.unpack_from(">I", image, position + 8 + length)[0]
        if zlib.crc32(kind + payload) != crc:
            raise ValueError("Invalid PNG checksum")
        if not seen_header:
            if kind != b"IHDR" or payload != struct.pack(">IIBBBBB", 1280, 800, 8, 2, 0, 0, 0):
                raise ValueError("Screenshot is not a 1280x800 RGB PNG")
            seen_header = True
        elif kind == b"IHDR":
            raise ValueError("Duplicate PNG header")
        if kind == b"IDAT":
            compressed.extend(payload)
        if kind in (b"IHDR", b"IDAT", b"IEND"):
            chunks.append(image[position:end])
        position = end
        if kind == b"IEND":
            if length != 0 or position != len(image):
                raise ValueError("Invalid PNG end")
            seen_end = True
            break
    if not seen_end or not compressed:
        raise ValueError("Incomplete PNG")
    expected_size = (1280 * 3 + 1) * 800
    decoder = zlib.decompressobj()
    pixels = decoder.decompress(compressed, expected_size + 1)
    if len(pixels) != expected_size or not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid PNG image data")
    if any(pixels[row * (1280 * 3 + 1)] > 4 for row in range(800)):
        raise ValueError("Invalid PNG row filter")
    # Ancillary chunks can carry arbitrary metadata; the screenshot needs none.
    return PNG_SIGNATURE + b"".join(chunks)


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Invalid repository")
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as event_file:
        target = target_run(json.load(event_file), repository)
    if target is None:
        print("Skipping an untrusted, ambiguous, or unrelated workflow run")
        return
    number, sha, run_id, attempt = target
    prefix = f"repos/{repository}"
    pull = api_json(f"{prefix}/pulls/{number}")
    if not eligible_pull(pull, repository, sha):
        print("Skipping a closed, untrusted, or outdated pull request")
        return

    artifacts = api_json(f"{prefix}/actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    candidates = [
        item for item in artifacts
        if item["name"] == f"tree-usage-{attempt}" and not item["expired"]
    ]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one screenshot from this run attempt")
    artifact = candidates[0]
    if not isinstance(artifact["id"], int) or artifact["size_in_bytes"] > MAX_ARCHIVE_BYTES:
        raise ValueError("Invalid screenshot artifact metadata")
    image = read_screenshot(api(f"{prefix}/actions/artifacts/{artifact['id']}/zip"))

    # Recheck the PR just before writing; the artifact is also bound to the exact SHA.
    if not eligible_pull(api_json(f"{prefix}/pulls/{number}"), repository, sha):
        print("Skipping a pull request that changed during capture")
        return
    encoded = base64.b64encode(image).decode("ascii")
    html = (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Tree extension screenshot</title></head><body>"
        "<h1>Tree extension in VS Code</h1>"
        f"<p>PR head commit: <code>{sha}</code></p>"
        "<p>Automated VS Code integration test on Linux with an isolated demo workspace. "
        "The Tree command opened the WebView preview. This is a real virtual-display capture.</p>"
        f"<img alt=\"Tree extension in VS Code\" src=\"data:image/png;base64,{encoded}\">"
        "</body></html>"
    )
    name_key = base64.urlsafe_b64encode(b"Automated Tree screenshot").decode("ascii").rstrip("=")
    result = api_json(
        f"{prefix}/pulls/{number}/artifacts/{name_key}",
        method="PUT",
        data={"type": "embedded_html", "body": html, "commit_oid": sha},
    )
    if result.get("commit_oid") != sha or result.get("body") != html:
        raise ValueError("Published artifact did not match the requested screenshot and commit")
    print(f"Published PR artifact {result['number']} for commit {sha}")


if __name__ == "__main__":
    main()
