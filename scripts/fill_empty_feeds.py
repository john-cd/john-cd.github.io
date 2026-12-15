"""Create empty RSS and Atom files when Zola has no public posts to emit."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FALLBACKS = ROOT / "templates" / "feed-fallbacks"
FEED_NAMES = ("atom.xml", "feed.xml")


class OutputDirectoryMissingError(FileNotFoundError):
    """Indicate that Zola's output directory is temporarily unavailable."""


class FeedFallbackMissingError(FileNotFoundError):
    """Indicate that a required source feed template is missing."""


def fill_empty_feeds(output_dir: Path) -> list[str]:
    """Copy missing feed files into output_dir and return their filenames.

    Raise OutputDirectoryMissingError if the output directory is absent or
    disappears during creation. Raise FeedFallbackMissingError if a needed
    template is missing.
    """
    if not output_dir.is_dir():
        raise OutputDirectoryMissingError(
            f"Zola output directory does not exist: {output_dir}"
        )

    added: list[str] = []
    for name in FEED_NAMES:
        output = output_dir / name
        if output.exists():
            continue
        fallback = FALLBACKS / name
        if not fallback.is_file():
            raise FeedFallbackMissingError(f"Feed fallback does not exist: {fallback}")
        try:
            contents = fallback.read_bytes()
        except FileNotFoundError as error:
            raise FeedFallbackMissingError(
                f"Feed fallback does not exist: {fallback}"
            ) from error
        try:
            # Zola can generate the feed after the existence check above.
            with output.open("xb") as feed:
                feed.write(contents)
        except FileExistsError:
            continue
        except FileNotFoundError as error:
            raise OutputDirectoryMissingError(
                f"Zola output directory does not exist: {output_dir}"
            ) from error
        added.append(name)
    return added


if __name__ == "__main__":
    public_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "public"
    added_feeds = fill_empty_feeds(public_dir)
    if added_feeds:
        print("Created empty feed fallback(s): " + ", ".join(added_feeds))
    else:
        print("Zola generated both feeds; no fallback was needed.")
