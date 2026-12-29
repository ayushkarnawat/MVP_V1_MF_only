"""Which file is newest, for two houses whose November 2026 factsheet was missed."""
import asyncio

import httpx

from app.services.analytics.amfi_factsheet_client import _static_link_candidates


def test_quantum_is_dated_by_the_link_text_not_by_digits_in_the_file_id():
    base = "https://www.quantumamc.com/FileCDN/FactSheet/"
    page = (f'<a href="{base}0f2adf58-8315-450b-8ccd-5c71182061a1.pdf">August 2025 - All Funds</a>'
            f'<a href="{base}370b3834-b02c-47ff-bd06-9641ed319ff4.pdf">November 2026 - All Funds</a>')

    async def run():
        transport = httpx.MockTransport(lambda request: httpx.Response(200, text=page))
        async with httpx.AsyncClient(transport=transport) as client:
            return await _static_link_candidates(client, "https://www.quantumamc.com/factsheets/combined/-1/0/0", None)

    links = asyncio.run(run())
    assert links[0].endswith("370b3834-b02c-47ff-bd06-9641ed319ff4.pdf")
