"""Class keys shared by net-worth readers; MF classification is added by H-X1."""
from app.models.assets import Asset


def class_of(asset: Asset) -> str:
    return asset.asset_class
