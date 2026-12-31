"""Helpers for extracting rows and script payloads from index pages."""

from __future__ import annotations

import json
from typing import Any

from bs4 import BeautifulSoup


def parse_tables(document: str) -> list[list[dict[str, str]]]:
    """Return each HTML table as rows keyed by its header labels."""
    soup = BeautifulSoup(document, "html.parser")
    tables: list[list[dict[str, str]]] = []

    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not rows:
            continue
        headers = [
            cell.get_text(" ", strip=True)
            for cell in rows[0].find_all(["th", "td"])
        ]
        if not headers:
            continue

        parsed_rows: list[dict[str, str]] = []
        for row in rows[1:]:
            values = [
                cell.get_text(" ", strip=True)
                for cell in row.find_all(["th", "td"])
            ]
            if values:
                parsed_rows.append(
                    {
                        headers[index] if index < len(headers) else f"column_{index + 1}": value
                        for index, value in enumerate(values)
                    }
                )
        tables.append(parsed_rows)
    return tables


def parse_script_json(document: str) -> list[Any]:
    """Parse JSON objects/arrays embedded in script tags, ignoring non-JSON scripts."""
    soup = BeautifulSoup(document, "html.parser")
    payloads: list[Any] = []
    for script in soup.find_all("script"):
        content = script.string or script.get_text()
        content = content.strip()
        if not content or content[0] not in "[{":
            continue
        try:
            payloads.append(json.loads(content))
        except json.JSONDecodeError:
            continue
    return payloads
