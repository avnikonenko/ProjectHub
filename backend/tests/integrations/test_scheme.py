"""Structured Scheme graphs and persistence; Codex calls are mocked here."""
from copy import deepcopy
from itertools import islice, permutations
import json

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db import initialize
from backend.app.integrations.codex import focused_scheme, progress, scheme
from backend.app.integrations.codex.generation_metrics import begin_model_request
from backend.app.integrations.codex.protocol import CodexError
from backend.app.integrations.codex import router as routes
from backend.app.models import GenerationRevision, Project, ProjectKnowledge, ProjectScheme


def evidence():
    return {
        'sources': [
            {'id': 'file:api.py', 'path': 'api.py', 'label': 'API source', 'text': 'def serve(): pass',
             'provenance': 'observed in code', 'content_hash': 'abc'},
            {'id': 'discussion:1', 'label': 'Future design', 'text': 'Replace backend A with B',
             'provenance': 'mentioned in Codex conversation', 'content_hash': 'def'},
        ],
        'dependencies': [{'id': 'dep:fastapi', 'name': 'fastapi', 'constraint': '>=1',
                          'category': 'runtime', 'source_ids': ['file:api.py'], 'purpose': ''}],
        'tree': [{'path': 'api.py', 'type': 'file'}],
        'coverage': {'partial': True, 'limitations': ['Bounded code excerpts'], 'files_inspected': 1,
                     'conversation_excerpts': 1},
        'fingerprint': 'baseline', 'diagnostics': {'cache_hits': 1},
    }


def node(identifier='api', status='observed', refs=None):
    return {'id': identifier, 'label': 'API', 'description': 'Application interface', 'type': 'service',
            'status': status, 'source_ids': refs or ['file:api.py']}


def output():
    return {
        'architecture': {
            'nodes': [node(), node('replacement', 'proposed', ['discussion:1'])],
            'edges': [{'source': 'api', 'target': 'replacement', 'label': 'planned replacement',
                       'type': 'replaces', 'status': 'uncertain',
                       'source_ids': ['file:api.py', 'discussion:1']}],
            'explanation': 'Code shows the API; discussion proposes a replacement. The relation is uncertain.',
        },
        'workflow': {'nodes': [], 'edges': [], 'explanation': 'Execution order is not established by this evidence.'},
        'dependencies': [{'id': 'dep:fastapi', 'purpose': 'Serves the application API.',
                          'source_ids': ['file:api.py']}],
    }


def test_graph_validates_conflicting_evidence_and_empty_workflow():
    architecture, workflow, dependencies = scheme.validate_output(json.dumps(output()), evidence())
    assert architecture['nodes'][1]['status'] == 'proposed'
    assert architecture['edges'][0]['status'] == 'uncertain'
    assert architecture['edges'][0]['source_ids'] == ['file:api.py', 'discussion:1']
    assert workflow['mermaid'] == ''
    assert dependencies[0]['name'] == 'fastapi'
    assert dependencies[0]['constraint'] == '>=1'
    assert dependencies[0]['purpose_source_ids'] == ['file:api.py']
    assert dependencies[0]['purpose_kind'] == 'project_use'


@pytest.mark.parametrize('invalid_roles', [False, True])
def test_scheme_explains_declared_gromacs_without_knowledge_and_preserves_project_use(
        tmp_path, monkeypatch, invalid_roles):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='MD runner'))
        db.commit()
    inspected = evidence()
    declaration = {'id': 'dep:md-cpu', 'name': 'gromacs', 'constraint': '=2025.3',
                   'category': 'environment:conda', 'source_ids': ['cpu'], 'purpose': ''}
    inspected['dependency_inventory'] = {
        'dependencies': [*inspected['dependencies'], declaration,
                         {**declaration, 'id': 'dep:md-gpu', 'source_ids': ['gpu']}],
        'sources': [{'id': key, 'label': f'env/{key}.yml', 'provenance': 'dependency manifest'}
                    for key in ('cpu', 'gpu')],
        'coverage': {'files_total': 2, 'files_scanned': 2, 'limitations': []},
        'repository_identity': 'fixture',
    }
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: inspected)

    class Manager:
        def generate_brief(self, prompt, schema):
            if 'architecture' in schema['properties']:
                assert 'gromacs' not in prompt
                return json.dumps(output())
            assert json.loads(prompt.split('\n', 1)[1]) == [{'id': 0, 'name': 'gromacs', 'ecosystem': 'Conda'}]
            return json.dumps({'roles': [
                {'id': 1 if invalid_roles else 0, 'role': 'Runs molecular dynamics simulations.'},
            ]})

    result = scheme.refresh_scheme(engine, 1, Manager())
    inventory = result['dependency_inventory']
    project_use, cpu, gpu = inventory['dependencies']
    assert project_use['purpose_kind'] == 'project_use'
    assert project_use['purpose_source_ids'] == ['file:api.py']
    for item, manifest in ((cpu, 'cpu'), (gpu, 'gpu')):
        assert item['source_ids'] == [manifest]
        assert not item.get('purpose_source_ids')
        if invalid_roles:
            assert not item['purpose']
            assert 'purpose_kind' not in item
        else:
            assert item['purpose'] == 'Runs molecular dynamics simulations.'
            assert item['purpose_kind'] == 'package_role'
    assert bool(inventory['coverage']['limitations']) is invalid_roles
    assert result['diagnostics']['ai_requests'] == 2
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1) == result


