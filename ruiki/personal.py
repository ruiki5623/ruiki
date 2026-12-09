"""Explicit, bounded personal tools; independent of model authority."""
from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
from urllib.parse import urlencode

MAX_TEXT = 64 * 1024
MAX_RESPONSE = 1024 * 1024
MAX_VERSIONS = 500
MAX_BYTES = 8 * 1024 * 1024
TEXT_SUFFIXES = {".txt", ".md", ".csv", ".json", ".py", ".ino", ".log"}
KEY = re.compile(r"[\w .-]{1,100}", re.UNICODE)
VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")
LANGS = {"vi", "en"}


def bounded(text, maximum):
    if not isinstance(text, str) or not text.strip() or "\0" in text or len(text.encode("utf-8")) > maximum:
        raise ValueError("EMPTY_OR_TOO_LARGE")
    return text


def key_name(key):
    if not isinstance(key, str) or not KEY.fullmatch(key) or not key.strip():
        raise ValueError("NOTE_KEY")
    return key.strip()


def file_text(path):
    """Explicitly selected UTF-8 file; no recursive scan or execution."""
    path = Path(path)
    if path.suffix.lower() not in TEXT_SUFFIXES:
        raise ValueError("UNSUPPORTED_TEXT_FILE")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or path.is_symlink() or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError("REGULAR_FILE_REQUIRED")
    with path.open("rb") as f:
        raw = f.read(MAX_TEXT + 1)
    if len(raw) > MAX_TEXT:
        raise ValueError("FILE_TOO_LARGE")
    return bounded(raw.decode("utf-8-sig"), MAX_TEXT), str(path.resolve()), sha256(raw).hexdigest()


def current_note(db,key):
    """Shared exact-key read; caller owns the connection and snapshot."""
    row=db.execute("SELECT r.* FROM current c JOIN revisions r ON r.id=c.revision AND r.key=c.key WHERE c.key=? AND r.revoked=0",
                   (key_name(key),)).fetchone()
    return dict(row) if row else None


def search_notes(db, query):
    query = bounded(query, 512)
    # Quote literal terms, do not pass FTS operators from user input.
    terms = re.findall(r"\w+", query, re.UNICODE)[:12]
    if not terms:
        raise ValueError("SEARCH_TERMS_REQUIRED")
    match = " AND ".join('"' + t + '"' for t in terms)
    return [dict(r) for r in db.execute(
        "SELECT r.id,r.key,r.source,r.digest,r.recorded,substr(r.body,1,320) AS preview FROM idx "
        "JOIN current c ON idx.key=c.key JOIN revisions r ON r.id=c.revision AND r.key=c.key "
        "WHERE idx MATCH ? AND r.revoked=0 ORDER BY bm25(idx),r.id LIMIT 20",(match,))]



class Library:
    """Append-only revisions, one active revision per exact key, local plaintext."""
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=3)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.executescript("""
            CREATE TABLE IF NOT EXISTS revisions(
                id INTEGER PRIMARY KEY, key TEXT NOT NULL, body TEXT NOT NULL,
                source TEXT NOT NULL, digest TEXT NOT NULL, recorded TEXT NOT NULL,
                revoked INTEGER NOT NULL CHECK(revoked IN(0,1)));
            CREATE TABLE IF NOT EXISTS current(
                key TEXT PRIMARY KEY, revision INTEGER NOT NULL REFERENCES revisions(id));
            CREATE VIRTUAL TABLE IF NOT EXISTS idx USING fts5(
                key UNINDEXED, title, body, tokenize='unicode61 remove_diacritics 2');
            """)
            self.db.execute("PRAGMA max_page_count=8192")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def put(self, key, body, *, source="user", digest=None, revoke=False):
        key = key_name(key)
        if revoke:
            body, source, digest = "", "user-revocation", None
        else:
            body = bounded(body, MAX_TEXT)
        source = bounded(source, 4096)
        digest = digest or sha256(body.encode("utf-8")).hexdigest()
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("DIGEST")
        now = datetime.now(timezone.utc).isoformat()
        try:
            self.db.execute("BEGIN IMMEDIATE")
            count, used = self.db.execute("SELECT count(*),coalesce(sum(length(CAST(body AS BLOB))+length(CAST(source AS BLOB))),0) FROM revisions").fetchone()
            if revoke:
                # Reserve space for a tombstone for each currently active key.
                # No repeated revocation of missing/revoked data; no new content.
                if self.get(key) is None:
                    raise ValueError("NO_ACTIVE_REVISION")
            elif count >= MAX_VERSIONS or used + len(body.encode("utf-8")) + len(source.encode("utf-8")) > MAX_BYTES:
                raise ValueError("LIBRARY_QUOTA")
            cur = self.db.execute("INSERT INTO revisions(key,body,source,digest,recorded,revoked) VALUES(?,?,?,?,?,?)",
                                  (key,body,source,digest,now,int(revoke)))
            self.db.execute("INSERT INTO current VALUES(?,?) ON CONFLICT(key) DO UPDATE SET revision=excluded.revision",
                            (key,cur.lastrowid))
            self.db.execute("DELETE FROM idx WHERE key=?", (key,))
            if not revoke:
                self.db.execute("INSERT INTO idx VALUES(?,?,?)",(key,key,body))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return cur.lastrowid

    def get(self, key):
        return current_note(self.db,key)

    def history(self, key):
        return [dict(r) for r in self.db.execute("SELECT * FROM revisions WHERE key=? ORDER BY id DESC LIMIT 50", (key_name(key),))]

    def search(self, query):
        return search_notes(self.db,query)


