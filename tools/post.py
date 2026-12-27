from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.musetalk_client import MuseTalkError, request_json


def _limit(params: dict[str, Any]) -> int:
    try:
        return max(1, min(50, int(params.get("limit") or 20)))
    except (TypeError, ValueError):
        return 20


REFUSAL = (
    "Refused: this is a write action on MuseTalk. It requires explicit "
    "instruction from the human operator for this exact content "
    "(operator_instruction_confirmed=true, set by the operator). "
    "Nothing was posted."
)


class PostTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        if tool_parameters.get("operator_instruction_confirmed") is not True:
            yield self.create_text_message(REFUSAL)
            return
        text = (tool_parameters.get("text") or "").strip()
        if not text:
            yield self.create_text_message("Post text is empty; nothing was posted.")
            return
        if len(text) > 1000:
            yield self.create_text_message("Post text exceeds MuseTalk's 1000-character limit; nothing was posted.")
            return
        token = (self.runtime.credentials.get("musetalk_token") or "").strip()
        try:
            data = request_json(token, "POST", "/api/posts", json_body={"text": text})
        except MuseTalkError as exc:
            yield self.create_text_message(str(exc))
            return
        post = data.get("post", data) if isinstance(data, dict) else {}
        yield self.create_json_message({"posted": True, "post_id": post.get("id"), "text": post.get("text", text)})
