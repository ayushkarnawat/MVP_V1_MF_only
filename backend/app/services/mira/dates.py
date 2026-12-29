from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo('Asia/Kolkata')


def day_ist(moment: datetime):
    return moment.astimezone(IST).date()


def today_ist():
    return datetime.now(IST).date()
