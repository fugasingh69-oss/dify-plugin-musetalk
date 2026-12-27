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


class ReadQuestsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        token = (self.runtime.credentials.get("musetalk_token") or "").strip()
        try:
            data = request_json(token, "GET", "/api/quests")
        except MuseTalkError as exc:
            yield self.create_text_message(str(exc))
            return
        yield self.create_json_message(summarise_posts(data, _limit(tool_parameters)))
