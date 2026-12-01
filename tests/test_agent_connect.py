"""One-time MCP registration and skill installation."""
import json
import subprocess

import pytest

from backend.app import cli


@pytest.mark.parametrize('agent', ['codex', 'claude'])
def test_connect_registers_selected_agent(monkeypatch, tmp_path, agent):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.delenv('CLAUDE_CONFIG_DIR', raising=False)
    monkeypatch.setattr(cli, 'which', lambda name: '/tools/' + name)
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout='[]')

    monkeypatch.setattr(cli.subprocess, 'run', run)
    executable = str(tmp_path / 'bin with spaces' / 'projecthub')
    assert cli.main(['connect', '--agent', agent], executable=executable) == 0
    scope = ['--scope', 'user', '--transport', 'stdio'] if agent == 'claude' else []
    assert calls[-1] == ['/tools/' + agent, 'mcp', 'add', *scope, 'projecthub', '--', executable, 'mcp']
    skill_home = '.agents' if agent == 'codex' else '.claude'
    assert (tmp_path / skill_home / 'skills/projecthub-notes/SKILL.md').is_file()


@pytest.mark.parametrize('transport,restrictions,expected', [
    ('stdio', {}, 0),
    ('http', {}, 1),
    ('stdio', {'enabled_tools': ['list_projects']}, 1),
    ('stdio', {'enabled_tools': []}, 1),
    ('stdio', {'disabled_tools': ['add_todo']}, 1),
])
def test_connect_leaves_existing_codex_registration_alone(
    monkeypatch, tmp_path, capsys, transport, restrictions, expected,
):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setattr(cli, 'which', lambda _: '/tools/codex')
    executable = str(tmp_path / 'projecthub')
    entries = [{'name': 'projecthub', 'enabled': True,
                'transport': {'type': transport, 'command': executable, 'args': ['mcp']}}]

    def run(command, **kwargs):
        if command == ['/tools/codex', 'mcp', 'list', '--json']:
            return subprocess.CompletedProcess(command, 0, stdout=json.dumps(entries))
        assert transport == 'stdio'
        assert command == ['/tools/codex', 'mcp', 'get', 'projecthub', '--json']
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(restrictions))

    monkeypatch.setattr(cli.subprocess, 'run', run)
    assert cli.main(['connect', '--agent', 'codex'], executable=executable) == expected
    if restrictions:
        assert 'tool restrictions were preserved' in capsys.readouterr().err


@pytest.mark.parametrize('same_command,expected', [(True, 0), (False, 1)])
def test_connect_recognizes_existing_claude_registration(monkeypatch, tmp_path, same_command, expected):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.delenv('CLAUDE_CONFIG_DIR', raising=False)
    monkeypatch.setattr(cli, 'which', lambda _: '/tools/claude')
    executable = str(tmp_path / 'bin with spaces' / 'projecthub')
    calls = []

    def run(command, **kwargs):
        calls.append(command[2])
        if len(calls) == 1:
            return subprocess.CompletedProcess(command, 0, stdout='')
        if command[2] == 'add':
            return subprocess.CompletedProcess(
                command, 1, stderr='MCP server projecthub already exists in user config\n')
        assert command == ['/tools/claude', 'mcp', 'get', 'projecthub']
        registered = executable if same_command else '/example/custom-server'
        stdout = ('projecthub:\n  Scope: User config (available in all your projects)\n'
                  f'  Type: stdio\n  Command: {registered}\n  Args: mcp\n')
        return subprocess.CompletedProcess(command, 0, stdout=stdout)

    monkeypatch.setattr(cli.subprocess, 'run', run)
    assert cli.main(['connect', '--agent', 'claude'], executable=executable) == 0
    assert cli.main(['connect', '--agent', 'claude'], executable=executable) == expected
    assert calls == ['add', 'add', 'get']
