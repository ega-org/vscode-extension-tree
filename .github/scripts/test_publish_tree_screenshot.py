import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock
import zipfile
import zlib


spec = importlib.util.spec_from_file_location(
    "publisher", Path(__file__).with_name("publish-tree-screenshot.py")
)
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)

REPOSITORY = "owner/repo"
SHA = "a" * 40


def event():
    return {"workflow_run": {
        "id": 123, "run_attempt": 2, "path": ".github/workflows/tree-screenshot.yml",
        "event": "pull_request", "conclusion": "success", "head_sha": SHA,
        "head_repository": {"full_name": REPOSITORY, "id": 42},
        "pull_requests": [{"number": 37, "head": {"sha": SHA, "repo": {"id": 42}}}],
    }}


def pull():
    return {
        "state": "open", "head": {"repo": {"full_name": REPOSITORY}, "sha": SHA},
        "base": {"repo": {"full_name": REPOSITORY}},
        "user": {"type": "User"}, "author_association": "MEMBER",
    }


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def screenshot_archive(*, name="tree-usage.png", pixels=None, metadata=b""):
    if pixels is None:
        pixels = b"\0" * ((1280 * 3 + 1) * 800)
    png = (
        publisher.PNG_SIGNATURE
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1280, 800, 8, 2, 0, 0, 0))
        + (chunk(b"tEXt", metadata) if metadata else b"")
        + chunk(b"IDAT", zlib.compress(pixels))
        + chunk(b"IEND", b"")
    )
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(name, png)
    return output.getvalue()


class PublisherTest(unittest.TestCase):
    def test_only_exact_same_repository_current_head_is_eligible(self):
        run = event()
        self.assertEqual(publisher.target_run(run, REPOSITORY), (37, SHA, 123, 2))
        run["workflow_run"]["head_repository"]["full_name"] = "fork/repo"
        self.assertIsNone(publisher.target_run(run, REPOSITORY))
        pr = pull()
        self.assertTrue(publisher.eligible_pull(pr, REPOSITORY, SHA))
        pr["head"]["sha"] = "b" * 40
        self.assertFalse(publisher.eligible_pull(pr, REPOSITORY, SHA))
        pr = pull()
        pr["user"]["type"] = "Bot"
        self.assertFalse(publisher.eligible_pull(pr, REPOSITORY, SHA))

    def test_screenshot_validation_and_metadata_removal(self):
        image = publisher.read_screenshot(screenshot_archive(metadata=b"private metadata"))
        self.assertNotIn(b"private metadata", image)
        with self.assertRaises(ValueError):
            publisher.read_screenshot(screenshot_archive(name="../tree-usage.png"))
        with self.assertRaises(ValueError):
            publisher.read_screenshot(screenshot_archive(pixels=b"not an image"))

    def test_publishes_only_verified_screenshot_bound_to_head(self):
        with tempfile.TemporaryDirectory() as directory:
            event_path = Path(directory, "event.json")
            event_path.write_text(json.dumps(event()), encoding="utf-8")
            env = {"GITHUB_REPOSITORY": REPOSITORY, "GITHUB_EVENT_PATH": str(event_path)}
            calls = []

            def fake_json(endpoint, **kwargs):
                calls.append((endpoint, kwargs))
                if endpoint.endswith("/pulls/37"):
                    return pull()
                if "/actions/runs/" in endpoint:
                    return {"artifacts": [{
                        "name": "tree-usage-2", "expired": False, "id": 55, "size_in_bytes": 1000
                    }]}
                return {"number": 3, **kwargs["data"]}

            with mock.patch.dict(os.environ, env), \
                 mock.patch.object(publisher, "api_json", side_effect=fake_json), \
                 mock.patch.object(publisher, "api", return_value=screenshot_archive()):
                publisher.main()
            endpoint, request = calls[-1]
            self.assertEqual(endpoint, "repos/owner/repo/pulls/37/artifacts/Automated%20Tree%20screenshot")
            self.assertEqual(request["method"], "PUT")
            self.assertEqual(request["data"]["commit_oid"], SHA)
            self.assertIn("data:image/png;base64,", request["data"]["body"])

    def test_stale_pull_is_not_published(self):
        with tempfile.TemporaryDirectory() as directory:
            event_path = Path(directory, "event.json")
            event_path.write_text(json.dumps(event()), encoding="utf-8")
            stale = pull()
            stale["head"]["sha"] = "b" * 40
            with mock.patch.dict(os.environ, {"GITHUB_REPOSITORY": REPOSITORY, "GITHUB_EVENT_PATH": str(event_path)}), \
                 mock.patch.object(publisher, "api_json", return_value=stale) as api:
                publisher.main()
            self.assertEqual(api.call_count, 1)


if __name__ == "__main__":
    unittest.main()