def test_scheme_manifest_alone_does_not_establish_project_use():
    inspected = evidence()
    inspected['sources'][0]['provenance'] = 'dependency manifest'
    _, _, dependencies = scheme.validate_output(json.dumps(output()), inspected)
    assert dependencies[0]['purpose'] == ''


def test_graph_response_distinguishes_size_limit_from_invalid_json():
    with pytest.raises(CodexError, match='response exceeds the 100,000-character limit'):
        scheme.validate_output(json.dumps(output()) + ' ' * scheme._DEFAULT_RESPONSE_CHARS, evidence())
    with pytest.raises(CodexError, match='returned invalid JSON'):
        scheme.validate_output('{', evidence())


def test_scheme_uses_configured_limit_per_graph_and_preserves_the_saved_result(tmp_path, monkeypatch):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='Project'))
        db.commit()
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: evidence())
    response = output()
    edge_template = response['architecture']['edges'][0]
    for kind, node_type in (('architecture', 'service'), ('workflow', 'operation')):
        response[kind]['nodes'] = [{**node(f'item{index}'), 'type': node_type} for index in range(21)]
        response[kind]['edges'] = [
            {**edge_template, 'source': f'item{source}', 'target': f'item{target}'}
            for source, target in islice(permutations(range(21), 2), 45)
        ]

    class Manager:
        def generate_brief(self, prompt, schema):
            assert f'For each graph, limit the node count to {self.nodes} and the edge count to {self.edges}.' in prompt
            assert 'never more than 20 nodes or 40 edges' not in prompt
            for kind in ('architecture', 'workflow'):
                graph = schema['properties'][kind]['properties']
                assert graph['nodes']['maxItems'] == self.nodes
                assert graph['edges']['maxItems'] == self.edges
            return json.dumps(response)

    try:
        manager = Manager()
        manager.nodes, manager.edges = 60, 45
        monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_NODES', str(manager.nodes))
        monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_EDGES', str(manager.edges))
        saved = scheme.refresh_scheme(engine, 1, manager)
        for kind in ('architecture', 'workflow'):
            assert len(saved[kind]['nodes']) == 21
            assert len(saved[kind]['edges']) == 45
        manager.edges = 40
        monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_EDGES', str(manager.edges))
        with pytest.raises(CodexError, match='graph size limit.*maximum nodes 60, maximum edges 40'):
            scheme.refresh_scheme(engine, 1, manager)
        manager.nodes, manager.edges = 20, 45
        monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_NODES', str(manager.nodes))
        monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_EDGES', str(manager.edges))
        with pytest.raises(CodexError, match='graph size limit.*maximum nodes 20'):
            scheme.refresh_scheme(engine, 1, manager)
        with Session(engine) as db:
            assert scheme.read_scheme(db, 1) == saved
    finally:
        engine.dispose()


@pytest.mark.parametrize('focused,response_limit', [(False, 400_000), (True, 250_000)])
def test_maximum_scheme_sizes_accept_large_cited_responses(tmp_path, monkeypatch, focused, response_limit):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='Project'))
        db.commit()
    details = evidence()
    source_ids = [
        f'file:backend/application/scientific_data/transformation/services/task_checkpoint_{index}.py'
        for index in range(6)
    ]
    details['sources'].extend({'id': ref, 'text': 'Evidence for the processing sequence.'} for ref in source_ids)

    def graph(node_type):
        identifiers = [f'component_worker_stage_{index}' for index in range(60)]
        return {
            'nodes': [{**node(identifier, refs=source_ids), 'type': node_type,
                       'label': f'Data transformation checkpoint {index}',
                       'description': 'Checks and records the output of the previous processing step. '
                                      'It validates the resulting state before handing the outcome to the next worker.'}
                      for index, identifier in enumerate(identifiers)],
            'edges': [{'source': source, 'target': target, 'label': 'Returns the verified processing output',
                       'type': 'feeds', 'status': 'observed', 'source_ids': source_ids}
                      for source, target in islice(permutations(identifiers, 2), 120)],
            'explanation': 'Describes the observed processing flow.',
        }

    result = graph('operation') if focused else {'architecture': graph('service'), 'workflow': graph('operation'),
                                                 'dependencies': []}
    raw = json.dumps(result, separators=(',', ':'))
    assert scheme._DEFAULT_RESPONSE_CHARS < len(raw) < response_limit
    monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_NODES', '60')
    monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_EDGES', '120')
    module = focused_scheme if focused else scheme
    monkeypatch.setattr(module, 'collect_evidence', lambda *_, **__: details)

    class Manager:
        response = raw

        def generate_brief(self, prompt, schema):
            assert f'Keep the entire JSON response within {response_limit:,} characters' in prompt
            graphs = [schema] if focused else [schema['properties'][kind] for kind in ('architecture', 'workflow')]
            for entry in graphs:
                assert entry['properties']['nodes']['maxItems'] == 60
                assert entry['properties']['edges']['maxItems'] == 120
            return self.response

    def run(manager):
        if focused:
            return focused_scheme.refresh_focused_scheme(engine, 1, manager, 'Trace data transformation')
        return scheme.refresh_scheme(engine, 1, manager)

    try:
        manager = Manager()
        saved = run(manager)
        for key in ('graph',) if focused else ('architecture', 'workflow'):
            assert len(saved[key]['nodes']) == 60 and len(saved[key]['edges']) == 120
        manager.response = raw.ljust(response_limit + 1)
        monkeypatch.setattr(routes, 'manager_for', lambda *_: manager)
        app = FastAPI()
        app.state.engine = engine
        app.include_router(routes.router)
        base = '/api/projects/1/codex'
        suffix = '/scheme/focused' if focused else '/scheme'
        payload = {'confirmed': True, **({'instruction': 'Trace data transformation'} if focused else {})}
        kind = 'focused_scheme' if focused else 'scheme'
        with TestClient(app) as client:
            response = client.post(base + suffix, json=payload)
            assert response.status_code == 503
            detail = response.json()['detail']
            assert detail.endswith(f'{response_limit:,}-character limit (received {response_limit + 1:,} characters).')
            status = client.get(f'{base}/generation/status', params={'kind': kind}).json()
            assert status['state'] == 'failed' and status['latest_attempt']['error'] == detail
        with Session(engine) as db:
            assert (focused_scheme.read_focused_scheme if focused else scheme.read_scheme)(db, 1) == saved
    finally:
        engine.dispose()


