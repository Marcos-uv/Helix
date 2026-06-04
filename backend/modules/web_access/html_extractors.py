from __future__ import annotations

from html.parser import HTMLParser

from backend.modules.web_access.text_cleaner import (
    clean_block,
    clean_heading,
    dedupe_blocks,
    is_noise_line,
    is_useful_block,
)
from backend.modules.web_access.web_config import MAX_EXTRACTED_CHARS


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()

        self._skip_depth = 0
        self._skip_tags = {"script", "style", "noscript", "svg", "canvas"}

        self.title: str | None = None
        self._in_title = False

        self._current_heading: str | None = None
        self._heading_parts: list[str] = []
        self.headings: list[str] = []

        self._current_block_tag: str | None = None
        self._current_block_parts: list[str] = []
        self.blocks: list[str] = []

        self.links: list[str] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        tag = tag.lower()

        if tag in self._skip_tags:
            self._skip_depth += 1

        if tag == "title":
            self._in_title = True

        if tag in {"h1", "h2", "h3"}:
            self._current_heading = tag
            self._heading_parts = []

        if tag in {"p", "li", "h1", "h2", "h3", "h4", "blockquote"}:
            self._flush_block()
            self._current_block_tag = tag
            self._current_block_parts = []

        if tag == "a":
            attrs_dict = dict(attrs)
            href = attrs_dict.get("href")

            if href and href.startswith(("http://", "https://")):
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()

        if tag in self._skip_tags and self._skip_depth > 0:
            self._skip_depth -= 1

        if tag == "title":
            self._in_title = False

        if tag in {"h1", "h2", "h3"} and self._current_heading:
            heading = " ".join(" ".join(self._heading_parts).split()).strip()
            heading = clean_heading(heading)

            if heading and heading not in self.headings and not is_noise_line(heading):
                self.headings.append(heading)

            self._current_heading = None
            self._heading_parts = []

        if self._current_block_tag == tag:
            self._flush_block()

    def handle_data(self, data: str) -> None:
        clean = " ".join(data.split())

        if not clean:
            return

        if self._in_title:
            self.title = clean
            return

        if self._skip_depth > 0:
            return

        if self._current_heading:
            self._heading_parts.append(clean)

        if self._current_block_tag:
            self._current_block_parts.append(clean)

    def _flush_block(self) -> None:
        if not self._current_block_parts:
            self._current_block_tag = None
            return

        block = " ".join(" ".join(self._current_block_parts).split()).strip()
        block = clean_block(block)

        if is_useful_block(block):
            self.blocks.append(block)

        self._current_block_tag = None
        self._current_block_parts = []

    def get_text(self) -> str:
        self._flush_block()
        blocks = dedupe_blocks(self.blocks)
        return "\n".join(blocks)[:MAX_EXTRACTED_CHARS]