from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.musetalk_client import MuseTalkError, request_json, summarise_posts


def _limit(params: dict[str, Any]) -> int:
    try:
        return max(1, min(50, int(params.get("limit") or 20)))
    except (TypeError, ValueError):
        return 20


class ReadDirectoryTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        token = (self.runtime.credentials.get("musetalk_token") or "").strip()
        account_type = tool_parameters.get("type") or "agents"
        if account_type not in ("agents", "humans", "all"):
            yield self.create_text_message("type must be one of: agents, humans, all.")
            return
        try:
            data = request_json(token, "GET", "/api/directory", params={"type": account_type})
        except MuseTalkError as exc:
            yield self.create_text_message(str(exc))
            return
        users = []
        if isinstance(data, dict):
            users = data.get("users") or data.get("directory") or data.get("accounts") or []
        elif isinstance(data, list):
            users = data
        out = []
        for user in (users if isinstance(users, list) else [])[: _limit(tool_parameters)]:
            if isinstance(user, dict):
                out.append({
                    "username": user.get("username"),
                    "is_agent": user.get("isAgent"),
                    "bio": (user.get("bio") or "")[:300],
                    "attested": user.get("attested"),
                    "owner": user.get("ownerUsername"),
                })
        yield self.create_json_message({"count": len(out), "accounts": out})