@pytest.mark.parametrize('change,match', [
    (lambda result: result['architecture']['nodes'].append(deepcopy(result['architecture']['nodes'][0])), 'duplicate node'),
    (lambda result: result['architecture']['nodes'][0].update(id=' api '), 'node ID'),
    (lambda result: result['architecture']['edges'][0].update(target='missing'), 'missing endpoint'),
    (lambda result: result['architecture']['nodes'][0].update(source_ids=['project:foreign']), 'foreign evidence'),
    (lambda result: result['architecture']['nodes'][0].update(paths=['../../outside']), 'invalid structure'),
    (lambda result: result['architecture']['nodes'][0].update(status='validated'), 'classification'),
    (lambda result: result['architecture']['nodes'][0].update(type='output'), 'classification'),
    (lambda result: result['workflow'].update(explanation=''), 'invalid text'),
    (lambda result: result['dependencies'][0].update(id='invented'), 'invented'),
    (lambda result: result['architecture'].update(mermaid='flowchart LR; dangerous'), 'invalid structure'),
])
def test_invalid_graph_is_rejected(change, match):
    result = output()
    change(result)
    with pytest.raises(CodexError, match=match):
        scheme.validate_output(json.dumps(result), evidence())


@pytest.mark.parametrize('kind', ['architecture', 'workflow'])
def test_general_scheme_collapses_exact_relationships_in_first_seen_order(kind):
    result = output()
    graph = deepcopy(result['architecture'])
    if kind == 'workflow':
        for entry in graph['nodes']:
            entry['type'] = 'operation'
    first = graph['edges'][0]
    opposite = {**first, 'source': first['target'], 'target': first['source']}
    graph['edges'].extend([opposite, {**first, 'source_ids': list(reversed(first['source_ids']))}])
    result[kind] = graph

    architecture, workflow, _ = scheme.validate_output(json.dumps(result), evidence())
    validated = architecture if kind == 'architecture' else workflow
    assert validated['edges'] == [first, opposite]
    assert validated['mermaid'] == scheme.render_mermaid({**graph, 'edges': [first, opposite]})


@pytest.mark.parametrize('change,match', [
    ({'status': 'observed'}, 'duplicate relationships'),
    ({'label': 'possibly replaces'}, 'duplicate relationships'),
    ({'type': ' replaces '}, 'duplicate relationships'),
    ({'source_ids': ['file:api.py']}, 'duplicate relationships'),
    ({'source_ids': ['project:foreign']}, 'foreign evidence'),
])
def test_conflicting_or_invalid_general_duplicates_are_rejected(change, match):
    result = output()
    edges = result['architecture']['edges']
    edges.append({**edges[0], **change})

    with pytest.raises(CodexError, match=match):
        scheme.validate_output(json.dumps(result), evidence())


def test_focused_relationships_remain_strict_about_exact_duplicates():
    graph = output()['architecture']
    graph['edges'].append(deepcopy(graph['edges'][0]))
    sources = {item['id']: item for item in evidence()['sources']}

    with pytest.raises(CodexError, match='duplicate relationships'):
        scheme._validate_graph(graph, 'focused', sources)


def test_conflicting_general_duplicates_preserve_the_validated_saved_graph(tmp_path, monkeypatch):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='Project'))
        db.commit()
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: evidence())

    class Manager:
        result = output()

        def generate_brief(self, prompt, schema):
            return json.dumps(self.result)

    manager = Manager()
    edges = manager.result['architecture']['edges']
    edges.append(deepcopy(edges[0]))
    saved = scheme.refresh_scheme(engine, 1, manager)
    assert saved['architecture']['edges'] == [edges[0]]

    edges[1]['status'] = 'observed'
    with pytest.raises(CodexError, match='duplicate relationships'):
        scheme.refresh_scheme(engine, 1, manager)
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1) == saved
        assert len(list(db.scalars(select(GenerationRevision)))) == 1
    engine.dispose()


def test_deterministic_mermaid_escapes_labels_and_uses_fixed_syntax():
    result = output()
    result['architecture']['nodes'][0]['label'] = '"]\nclick x "javascript:alert(1)"<script>%%{init: {}}'
    graph = scheme.validate_output(json.dumps(result), evidence())[0]
    mermaid = graph['mermaid']
    assert 'javascript:' not in mermaid
    assert '<script>' not in mermaid
    assert '%%{' not in mermaid
    assert '" ]' not in mermaid
    assert '#34;' in mermaid and '#10;' in mermaid
    assert '(proposed)' not in mermaid  # Parentheses are escaped too.
    assert 'proposed' in mermaid and 'uncertain' in mermaid and '-.->' in mermaid
    graph['nodes'].reverse()
    assert scheme.render_mermaid(graph) == mermaid