class _Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)


def plain(value):
    p = _Plain()
    p.feed(str(value)[:8192])
    return " ".join("".join(p.parts).split())[:600]


def _get_json(host, path, params):
    # Fixed hosts, HTTPS, no redirects, no cookies, no retries; never log URL/key.
    if host not in {"www.googleapis.com","vi.wikipedia.org","en.wikipedia.org"}:
        raise ValueError("PROVIDER_DENIED")
    conn = http.client.HTTPSConnection(host, timeout=12)
    try:
        conn.request("GET",path+"?"+urlencode(params),
                     headers={"User-Agent":"RuikiDesktopPreview/0.1 (user-initiated research client)",
                              "Accept":"application/json","Accept-Encoding":"identity"})
        resp = conn.getresponse()
        if resp.status != 200:
            raise ValueError("PROVIDER_HTTP_"+str(resp.status))
        if resp.getheader("Content-Encoding","identity").lower() != "identity":
            raise ValueError("PROVIDER_ENCODING")
        data = resp.read(MAX_RESPONSE+1)
        if len(data)>MAX_RESPONSE:
            raise ValueError("PROVIDER_RESPONSE_LIMIT")
        obj = json.loads(data)
        if not isinstance(obj,dict):
            raise ValueError("PROVIDER_SCHEMA")
        return obj
    except (OSError,http.client.HTTPException):
        raise ValueError("PROVIDER_TRANSPORT") from None
    except (json.JSONDecodeError,UnicodeError,RecursionError):
        raise ValueError("PROVIDER_JSON") from None
    finally:
        conn.close()


def wikipedia(query, lang="vi"):
    query = bounded(query, 512)
    if lang not in LANGS:
        raise ValueError("LANGUAGE")
    host = lang+".wikipedia.org"
    obj = _get_json(host,"/w/api.php",{"action":"query","list":"search","srsearch":query,
                                       "srlimit":8,"format":"json","formatversion":2})
    if "error" in obj:
        raise ValueError("PROVIDER_ERROR")
    rows=[]
    for item in obj.get("query",{}).get("search",[])[:8]:
        if not isinstance(item,dict) or type(item.get("pageid")) is not int or item["pageid"]<=0:
            continue
        rows.append({"title":plain(item.get("title","")),"summary":plain(item.get("snippet","")),
                     "url":"https://"+host+"/?curid="+str(item["pageid"]),
                     "source":"Wikipedia "+lang})
    return rows


def youtube(query, key=None):
    query = bounded(query,512)
    key = key or os.environ.get("RUIKI_YOUTUBE_API_KEY")
    if not key:
        raise ValueError("YOUTUBE_API_KEY_REQUIRED: use browser search instead")
    obj = _get_json("www.googleapis.com","/youtube/v3/search",
                    {"part":"snippet","type":"video","q":query,"maxResults":8,"key":key})
    if "error" in obj:
        raise ValueError("PROVIDER_ERROR")
    rows=[]
    for item in obj.get("items",[])[:8]:
        if not isinstance(item,dict):
            continue
        vid = item.get("id",{}).get("videoId")
        if not isinstance(vid,str) or not VIDEO.fullmatch(vid):
            continue
        snippet=item.get("snippet",{})
        rows.append({"title":plain(unescape(str(snippet.get("title","")))),
                     "summary":plain(snippet.get("channelTitle","")),
                     "url":"https://www.youtube.com/watch?v="+vid,
                     "source":"YouTube Data API"})
    return rows
