# bug_fix
neuro-slop
файлы находятся на ветке master

## 1. Реестр дефектов

| ID  | Файл / место                        | Критичность    | Суть                                                            |
| --- | ----------------------------------- | -------------- | --------------------------------------------------------------- |
| B1  | `app.py` → `get_tasks`              | Высокая        | Фильтры `active`/`completed` перевёрнуты *(BUG 1a/1b)*             |
| B2  | `app.py` → `get_tasks`              | Высокая        | `LIMIT {per_page - 1}` — off-by-one *(BUG 2)*                      |
| B3  | `app.py` → `search_tasks`           | **Критическая** | SQL-инъекция через f-строку *(BUG 3)*                             |
| B4  | `app.py` → `create_task`            | Высокая        | Нет валидации `title`, `description`, `priority` *(BUG 4)*         |
| B5  | `app.py` → `create_task`            | Низкая         | `200` вместо `201 Created` *(BUG 5)*                               |
| B6  | `app.py` → `update_task`            | **Критическая** | `UPDATE` без `WHERE` — портит всю таблицу *(BUG 6)*               |
| B7  | `app.py` → `update_task`            | Высокая        | `completed` не валидируется (в INTEGER пишется текст)              |
| B8  | `app.py` → `update_task`            | Средняя        | Нет `404` для чужого id и `400` для пустого тела                   |
| B9  | `app.py` → `delete_task`            | Высокая        | Soft-delete вместо удаления *(BUG 7)*                              |
| B10 | `app.py` → `stats`                  | Средняя        | `rate` — доля, а не проценты *(BUG 8)*                             |
| B11 | `app.py` → `__main__`               | **Критическая** | `init_db()` не вызывается при `flask run` / WSGI                  |
| B12 | `app.py` → `get_tasks`, `search_tasks` | Высокая     | `int()` без обработки, отрицательные/безграничные параметры        |
| B13 | `app.py` → все ручки                | Средняя        | Соединение не закрывается при исключении                           |
| B14 | `app.py` → `search_tasks`           | Высокая        | Ошибка отдаётся с кодом `200` и меняет тип ответа                  |
| B15 | `app.py` → `create_task`, `update_task` | Средняя    | `get_json()` без `silent=True` → HTML-ошибки 415/400               |
| B16 | `app.py` → `app.run`                | **Критическая** | `debug=True` (Werkzeug-консоль = RCE)                             |
| B17 | `app.py` → `get_tasks`              | Средняя        | Нестабильная сортировка без тайбрейкера                            |
| B18 | `app.py` → `search_tasks`           | Средняя        | Поиск игнорирует `status` и пагинацию, без `LIMIT`                 |
| B19 | `app.py` → уровень приложения       | Средняя        | Нет JSON-обработчиков ошибок БД/404                                |
| F1  | `index.html` → `render`             | **Критическая** | Хранимая XSS + подстановка типов в `onclick` *(BUG 9)*            |
| F2  | `index.html` → `render` / `loadTasks` | Высокая      | Нет проверки `res.ok` и типа ответа                                |
| F3  | `index.html` → все `fetch`          | Высокая        | Нет `try/catch` — «немые» падения                                  |
| F4  | `index.html` → `addTask`            | Средняя        | Нет валидации; поля очищаются даже при ошибке                      |
| F5  | `index.html` → `searchTasks` / `loadTasks` | Высокая | Поиск и фильтр конфликтуют, результаты затираются                  |
| F6  | `index.html` → `oninput`            | Средняя        | Нет debounce, гонки ответов                                        |
| F7  | `index.html`                        | Средняя        | Пагинации нет → часть задач недостижима                            |
| F8  | `index.html` → `del`                | Средняя        | Нет подтверждения необратимого удаления                            |
| F9  | `index.html` → `loadStats`          | Низкая         | В UI печатается длинная дробь                                      |
| F10 | `index.html`                        | Низкая         | Нет `viewport`, `aria-label`, Enter в форме, пустого состояния     |

**Всего:** 29 дефектов — 9 помеченных автором (`BUG 1…9`) и 20 найденных дополнительно.
