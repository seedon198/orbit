"""Keep the test suite independent of Planet credentials and network access."""

import pytest
import responses


@pytest.fixture(autouse=True)
def planet_http(monkeypatch):
    monkeypatch.setenv("PLANET_API_KEY", "test-key")
    with responses.RequestsMock() as http:
        yield http
