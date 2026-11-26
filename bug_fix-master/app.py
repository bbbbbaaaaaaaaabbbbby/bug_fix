from contextlib import closing
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
DB_PATH = 'tasks.db'

MAX_PER_PAGE = 100
TITLE_MAX = 200
DESC_MAX = 2000


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            priority INTEGER DEFAULT 1,
            completed INTEGER DEFAULT 0,
            created_at TEXT
        )''')
        count = c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        if count == 0:
            now = datetime.now(timezone.utc).isoformat()
            c.executemany(
                "INSERT INTO tasks (title, description, priority, completed, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                [
                    ("Купить молоко", "2 литра", 1, 0, now),
                    ("Позвонить маме", "", 2, 0, now),
                    ("Сдать отчёт", "до пятницы", 3, 1, now),
                ],
            )
        conn.commit()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_pagination():
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
    except (TypeError, ValueError):
        raise ValueError("page и per_page должны быть целыми числами")
    if page < 1:
        raise ValueError("page должен быть целым числом >= 1")
    if per_page < 1:
        raise ValueError("per_page должен быть целым числом >= 1")
    return page, min(per_page, MAX_PER_PAGE)


def status_filter(status):
    if status == 'active':
        return "completed = 0"
    if status == 'completed':
        return "completed = 1"
    return None


def like_pattern(q):
    escaped = q.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return '%' + escaped + '%'


def clean_title(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("title не может быть пустым")
    value = value.strip()
    if len(value) > TITLE_MAX:
        raise ValueError(f"title длиннее {TITLE_MAX} символов")
    return value


def clean_completed(value):
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int) and value in (0, 1):
        return value
    if isinstance(value, str) and value in ('0', '1'):
        return int(value)
    raise ValueError("completed должен быть 0 или 1")


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    status = request.args.get('status', 'all')
    try:
        page, per_page = get_pagination()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    where = status_filter(status)
    query = "SELECT * FROM tasks"
    if where:
        query += " WHERE " + where
    query += " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?"

    with closing(get_db()) as conn:
        rows = conn.execute(query, (per_page, (page - 1) * per_page)).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route('/api/tasks/search', methods=['GET'])
def search_tasks():
    q = request.args.get('q', '')
    status = request.args.get('status', 'all')
    try:
        page, per_page = get_pagination()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    conditions = ["title LIKE ? ESCAPE '\\'"]
    params = [like_pattern(q)]
    where = status_filter(status)
    if where:
        conditions.append(where)
    query = ("SELECT * FROM tasks WHERE " + " AND ".join(conditions)
             + " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?")
    params += [per_page, (page - 1) * per_page]

    with closing(get_db()) as conn:
        rows = conn.execute(query, params).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route('/api/tasks', methods=['POST'])
def create_task():
    data = request.get_json(silent=True) or {}
    try:
        title = clean_title(data.get('title', ''))
        description = data.get('description', '')
        if not isinstance(description, str):
            raise ValueError("description должен быть строкой")
        description = description.strip()
        if len(description) > DESC_MAX:
            raise ValueError(f"description длиннее {DESC_MAX} символов")
        priority = data.get('priority', 1)
        if isinstance(priority, bool) or not isinstance(priority, int) or priority not in (1, 2, 3):
            raise ValueError("priority должен быть 1, 2 или 3")
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    created_at = datetime.now(timezone.utc).isoformat()
    with closing(get_db()) as conn:
        c = conn.cursor()
        c.execute(
            "INSERT INTO tasks (title, description, priority, created_at) "
            "VALUES (?, ?, ?, ?)",
            (title, description, priority, created_at),
        )
        conn.commit()
        task_id = c.lastrowid
    return jsonify({"id": task_id, "message": "created"}), 201


@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    fields, params = [], []
    try:
        if 'completed' in data:
            fields.append("completed = ?")
            params.append(clean_completed(data['completed']))
        if 'title' in data:
            fields.append("title = ?")
            params.append(clean_title(data['title']))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if not fields:
        return jsonify({"error": "нет полей для обновления"}), 400

    params.append(task_id)
    with closing(get_db()) as conn:
        c = conn.cursor()
        c.execute("UPDATE tasks SET " + ", ".join(fields) + " WHERE id = ?", params)
        conn.commit()
        if c.rowcount == 0:
            return jsonify({"error": "задача не найдена"}), 404
    return jsonify({"message": "updated"})


@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    with closing(get_db()) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        if c.rowcount == 0:
            return jsonify({"error": "задача не найдена"}), 404
    return jsonify({"message": "deleted"})


@app.route('/api/stats', methods=['GET'])
def stats():
    with closing(get_db()) as conn:
        c = conn.cursor()
        total = c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        completed = c.execute("SELECT COUNT(*) FROM tasks WHERE completed = 1").fetchone()[0]
    rate = round(completed / total * 100, 1) if total > 0 else 0.0
    return jsonify({
        "total": total,
        "completed": completed,
        "active": total - completed,
        "rate": rate,
    })


@app.errorhandler(sqlite3.Error)
def handle_db_error(e):
    app.logger.exception("Ошибка БД")
    return jsonify({"error": "внутренняя ошибка базы данных"}), 500


@app.errorhandler(404)
def handle_404(e):
    if request.path.startswith('/api/'):
        return jsonify({"error": "ресурс не найден"}), 404
    return e


init_db()

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1', port=5000)