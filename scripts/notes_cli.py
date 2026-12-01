"""Local terminal bridge for ProjectHub notes, TODOs, and linked sessions."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener, getproxies, proxy_bypass

MAX_CONTENT = 200_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def projecthub_proxy():
    if os.environ.get('PROJECTHUB_USE_LOCAL_PROXY') != '1':
        return ProxyHandler({})
    proxy = getproxies().get('http', '')
    if not proxy:
        return ProxyHandler({})
    match = re.fullmatch(r'http://127\.0\.0\.1:([0-9]{1,5})/?', proxy)
    if not match or not 1 <= int(match[1]) <= 65535:
        raise ValueError('PROJECTHUB_USE_LOCAL_PROXY requires a trusted local HTTP proxy at http://127.0.0.1:<port>.')
    if proxy_bypass('127.0.0.1'):
        raise ValueError('The proxy bypass list excludes 127.0.0.1. Remove that exclusion to use the local proxy.')
    return ProxyHandler({'http': proxy})


def request(method, path, payload=None):
    from backend.app.config import load_settings
    # Settings validation already checks the port. Preserve its actual error:
    # an invalid profile, budget or config file is not a port problem.
    port = load_settings().port
    data = None if payload is None else json.dumps(payload).encode('utf-8')
    endpoint = f'127.0.0.1:{port}'
    req = Request(f'http://{endpoint}/api{path}', data=data, method=method,
                  headers={'Content-Type': 'application/json'})
    opener = build_opener(projecthub_proxy(), NoRedirect())
    try:
        with opener.open(req, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        if method == 'POST' and exc.code >= 500:
            raise ValueError('ProjectHub returned a server error. Check Notes, TODO, or Sources before retrying; the item may have been saved.') from exc
        raise ValueError(f'ProjectHub rejected the request (HTTP {exc.code}).') from exc
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        reason = exc.reason if isinstance(exc, URLError) else exc
        if isinstance(reason, PermissionError):
            raise ValueError(f'Access to ProjectHub at {endpoint} was denied. '
                             'Check whether this session permits local connections.') from exc
        if isinstance(reason, ConnectionRefusedError):
            raise ValueError(f'ProjectHub refused the connection at {endpoint}. '
                             'Check that the app is running and the configured port matches.') from exc
        message = (f'ProjectHub at {endpoint} timed out.' if isinstance(reason, TimeoutError)
                   else f'Could not confirm the response from ProjectHub at {endpoint}.')
        if method == 'POST':
            message += ' Check Notes, TODO, or Sources before retrying to avoid a duplicate.'
        raise ValueError(message) from exc


def resolve_project(projects, args):
    matches = [p for p in projects if p['id'] == args.project_id] if args.project_id is not None else [
        p for p in projects if p['name'] == args.project]
    if len(matches) != 1:
        raise ValueError('Project not found or name is ambiguous. Run projecthub projects and use --project-id.')
    return matches[0]


def project_arguments(command):
    project = command.add_mutually_exclusive_group(required=True)
    project.add_argument('--project', help='Exact project name')
    project.add_argument('--project-id', type=int)


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest='command', required=True)
    commands.add_parser('projects', help='List project IDs and names')
    notes = commands.add_parser('note', aliases=['notes'], help='Read notes or add an AI-authored note')
    actions = notes.add_subparsers(dest='action', required=True)
    add = actions.add_parser('add')
    project_arguments(add)
    project_arguments(actions.add_parser('list'))
    add.add_argument('--title', required=True)
    content = add.add_mutually_exclusive_group(required=True)
    content.add_argument('--content')
    content.add_argument('--file', type=Path, help='UTF-8 Markdown/text file')
    content.add_argument('--stdin', action='store_true', help='Read Markdown/text from standard input')
    add.add_argument('--session', help='Originating session ID (defaults to CODEX_THREAD_ID)')
    todos = commands.add_parser('todo', help='Read or add checklist items')
    todo_actions = todos.add_subparsers(dest='action', required=True)
    listing = todo_actions.add_parser('list')
    project_arguments(listing)
    listing.add_argument('--all', action='store_true', help='Include completed TODOs')
    todo_add = todo_actions.add_parser('add')
    project_arguments(todo_add)
    todo_add.add_argument('--title', required=True)
    todo_notes = todo_add.add_mutually_exclusive_group()
    todo_notes.add_argument('--notes', '--description', dest='notes', help='Details stored in this TODO’s Notes field')
    todo_notes.add_argument('--notes-file', type=Path, help='UTF-8 Markdown/text file for TODO details')
    todo_notes.add_argument('--notes-stdin', action='store_true', help='Read TODO details from standard input')
    done = todo_actions.add_parser('complete', aliases=['done'], help='Mark an existing TODO completed')
    project_arguments(done)
    done.add_argument('--todo-id', type=int, required=True)
    sessions = commands.add_parser('session', help='List, link or unlink Codex sessions')
    session_actions = sessions.add_subparsers(dest='action', required=True)
    session_listing = session_actions.add_parser('list')
    project_arguments(session_listing)
    session_listing.add_argument('--include-unlinked', action='store_true', help='Include saved unlinked associations')
    linking = session_actions.add_parser('link')
    project_arguments(linking)
    linking.add_argument('--session', help='Codex thread ID (defaults to CODEX_THREAD_ID)')
    linking.add_argument('--title', help='Optional display name (otherwise use the Codex name)')
    unlinking = session_actions.add_parser('unlink', help='Unlink one exact session without deleting history')
    project_arguments(unlinking)
    unlink_selector = unlinking.add_mutually_exclusive_group(required=True)
    unlink_selector.add_argument('--session', help='Exact Codex thread ID')
    unlink_selector.add_argument('--session-id', type=int, help='Exact ProjectHub session ID')
    moving = session_actions.add_parser('move', help='Move one session association to another project')
    project_arguments(moving)
    move_selector = moving.add_mutually_exclusive_group(required=True)
    move_selector.add_argument('--session', help='Exact Codex thread ID')
    move_selector.add_argument('--session-id', type=int, help='Exact ProjectHub session ID')
    target_selector = moving.add_mutually_exclusive_group(required=True)
    target_selector.add_argument('--target-project-id', type=int, help='Destination ProjectHub project ID')
    target_selector.add_argument('--target-project', help='Exact destination project name')
    context = commands.add_parser('context', help='Read a compact saved project briefing')
    project_arguments(context)
    context.add_argument('--query', default='', help='Optional focus for relevant saved information')
    reading = commands.add_parser('read', help='Read a bounded page of saved project information')
    project_arguments(reading)
    reading.add_argument('--kind', required=True, choices=(
        'overview', 'knowledge', 'qa', 'scheme', 'notes', 'tasks', 'sessions', 'responses'))
    reading.add_argument('--offset', type=int, default=0)
    reading.add_argument('--limit', type=int, default=5, help='Records per page (1–20)')
    reading.add_argument('--id', dest='record_id', help='Read one record by its returned ID')
    reading.add_argument('--text-offset', type=int, default=0, help='Character offset within long prose')
    searching = commands.add_parser('search', help='Search saved project records locally')
    project_arguments(searching)
    searching.add_argument('--query', required=True)
    searching.add_argument('--kind', default='all', choices=(
        'all', 'tasks', 'notes', 'conversations', 'qa', 'knowledge', 'sessions', 'other'))
    searching.add_argument('--offset', type=int, default=0)
    return root


def main(argv=None, *, output=None, errors=None):
    args = parser().parse_args(argv)
    emit = partial(print, file=output if output is not None else sys.stdout)
    try:
        if args.command in ('context', 'read', 'search'):
            if args.project_id is not None and args.project_id <= 0:
                raise ValueError('Project ID must be a positive integer.')
            if args.project_id is None and not args.project.strip():
                raise ValueError('Project name must not be blank.')
            if args.command in ('context', 'search'):
                if len(args.query) > 2000 or (args.command == 'search' and not args.query.strip()):
                    raise ValueError('Query must contain 1–2,000 characters (optional for context).')
            if args.command in ('read', 'search') and not 0 <= args.offset <= 2_147_483_647:
                raise ValueError('Offset must be between 0 and 2,147,483,647.')
            if args.command == 'read':
                if not 1 <= args.limit <= 20 or not 0 <= args.text_offset <= 2_147_483_647:
                    raise ValueError('Limit must be 1–20 and text offset must be between 0 and 2,147,483,647.')
                if args.record_id is not None and (not args.record_id.strip() or len(args.record_id) > 200):
                    raise ValueError('Record ID must contain 1–200 characters.')
            project = resolve_project(request('GET', '/projects?compact=true'), args)
            base = f"/projects/{project['id']}"
            if args.command == 'context':
                path = base + '/agent/context?' + urlencode({'q': args.query})
            elif args.command == 'search':
                path = base + '/search/all?' + urlencode({'q': args.query, 'kind': args.kind, 'offset': args.offset})
            else:
                values = {'kind': args.kind, 'offset': args.offset, 'limit': args.limit,
                          'text_offset': args.text_offset}
                if args.record_id is not None:
                    values['record_id'] = args.record_id
                path = base + '/agent/read?' + urlencode(values)
            emit(json.dumps(request('GET', path), ensure_ascii=False))
            return 0
        if args.command == 'projects':
            projects = request('GET', '/projects?compact=true')
            emit(json.dumps([{'id': p['id'], 'name': p['name']} for p in projects], ensure_ascii=False))
            return 0
        if args.command == 'todo' and args.action in ('complete', 'done'):
            if args.todo_id <= 0:
                raise ValueError('TODO ID must be a positive integer.')
            project = resolve_project(request('GET', '/projects?compact=true'), args)
            path = f"/projects/{project['id']}/tasks"
            rows = request('GET', path)
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                raise ValueError('Unexpected TODO list response.')
            item = next((row for row in rows if row.get('id') == args.todo_id), None)
            if item is None:
                raise ValueError('TODO not found in this project. Run projecthub todo list --all.')
            already_completed = item.get('status') == 'completed'
            created_at = item.get('created_at')
            identity = '?' + urlencode({'created_at': created_at}) if isinstance(created_at, str) else ''
            result = item if already_completed else request('PATCH', f"{path}/{args.todo_id}{identity}", {'status': 'completed'})
            if (not isinstance(result, dict) or result.get('id') != args.todo_id
                    or result.get('project_id') != project['id'] or result.get('status') != 'completed'):
                raise ValueError('Could not confirm completion. Check projecthub todo list --all before retrying.')
            emit(json.dumps({'todo_id': args.todo_id, 'project_id': project['id'],
                              'project': project['name'], 'status': 'completed',
                              'already_completed': already_completed}, ensure_ascii=False))
            return 0
        if args.command == 'session':
            session = None
            if args.action in ('unlink', 'move'):
                session = args.session
                if args.session_id is not None and args.session_id <= 0:
                    raise ValueError('Session ID must be a positive integer.')
                if session is not None and not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', session):
                    raise ValueError('Provide a valid exact Codex thread ID with --session.')
                if args.action == 'move' and args.target_project_id is not None and args.target_project_id <= 0:
                    raise ValueError('Target project ID must be a positive integer.')
            if args.action == 'link':
                session = args.session if args.session is not None else os.environ.get('CODEX_THREAD_ID', '')
                if not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', session):
                    raise ValueError('Provide a valid --session or run from a Codex session with CODEX_THREAD_ID.')
                if args.title is not None and not 1 <= len(args.title.strip()) <= 200:
                    raise ValueError('Session title must contain 1–200 characters.')
            projects = request('GET', '/projects?compact=true')
            project = resolve_project(projects, args)
            target_project = None
            if args.action == 'move':
                target_project = resolve_project(projects, argparse.Namespace(
                    project_id=args.target_project_id, project=args.target_project))
                if target_project['id'] == project['id']:
                    raise ValueError('Choose a different target project.')
            path = f"/projects/{project['id']}/codex/sessions"
            include_unlinked = args.action in ('unlink', 'move') or (args.action == 'list' and args.include_unlinked)
            rows = request('GET', path + ('?include_unlinked=true' if include_unlinked else ''))
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                raise ValueError('Unexpected session list response.')
            if args.action == 'list':
                emit(json.dumps({'project_id': project['id'], 'sessions': rows}, ensure_ascii=False))
                return 0
            if args.action in ('unlink', 'move'):
                matches = [row for row in rows if (row.get('thread_id') == session if session is not None
                           else type(row.get('id')) is int and row['id'] == args.session_id)]
                if len(matches) != 1:
                    raise ValueError('Session not found uniquely in this project. Check projecthub session list --include-unlinked.')
                existing = matches[0]
                if (type(existing.get('id')) is not int or existing['id'] <= 0
                        or existing.get('project_id') != project['id']
                        or not isinstance(existing.get('thread_id'), str)
                        or not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', existing['thread_id'])
                        or type(existing.get('is_linked')) is not bool):
                    raise ValueError('Unexpected session identity or link state. Check Sources before retrying.')
                if args.action == 'move':
                    result = request('POST', f"{path}/{existing['id']}/move", {'target_project_id': target_project['id']})
                    if (not isinstance(result, dict) or type(result.get('id')) is not int
                            or result['id'] != existing['id'] or result.get('project_id') != target_project['id']
                            or result.get('thread_id') != existing['thread_id'] or result.get('is_linked') is not True):
                        raise ValueError('Could not confirm the move. Check Sources in both projects before retrying.')
                    emit(json.dumps({'session_id': result['id'], 'thread_id': result['thread_id'],
                                      'project_id': target_project['id'], 'project': target_project['name'],
                                      'from_project_id': project['id'], 'from_project': project['name'],
                                      'title': result.get('title', '')}, ensure_ascii=False))
                    return 0
                already_unlinked = existing['is_linked'] is False
                result = existing if already_unlinked else request('PATCH', f"{path}/{existing['id']}/link", {'linked': False})
                if (not isinstance(result, dict) or type(result.get('id')) is not int
                        or result['id'] != existing['id'] or result.get('project_id') != project['id']
                        or result.get('thread_id') != existing['thread_id'] or result.get('is_linked') is not False):
                    raise ValueError('Could not confirm unlinking. Check Sources or projecthub session list --include-unlinked before retrying.')
                emit(json.dumps({'session_id': result['id'], 'thread_id': result['thread_id'],
                                  'project_id': project['id'], 'project': project['name'],
                                  'title': result.get('title', ''), 'already_unlinked': already_unlinked}, ensure_ascii=False))
                return 0
            existing = next((row for row in rows if row.get('thread_id') == session
                             and row.get('is_linked') is True), None)
            payload = {'thread_id': session}
            if args.title is not None:
                payload['title'] = args.title.strip()
            result = existing if existing is not None else request('POST', path, payload)
            if (not isinstance(result, dict) or type(result.get('id')) is not int
                    or result.get('project_id') != project['id'] or result.get('thread_id') != session
                    or result.get('is_linked') is not True):
                raise ValueError('Unexpected session response. Check Sources or projecthub session list before retrying; '
                                 'the session may already be linked.')
            emit(json.dumps({'session_id': result['id'], 'thread_id': session, 'project_id': project['id'],
                              'project': project['name'], 'title': result.get('title', ''),
                              'already_linked': existing is not None}, ensure_ascii=False))
            return 0
        if args.action == 'list':
            project = resolve_project(request('GET', '/projects?compact=true'), args)
            collection = 'tasks' if args.command == 'todo' else 'notes'
            items = request('GET', f"/projects/{project['id']}/{collection}")
            if args.command == 'todo' and not args.all:
                items = [item for item in items if item['status'] != 'completed']
            emit(json.dumps({'project_id': project['id'], collection: items}, ensure_ascii=False))
            return 0
        title = args.title.strip()
        if not title or len(title) > 500:
            raise ValueError('Title must contain 1–500 characters.')
        if args.command == 'todo':
            details = args.notes
            if args.notes_file:
                with args.notes_file.open(encoding='utf-8') as stream:
                    details = stream.read(MAX_CONTENT + 1)
            elif args.notes_stdin:
                details = sys.stdin.read(MAX_CONTENT + 1)
            if details is not None and len(details) > MAX_CONTENT:
                raise ValueError('TODO notes must contain at most 200,000 characters.')
            payload = {'title': title}
            if details is not None:
                payload['description'] = details
            project = resolve_project(request('GET', '/projects?compact=true'), args)
            result = request('POST', f"/projects/{project['id']}/tasks", payload)
            if (not isinstance(result, dict) or not isinstance(result.get('id'), int)
                    or result.get('project_id') != project['id']):
                raise ValueError('Unexpected TODO response. Check TODO before retrying; the item may have been saved.')
            emit(json.dumps({'todo_id': result['id'], 'project_id': project['id'], 'project': project['name']}, ensure_ascii=False))
            return 0
        if args.file:
            with args.file.open(encoding='utf-8') as stream:
                content = stream.read(MAX_CONTENT + 1)
        elif args.stdin:
            content = sys.stdin.read(MAX_CONTENT + 1)
        else:
            content = args.content
        if not content.strip() or len(content) > MAX_CONTENT:
            raise ValueError('Note text must contain 1–200,000 characters.')
        session = args.session if args.session is not None else os.environ.get('CODEX_THREAD_ID', '')
        if session and not re.fullmatch(r'[A-Za-z0-9_-]{1,200}', session):
            raise ValueError('Session ID must contain only letters, numbers, underscores, or hyphens.')
        project = resolve_project(request('GET', '/projects?compact=true'), args)
        result = request('POST', f"/projects/{project['id']}/notes", {
            'title': title, 'content': content, 'kind': 'ai_note',
            'reference': f'AI terminal session {session}' if session else 'AI terminal session (ID not supplied)',
        })
        if (not isinstance(result, dict) or not isinstance(result.get('id'), int)
                or result.get('project_id') != project['id'] or result.get('kind') != 'ai_note'):
            raise ValueError('Unexpected note response. Check Notes before retrying; the note may have been saved.')
        emit(json.dumps({'note_id': result['id'], 'project_id': project['id'],
                          'project': project['name'], 'kind': 'ai_note'}, ensure_ascii=False))
        return 0
    except (ValueError, OSError) as exc:
        print(f'projecthub: {exc}', file=errors if errors is not None else sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