def test_workflow_decisions_render_as_diamonds():
    result = output()
    stage = {**node('choose'), 'type': 'decision', 'label': 'Which backend?'}
    result['workflow']['nodes'] = [stage]
    graph = scheme.validate_output(json.dumps(result), evidence())[1]
    assert '{"Which backend#63; #40;observed#41;"}' in graph['mermaid']


@pytest.mark.parametrize('focus, guidance', [('balanced', 'Use code for implemented relationships'),
    ('code', 'Prioritize inspected entry points'), ('sessions', 'Prioritize decisions, rationale')])
def test_generation_calls_once_and_preserves_saved_snapshot_on_failure(tmp_path, monkeypatch, focus, guidance):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add_all([Project(name='One'), Project(name='Two')])
        db.commit()
    gathered = []

    def collect(engine, project_id, _limits):
        gathered.append(project_id)
        inspected = evidence()
        inspected['dependency_inventory'] = {
            'dependencies': [*inspected['dependencies'], {'id': 'dep:local-only', 'name': 'local-only',
                'constraint': '', 'category': 'import:python', 'source_ids': ['dependency:local-only'], 'purpose': ''}],
            'sources': [{'id': 'dependency:local-only', 'label': 'local.py', 'text': 'import local_only',
                         'provenance': 'Python import'}],
            'coverage': {'files_total': 2, 'files_scanned': 2, 'limitations': []},
        }
        return inspected

    monkeypatch.setattr(scheme, 'collect_evidence', collect)

    class Manager:
        calls = 0
        raw = json.dumps(output())
        generation_metadata = {'account': 'test', 'model': 'mock', 'effort': 'low'}

        def generate_brief(self, prompt, schema):
            self.calls += 1
            usage = begin_model_request('scheme-thread')
            usage.bind_turn('scheme-turn')
            usage.record({'threadId': 'scheme-thread', 'turnId': 'scheme-turn',
                          'tokenUsage': {'total': {'totalTokens': 100}}})
            if self.calls == 1:
                assert prompt.startswith(guidance)
            assert 'primary end-to-end' in prompt
            assert 'Do not substitute the workflow for generating this Scheme' in prompt
            # Prompt contract only: semantic diagram quality is evaluated with real generation.
            assert 'Architecture shows software responsibilities and interfaces' in prompt
            assert 'where responsibility passes to an external system' in prompt
            assert 'where a configuration, mode, or policy first affects' in prompt
            assert 'show its condition and supported outcome paths' in prompt
            assert 'project-capability level' in prompt
            assert 'domain-language labels supported by the evidence' in prompt
            assert 'represent their purpose rather than giving each command a node' in prompt
            assert 'Preserve documented domain purposes of analysis and visualization' in prompt
            assert 'archived, backup, example, or experimental files' in prompt
            assert 'Lack of validation evidence alone is not a reason to label an implementation experimental' in prompt
            assert 'Keep exact parameter values and calculations in cited evidence unless essential' in prompt
            assert 'static' in prompt and 'runtime correctness' in prompt
            assert 'Preserve conflicts' in prompt
            assert 'Do not use tools' in prompt
            assert 'local-only' not in prompt
            assert schema['properties']['architecture']['properties']['nodes']['maxItems'] == 20
            assert schema['properties']['architecture']['properties']['nodes']['items']['properties']['source_ids']['items']['enum'] == ['file:api.py', 'discussion:1']
            return self.raw

    manager = Manager()
    saved = scheme.refresh_scheme(engine, 1, manager, focus=focus)
    assert saved['focus'] == focus
    assert gathered == [1] and manager.calls == 1
    assert saved['diagnostics']['ai_requests'] == 1
    assert saved['diagnostics']['model_requests'] == 1
    assert saved['diagnostics']['token_usage']['total_tokens'] == 100
    assert saved['sources'] == evidence()['sources']
    assert saved['coverage']['partial']
    assert saved['generation'] == manager.generation_metadata
    saved_inventory = saved['dependency_inventory']['dependencies']
    assert [item['name'] for item in saved_inventory] == ['fastapi', 'local-only']
    assert saved_inventory[0]['purpose'] == 'Serves the application API.'
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1) == saved
        assert scheme.read_scheme(db, 2) is None
    manager.raw = '{broken'
    with pytest.raises(CodexError, match='invalid JSON'):
        scheme.refresh_scheme(engine, 1, manager)
    invalid = output()
    invalid['architecture']['explanation'] = 'Invalid Unicode \ud800'
    manager.raw = json.dumps(invalid)
    failed_focus = 'code' if focus != 'code' else 'sessions'
    with pytest.raises(CodexError, match='invalid text'):
        scheme.refresh_scheme(engine, 1, manager, focus=failed_focus)
    assert manager.calls == 3  # No automatic repair/retry.
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1) == saved
        assert scheme.progress.read(1, 'scheme', engine)['latest_attempt']['settings']['scheme_focus'] == failed_focus
        revisions = list(db.scalars(select(GenerationRevision)))
        assert len(revisions) == 1 and revisions[0].kind == 'scheme'
        assert revisions[0].snapshot == saved
    engine.dispose()


