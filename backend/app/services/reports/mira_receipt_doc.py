from app.services.mira.receipts import open_receipt
from app.services.reports.document import KvBlock, NoteBlock, PrintDocument, PrintPart, TextBlock


def receipt_params(db, user, params):
    receipt = open_receipt(db, user, params.get('id', ''))
    return {'id': receipt.id}


def build_receipt_document(db, user, params, progress):
    receipt = open_receipt(db, user, params['id'])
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
