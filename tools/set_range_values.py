from __future__ import annotations

import json
from typing import Any, Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from tools.mcp_client import client_from_runtime


class SetRangeValues(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        result = client_from_runtime(self.runtime).call_tool("set_range_values", {
            "siteId": tool_parameters["siteId"],
            "filePath": tool_parameters["filePath"],
            "worksheetName": tool_parameters["worksheetName"],
            "startCellAddress": tool_parameters["startCellAddress"],
            "values": json.loads(str(tool_parameters["values_json"])),
        })
        yield self.create_json_message(result if isinstance(result, (dict, list)) else {"result": result})
