"""Expose ProjectHub's saved project tools over local MCP stdio."""
import io
import json

from scripts import notes_cli
from scripts.mcp_protocol import serve


def integer(minimum=1, maximum=2_147_483_647):
    return {'type': 'integer', 'minimum': minimum, 'maximum': maximum}


def string(maximum, *, choices=()):
    if choices:
        return {'type': 'string', 'enum': list(choices)}
    return {'type': 'string', 'maxLength': maximum}


PROJECT = {'project_id': integer()}
SESSION = {'thread_id': string(200), 'session_id': integer()}
READ_KINDS = ('overview', 'knowledge', 'qa', 'scheme', 'notes', 'tasks', 'sessions', 'responses')
SEARCH_KINDS = ('all', 'tasks', 'notes', 'conversations', 'qa', 'knowledge', 'sessions', 'other')


def tool(description, command, properties, required=(), *, edit=False, session_selector=False):
    schema = {'type': 'object', 'properties': properties, 'required': list(required),
              'additionalProperties': False}
    if session_selector:
        schema['oneOf'] = [{'required': ['thread_id']}, {'required': ['session_id']}]
    return (command, {'description': description, 'inputSchema': schema, 'annotations': {
        'readOnlyHint': not edit, 'destructiveHint': edit, 'openWorldHint': False,
    }})


TOOLS = {
    'list_projects': tool('List local project IDs and names.', ('projects',), {}),
    'project_context': tool('Read a compact briefing from existing saved project records.',
                            ('context',), {**PROJECT, 'query': string(2000)}, ('project_id',)),
    'read_project': tool('Read a page of saved project information. Follow next_offset and per-field text offsets.',
                         ('read',), {**PROJECT, 'kind': string(0, choices=READ_KINDS),
                                     'id': string(200), 'offset': integer(0), 'limit': integer(1, 20),
                                     'text_offset': integer(0)}, ('project_id', 'kind')),
    'search_project': tool('Search saved project records without refreshing history.',
                           ('search',), {**PROJECT, 'query': string(2000),
                                         'kind': string(0, choices=SEARCH_KINDS),
                                         'offset': integer(0)}, ('project_id', 'query')),
    'add_note': tool('Save a Markdown note in the requested project only when the user asks.',
                     ('note', 'add'), {**PROJECT, 'title': string(500), 'content': string(notes_cli.MAX_CONTENT),
                                       'thread_id': string(200)}, ('project_id', 'title', 'content'), edit=True),
    'add_todo': tool('Add a TODO in the requested project only when the user asks.',
                     ('todo', 'add'), {**PROJECT, 'title': string(500), 'notes': string(notes_cli.MAX_CONTENT)},
                     ('project_id', 'title'), edit=True),
    'complete_todo': tool('Mark an exact TODO in the requested project complete only when the user asks.',
                          ('todo', 'complete'), {**PROJECT, 'todo_id': integer()},
                          ('project_id', 'todo_id'), edit=True),
    'list_sessions': tool('List existing Codex session associations for this project.',
                          ('session', 'list'), {**PROJECT, 'include_unlinked': {'type': 'boolean'}},
                          ('project_id',)),
    'link_session': tool('Link an exact Codex thread to the requested project only when the user asks.',
                         ('session', 'link'), {**PROJECT, 'thread_id': string(200), 'title': string(200)},
                         ('project_id', 'thread_id'), edit=True),
    'unlink_session': tool('Unlink the specified Codex association only when the user asks. Supply one session identifier.',
                           ('session', 'unlink'), {**PROJECT, **SESSION}, ('project_id',),
                           edit=True, session_selector=True),
    'move_session': tool('Move the specified Codex association only when the user asks. Supply one session identifier.',
                         ('session', 'move'), {**PROJECT, **SESSION, 'target_project_id': integer()},
                         ('project_id', 'target_project_id'), edit=True, session_selector=True),
}


def list_tools():
    return [{'name': name, **definition} for name, (_, definition) in TOOLS.items()]


def tool_error(message):
    return {'isError': True, 'content': [{'type': 'text', 'text': message}]}


def valid_value(value, schema):
    kind = schema['type']
    if kind == 'boolean':
        return type(value) is bool
    if kind == 'integer':
        return type(value) is int and schema['minimum'] <= value <= schema['maximum']
    return isinstance(value, str) and (
        value in schema['enum'] if 'enum' in schema else len(value) <= schema['maxLength'])


def call_tool(name, arguments):
    entry = TOOLS.get(name)
    if entry is None:
        return tool_error('Unknown ProjectHub tool.')
    command, definition = entry
    schema = definition['inputSchema']
    fields = schema['properties']
    if arguments.keys() - fields.keys():
        return tool_error('Unexpected ProjectHub tool argument.')
    missing = set(schema['required']) - arguments.keys()
    if missing:
        return tool_error('Missing required argument. Supply ' + ', '.join(sorted(missing)) + '.')
    if 'oneOf' in schema and len(arguments.keys() & SESSION.keys()) != 1:
        return tool_error('Supply one of thread_id or session_id.')
    argv = list(command)
    for field, value in arguments.items():
        if not valid_value(value, fields[field]):
            return tool_error(f'Invalid value for {field}.')
        flag = '--session' if field == 'thread_id' else '--' + field.replace('_', '-')
        if type(value) is bool:
            if value:
                argv.append(flag)
        else:
            argv.append(f'{flag}={value}')
    if name == 'add_note' and 'thread_id' not in arguments:
        # A persistent MCP process has no reliable identity for the calling chat.
        argv.append('--session=')
    output, errors = io.StringIO(), io.StringIO()
    if notes_cli.main(argv, output=output, errors=errors):
        return tool_error(errors.getvalue().strip())
    return {'content': [{'type': 'text', 'text': output.getvalue().strip()}]}


def main():
    return serve(list_tools, call_tool)


if __name__ == '__main__':
    raise SystemExit(main())
