"""Local ProjectHub entry point; configuration is applied before app startup."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
from shutil import which
import subprocess
import sys

from .config import ConfigError, create_config, load_settings
from .resource_paths import bundled_resources_available, runtime_resource


_AGENT_COMMANDS = ('projects', 'context', 'read', 'search', 'note', 'notes', 'todo', 'session')
_SKILL_AGENTS = ('codex', 'claude')


def _install_skill(argv):
    parser = argparse.ArgumentParser(prog='projecthub install-skill', description='Install the optional ProjectHub skill.')
    parser.add_argument('--agent', nargs='+', choices=_SKILL_AGENTS,
                        help='terminal agents (default: detect Codex and Claude Code on PATH)')
    args = parser.parse_args(argv)
    agents = list(dict.fromkeys(args.agent)) if args.agent else [agent for agent in _SKILL_AGENTS if which(agent)]
    if not agents:
        print('Codex and Claude Code were not found on PATH. Use --agent to install the skill explicitly.')
        return 0
    try:
        source = (runtime_resource('skills', 'skills') / 'projecthub-notes').resolve()
    except (OSError, RuntimeError):
        print('projecthub: Could not locate the ProjectHub notes skill.', file=sys.stderr)
        return 1
    if not (source / 'SKILL.md').is_file():
        print('projecthub: The ProjectHub notes skill is missing from this installation.', file=sys.stderr)
        return 1
    results = [_link_skill(source, agent) for agent in agents]
    return max(results)


def _link_skill(source, agent):
    agent_name = 'Claude Code' if agent == 'claude' else 'Codex'
    try:
        if agent == 'claude':
            config_dir = os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude'
            skill_home = Path(config_dir).expanduser()
        else:
            skill_home = Path.home() / '.agents'
        target = skill_home / 'skills' / 'projecthub-notes'
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.symlink_to(source, target_is_directory=True)
        except FileExistsError:
            if not target.is_symlink() or target.resolve() != source:
                print(f'projecthub: Refusing to replace existing skill: {target}', file=sys.stderr)
                return 1
    except (OSError, RuntimeError):
        print(f'projecthub: Could not install the ProjectHub notes skill for {agent_name}.', file=sys.stderr)
        return 1
    print(f'Installed {agent_name} skill: {target}')
    print(f'Open a new {agent_name} session with ProjectHub running to use the skill.')
    return 0


def _register_claude(binary, command):
    registration = subprocess.run(
        [binary, 'mcp', 'add', '--scope', 'user', '--transport', 'stdio', 'projecthub', '--', command, 'mcp'],
        capture_output=True, text=True, timeout=30)
    if not registration.returncode:
        return True
    if 'MCP server projecthub already exists in user config' not in registration.stderr.splitlines():
        registration.check_returncode()
    existing = subprocess.run([binary, 'mcp', 'get', 'projecthub'], capture_output=True,
                              text=True, check=True, timeout=30)
    fields = dict(line[2:].split(': ', 1) for line in existing.stdout.splitlines()
                  if line.startswith('  ') and not line.startswith('   ') and ': ' in line)
    return (fields.get('Scope') == 'User config (available in all your projects)'
            and fields.get('Type') == 'stdio' and fields.get('Args') == 'mcp'
            and Path(fields.get('Command', '')).resolve() == Path(command).resolve())


def _connect_agent(argv, executable):
    parser = argparse.ArgumentParser(prog='projecthub connect',
                                     description='Install the ProjectHub skill and register local MCP tools.')
    parser.add_argument('--agent', required=True, choices=_SKILL_AGENTS)
    agent = parser.parse_args(argv).agent
    binary = which(agent)
    if binary is None:
        print(f'projecthub: Install {agent} and make it available on PATH first.', file=sys.stderr)
        return 1
    command = str(Path(executable).absolute())
    try:
        if agent == 'codex':
            status = subprocess.run([binary, 'mcp', 'list', '--json'], capture_output=True,
                                    text=True, check=True, timeout=30)
            existing = next((server for server in json.loads(status.stdout)
                             if server['name'] == 'projecthub'), None)
            if existing is not None:
                transport = existing.get('transport', {})
                if (not existing.get('enabled') or transport.get('type') != 'stdio'
                        or transport.get('args') != ['mcp']
                        or Path(transport.get('command', '')).resolve() != Path(command).resolve()):
                    print('projecthub: The existing Codex ProjectHub registration was preserved. '
                          'Review it with codex mcp get projecthub.', file=sys.stderr)
                    return 1
                details = subprocess.run([binary, 'mcp', 'get', 'projecthub', '--json'],
                                         capture_output=True, text=True, check=True, timeout=30)
                config = json.loads(details.stdout)
                from scripts.projecthub_mcp import TOOLS

                enabled = config.get('enabled_tools')
                disabled = config.get('disabled_tools') or []
                if (enabled is not None and TOOLS.keys() - set(enabled)) or TOOLS.keys() & set(disabled):
                    print('projecthub: The existing Codex ProjectHub registration limits which tools are available. '
                          'Its tool restrictions were preserved. Review it with codex mcp get projecthub.',
                          file=sys.stderr)
                    return 1
            registration = None if existing else [binary, 'mcp', 'add', 'projecthub', '--', command, 'mcp']
        if _install_skill(['--agent', agent]):
            return 1
        if agent == 'claude':
            if not _register_claude(binary, command):
                print('projecthub: The existing Claude Code ProjectHub registration was preserved. '
                      'Review it with claude mcp get projecthub.', file=sys.stderr)
                return 1
        elif registration:
            subprocess.run(registration, capture_output=True, check=True, timeout=30)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        print(f'projecthub: Could not register ProjectHub with {agent}. Check profile permissions '
              f'and any existing registration with {agent} mcp get projecthub.', file=sys.stderr)
        return 1
    print(f'ProjectHub MCP is registered with {agent}. With ProjectHub running, open a new session '
          'in the same profile and ask it to list your ProjectHub projects.')
    return 0


def main(argv=None, *, executable=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == 'mcp':
        argparse.ArgumentParser(prog='projecthub mcp',
                                description='Serve saved project tools over local MCP stdio.').parse_args(argv[1:])
        from scripts.projecthub_mcp import main as mcp_main

        return mcp_main()
    if argv and argv[0] in _AGENT_COMMANDS:
        from scripts.notes_cli import main as agent_main

        return agent_main(argv)
    if argv and argv[0] == 'install-skill':
        return _install_skill(argv[1:])
    if argv and argv[0] == 'connect':
        return _connect_agent(argv[1:], executable or sys.argv[0])
    parser = argparse.ArgumentParser(
        prog='projecthub', description='Start or configure your local ProjectHub workspace.',
        epilog='Project commands: connect, projects, context, read, search, note, todo, session, mcp. '
               'Use projecthub COMMAND --help for details.',
    )
    parser.add_argument('command', nargs='?', choices=('start', 'config', 'install-skill', 'help'), default='start',
                        help='start the app (default), show the configuration path, install the optional skill, or show help')
    args = parser.parse_args(argv)
    if args.command == 'help':
        parser.print_help()
        return 0
    try:
        if args.command == 'config':
            print(create_config())
            return 0
        startup_environment = dict(os.environ)
        settings = load_settings()
        settings.apply_environment()
    except (ConfigError, OSError) as exc:
        message = str(exc) if isinstance(exc, ConfigError) else 'Could not create the local configuration file.'
        print(f'projecthub: {message}', file=sys.stderr)
        return 1
    import uvicorn
    from .main import create_app
    from .restart import RestartController, own_data_directory
    def validate_restart():
        from fastapi import HTTPException
        try:
            updated = load_settings(startup_environment)
        except ConfigError as exc:
            raise HTTPException(422, str(exc)) from exc
        except OSError as exc:
            raise HTTPException(503, 'Could not read the local ProjectHub configuration.') from exc
        if updated.port != settings.port:
            raise HTTPException(409, 'Restart from the terminal to apply a changed server port.')

    controller = RestartController(validate_restart=validate_restart)
    config = uvicorn.Config(lambda: create_app(data_dir=settings.data_dir, restart_controller=controller,
                                              data_directory_owned=True),
                            factory=True, host='127.0.0.1', port=settings.port)
    server = uvicorn.Server(config)
    controller.bind(lambda: setattr(server, 'should_exit', True))
    with ExitStack() as resources:
        try:
            resources.enter_context(own_data_directory(settings.data_dir))
        except BlockingIOError:
            print('projecthub: Another server is using this data directory.', file=sys.stderr)
            return 3
        except OSError:
            print('projecthub: Could not lock the local data directory.', file=sys.stderr)
            return 1
        try:
            # Uvicorn normally binds after startup. Reserve the port before
            # building the app, which performs persistent recovery at startup.
            listener = resources.enter_context(config.bind_socket())
        except SystemExit as exc:
            return exc.code if isinstance(exc.code, int) else 3
        listener.set_inheritable(False)
        print(f'ProjectHub: http://127.0.0.1:{settings.port}', flush=True)
        try:
            server.run(sockets=[listener])
        except BaseException:
            controller.close(cancel=True)
            raise
    if not getattr(server, 'started', True):
        controller.close(cancel=True)
        return 3
    if controller.requested:
        try:
            safe_path = ['-P'] if bundled_resources_available() else []
            os.execve(sys.executable, [sys.executable, *safe_path, '-m', 'backend.app.cli', 'start'],
                      startup_environment)
        except OSError:
            print('projecthub: Could not restart ProjectHub. Start it again with the projecthub command.',
                  file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
