from datetime import date

from sqlalchemy import BigInteger, Date, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PageSpeed(Base):
    __tablename__ = "page_speed"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    part: Mapped[str] = mapped_column(Text, primary_key=True)
    count: Mapped[int] = mapped_column(Integer, nullable=False)
    slow_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_ms: Mapped[int] = mapped_column(BigInteger, nullable=False)
    max_ms: Mapped[int] = mapped_column(Integer, nullable=False)
