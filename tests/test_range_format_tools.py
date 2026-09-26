"""Run with: python -m unittest discover -s tests -v"""
import importlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import yaml
from dify_plugin.entities.tool import ToolConfiguration


ROOT = Path(__file__).resolve().parents[1]
TOOLS = {
    'set_range_format': 'SetRangeFormat',
    'set_range_background': 'SetRangeBackground',
    'get_range_format': 'GetRangeFormat',
    'get_range_background': 'GetRangeBackground',
}
BASE = dict(siteId='site', filePath='report.xlsx', worksheetName='Sheet1', rangeAddress='A1:C10')


class RangeFormatToolsTest(unittest.TestCase):
    def invoke(self, name, options, result):
        module = importlib.import_module(f'tools.{name}')
        runtime = SimpleNamespace(credentials={'access_token': 'test-token'}, provider_credentials={
            'excel_mcp_url': 'https://example.invalid/mcp',
        })
        context = SimpleNamespace(runtime=runtime, create_json_message=lambda value: value)
        response = Mock(ok=True, text='', headers={'content-type': 'application/json'})
        response.json.return_value = {'jsonrpc': '2.0', 'result': {
            'content': [{'type': 'text', 'text': json.dumps(result)}],
        }}
        with patch('tools.mcp_client.requests.post', return_value=response) as post:
            messages = list(getattr(module, TOOLS[name])._invoke(context, BASE | options))
        self.assertEqual(messages, [result if isinstance(result, (dict, list)) else {'result': result}])
        self.assertEqual(post.call_args.kwargs['headers']['Authorization'], 'Bearer test-token')
        payload = post.call_args.kwargs['json']['params']
        self.assertEqual(payload['name'], name)
        return payload['arguments']

    def test_registered_definitions_match_sdk_and_have_no_optional_defaults(self):
        provider = yaml.safe_load((ROOT / 'provider/excel_mcp.yaml').read_text(encoding='utf-8'))
        for name in TOOLS:
            with self.subTest(name=name):
                path = f'tools/{name}.yaml'
                self.assertEqual(provider['tools'].count(path), 1)
                definition = yaml.safe_load((ROOT / path).read_text(encoding='utf-8'))
                ToolConfiguration.model_validate(definition)
                self.assertEqual(definition['identity']['name'], name)
                self.assertEqual(definition['extra']['python']['source'], f'tools/{name}.py')
                self.assertEqual({p['name'] for p in definition['parameters'] if p['required']}, set(BASE))
                for parameter in definition['parameters']:
                    self.assertNotIn('default', parameter)

    def test_all_format_options_and_false_are_forwarded(self):
        options = dict(bold=False, italic=True, fontName='Calibri', fontSize=12.5,
                       fontColor='#FF0000', horizontalAlignment='Center',
                       verticalAlignment='Top', wrapText=False, numberFormat='#,##0.00')
        self.assertEqual(self.invoke('set_range_format', options, {'success': True}), BASE | options)

    def test_empty_and_null_optional_fields_are_omitted(self):
        options = dict(bold=False, italic=None, fontName='', fontSize=None, numberFormat='')
        self.assertEqual(self.invoke('set_range_format', options, {'success': True}), BASE | {'bold': False})

    def test_invalid_zero_size_is_not_silently_dropped(self):
        self.assertEqual(self.invoke('set_range_format', {'fontSize': 0}, {}), BASE | {'fontSize': 0})

    def test_background_color_and_clear(self):
        for options, expected in [({'color': '#FFFF00'}, {'color': '#FFFF00'}),
                                  ({'clear': True, 'color': ''}, {'clear': True}),
                                  ({'clear': True, 'color': None}, {'clear': True}),
                                  ({'clear': False, 'color': '#000000'}, {'clear': False, 'color': '#000000'})]:
            with self.subTest(options=options):
                self.assertEqual(self.invoke('set_range_background', options, {'success': True}), BASE | expected)

    def test_read_format_preserves_mixed_values_and_number_formats(self):
        result = {'bold': False, 'italic': None, 'fontColor': None, 'fontSize': 12.5,
                  'numberFormat': [['General', '0.00'], ['yyyy-mm-dd', '0.00%']]}
        self.assertEqual(self.invoke('get_range_format', {}, result), BASE)
        self.assertEqual(self.invoke('get_range_format', {}, {'numberFormat': None}), BASE)

    def test_read_background_preserves_null_and_empty(self):
        for color in [None, '', '#FFFFFF']:
            with self.subTest(color=color):
                self.assertEqual(self.invoke('get_range_background', {}, {'color': color}), BASE)

    def test_scalar_response_uses_existing_result_wrapper(self):
        self.invoke('set_range_format', {'bold': True}, 'ok')


if __name__ == '__main__':
    unittest.main()
