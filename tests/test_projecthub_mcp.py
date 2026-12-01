import io
import json
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit

import pytest

from scripts import notes_cli, projecthub_mcp
from scripts.mcp_protocol import serve


def message(method, ident=None, params=None):
    value = {'jsonrpc': '2.0', 'method': method}
    if ident is not None:
        value['id'] = ident
    if params is not None:
        value['params'] = params
    return value


def lines(messages):
    return ''.join(json.dumps(value) + '\n' for value in messages)


def legacy_initialize():
    return [
        message('initialize', 1, {
            'protocolVersion': '2025-11-25', 'capabilities': {},
            'clientInfo': {'name': 'ProjectHub tests', 'version': '1'},
        }),
        message('notifications/initialized'),
    ]


def tool_call(ident, name, arguments):
    return message('tools/call', ident, {'name': name, 'arguments': arguments})


def payload(result):
    assert not result.get('isError')
    return json.loads(result['content'][0]['text'])


@pytest.mark.parametrize('protocol_version', ['2025-11-25', '2026-07-28'])
def test_projecthub_mcp_command_discovers_project_tools(protocol_version):
    if protocol_version == '2026-07-28':
        meta = {
            'io.modelcontextprotocol/protocolVersion': protocol_version,
            'io.modelcontextprotocol/clientCapabilities': {},
        }
        inputs = [message('server/discover', 1, {'_meta': meta}),
                  message('tools/list', 2, {'_meta': meta})]
    else:
        inputs = [*legacy_initialize(), message('tools/list', 2)]
    result = subprocess.run(
        [sys.executable, '-m', 'backend.app.cli', 'mcp'],
        input=lines(inputs),
        capture_output=True, text=True, timeout=10, check=True,
    )
    initialized, discovered = [json.loads(line) for line in result.stdout.splitlines()]
    assert initialized['id'] == 1
    if protocol_version == '2026-07-28':
        assert protocol_version in initialized['result']['supportedVersions']
        assert discovered['result']['resultType'] == 'complete'
    else:
        assert initialized['result']['protocolVersion'] == protocol_version
    assert 'tools' in initialized['result']['capabilities']
    assert discovered['id'] == 2
    tools = {entry['name']: entry for entry in discovered['result']['tools']}
    assert {name for name, tool in tools.items() if tool['annotations']['readOnlyHint']} == {
        'list_projects', 'project_context', 'read_project', 'search_project', 'list_sessions',
    }
    assert {name for name, tool in tools.items() if not tool['annotations']['readOnlyHint']} == {
        'add_note', 'add_todo', 'complete_todo', 'link_session', 'unlink_session', 'move_session',
    }
    assert all(not tool['inputSchema']['additionalProperties'] for tool in tools.values())


def test_mcp_reads_requested_page_and_saves_literal_markdown(monkeypatch):
    markdown = '--file stays text\n\n## Café\n\nKeep `code` and $(literal).'
    path_prefix = '/projects/4'
    page = {'items': [{'id': 'doc-1'}], 'next_offset': 9}
    calls = []

    def request(method, path, body=None):
        parsed = urlsplit(path)
        calls.append((method, parsed.path))
        if path == '/projects?compact=true':
            return [{'id': 4, 'name': 'Test project'}]
        if parsed.path == f'{path_prefix}/agent/read':
            assert method == 'GET'
            assert parse_qs(parsed.query) == {
                'kind': ['notes'], 'offset': ['7'], 'limit': ['2'],
                'text_offset': ['11'], 'record_id': ['doc-1'],
            }
            return page
        assert method == 'POST' and path == f'{path_prefix}/notes'
        assert body == {
            'title': 'MCP note', 'content': markdown, 'kind': 'ai_note',
            'reference': 'AI terminal session (ID not supplied)',
        }
        return {'id': 12, 'project_id': 4, 'kind': 'ai_note'}

    monkeypatch.setenv('CODEX_THREAD_ID', 'unrelated-shell-thread')
    monkeypatch.setattr(notes_cli, 'request', request)
    incoming = io.StringIO(lines([
        *legacy_initialize(),
        tool_call(2, 'read_project', {
            'project_id': 4, 'kind': 'notes', 'offset': 7, 'limit': 2, 'text_offset': 11, 'id': 'doc-1',
        }),
        tool_call(3, 'add_note', {'project_id': 4, 'title': 'MCP note', 'content': markdown}),
    ]))
    outgoing = io.StringIO()
    assert serve(projecthub_mcp.list_tools, projecthub_mcp.call_tool,
                 input_stream=incoming, output_stream=outgoing) == 0
    responses = {row['id']: row for row in map(json.loads, outgoing.getvalue().splitlines())}
    assert payload(responses[2]['result']) == page
    assert payload(responses[3]['result'])['note_id'] == 12
    assert [call for call in calls if call[0] != 'GET'] == [('POST', f'{path_prefix}/notes')]


@pytest.mark.parametrize(('tool', 'arguments'), [
    ('read_project', {'project_id': True, 'kind': 'notes'}),
    ('read_project', {'project_id': 4, 'kind': 'notes', 'limit': 21}),
    ('read_project', {'project_id': 4, 'kind': 'notes', 'offset': -1}),
    ('add_note', {'project_id': 4, 'title': 'A', 'file': '/tmp/note.md'}),
    ('add_note', {'project_id': 4, 'title': 'A', 'content': 'B', 'file': '/tmp/note.md'}),
    ('add_todo', {'project_id': 4, 'title': 'A', 'notes_file': '/tmp/note.md'}),
    ('unlink_session', {'project_id': 4, 'session_id': 5, 'thread_id': 'thread-7'}),
    ('move_session', {'project_id': 4, 'target_project_id': 5}),
    ('link_session', {'project_id': 4}),
])
def test_invalid_tool_arguments_never_access_project(monkeypatch, tool, arguments):
    def unexpected_request(*args, **kwargs):
        pytest.fail('Invalid input must not reach the ProjectHub API')

    monkeypatch.setattr(notes_cli, 'request', unexpected_request)
    result = projecthub_mcp.call_tool(tool, arguments)
    assert result['isError']


def test_mcp_completes_only_matching_project_todo(monkeypatch):
    task = {'id': 12, 'project_id': 5, 'status': 'backlog', 'created_at': '2025-07-23T12:00:00+00:00'}
    changes = []

    def request(method, path, body=None):
        parsed = urlsplit(path)
        if path == '/projects?compact=true':
            return [{'id': 4, 'name': 'Other project'}, {'id': 5, 'name': 'Owning project'}]
        if method == 'GET':
            return {'/projects/4/tasks': [], '/projects/5/tasks': [task]}[path]
        assert method == 'PATCH' and parsed.path == '/projects/5/tasks/12'
        assert parse_qs(parsed.query) == {'created_at': [task['created_at']]}
        changes.append(body)
        return {**task, 'status': 'completed'}

    monkeypatch.setattr(notes_cli, 'request', request)
    result = projecthub_mcp.call_tool('complete_todo', {'project_id': 4, 'todo_id': 12})
    assert result['isError']
    assert not changes
    result = projecthub_mcp.call_tool('complete_todo', {'project_id': 5, 'todo_id': 12})
    assert payload(result)['project_id'] == 5
    assert changes == [{'status': 'completed'}]
