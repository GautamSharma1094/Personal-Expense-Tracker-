# Personal Expense Tracker

Track your daily expenses in the browser. Sign up, add expenses, organise them into categories, and see where your money goes with totals and charts.

## Live application

[Open the deployed application](https://personal-expense-tracker-gy1n.onrender.com)

The Render free service may take about 30 seconds to respond after being idle. This is a demo, so please use fake data. The free database is temporary and may be reset.

## Features

- Sign up, log in and log out with a username or an email
- Add, edit and delete expenses
- Per-user categories (each user only sees their own data)
- Filter by category and date range, and sort by date or amount
- Dashboard with a total, this month's total and spending by category
- Line chart of monthly spending and a doughnut chart by category
- Form validation (for example, amounts must be above zero) and flash messages
- Responsive Bootstrap interface
- Add by sentence: type "spent 450 on dinner yesterday" and review a pre-filled form (runs locally with Ollama and is disabled on the live demo)

## Technology

- Python and Django
- SQLite locally, PostgreSQL in production
- HTML, CSS, Bootstrap 5, JavaScript and Chart.js
- Gunicorn and WhiteNoise
- Optional: OpenAI-compatible client with a local Ollama model (`llama3.2:3b`)
- Render deployment

No paid service is required. The optional AI feature sends the typed sentence to the model you configure. With local Ollama nothing leaves your computer.

## Run locally (Windows PowerShell)

From the project root:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file next to `manage.py`:

```
SECRET_KEY=your-long-random-string
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
```

Then:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py test
python manage.py runserver
```

Open http://127.0.0.1:8000 in a browser. The admin site is at http://127.0.0.1:8000/admin/.

### Optional: AI feature

1. Install [Ollama](https://ollama.com) and run `ollama pull llama3.2:3b`.
2. Add these lines to `.env`:

```
LLM_BASE_URL=http://127.0.0.1:11434/v1
LLM_API_KEY=ollama
LLM_MODEL=llama3.2:3b
```

If these variables are missing, the Parse box shows "AI features are not enabled on this server" and the rest of the app works normally. The provider can be switched (for example to a hosted API) by changing only these three values.

## Pages

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Home page |
| GET, POST | `/register/` | Sign up |
| GET, POST | `/login/` | Log in with username or email |
| POST | `/logout/` | Log out |
| GET | `/dashboard/` | Totals, charts, filters and the expense table |
| GET, POST | `/expenses/add/` | Add an expense (can be pre-filled) |
| GET, POST | `/expenses/<id>/edit/` | Edit your expense |
| GET, POST | `/expenses/<id>/delete/` | Delete your expense |
| GET, POST | `/categories/` | List and add categories |
| POST | `/categories/<id>/delete/` | Delete a category |
| POST | `/expenses/ai-parse/` | Turn a sentence into a pre-filled expense form |
| GET | `/admin/` | Django admin (staff only) |

All pages except the home, sign up and login pages require login.

## Design decisions

- Every query is scoped to the logged-in user, so users cannot view or change each other's data. Another user's expense returns a 404, and tests cover this.
- Passwords are hashed by Django. Secrets are read from environment variables, never from the code.
- AI output is treated as untrusted. It is validated field by field, categories must come from the user's own list, and nothing is saved until the user reviews and confirms.
- Delete and logout use POST requests.
- Deleting a category keeps its expenses (their category becomes empty).

## Tests

```powershell
python manage.py test
```

There are 18 tests, covering access control, validation, analytics and the AI parsing. The AI tests mock the model, so they run offline and fast.

## Project structure

```
Personal Expense Tracker/
├── config/          settings and main URL routes
├── expenses/        models, views, forms, analytics, AI, tests
├── templates/       HTML templates
├── static/css/      stylesheet
├── Procfile         process definition for the host
├── requirements.txt
└── manage.py
```

## Deploy on Render

Create a PostgreSQL database and a Web Service from the GitHub repository, both in the same region.

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` |
| Start command | `gunicorn config.wsgi` |

Environment variables:

| Key | Value |
|---|---|
| `SECRET_KEY` | A new random string |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | `.onrender.com` |
| `DATABASE_URL` | The database's Internal URL |
| `CSRF_TRUSTED_ORIGINS` | Your full `https://...onrender.com` address |
| `PYTHON_VERSION` | `3.12.3` |

The free Render database expires after 30 days, so the demo data is temporary.

## Possible improvements

- Monthly budgets compared with actual spending
- Income tracking
- CSV export
- Password reset by email
- A chat interface that answers questions about your spending using tool calling

## Author

Gautam Sharma