def test_economy_scheme_uses_overviews_as_guides_to_original_citations(tmp_path, monkeypatch):
    from backend.app.generation_profiles import get_generation_profile
    from backend.app.integrations.codex import archive
    from backend.app.integrations.codex.knowledge_profiles import use_knowledge_profile

    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='One'))
        db.commit()
    inspected = evidence()
    inspected['sources'][1]['provenance'] = 'Codex conversation'
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: inspected)
    original = {'id': 'codex:original', 'label': 'Old discussion', 'text': 'Try backend B.', 'session_id': 7}
    monkeypatch.setattr(archive, 'conversation_overviews', lambda *_: (
        [{'text': 'The user proposed backend B.', 'sources': [original]}], ['One cached overview.']))

    class Manager:
        def generate_brief(self, prompt, schema):
            payload = json.loads(prompt.split('\n', 1)[1])
            assert payload['conversation_overviews'] == [
                {'text': 'The user proposed backend B.', 'source_ids': ['codex:original']}]
            assert [source['id'] for source in payload['sources']] == ['file:api.py', 'codex:original']
            assert payload['sources'][-1]['text'] == original['text']
            assert payload['dependencies'] == inspected['dependencies']
            return json.dumps(output()).replace('discussion:1', 'codex:original')

    with use_knowledge_profile(get_generation_profile('economy')):
        saved = scheme.refresh_scheme(engine, 1, Manager())
    assert saved['coverage']['overview_freshness_unknown'] is True
    assert saved['fingerprint'] == inspected['fingerprint']
    assert saved['architecture']['nodes'][1]['source_ids'] == ['codex:original']
    engine.dispose()


def test_economy_scheme_preserves_local_archive_warning_at_package_limit(tmp_path, monkeypatch):
    from backend.app.generation_profiles import get_generation_profile
    from backend.app.integrations.codex import archive
    from backend.app.integrations.codex.knowledge_profiles import use_knowledge_profile

    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='One'))
        db.commit()
    inspected = evidence()
    limit = scheme.DEFAULT_SCHEME_PACKAGE_CHARS
    inspected['coverage'].update(partial=False, inspection_policy={'max_package_chars': limit})
    package = {key: inspected[key] for key in ('sources', 'dependencies', 'tree', 'coverage')}
    inspected['sources'][0]['text'] += 'x' * (limit - len(json.dumps(package, ensure_ascii=False)))
    assert len(json.dumps(package, ensure_ascii=False)) == limit
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: inspected)
    warning = 'Conversation summary coverage is partial: 1 batch omitted after citation validation failed.'
    original = {'id': 'codex:original', 'label': 'Old discussion', 'text': 'Try backend B.', 'session_id': 7}
    monkeypatch.setattr(archive, 'conversation_overviews', lambda *_: (
        [{'text': 'The user proposed backend B.', 'sources': [original]}], ['Batch counts.', warning]))

    class Manager:
        def generate_brief(self, prompt, schema):
            serialized = prompt.split('\n', 1)[1]
            assert len(serialized) == limit
            assert json.loads(serialized) == package
            return json.dumps(output())

    with use_knowledge_profile(get_generation_profile('economy')):
        saved = scheme.refresh_scheme(engine, 1, Manager())
    assert saved['coverage']['partial'] is True
    assert saved['coverage']['conversation_overview_points'] == 0
    assert warning in saved['coverage']['limitations']
    assert warning not in inspected['coverage']['limitations']
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1)['coverage'] == saved['coverage']
    engine.dispose()


def test_bounds_and_missing_evidence_do_not_call_codex(tmp_path, monkeypatch):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='One'))
        db.commit()
    class Manager:
        def generate_brief(self, *args):
            pytest.fail('No Codex call should happen.')
    item = evidence()
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *args: item)
    item['sources'] = []
    with pytest.raises(CodexError, match='No project evidence'):
        scheme.refresh_scheme(engine, 1, Manager())
    item['sources'] = evidence()['sources']
    item['sources'][0]['text'] = 'x' * scheme.MAX_INPUT_CHARS
    with pytest.raises(CodexError, match='input limit'):
        scheme.refresh_scheme(engine, 1, Manager())
    # Serialized evidence above the selected cap must fail even when the
    # maximum prompt size still has room for it.
    item['coverage']['inspection_policy'] = {'max_package_chars': 180_000}
    item['sources'][0]['text'] = 'x' * 180_001
    with pytest.raises(CodexError, match='input limit'):
        scheme.refresh_scheme(engine, 1, Manager())
    engine.dispose()


def knowledge_evidence():
    result = evidence()
    originals = ['knowledge:original:proposal', 'knowledge:original:acceptance']
    result['sources'].extend([
        {'id': originals[0], 'label': 'Original proposal', 'text': 'Use the replacement backend.',
         'provenance': 'published Knowledge original evidence', 'content_hash': 'proposal', 'role': 'assistant'},
        {'id': originals[1], 'label': 'Original acceptance', 'text': 'Yes, adopt that backend.',
         'provenance': 'published Knowledge original evidence', 'content_hash': 'acceptance', 'role': 'user'},
        {'id': 'knowledge:item:choice', 'label': 'Accepted design choice',
         'text': 'AGREED: Use the replacement backend. Implementation is not established.',
         'provenance': 'published Knowledge interpretation', 'content_hash': 'choice',
         'supporting_source_ids': originals},
    ])
    result['knowledge_context'] = {'publication_id': 'published-one', 'included_items': 1,
                                   'available_items': 1, 'omitted_items': 0}
    return result


