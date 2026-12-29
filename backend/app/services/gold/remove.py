from app.services.mira.jobs.undo import remove_asset


def remove_holding(db, *, user_id, holding_id) -> None:
    remove_asset(db, user_id=user_id, asset_id=holding_id, asset_class='gold')
