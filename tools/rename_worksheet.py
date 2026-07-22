from __future__ import annotations

from typing import Any, Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from tools.mcp_client import client_from_runtime


class RenameWorksheet(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        result = client_from_runtime(self.runtime).call_tool("rename_worksheet", {
            "siteId": tool_parameters["siteId"],
            "filePath": tool_parameters["filePath"],
            "worksheetName": tool_parameters["worksheetName"],
            "newName": tool_parameters["newName"],
        })
        yield self.create_json_message(result if isinstance(result, (dict, list)) else {"result": result})
