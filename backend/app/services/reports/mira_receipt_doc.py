from app.services.mira.receipts import open_receipt
from app.services.mira.errors import MiraError
from fastapi import HTTPException
from app.services.reports.document import KvBlock, NoteBlock, PrintDocument, PrintPart, TextBlock


def receipt_params(db, user, params):
    receipt = _receipt(db, user, params.get('id', ''))
    return {'id': receipt.id}


def _receipt(db, user, receipt_id):
    from app.services.mira.status import load_status
    try:
        status = load_status(db, user)
        if not status.enabled or status.consent['mira'] is None:
            raise HTTPException(404)
        return open_receipt(db, user, receipt_id)
    except MiraError:
        raise HTTPException(404) from None


def build_receipt_document(db, user, params, progress):
    receipt = _receipt(db, user, params['id'])
    progress('receipt', 0, 1)
    document = PrintDocument(kind='mira_receipt', title=receipt.title, subtitle='',
        file_name='mira-receipt.pdf', rule_version=receipt.rule_version,
        parts=[PrintPart(heading=receipt.title, blocks=[
            TextBlock(text=receipt.formula),
            KvBlock(items=[(row.label, row.value or '') for row in receipt.inputs + receipt.figures + receipt.data_dates]),
            *[NoteBlock(text=text) for text in receipt.left_out],
        ])])
    progress('receipt', 1, 1)
    return document


def report_member_ids(params):
    return []
