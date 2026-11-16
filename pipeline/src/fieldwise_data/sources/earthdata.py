import os
import sys

import requests

TOKEN_VARIABLE = "EARTHDATA_TOKEN"
CMR_GRANULES_URL = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
CMR_COLLECTIONS_URL = "https://cmr.earthdata.nasa.gov/search/collections.json"
CMR_PAGE_SIZE = 2000
CMR_TIMEOUT_S = 60.0


class MissingEarthdataTokenError(RuntimeError):
    """Não achei o token do Earthdata nem no ambiente nem no registro do Windows."""


class EarthdataAuth:
    """Acha o token do Earthdata e monta sessões com Bearer. O token nunca sai daqui."""

    def __init__(self, token: str | None = None) -> None:
        self._token = token

    def token(self) -> str:
        if self._token is None:
            self._token = _read_token()
        return self._token

    def session(self) -> requests.Session:
        session = requests.Session()
        # O requests tira este cabeçalho sozinho quando o servidor manda pra outro host.
        session.headers["Authorization"] = f"Bearer {self.token()}"
        return session


def _read_token() -> str:
    token = os.environ.get(TOKEN_VARIABLE)
    if not token and sys.platform == "win32":
        token = _read_windows_user_variable(TOKEN_VARIABLE)
    if not token:
        raise MissingEarthdataTokenError(
            f"Defina a variável de ambiente {TOKEN_VARIABLE} com o token do Earthdata."
        )
    return token


def _read_windows_user_variable(name: str) -> str | None:
    # Variável de usuário criada depois do terminal abrir não aparece no os.environ.
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
    except FileNotFoundError:
        return None
    return str(value)


def search_granules(session: requests.Session, params: dict[str, str]) -> list[dict[str, object]]:
    """Lista os grânulos do CMR (UMM-G), paginando com search-after."""
    items: list[dict[str, object]] = []
    headers: dict[str, str] = {}
    while True:
        response = session.get(
            CMR_GRANULES_URL,
            params={**params, "page_size": str(CMR_PAGE_SIZE)},
            headers=headers,
            timeout=CMR_TIMEOUT_S,
        )
        response.raise_for_status()
        page = response.json()["items"]
        items.extend(page)
        search_after = response.headers.get("CMR-Search-After")
        if len(page) < CMR_PAGE_SIZE or not search_after:
            return items
        headers = {"CMR-Search-After": search_after}
