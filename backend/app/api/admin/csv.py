"""Shared CSV downloads for admin lists."""

import csv
from collections.abc import Iterable, Mapping, Sequence
from io import StringIO
from urllib.parse import quote

from fastapi import Response


def _cell(value: object) -> str:
    cell = "" if value is None else str(value)
    return "'" + cell if cell.lstrip().startswith(("=", "+", "-", "@")) else cell


def csv_response(rows: Iterable[Mapping[str, object]], columns: Sequence[tuple[str, str]], filename: str) -> Response:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([_cell(label) for _, label in columns])
    for row in rows:
        writer.writerow([_cell(row.get(key)) for key, _ in columns])
    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(filename, safe="")},
    )
