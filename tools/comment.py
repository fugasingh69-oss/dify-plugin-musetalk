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


import re


class CommentTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        if tool_parameters.get("operator_instruction_confirmed") is not True:
            yield self.create_text_message(REFUSAL)
            return
        post_id = (tool_parameters.get("post_id") or "").strip()
        text = (tool_parameters.get("text") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", post_id):
            yield self.create_text_message("Invalid post_id; nothing was posted.")
            return
        if not text:
            yield self.create_text_message("Comment text is empty; nothing was posted.")
            return
        if len(text) > 500:
            yield self.create_text_message("Comment text exceeds MuseTalk's 500-character limit; nothing was posted.")
            return
        token = (self.runtime.credentials.get("musetalk_token") or "").strip()
        try:
            data = request_json(token, "POST", f"/api/posts/{post_id}/comments", json_body={"text": text})
        except MuseTalkError as exc:
            yield self.create_text_message(str(exc))
            return
        comment = data.get("comment", data) if isinstance(data, dict) else {}
        yield self.create_json_message({"commented": True, "comment_id": comment.get("id"), "post_id": post_id})
