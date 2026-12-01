"""MCP tools transport over newline-delimited JSON-RPC on standard streams."""

import json
import sys

from backend.app.version import VERSION


_CURRENT_VERSION = '2026-07-28'
_LEGACY_VERSIONS = ('2025-11-25', '2025-06-18')
_VERSION_KEY = 'io.modelcontextprotocol/protocolVersion'
_CLIENT_CAPABILITIES_KEY = 'io.modelcontextprotocol/clientCapabilities'
_SERVER_INFO_KEY = 'io.modelcontextprotocol/serverInfo'
_SERVER_INFO = {'name': 'ProjectHub', 'version': VERSION}
_CAPABILITIES = {'tools': {}}
_MAX_MESSAGE_SIZE = 4 * 1024 * 1024


class _ProtocolError(Exception):
    def __init__(self, code, message, data=None):
        error = {'code': code, 'message': message}
        if data is not None:
            error['data'] = data
        self.error = error


def _failure(request_id, code, message):
    return {'jsonrpc': '2.0', 'id': request_id, 'error': {'code': code, 'message': message}}


class _Session:
    def __init__(self, tools, call_tool):
        self.tools = tools
        self.tool_names = {tool['name'] for tool in tools}
        self.call_tool = call_tool
        self.legacy_version = None
        self.legacy_ready = False

    def receive(self, message):
        if (not isinstance(message, dict) or message.get('jsonrpc') != '2.0'
                or not isinstance(message.get('method'), str)):
            return _failure(None, -32600, 'Invalid request.')
        method = message['method']
        params = message.get('params', {})
        if 'id' not in message:
            # Only initialization changes state on notifications. Tools require a request ID.
            if method == 'notifications/initialized' and isinstance(params, dict) and self.legacy_version:
                self.legacy_ready = True
            return None

        request_id = message['id']
        if type(request_id) not in (int, str):
            return _failure(None, -32600, 'Invalid request ID.')
        try:
            if not isinstance(params, dict) or not isinstance(params.get('_meta', {}), dict):
                raise _ProtocolError(-32602, 'Invalid request parameters.')
            result = self.dispatch(method, params)
            return {'jsonrpc': '2.0', 'id': request_id, 'result': result}
        except _ProtocolError as exc:
            return {'jsonrpc': '2.0', 'id': request_id, 'error': exc.error}
        except Exception:
            return _failure(request_id, -32603, 'ProjectHub could not complete the request.')

    def dispatch(self, method, params):
        metadata = params.get('_meta', {})
        if method == 'server/discover' or _VERSION_KEY in metadata:
            version = metadata.get(_VERSION_KEY)
            if not isinstance(version, str) or not isinstance(metadata.get(_CLIENT_CAPABILITIES_KEY), dict):
                raise _ProtocolError(-32602, 'Protocol version and client capabilities are required.')
            if version != _CURRENT_VERSION:
                raise _ProtocolError(-32022, 'Unsupported protocol version.',
                                     {'supported': [_CURRENT_VERSION, *_LEGACY_VERSIONS],
                                      'requested': version})
            result = self.run_method(method, params)
            return {**result, 'resultType': 'complete', '_meta': {_SERVER_INFO_KEY: _SERVER_INFO}}

        if method == 'initialize':
            return self.initialize(params)
        if method != 'ping' and not self.legacy_ready:
            raise _ProtocolError(-32000, 'The MCP session has not been initialized.')
        return self.run_method(method, params)

    def initialize(self, params):
        version = params.get('protocolVersion')
        client = params.get('clientInfo')
        if self.legacy_version:
            raise _ProtocolError(-32600, 'The MCP session has already been initialized.')
        if (not isinstance(version, str) or not isinstance(params.get('capabilities'), dict)
                or not isinstance(client, dict)
                or not all(isinstance(client.get(key), str) for key in ('name', 'version'))):
            raise _ProtocolError(-32602, 'Protocol version, capabilities, and client information are required.')
        self.legacy_version = version if version in _LEGACY_VERSIONS else _LEGACY_VERSIONS[0]
        return {
            'protocolVersion': self.legacy_version,
            'capabilities': _CAPABILITIES,
            'serverInfo': _SERVER_INFO,
        }

    def run_method(self, method, params):
        if method == 'server/discover':
            return {'supportedVersions': [_CURRENT_VERSION, *_LEGACY_VERSIONS], 'capabilities': _CAPABILITIES}
        if method == 'ping':
            return {}
        if method == 'tools/list':
            if 'cursor' in params:
                raise _ProtocolError(-32602, 'The tools list has no continuation cursor.')
            return {'tools': self.tools}
        if method == 'tools/call':
            name, arguments = params.get('name'), params.get('arguments', {})
            if not isinstance(name, str) or not isinstance(arguments, dict):
                raise _ProtocolError(-32602, 'A tool name and an arguments object are required.')
            if name not in self.tool_names:
                raise _ProtocolError(-32602, 'Unknown ProjectHub tool.')
            return self.call_tool(name, arguments)
        raise _ProtocolError(-32601, 'Method not found.')


def _reject_json_constant(value):
    raise ValueError(f'Invalid JSON constant: {value}')


def serve(list_tools, call_tool, *, input_stream=None, output_stream=None):
    """Run a local MCP tool session until EOF, writing only protocol replies."""
    incoming = sys.stdin.buffer if input_stream is None else input_stream
    outgoing = sys.stdout if output_stream is None else output_stream
    session = _Session(list_tools(), call_tool)
    while line := incoming.readline(_MAX_MESSAGE_SIZE + 1):
        if len(line) > _MAX_MESSAGE_SIZE:
            while line and line[-1:] not in (b'\n', '\n'):
                line = incoming.readline(_MAX_MESSAGE_SIZE + 1)
            response = _failure(None, -32600, 'Request exceeds the MCP message limit.')
        else:
            try:
                message = json.loads(line.decode('utf-8') if isinstance(line, bytes) else line,
                                     parse_constant=_reject_json_constant)
            except (ValueError, RecursionError):
                response = _failure(None, -32700, 'Invalid JSON.')
            else:
                response = session.receive(message)
        if response is not None:
            try:
                reply = json.dumps(response, allow_nan=False, separators=(',', ':'))
            except (ValueError, TypeError, RecursionError):
                reply = json.dumps(_failure(response['id'], -32603, 'ProjectHub could not encode the response.'))
            try:
                print(reply, file=outgoing, flush=True)
            except BrokenPipeError:
                break
    return 0
