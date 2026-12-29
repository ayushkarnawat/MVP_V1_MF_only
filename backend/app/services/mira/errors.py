from app.services.mira.schemas import Lang
from app.services.mira.templates.common import TEXTS

STATUS = dict(not_enabled=404, consent_needed=403, not_found=404, limit_reached=429,
              busy=409, too_long=422, bad_file=422, changed=409, expired=410, failed=422)


class MiraError(Exception):
    """`code` is the contract with the page. `text` picks another approved sentence for the same code."""

    def __init__(self, code: str, language: Lang = 'en', *, text: str | None = None):
        self.code = code
        self.text = text or code
        self.message = TEXTS[f'error.{self.text}'][language][0]
        self.status_code = STATUS[code]
        super().__init__(code)