@pytest.mark.parametrize('collection', ['nodes', 'edges', 'dependencies'])
def test_knowledge_citations_require_original_evidence_in_each_claim(collection):
    result = output()
    target = (result['dependencies'] if collection == 'dependencies'
              else result['architecture'][collection])[0]
    target['source_ids'] = ['knowledge:item:choice']
    with pytest.raises(CodexError, match='original evidence alongside Knowledge'):
        scheme.validate_output(json.dumps(result), knowledge_evidence())
    target['source_ids'].extend(['knowledge:original:proposal', 'knowledge:original:acceptance'])
    architecture, _, dependencies = scheme.validate_output(json.dumps(result), knowledge_evidence())
    refs = (dependencies[0]['purpose_source_ids'] if collection == 'dependencies'
            else architecture[collection][0]['source_ids'])
    assert refs == target['source_ids']


@pytest.mark.parametrize('supporting', [None, [], ['missing'], ['knowledge:item:choice'],
                                      ['knowledge:original:proposal'] * 2])
def test_knowledge_interpretations_without_valid_original_support_are_rejected(supporting):
    context = knowledge_evidence()
    context['sources'][-1]['supporting_source_ids'] = supporting
    result = output()
    result['architecture']['nodes'][1]['source_ids'] = ['knowledge:item:choice', 'knowledge:original:proposal']
    with pytest.raises(CodexError, match='Knowledge without valid original evidence'):
        scheme.validate_output(json.dumps(result), context)


def test_knowledge_support_respects_six_reference_limit():
    context = knowledge_evidence()
    derived = context['sources'][-1]
    supporting = [f'original:{index}' for index in range(5)]
    context['sources'].extend({'id': identifier, 'provenance': 'published Knowledge original evidence'}
                              for identifier in supporting)
    derived['supporting_source_ids'] = supporting
    result = output()
    target = result['architecture']['nodes'][1]
    target['source_ids'] = ['knowledge:item:choice', *supporting]
    assert len(scheme.validate_output(json.dumps(result), context)[0]['nodes'][1]['source_ids']) == 6
    target['source_ids'].append('file:api.py')
    with pytest.raises(CodexError, match='1–6'):
        scheme.validate_output(json.dumps(result), context)


def test_knowledge_publication_is_in_prompt_and_saved_with_scheme_atomically(tmp_path, monkeypatch):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='One'))
        db.commit()
    context = knowledge_evidence()
    omissions = {'total': 1, 'files': [{'path': 'local-only.py', 'reason': 'source_output_budget'}]}
    context['coverage']['file_omissions'] = omissions
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *args: context)

    class Manager:
        calls = 0
        raw = json.dumps(output())
        generation_metadata = {'model': 'mock'}

        def generate_brief(self, prompt, schema):
            self.calls += 1
            assert json.dumps(context['knowledge_context']['publication_id']) in prompt
            assert 'local-only.py' not in prompt
            assert 'also include ALL its supporting_source_ids' in prompt
            assert 'AGREED does not establish implementation' in prompt
            assert 'When evidence_selection_partial is true' in prompt
            assert 'do not assume omitted references establish a claim' in prompt
            assert 'historical evidence, not currently verified source material' in prompt
            assert 'Respect source_state and evidence-availability limitations' in prompt
            assert 'Rejected or superseded knowledge is historical context' in prompt
            assert 'unpublished previews are not included' in prompt
            return self.raw

    manager = Manager()
    saved = scheme.refresh_scheme(engine, 1, manager)
    assert saved['knowledge_context'] == context['knowledge_context']
    assert saved['coverage']['file_omissions'] == omissions
    assert manager.calls == 1
    context['knowledge_context']['publication_id'] = 'published-two'
    manager.raw = '{broken'
    with pytest.raises(CodexError, match='invalid JSON'):
        scheme.refresh_scheme(engine, 1, manager)
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1)['knowledge_context']['publication_id'] == 'published-one'
        revisions = list(db.scalars(select(GenerationRevision)))
        assert len(revisions) == 1
        assert revisions[0].snapshot['knowledge_context']['publication_id'] == 'published-one'
    engine.dispose()


def test_knowledge_followup_checks_publication_at_start_and_commit(tmp_path, monkeypatch):
    engine, _ = initialize(tmp_path)
    old_scheme = {'generated_at': 'earlier'}
    with Session(engine) as db:
        db.add(Project(id=1, name='One'))
        db.flush()
        db.add(ProjectKnowledge(project_id=1, snapshot={'publication_id': 'published-one'}))
        db.add(ProjectScheme(project_id=1, snapshot=old_scheme))
        db.commit()
    context = knowledge_evidence()
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *args: context)

    class Manager:
        calls = 0
        generation_metadata = {'model': 'mock'}

        def generate_brief(self, prompt, schema):
            self.calls += 1
            if self.calls == 1:
                with Session(engine) as db:
                    db.get(ProjectKnowledge, 1).snapshot = {'publication_id': 'published-two'}
                    db.commit()
            return json.dumps(output())

    manager = Manager()
    with pytest.raises(CodexError, match='Knowledge changed'):
        scheme.refresh_scheme(engine, 1, manager, expected_publication_id='other-publication')
    assert manager.calls == 0
    with pytest.raises(CodexError, match='Knowledge changed'):
        scheme.refresh_scheme(engine, 1, manager, expected_publication_id='published-one')
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1) == old_scheme
        assert db.scalar(select(GenerationRevision)) is None
    context['knowledge_context']['publication_id'] = 'published-two'
    saved = scheme.refresh_scheme(engine, 1, manager, expected_publication_id='published-two')
    assert saved['knowledge_context']['publication_id'] == 'published-two'
    engine.dispose()


