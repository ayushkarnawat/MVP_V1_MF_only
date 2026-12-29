"""An invented AMFI TER Excel download, laid out like the live one (checked 29 Dec 2026)."""
import io

import openpyxl

HEADER = ('NSDL Scheme Code', 'Scheme Name', 'Scheme Type', 'Scheme Category', 'TER Date',
          'Regular Plan - Total TER (%)', 'Direct Plan - Total TER (%)')


def ter_workbook(rows, header=HEADER) -> bytes:
    """`rows` are (code, name, date, regular TER, direct TER)."""
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(header)
    for code, name, day, regular, direct in rows:
        sheet.append((code, name, 'Open Ended', 'Equity', day, regular, direct))
    sheet.append([])
    sheet.append(('Disclaimer :',))
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()
