import pytest

from tests.api.test_explore_score import authenticated, fund
from tests.services.explore.test_score_card import SID, setting


@pytest.mark.parametrize("visible", [False, True])
def test_v1_score_routes_absent(authenticated, fund, visible):
    setting(fund, "explore.score_visible", visible)
    for path in (f"/analytics/funds/{SID}/score", f"/fund-page/{SID}/score"):
        response = authenticated.get(path)
        assert response.status_code == 404, (path, response.text)
