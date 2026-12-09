# HeartLink — Flask dating app starter

A small browser-based dating application built with Python, Flask, SQLite and Bootstrap.

## Included
- Adult (18+) account registration and login
- Password hashing
- Editable dating profile (bio, city, interests, optional photo URL)
- Discover other profiles
- Like users; mutual likes create a match
- Private text chat available only to matched users
- SQLite database created automatically

## Run locally

Python 3.10+ recommended.

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

### Windows PowerShell
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:SECRET_KEY = "replace-with-a-long-random-secret"
python app.py
```

Open http://127.0.0.1:5000 in your browser. Register two separate accounts in different browser sessions to test mutual likes and chat.

## Optional Docker
```bash
docker build -t heartlink .
docker run --rm -p 5000:5000 -e SECRET_KEY="replace-this" heartlink
```

Then open http://127.0.0.1:5000.

## Important before production
This is an educational MVP, not a production-ready dating service. Before public deployment, add CSRF protection, rate limiting, email verification, password reset, account deletion, block/report and moderation tools, image upload validation/storage, HTTPS, secure cookie settings, database backups, privacy policy/consent, and abuse monitoring. Use PostgreSQL rather than SQLite for a multi-user production deployment. Never commit real secrets. Profile photo URLs are user-supplied; production systems should proxy/validate images to reduce tracking and unsafe URL risks.