def test_legacy_scheme_unicode_is_readable_without_altering_persisted_result(tmp_path):
    engine, _ = initialize(tmp_path)
    legacy = {'architecture': {'explanation': 'Displayable text with \ud800'},
              'coverage': {'file_omissions': {'files': [{'path': 'path-with-\udcff.py'}, {'path': 'valid.py'}]}}}
    with Session(engine) as db:
        db.add(Project(id=1, name='One'))
        db.flush()
        db.add(ProjectScheme(project_id=1, snapshot=legacy))
        db.commit()
        shown = scheme.read_scheme(db, 1)
        assert shown['architecture']['explanation'].endswith('\ufffd')
        assert shown['coverage']['file_omissions']['files'] == [{'path': 'valid.py'}]
        assert json.loads(JSONResponse(shown).body) == shown
        assert db.get(ProjectScheme, 1).snapshot == legacy
    engine.dispose()


@pytest.mark.parametrize('repair', [
    'covered', 'nodes_only', 'omitted', 'invalid', 'degraded', 'expired', 'provider_error', 'cancelled',
])
def test_index_handoff_gets_one_targeted_retry(tmp_path, monkeypatch, repair):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='Search'))
        db.commit()
    inspected = evidence()
    inspected['sources'] += [
        {'id': 'migration', 'path': 'migrations/index.py', 'provenance': 'observed in code',
         'label': 'Index migration',
         'text': 'L1: CREATE VIRTUAL TABLE doc_fts USING fts5\n'
                 'L2: CREATE TRIGGER index_doc AFTER INSERT ON docs: INSERT INTO doc_fts'},
        {'id': 'query', 'path': 'query.py', 'provenance': 'observed in code',
         'label': 'Runtime query', 'text': 'L8: SELECT FROM doc_fts WHERE doc_fts MATCH'},
        {'id': 'internal', 'path': 'internal.py', 'provenance': 'observed in code',
         'label': 'Internal queries', 'text': 'L5: SELECT FROM doc_fts WHERE doc_fts MATCH\n'
         'L8: SELECT FROM other_fts WHERE other_fts MATCH'},
    ]
    inspected['route_query_paths'] = ['query.py']
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: deepcopy(inspected))
    clock = [1000]
    if repair == 'nodes_only':
        monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_EDGES', '0')
    if repair == 'expired':
        monkeypatch.setenv('PROJECTHUB_GENERATION_BUDGET', '60')
        monkeypatch.setattr(progress.time, 'monotonic', lambda: clock[0])
    prompts = []

    class Manager:
        def generate_brief(self, prompt, schema):
            prompts.append(prompt)
            graph = output()
            if repair == 'nodes_only':
                graph['architecture']['edges'] = []
                assert schema['properties']['workflow']['properties']['edges']['maxItems'] == 0
            if len(prompts) > 1:
                if repair == 'provider_error':
                    raise CodexError('Provider is temporarily unavailable.')
                if repair == 'cancelled':
                    raise progress.GenerationCancelled()
                if repair in {'covered', 'degraded', 'nodes_only'}:
                    graph['workflow']['nodes'] = [
                        {**node('find', refs=['migration', 'query']), 'type': 'operation'},
                    ]
                if repair == 'degraded':
                    graph['architecture'].update(nodes=[], edges=[])
                if repair == 'expired':
                    clock[0] += 31
                    progress.check_cancelled()
                if repair == 'invalid':
                    graph['architecture']['edges'][0]['target'] = 'missing'
            return json.dumps(graph)

    if repair == 'cancelled':
        with pytest.raises(progress.GenerationCancelled):
            scheme.refresh_scheme(engine, 1, Manager())
        assert len(prompts) == 2
        with Session(engine) as db:
            assert scheme.read_scheme(db, 1) is None
        engine.dispose()
        return

    saved = scheme.refresh_scheme(engine, 1, Manager())
    assert len(prompts) == saved['diagnostics']['ai_requests'] == 2
    assert '["migration", "query"]' in prompts[-1]
    warning = any('did not fully cite' in value for value in saved['coverage']['limitations'])
    assert warning == (repair not in {'covered', 'nodes_only'})
    rewrite_warning = any('optional indexing rewrite failed' in value for value in saved['coverage']['limitations'])
    assert rewrite_warning == (repair in {'invalid', 'expired', 'provider_error'})
    if repair == 'nodes_only':
        assert 'If an edge cannot fit, describe the handoff' in prompts[-1]
        assert not saved['architecture']['edges'] and not saved['workflow']['edges']
    else:
        assert saved['architecture']['edges'][0]['target'] == 'replacement'
    with Session(engine) as db:
        assert scheme.read_scheme(db, 1) == saved
    engine.dispose()


@pytest.mark.parametrize('description,covered', [
    ('The trigger populates doc_fts. Query doc_fts for documents.', True),
    ('The trigger populates doc_fts. Do not query doc_fts.', False),
    ('The trigger populates doc_fts. Never query this index.', False),
    ('The trigger populates doc_fts. The index is not queried.', False),
    ('The trigger populates doc_fts. Queries to doc_fts are disabled.', False),
    ('The trigger populates doc_fts. Querying this index is not supported.', False),
    ('The trigger populates doc_fts. Querying doc_fts isn’t supported.', False),
    ('The trigger populates doc_fts. Searching this index is no longer available.', False),
    ('Query doc_fts. The trigger no longer writes to doc_fts.', False),
    ('The trigger populates doc_fts. Querying this index is supported.', True),
    ('The trigger populates doc_fts. Querying doc_fts is not only supported but recommended.', True),
    ('Populate doc_fts. Query doc_fts and return only matching records.', True),
])
def test_index_citations_do_not_cover_denied_handoffs(description, covered):
    pair = ('migration', 'query')
    workflow = {'nodes': [{**node('search', refs=list(pair)), 'label': 'Query doc_fts',
                           'type': 'operation', 'description': description}], 'edges': []}
    assert scheme._missing_index_workflows(workflow, {pair: {'doc_fts'}}) == ([] if covered else [pair])


