from __future__ import annotations

from typing import Any, Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from tools.mcp_client import client_from_runtime


class UploadFileBase64(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        result = client_from_runtime(self.runtime).call_tool("upload_file_base64", {
            "siteId": tool_parameters["siteId"],
            "filePath": tool_parameters["filePath"],
            "base64Content": tool_parameters["base64Content"],
        })
        yield self.create_json_message(result if isinstance(result, (dict, list)) else {"result": result})
