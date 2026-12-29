from app.services.mira.schemas import Lang
from app.services.mira.templates.common import TEXTS

STATUS = dict(not_enabled=404, consent_needed=403, not_found=404, limit_reached=429,
              busy=409, too_long=422, bad_file=422, changed=409, expired=410)


class MiraError(Exception):
    def __init__(self, code: str, language: Lang = 'en'):
        self.code = code
        self.message = TEXTS[f'error.{code}'][language][0]
        self.status_code = STATUS[code]
        super().__init__(code)
