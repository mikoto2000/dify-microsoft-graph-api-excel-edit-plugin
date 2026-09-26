from __future__ import annotations

from typing import Any, Generator

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from tools.mcp_client import client_from_runtime


class SetRangeFormat(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        arguments = {
            "siteId": tool_parameters["siteId"],
            "filePath": tool_parameters["filePath"],
            "worksheetName": tool_parameters["worksheetName"],
            "rangeAddress": tool_parameters["rangeAddress"],
        }
        # Empty optional fields are treated as omitted; explicit False must survive.
        for name in (
            "bold", "italic", "fontName", "fontSize", "fontColor",
            "horizontalAlignment", "verticalAlignment", "wrapText", "numberFormat",
        ):
            value = tool_parameters.get(name)
            if value is not None and value != "":
                arguments[name] = value
        result = client_from_runtime(self.runtime).call_tool("set_range_format", arguments)
        yield self.create_json_message(result if isinstance(result, (dict, list)) else {"result": result})
