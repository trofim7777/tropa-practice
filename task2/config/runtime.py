from os import environ
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

from DB.prepare_database import prepare_database


BASE_DIR = Path(__file__).resolve().parent.parent
LOCAL_DIR = BASE_DIR / '.local'
WORKING_DATABASE = LOCAL_DIR / 'db.sqlite3'
DATABASE = Path(environ.get('TROPA_DB_PATH', str(WORKING_DATABASE))).expanduser().resolve()


def ensure_database(path):
    if path == WORKING_DATABASE and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            prepare_database(path)
        except FileExistsError:
            pass  # Another process prepared the same database first.


def local_secret_key():
    configured_key = environ.get('TROPA_SECRET_KEY')
    if configured_key:
        return configured_key

    LOCAL_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    key_path = LOCAL_DIR / 'secret-key'
    if not key_path.exists():
        with TemporaryDirectory(dir=LOCAL_DIR) as directory:
            candidate = Path(directory) / 'secret-key'
            candidate.write_text(token_urlsafe(48), encoding='ascii')
            candidate.chmod(0o600)
            try:
                key_path.hardlink_to(candidate)
            except FileExistsError:
                pass
    return key_path.read_text(encoding='ascii')
