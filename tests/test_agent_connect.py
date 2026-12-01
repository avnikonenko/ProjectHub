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


@pytest.mark.parametrize('transport,expected', [('stdio', 0), ('http', 1)])
def test_connect_leaves_existing_codex_registration_alone(monkeypatch, tmp_path, transport, expected):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setattr(cli, 'which', lambda _: '/tools/codex')
    executable = str(tmp_path / 'projecthub')
    entries = [{'name': 'projecthub', 'enabled': True,
                'transport': {'type': transport, 'command': executable, 'args': ['mcp']}}]

    def run(command, **kwargs):
        assert command == ['/tools/codex', 'mcp', 'list', '--json']
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(entries))

    monkeypatch.setattr(cli.subprocess, 'run', run)
    assert cli.main(['connect', '--agent', 'codex'], executable=executable) == expected
