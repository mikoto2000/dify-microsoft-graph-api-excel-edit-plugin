# Dify Microsoft OAuth Plugin for Excel MCP

This Dify tool plugin obtains a per-user Microsoft Entra OAuth access token for the Excel MCP API scope and forwards it to the Excel MCP server as `Authorization: Bearer ...`.

The Excel MCP server then uses On-Behalf-Of Flow to exchange that token for Microsoft Graph delegated tokens.

## Azure setup

Create two app registrations:

1. Excel MCP API
   - Expose an API: `api://<ExcelMcpClientId>/access_as_user`
   - Add Microsoft Graph delegated permissions used by the Excel MCP server, such as `Sites.ReadWrite.All` and `Files.ReadWrite.All`
   - Create a client secret and configure it in the Excel MCP server

2. Dify Excel Plugin OAuth client
   - Add delegated API permission to `api://<ExcelMcpClientId>/access_as_user`
   - Add the redirect URI shown by Dify when configuring this plugin OAuth client
   - Create a client secret for Dify plugin OAuth client setup

## Dify OAuth settings

Configure the plugin OAuth client settings:

- `tenant_id`: Microsoft Entra tenant ID
- `client_id`: Dify Excel Plugin OAuth client ID
- `client_secret`: Dify Excel Plugin OAuth client secret value
- `excel_mcp_scope`: `api://<ExcelMcpClientId>/access_as_user`
- `excel_mcp_url`: Excel MCP Streamable HTTP endpoint, for example `https://excel-mcp.example.com/mcp`
- `request_timeout_seconds`: optional timeout, default `60`

Each Dify user must authorize the plugin once. Dify stores that user's OAuth tokens and the Excel MCP endpoint information in that user's plugin credentials. Tool calls then forward the user's access token to Excel MCP as `Authorization: Bearer ...`.

## Tools

- `call_mcp_tool`: generic MCP tool wrapper
- `create_empty_excel_file`
- `list_worksheets`
- `set_range_values`
- `get_cell_value`
