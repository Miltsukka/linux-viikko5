import os
import secrets
from pathlib import Path

import pymysql
import requests
from flask import Flask, jsonify, render_template, request, session

BASE = Path(__file__).resolve().parent


def connect_db():
    return pymysql.connect(
        unix_socket=os.environ['DB_SOCKET'], user=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'], database=os.environ['DB_NAME'],
        charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
    )


def load_messages(sid):
    with connect_db() as db, db.cursor() as cur:
        cur.execute('SELECT role, content FROM messages WHERE session_id=%s '
                    'ORDER BY id DESC LIMIT 100', (sid,))
        return list(reversed(cur.fetchall()))


def save_exchange(sid, prompt, reply):
    with connect_db() as db:
        with db.cursor() as cur:
            cur.executemany('INSERT INTO messages (session_id, role, content) '
                            'VALUES (%s, %s, %s)',
                            [(sid, 'user', prompt), (sid, 'assistant', reply)])
        db.commit()


def model_reply(history, prompt):
    response = requests.post(
        os.environ.get('OLLAMA_URL', 'http://127.0.0.1:11434') + '/api/chat',
        json={'model': os.environ.get('OLLAMA_MODEL', 'qwen2.5:0.5b'),
              'messages': history[-8:] + [{'role': 'user', 'content': prompt}],
              'stream': False, 'options': {'num_ctx': 1024, 'num_predict': 100}},
        timeout=120,
    )
    response.raise_for_status()
    answer = response.json()['message']['content'].strip()
    if not answer:
        raise ValueError('Empty model reply')
    return answer


def create_app(config=None):
    app = Flask(__name__, static_url_path='/viikko5/static')
    version = BASE / 'VERSION'
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY'),
        VERSION=version.read_text().strip() if version.exists() else 'development',
        SESSION_COOKIE_NAME='week5_session', SESSION_COOKIE_PATH='/viikko5/',
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        MAX_CONTENT_LENGTH=16384,
    )
    if config:
        app.config.update(config)
    if not app.secret_key:
        raise RuntimeError('Configure the application secret on the server')

    def session_id():
        if 'sid' not in session:
            session['sid'] = secrets.token_hex(24)
        return session['sid']

    @app.get('/viikko5/')
    def index():
        return render_template('index.html', messages=load_messages(session_id()))

    @app.post('/viikko5/api/chat')
    def chat():
        data = request.get_json(silent=True)
        prompt = data.get('message') if isinstance(data, dict) else None
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 1000:
            return jsonify(error='Enter a message of 1–1000 characters.'), 400
        prompt = prompt.strip()
        sid = session_id()
        try:
            reply = model_reply(load_messages(sid), prompt)
            save_exchange(sid, prompt, reply)
        except (requests.RequestException, pymysql.MySQLError, ValueError, KeyError):
            app.logger.warning('Chat request failed', exc_info=True)
            return jsonify(error='Chat is temporarily unavailable. Please try again.'), 503
        return jsonify(reply=reply)

    @app.get('/viikko5/health')
    def health():
        response = jsonify(sha=app.config['VERSION'])
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.get('/viikko5/documentation/')
    def documentation():
        evidence = (BASE / 'evidence.txt').read_text(encoding='utf-8')
        return render_template('documentation.html', evidence=evidence)

    return app
