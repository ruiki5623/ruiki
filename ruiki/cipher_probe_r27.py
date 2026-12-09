"""Explicit synthetic SQLCipher capability probe; never opens a user database."""
import argparse
from contextlib import closing
import importlib
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory

DRIVER = "sqlcipher3.dbapi2"
MAX_FIXTURE_BYTES = 2 * 1024 * 1024


def _cipher_version(db):
    row = db.execute("PRAGMA cipher_version").fetchone()
    if not row or type(row[0]) is not str or not row[0].strip():
        raise ValueError("CIPHER_BACKEND_REQUIRED")
    return row[0][:128]


def _key(db, key):
    # SQLCipher raw key syntax; only generated 32-byte keys, no user SQL.
    if type(key) is not bytes or len(key)!=32:
        raise ValueError("KEY_LENGTH")
    db.execute("PRAGMA key = \"x'" + key.hex() + "'\"")
    db.execute("PRAGMA temp_store=MEMORY")
    if db.execute("PRAGMA temp_store").fetchone() != (2,):
        raise ValueError("TEMP_STORE")


def _inspect(directory, marker):
    count = 0
    for path in directory.iterdir():
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_FIXTURE_BYTES:
            raise ValueError("FIXTURE_FILE")
        if marker.encode("ascii") in path.read_bytes():
            raise ValueError("PLAINTEXT_MARKER")
        count += 1
    return count


def evaluate(driver):
    """Screen one explicit driver using random synthetic data; no install or fallback."""
    result = {"schema":1,"status":"FAIL","scope":"SYNTHETIC_CAPABILITY_ONLY",
              "driver":DRIVER,"cipher_version":None,"checks":{},
              "live_data_security":"BLOCKED","acceptance":"NOT_ASSESSED"}
    stage = "cipher_backend"
    try:
        # Stock SQLite ignores unknown PRAGMAs. Reject it before any disk DB.
        with closing(driver.connect(":memory:")) as db:
            result["cipher_version"] = _cipher_version(db)
        result["checks"][stage] = "PASS"
        with TemporaryDirectory(prefix="ruiki-cipher-probe-") as tmp:
            directory = Path(tmp)
            path = directory/"fixture.db"
            key = secrets.token_bytes(32)
            wrong_key = bytes([key[0]^1]) + key[1:]
            marker = "ruikisynthetic" + secrets.token_hex(16)
            stage = "encrypted_fts_write"
            with closing(driver.connect(str(path))) as db:
                _key(db,key)
                if db.execute("PRAGMA journal_mode=DELETE").fetchone()[0].lower() != "delete":
                    raise ValueError("JOURNAL_MODE")
                db.execute("CREATE TABLE notes(body TEXT NOT NULL)")
                db.execute("CREATE VIRTUAL TABLE idx USING fts5(body)")
                db.commit()
                db.execute("BEGIN IMMEDIATE")
                db.execute("INSERT INTO notes VALUES(?)",(marker,))
                db.execute("INSERT INTO idx VALUES(?)",(marker,))
                _inspect(directory,marker)
                db.commit()
            result["checks"][stage] = "PASS"
            stage = "disk_marker_and_header"
            if _inspect(directory,marker)<1 or path.stat().st_size<=16:
                raise ValueError("FIXTURE_FILE")
            with path.open("rb") as src:
                if src.read(16)==b"SQLite format 3\x00":
                    raise ValueError("PLAINTEXT_HEADER")
            result["checks"][stage] = "PASS"
            stage = "wrong_key_rejected"
            with closing(driver.connect(str(path))) as db:
                _key(db,wrong_key)
                try:
                    db.execute("SELECT body FROM notes").fetchall()
                except driver.DatabaseError:
                    pass
                else:
                    raise ValueError("WRONG_KEY_ACCEPTED")
            result["checks"][stage] = "PASS"
            stage = "reopen_and_fts"
            with closing(driver.connect(str(path))) as db:
                _key(db,key)
                if db.execute("SELECT body FROM notes").fetchall()!=[(marker,)]:
                    raise ValueError("REOPEN")
                if db.execute("SELECT body FROM idx WHERE idx MATCH ?",(marker,)).fetchall()!=[(marker,)]:
                    raise ValueError("FTS")
                if db.execute("PRAGMA quick_check").fetchall()!=[("ok",)]:
                    raise ValueError("INTEGRITY")
            result["checks"][stage] = "PASS"
            stage = "cleanup"
        result["checks"][stage] = "PASS"
        result["status"] = "CAPABILITY_PASS"
    except Exception:
        # Never print SQL, key material, paths, marker or driver exception text.
        result["checks"][stage] = "FAIL"
        result["failed_stage"] = stage
    return result


def run():
    try:
        driver = importlib.import_module(DRIVER)
    except (ImportError,OSError):
        return {"schema":1,"status":"NOT_RUN","scope":"SYNTHETIC_CAPABILITY_ONLY",
                "driver":DRIVER,"reason":"BACKEND_UNAVAILABLE",
                "live_data_security":"BLOCKED","acceptance":"NOT_ASSESSED"}
    return evaluate(driver)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-synthetic",action="store_true",required=True)
    parser.parse_args()
    report=run()
    print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
    return 0 if report["status"]=="CAPABILITY_PASS" else 2 if report["status"]=="NOT_RUN" else 1


if __name__=="__main__":
    raise SystemExit(main())
