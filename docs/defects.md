# Defects

| ID | Issue | What was wrong | How I caught it | Fix commit |
|---|---|---|---|---|
| D1 | [01 Manage customer records](../issues/01-manage-customer-records.md) | Saving a customer edit without changing any field showed a 404 "not found" error. The update code treated "0 rows changed" as "customer doesn't exist", but MySQL reports 0 changed rows when the new values are the same as the old ones. The same commit also undid Copilot's unrequested renaming of the template's header and navbar. | _TODO: how you noticed it_ | [909dd8a](https://github.com/bhavya-c211/bit4444project/commit/909dd8a) |
| D2 | [01 Manage customer records](../issues/01-manage-customer-records.md) | Copilot replaced the class Flask template's structure (`app = Flask(__name__)` in `app/__init__.py`, `@app.route` in `views.py`, `from app import app` in `run.py`) with an app factory (`create_app`) and a Blueprint, which I did not ask for (scope drift). | Compared `app/__init__.py` and `run.py` against the original class template while reviewing issue 01. | [205b690](https://github.com/bhavya-c211/bit4444project/commit/205b690) |
