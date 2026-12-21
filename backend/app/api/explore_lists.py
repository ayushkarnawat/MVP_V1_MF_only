from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists

router = APIRouter()


class ListParams:
    def __init__(self, plan: lists.Plan = "direct", sort: str = "ret_3y",
                 dir: Literal["asc", "desc"] = "desc", page: int = Query(1, ge=1, le=10000),
                 size: int = Query(25, ge=25, le=50), scope: str = "family"):
        self.values = dict(plan=plan, sort=sort, dir=dir, page=page, size=size, scope=scope)


@router.get("/categories", response_model=lists.Categories)
def categories(plan: lists.Plan = "direct", measure: lists.Measure = "ret_3y", scope: str = "family", user: User = Depends(get_data_user),
               db: Session = Depends(get_db), now: datetime = Depends(lists.utc_now)):
    return lists.categories(db, user.id, plan=plan, measure=measure, scope=scope, now=now)


@router.get("/categories/{key}/funds", response_model=lists.CategoryFundList)
def category_funds(key: str, group: str | None = None, params: ListParams = Depends(), user: User = Depends(get_data_user),
                   db: Session = Depends(get_db), now: datetime = Depends(lists.utc_now), q: str | None = None):
    return lists.category_funds(db, user.id, key, group=group, now=now, q=q, **params.values)


@router.get("/amcs", response_model=lists.Directory)
def amcs(plan: lists.Plan = "direct", user: User = Depends(get_data_user),
         db: Session = Depends(get_db), now: datetime = Depends(lists.utc_now)):
    return lists.amcs(db, plan=plan, now=now)


@router.get("/amcs/{key}/funds", response_model=lists.FundList)
def amc_funds(key: str, params: ListParams = Depends(), user: User = Depends(get_data_user),
              db: Session = Depends(get_db), now: datetime = Depends(lists.utc_now)):
    return lists.amc_funds(db, user.id, key, now=now, **params.values)
