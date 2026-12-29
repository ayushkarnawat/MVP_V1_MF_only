"""Input length guard. Turn reservation awaits the shared persisted-lock contract."""
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Lang


def check_length(text: str, language: Lang) -> None:
    if len(text) > 500:
        raise MiraError('too_long', language)
