"""Regression tests for empty feed handling during local preview."""

import io
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr
from pathlib import Path
from unittest.mock import Mock, patch

import fill_empty_feeds
import serve_site


class PreviewFeedTests(unittest.TestCase):
    """Run the preview loop against a temporary site and a stub Zola process."""

    def setUp(self):
        """Create a site root and replace process controls for the preview loop."""
        contexts = ExitStack()
        self.addCleanup(contexts.close)
        self.root = Path(contexts.enter_context(tempfile.TemporaryDirectory()))
        self.output = self.root / "public"
        self.fallbacks = self.root / "templates" / "feed-fallbacks"
        self.fallbacks.mkdir(parents=True)
        self.server = Mock(returncode=0)
        contexts.enter_context(patch.object(serve_site, "ROOT", self.root))
        contexts.enter_context(
            patch.object(fill_empty_feeds, "FALLBACKS", self.fallbacks)
        )
        contexts.enter_context(
            patch.object(serve_site.subprocess, "Popen", return_value=self.server)
        )
        self.sleep = contexts.enter_context(patch.object(serve_site.time, "sleep"))

    def test_preview_retries_until_output_exists(self):
        """Restore both fallback feeds once Zola creates the output directory."""
        for name in fill_empty_feeds.FEED_NAMES:
            (self.fallbacks / name).write_bytes(name.encode())
        self.server.poll.side_effect = [None, None, 0, 0]

        def finish_build_on_first_retry(_seconds):
            """Create the output directory during the first poll interval."""
            if self.sleep.call_count == 1:
                self.output.mkdir()

        self.sleep.side_effect = finish_build_on_first_retry

        self.assertEqual(serve_site.main(), 0)
        self.assertEqual(self.sleep.call_count, 2)
        for name in fill_empty_feeds.FEED_NAMES:
            self.assertEqual((self.output / name).read_bytes(), name.encode())

    def test_preview_retries_when_output_disappears_during_copy(self):
        """Keep preview running when Zola removes output between check and copy."""
        self.output.mkdir()
        (self.fallbacks / "atom.xml").write_bytes(b"fallback atom")
        (self.fallbacks / "feed.xml").write_bytes(b"fallback rss")
        self.server.poll.side_effect = [None, None, 0, 0]
        self.sleep.side_effect = lambda _seconds: self.output.mkdir(exist_ok=True)
        read_bytes = Path.read_bytes

        def read_during_rebuild(path):
            """Remove the empty output directory just before the first copy."""
            if self.sleep.call_count == 0:
                self.output.rmdir()
            return read_bytes(path)

        with patch.object(Path, "read_bytes", read_during_rebuild):
            self.assertEqual(serve_site.main(), 0)
        self.assertEqual((self.output / "atom.xml").read_bytes(), b"fallback atom")
        self.assertEqual((self.output / "feed.xml").read_bytes(), b"fallback rss")

    def test_preview_reports_missing_fallback(self):
        """Identify the missing source template on stderr and stop Zola."""
        self.output.mkdir()
        self.server.poll.side_effect = [None, None]
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            self.assertEqual(serve_site.main(), 1)

        self.assertIn("Feed fallback does not exist", stderr.getvalue())
        self.assertIn(str(self.fallbacks / "atom.xml"), stderr.getvalue())
        self.sleep.assert_not_called()
        self.server.terminate.assert_called_once()
        self.server.wait.assert_called_once()

    def test_preview_preserves_a_generated_feed(self):
        """Keep an existing feed even when its fallback template is absent."""
        self.output.mkdir()
        generated = self.output / "atom.xml"
        generated.write_bytes(b"Zola-generated feed")
        (self.fallbacks / "feed.xml").write_bytes(b"fallback rss")
        self.server.poll.side_effect = [None, 0, 0]

        self.assertEqual(serve_site.main(), 0)
        self.assertEqual(generated.read_bytes(), b"Zola-generated feed")
        self.assertEqual((self.output / "feed.xml").read_bytes(), b"fallback rss")

    def test_preview_preserves_a_feed_generated_during_copy(self):
        """Keep the feed Zola creates after the preview's existence check."""
        self.output.mkdir()
        generated = self.output / "atom.xml"
        fallback = self.fallbacks / generated.name
        fallback.write_bytes(b"fallback atom")
        (self.fallbacks / "feed.xml").write_bytes(b"fallback rss")
        self.server.poll.side_effect = [None, 0, 0]
        read_bytes = Path.read_bytes

        def read_during_generation(path):
            """Generate an Atom feed before the preview can create one."""
            if path == fallback:
                generated.write_bytes(b"Zola-generated feed")
            return read_bytes(path)

        with patch.object(Path, "read_bytes", read_during_generation):
            self.assertEqual(serve_site.main(), 0)
        self.assertEqual(generated.read_bytes(), b"Zola-generated feed")
