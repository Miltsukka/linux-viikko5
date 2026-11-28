from unittest.mock import patch

import pytest

from app import create_app


@pytest.fixture
def app():
    return create_app({'TESTING': True, 'SECRET_KEY': 'test-only', 'VERSION': 'a' * 40})


def test_health(app):
    response = app.test_client().get('/viikko5/health')
    assert response.status_code == 200
    assert response.json == {'sha': 'a' * 40}


def test_chat_saves_reply(app):
    with patch('app.load_messages', return_value=[]), \
         patch('app.model_reply', return_value='Hello!') as model, \
         patch('app.save_exchange') as save:
        response = app.test_client().post('/viikko5/api/chat', json={'message': 'Hi'})
    assert response.json == {'reply': 'Hello!'}
    model.assert_called_once_with([], 'Hi')
    assert save.call_args.args[1:] == ('Hi', 'Hello!')


def test_blank_message(app):
    with patch('app.model_reply') as model:
        response = app.test_client().post('/viikko5/api/chat', json={'message': ' '})
    assert response.status_code == 400
    model.assert_not_called()


def test_history_and_isolation(app):
    first, second = app.test_client(), app.test_client()
    records = {}

    def save(sid, prompt, reply):
        records[sid] = [{'role': 'user', 'content': prompt},
                        {'role': 'assistant', 'content': reply}]

    with patch('app.load_messages', side_effect=lambda sid: records.get(sid, [])), \
         patch('app.model_reply', return_value='Mock answer'), \
         patch('app.save_exchange', side_effect=save):
        first.get('/viikko5/')
        first.post('/viikko5/api/chat', json={'message': 'Private test'})
        assert b'Private test' in first.get('/viikko5/').data
        assert b'Private test' not in second.get('/viikko5/').data


def test_static_and_documentation(app):
    client = app.test_client()
    with patch('app.load_messages', return_value=[]):
        page = client.get('/viikko5/').data
    assert b'/viikko5/static/style.css' in page
    assert b'/viikko5/api/chat' in page
    assert client.get('/viikko5/static/style.css').status_code == 200
    assert client.get('/viikko5/documentation/').status_code == 200


def test_ci_failure():
    assert False
