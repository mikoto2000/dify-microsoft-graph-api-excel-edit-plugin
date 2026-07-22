from __future__ import annotations

import json
from typing import Any, Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from tools.mcp_client import client_from_runtime


class UpdateRow(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        result = client_from_runtime(self.runtime).call_tool("update_row", {
            "siteId": tool_parameters["siteId"],
            "filePath": tool_parameters["filePath"],
            "worksheetName": tool_parameters["worksheetName"],
            "rowNumber": int(tool_parameters["rowNumber"]),
            "row": json.loads(str(tool_parameters["row_json"])),
        })
        yield self.create_json_message(result if isinstance(result, (dict, list)) else {"result": result})
