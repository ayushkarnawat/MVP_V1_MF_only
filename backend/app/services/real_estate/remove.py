from app.services.mira.jobs.undo import remove_asset


def remove_property(db, *, user_id, property_id) -> None:
    remove_asset(db, user_id=user_id, asset_id=property_id, asset_class='real_estate')
