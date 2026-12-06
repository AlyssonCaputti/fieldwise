"""Respostas HTTP de mentira para os testes das fontes (sem internet)."""

from collections.abc import Callable
from typing import Any

import requests


class FakeResponse:
    def __init__(
        self,
        content: bytes,
        url: str = "https://example.org",
        status_code: int = 200,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.content = content
        self.url = url
        self.status_code = status_code
        self.headers = headers or {}

    @property
    def text(self) -> str:
        return self.content.decode("utf-8")

    def json(self) -> Any:
        import json

        return json.loads(self.content)

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


Router = Callable[[str, dict[str, Any]], FakeResponse]


class FakeSession:
    """Encaminha cada GET para uma função que eu escolho e anota as chamadas."""

    def __init__(self, router: Router) -> None:
        self.router = router
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.headers: dict[str, str] = {}

    def get(self, url: str, params: Any = None, **_: Any) -> FakeResponse:
        params = dict(params or {})
        self.calls.append((url, params))
        return self.router(url, params)
