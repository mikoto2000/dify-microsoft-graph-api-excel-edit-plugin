# Dify Microsoft OAuth Plugin for Excel MCP

この Dify ツールプラグインは、Excel MCP API スコープ用のユーザーごとの Microsoft Entra OAuth アクセストークンを取得し、`Authorization: Bearer ...` として Excel MCP サーバーへ転送します。

Excel MCP サーバーは、そのトークンを On-Behalf-Of Flow で Microsoft Graph の委任トークンに交換します。

## Azure のセットアップ

2 つのアプリ登録を作成します。

1. Excel MCP API
   - API を公開します: `api://<ExcelMcpClientId>/access_as_user`
   - Excel MCP サーバーが使用する Microsoft Graph の委任アクセス許可を追加します。例: `Sites.ReadWrite.All`、`Files.ReadWrite.All`
   - クライアントシークレットを作成し、Excel MCP サーバーに設定します

2. Dify Excel Plugin OAuth client
   - `api://<ExcelMcpClientId>/access_as_user` への委任 API アクセス許可を追加します
   - このプラグイン OAuth クライアントを設定するときに Dify が表示するリダイレクト URI を追加します
   - Dify プラグイン OAuth クライアント設定用のクライアントシークレットを作成します

## Dify OAuth 設定

プラグイン OAuth クライアント設定を構成します。

- `tenant_id`: Microsoft Entra tenant ID
- `client_id`: Dify Excel Plugin OAuth client ID
- `client_secret`: Dify Excel Plugin OAuth client secret value
- `excel_mcp_scope`: `api://<ExcelMcpClientId>/access_as_user`
- `excel_mcp_url`: Excel MCP Streamable HTTP エンドポイント。例: `https://excel-mcp.example.com/mcp`
- `request_timeout_seconds`: 任意のタイムアウト。デフォルトは `60`

各 Dify ユーザーは、このプラグインを一度承認する必要があります。Dify は、そのユーザーの OAuth トークンと Excel MCP エンドポイント情報を、ユーザーごとのプラグイン認証情報に保存します。以降のツール呼び出しでは、ユーザーのアクセストークンを `Authorization: Bearer ...` として Excel MCP に転送します。

## ツール

- `call_mcp_tool`: 汎用 MCP ツールラッパー
- `create_empty_excel_file`
- `list_worksheets`
- `set_range_values`
- `get_cell_value`

- `set_range_format`: 範囲のフォント・文字色・配置・表示形式を設定
- `set_range_background`: 範囲の背景色を設定、または塗りつぶしを解除
- `get_range_format`: 範囲のフォント・文字色・配置・セルごとの表示形式を取得
- `get_range_background`: 範囲の背景色を取得

### 書式・背景ツール

4つのツールはいずれも `siteId`、`filePath`、`worksheetName`、`rangeAddress` が必須です。`rangeAddress` は `A1` のような単一セル、または `A1:C10` のような範囲を指定します。対応する4つのツールを実装した MicrosoftGraphApiExcelEditMcp が必要です。

`set_range_format` の任意項目は `bold`、`italic`、`fontName`、`fontSize`、`fontColor`、`horizontalAlignment`、`verticalAlignment`、`wrapText`、`numberFormat` です。少なくとも1項目を指定してください。省略・null・空文字列の項目は送信せず、既存の設定を維持します。`bold`、`italic`、`wrapText` は明示的な `false` で解除できます。`fontSize` は0より大きいポイント数、`fontColor` は `#RRGGBB` 形式です。`numberFormat` は `#,##0.00`、`yyyy-mm-dd` などの文字列を範囲全体に適用します。更新途中に失敗すると、それまでの変更は残る場合があります。

`set_range_background` は `color` に `#FFFF00` などの `#RRGGBB` 形式の色を指定します。解除時は `color` を省略し、`clear` を `true` にしてください。`color` と `clear: true` は同時に指定できません。

取得ツールは MCP の結果を JSON として返します。`get_range_format` の `numberFormat` はセルごとの二次元配列（または取得不能時の `null`）です。`get_range_background` の `color` は `null` や空文字列も保持します。書式の混在・取得不能による `null` を「塗りつぶしなし」と断定せず、詳細が必要なら単一セルを指定してください。
