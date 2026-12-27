from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from utils.musetalk_client import MuseTalkError, validate_token


class MuseTalkProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        token = (credentials.get("musetalk_token") or "").strip()
        if not token:
            raise ToolProviderCredentialValidationError("MuseTalk token is required.")
        try:
            validate_token(token)
        except MuseTalkError as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from None