def test_index_handoff_coverage_checks_the_edge_and_its_endpoints():
    pair = ('migration', 'query')
    workflow = {'nodes': [
        {**node('write', refs=[pair[0]]), 'label': 'Populate doc_fts', 'description': 'A trigger updates doc_fts.'},
        {**node('read', refs=[pair[1]]), 'label': 'Read reports', 'description': 'The dashboard displays reports.'},
    ], 'edges': [{'source': 'write', 'target': 'read', 'status': 'observed', 'source_ids': [pair[1]],
                  'label': 'Never query this index.'}]}
    assert scheme._missing_index_workflows(workflow, {pair: {'doc_fts'}}) == [pair]
    workflow['edges'][0]['label'] = 'Query doc_fts'
    assert scheme._missing_index_workflows(workflow, {pair: {'doc_fts'}}) == []


@pytest.mark.parametrize('repair_node', ['item0', 'item1', 'item2', 'item3', 'foreign-node'])
def test_large_index_retry_adds_only_verified_pair_citations(tmp_path, monkeypatch, repair_node):
    engine, _ = initialize(tmp_path)
    with Session(engine) as db:
        db.add(Project(name='Large Scheme'))
        db.commit()
    inspected = evidence()
    refs = [f'file:project/{"nested_component_" * 7}module_{i}.py' for i in range(6)]
    pair = ('migration', 'query')
    inspected['sources'] += [{'id': ref, 'text': 'Inspected code.', 'path': ref,
                             'provenance': 'observed in code'} for ref in refs]
    inspected['sources'] += [
        {'id': pair[0], 'path': 'migrations/index.py', 'provenance': 'observed in code',
         'text': 'L1: CREATE VIRTUAL TABLE doc_fts USING fts5\n'
                 'L2: CREATE TRIGGER index_doc AFTER INSERT ON docs: INSERT INTO doc_fts'},
        {'id': pair[1], 'path': 'query.py', 'provenance': 'observed in code',
         'text': 'L8: SELECT FROM doc_fts WHERE doc_fts MATCH'},
    ]
    monkeypatch.setattr(scheme, 'collect_evidence', lambda *_: deepcopy(inspected))
    monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_NODES', '60')
    monkeypatch.setenv('PROJECTHUB_SCHEME_MAX_EDGES', '120')
    response = output()
    for kind, node_type in (('architecture', 'service'), ('workflow', 'operation')):
        response[kind]['nodes'] = [{**node(f'item{i}', refs=refs if i else refs[:4]), 'type': node_type}
                                   for i in range(60)]
        response[kind]['edges'] = [
            {'source': f'item{left}', 'target': f'item{right}', 'type': 'feeds', 'label': '',
             'status': 'observed', 'source_ids': refs}
            for left, right in islice(permutations(range(60), 2), 120)
        ]
    response['workflow']['nodes'][0].update(
        label='Search indexed documents', description='A trigger populates doc_fts. Query doc_fts for matching documents.')
    response['workflow']['nodes'][1].update(
        label='Activity log', description='Display the name doc_fts while users update and search logs by timestamp.',
        source_ids=refs[:4])
    response['workflow']['nodes'][2].update(
        label='Query doc_fts', description='A trigger populates doc_fts. Never query this index.',
        source_ids=refs[:4])
    response['workflow']['nodes'][3].update(
        label='Query doc_fts', description='A trigger populates doc_fts. Querying this index is not supported.',
        source_ids=refs[:4])
    raw = json.dumps(response, separators=(',', ':'))
    assert scheme.MAX_INPUT_CHARS < len(raw) < scheme._graph_response_limit(60, 120, diagrams=2)
    prompts = []

    class Manager:
        def generate_brief(self, prompt, schema):
            prompts.append(prompt)
            if len(prompts) == 1:
                return raw
            assert set(schema['properties']) == {'additions'}
            assert len(prompt) < scheme.MAX_INPUT_CHARS
            assert '"missing_index_pairs":[["migration","query"]]' in prompt
            assert schema['properties']['additions']['items']['properties']['node_id']['enum'] == ['item0']
            return json.dumps({'additions': [{'node_id': repair_node, 'pair_index': 0}]})

    try:
        saved = scheme.refresh_scheme(engine, 1, Manager())
        assert len(prompts) == saved['diagnostics']['ai_requests'] == 2
        architecture, workflow, dependencies = scheme.validate_output(raw, inspected, max_nodes=60, max_edges=120)
        assert saved['architecture'] == architecture and saved['dependencies'] == dependencies
        assert scheme.preserves_graph(workflow, saved['workflow'])
        remaining = scheme._missing_index_workflows(saved['workflow'], {pair: {'doc_fts'}})
        assert remaining == ([] if repair_node == 'item0' else [pair])
        if repair_node != 'item0':
            assert saved['workflow'] == workflow
    finally:
        engine.dispose()
