"""Pure helpers for the Qianwen (qianwen.com) audioread state machine.

No browser calls. Feed a probe dict, URL, and snapshot text in; get a state,
an action, and write-gate verdicts out.

Evidence date: 2026-12-10, qianwen.com/discover/audioread and
qianwen.com/efficiency/doc/transcripts/<id>.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

# ===== SITE CONFIG =========================================================

AUDIOREAD_URL_RE = re.compile(r"qianwen\.com/discover/audioread")
DETAIL_URL_RE = re.compile(r"qianwen\.com/efficiency/doc/transcripts/[A-Za-z0-9]+")
WORKSPACE_URL_RE = re.compile(r"qianwen\.com/creations/")
LOGIN_URL_RE = re.compile(r"passport\.qianwen\.com|/login")

STATUS_UPLOAD_RE = re.compile(r"上传中")
STATUS_PROCESS_RE = re.compile(r"解析中|转写中|处理中|生成中|排队中|等待中")
STATUS_FAIL_RE = re.compile(r"失败|错误|已失效|无法处理")
DURATION_RE = re.compile(r"^\d{1,3}:\d{2}(?::\d{2})?$")
ROW_MENU_ACTION_RE = re.compile(r"导出|删除|重命名|收藏|分享")
EXPORTING_RE = re.compile(r"导出中")
EXPORT_DONE_RE = re.compile(r"导出成功")

LOGIN_TEXT_RE = re.compile(r"登录解锁完整功能|扫码登录|手机号登录|千问APP/淘宝/支付宝扫码登录")
DELETE_TITLE = "确定删除本记录吗"
DELETE_BODY = "删除后将无法恢复"
DELETE_CONFIRM_TEXT = "确定删除"
DELETE_CANCEL_TEXT = "再考虑下"

EXPORT_FORMATS = {
    "原文": {".docx", ".pdf", ".txt", ".md", ".srt"},
    "导读": {".docx", ".pdf", ".txt", ".md"},
    "脑图": {".md", ".jpg", ".xmind"},
    "笔记": {".docx", ".pdf", ".txt", ".md"},
    "音视频": {".mp3", ".mp4"},
}
RECOMMENDED_EXPORT = [
    {"title": "导读", "format": ".md"},
    {"title": "脑图", "format": ".md"},
    {"title": "原文", "format": ".md"},
]

EXPORT_DIRNAME = "exports"
EXPORT_FILENAMES = {"导读": "导读.md", "脑图": "思维导图.md", "原文": "原文.md"}

ALLOWED_AUDIO = {".mp3", ".wav", ".m4a", ".wma", ".aac", ".ogg", ".amr", ".flac", ".aiff"}
ALLOWED_VIDEO = {".mp4", ".wmv", ".m4v", ".flv", ".rmvb", ".dat", ".mov", ".mkv", ".webm", ".avi", ".mpeg", ".3gp", ".ogg"}
AUDIO_LIMIT = 500 * 1024 * 1024
VIDEO_LIMIT = 6 * 1024 * 1024 * 1024
MAX_FILES = 50

REQUIRED_PROBE = {
    "probe_version", "url", "login", "rows", "file", "export_panel",
    "row_menu_items", "rename_input", "delete_modal", "detail", "toasts",
    "errors",
}

STATE_ACTIONS = {
    "S0_LOGIN_REQUIRED": "Hand off: task.handOff(), ask the user to log in; do not fill credentials.",
    "S1_ENTRY_IDLE": "Choose an upload (needs a user-provided file) or read the existing records.",
    "S2_FILE_SELECTED": "Set language/translation/speaker, show the selection, then click 确认 once.",
    "S3_UPLOADING": "Wait for the newest row to leave 上传中; poll the DOM, do not re-click 确认.",
    "S4_PROCESSING": "Wait for 解析中/转写中 to end; poll the DOM, do not open the row yet.",
    "S5_LIST_READY": "Open a completed record, or export it; records are ready when status is empty and duration > 0.",
    "S6_PROCESS_FAILED": "Record the failure text and stop; do not retry the same file blindly.",
    "S7_ROW_MENU": "Choose 导出 or 删除. 删除 needs the delete gate.",
    "S8_RENAME_INLINE": "Fill the inline title and press Enter; verify the toast 标题修改成功.",
    "S9_EXPORT_PANEL": "Check the wanted items, set each format, then click 导出 once.",
    "S10_DELETE_CONFIRM": "Click 确定删除 only after the delete gate passes; otherwise click 再考虑下.",
    "S11_DETAIL": "Read the active tab: 导读 (keywords/summary/chapters), 原文 (speaker+time), or export.",
    "S12_DETAIL_EDIT": "Rename the title/speaker, then click the 保存 icon; verify 保存成功.",
    "S13_DETAIL_SEARCH": "Type the query and press Enter; read the 1/N counter; close with 取消.",
    "S14_DETAIL_NOTES": "Click the editor, paste text, wait for 已保存于 HH:MM:SS; verify after reload.",
    "S15_DETAIL_MINDMAP": "Read the SVG or export 脑图 as .md; do not edit it.",
    "S16_EXPORTING": "Wait for 导出成功; if the browser asks to allow multiple downloads, hand off.",
    "S17_WORKSPACE": "Out of scope. Navigate back to /discover/audioread; do not manage the space here.",
    "S_UNKNOWN": "Take a viewport screenshot and stop; do not write.",
}

MANUAL_STATES = {"S18_BROWSER_PROMPT", "S19_USER_CONTROL"}

STATES = set(STATE_ACTIONS) | MANUAL_STATES

# ===== state result ========================================================

@dataclass
class StateResult:
    state: str
    confidence: str
    signals: list[str] = field(default_factory=list)
    action: str = ""

    def as_dict(self) -> dict:
        return {
            "state": self.state,
            "confidence": self.confidence,
            "signals": self.signals,
            "action": self.action or STATE_ACTIONS.get(self.state, ""),
        }


def validate_probe(dom: dict) -> None:
    missing = sorted(REQUIRED_PROBE - set(dom or {}))
    if missing:
        raise ValueError("probe missing keys: " + ", ".join(missing))


def _norm(text: str) -> str:
    return re.sub(r"[\s\W_]+", "", (text or "").casefold())


def _texts(value) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def row_status(row: dict) -> str:
    """One row's progress: uploading | processing | failed | ready | unknown."""
    status = str((row or {}).get("status") or "").strip()
    duration = str((row or {}).get("duration") or "").strip()
    if STATUS_FAIL_RE.search(status):
        return "failed"
    if STATUS_UPLOAD_RE.search(status):
        return "uploading"
    if STATUS_PROCESS_RE.search(status):
        return "processing"
    if not status and DURATION_RE.match(duration) and duration not in {"00:00", "00:00:00"}:
        return "ready"
    if status:
        return "processing"  # unknown progress label: treat as not ready
    return "unknown"


def list_records(dom: dict) -> list[dict]:
    """Normalize rows for the caller, newest first (probe order)."""
    out = []
    for row in (dom or {}).get("rows") or []:
        item = {
            "title": str(row.get("title") or "").strip(),
            "status": str(row.get("status") or "").strip(),
            "duration": str(row.get("duration") or "").strip(),
            "size": str(row.get("size") or "").strip(),
            "time": str(row.get("time") or "").strip(),
            "keywords": list(row.get("keywords") or []),
            "state": row_status(row),
        }
        out.append(item)
    return out


# ===== classifier =========================================================

def classify(snapshot: str = "", url: str = "", *, dom: dict | None = None,
             notice_text: str = "", prior_state: str | None = None,
             **_: object) -> StateResult:
    """Classify the current page. Facts in, state out.

    Order: login > workspace > delete modal > export panel > row menu >
    rename > exporting > detail (edit/search/notes/mindmap) > newest row
    progress > file selected > list ready > entry > unknown.
    """
    dom = dom or {}
    url = url or str(dom.get("url") or "")
    snap = snapshot or ""

    if dom.get("probe_version") is not None:
        try:
            validate_probe(dom)
        except ValueError as exc:
            return StateResult("S_UNKNOWN", "low", [str(exc)],
                               "Fix the probe; do not act on partial facts.")

    toasts = _texts(dom.get("toasts"))
    notice = notice_text or " | ".join(toasts)

    # Snapshot-only adapter (tests / partial probes).
    if not dom:
        if DELETE_TITLE in snap and DELETE_BODY in snap:
            return StateResult("S10_DELETE_CONFIRM", "medium", ["snapshot modal"], STATE_ACTIONS["S10_DELETE_CONFIRM"])
        if LOGIN_TEXT_RE.search(snap):
            return StateResult("S0_LOGIN_REQUIRED", "medium", ["snapshot login"], STATE_ACTIONS["S0_LOGIN_REQUIRED"])
        if "上传中" in snap:
            return StateResult("S3_UPLOADING", "medium", ["snapshot upload"], STATE_ACTIONS["S3_UPLOADING"])
        if "解析中" in snap or "转写中" in snap:
            return StateResult("S4_PROCESSING", "medium", ["snapshot process"], STATE_ACTIONS["S4_PROCESSING"])
        if AUDIOREAD_URL_RE.search(url):
            return StateResult("S1_ENTRY_IDLE", "medium", ["audioread URL"], STATE_ACTIONS["S1_ENTRY_IDLE"])
        return StateResult("S_UNKNOWN", "low", [], STATE_ACTIONS["S_UNKNOWN"])

    # 1. Hard blocker: login wall.
    login = dom.get("login") or {}
    if (login.get("frame") or login.get("dialog")
            or LOGIN_URL_RE.search(url) or LOGIN_TEXT_RE.search(snap)):
        return StateResult("S0_LOGIN_REQUIRED", "high", ["login wall"], STATE_ACTIONS["S0_LOGIN_REQUIRED"])

    # 2. Workspace is a different record system.
    if WORKSPACE_URL_RE.search(url) or dom.get("workspace"):
        return StateResult("S17_WORKSPACE", "high", ["workspace URL"], STATE_ACTIONS["S17_WORKSPACE"])

    # 3. Destructive confirmation beats every page state.
    modal = dom.get("delete_modal") or {}
    modal_text = str(modal.get("text") or "")
    if modal.get("visible") or (DELETE_TITLE in modal_text and DELETE_BODY in modal_text):
        return StateResult("S10_DELETE_CONFIRM", "high", ["delete confirm modal"], STATE_ACTIONS["S10_DELETE_CONFIRM"])

    # 4. Export panel.
    panel = dom.get("export_panel") or {}
    if panel.get("visible") or panel.get("items"):
        return StateResult("S9_EXPORT_PANEL", "high", ["export panel open"], STATE_ACTIONS["S9_EXPORT_PANEL"])

    # 5. Row overflow menu (ignore language/format dropdowns).
    menu_items = [m for m in _texts(dom.get("row_menu_items")) if ROW_MENU_ACTION_RE.search(m)]
    if menu_items:
        return StateResult("S7_ROW_MENU", "high", [f"menu={','.join(menu_items)}"], STATE_ACTIONS["S7_ROW_MENU"])

    # 6. Inline rename.
    rename = dom.get("rename_input") or {}
    if rename.get("visible"):
        return StateResult("S8_RENAME_INLINE", "high", ["inline title editor"], STATE_ACTIONS["S8_RENAME_INLINE"])

    # 7. Export in flight (popover already closed).
    if EXPORTING_RE.search(notice):
        return StateResult("S16_EXPORTING", "high", ["export toast"], STATE_ACTIONS["S16_EXPORTING"])

    # 8. Detail page. A detail URL without content means "still loading".
    detail = dom.get("detail") or {}
    if detail.get("present"):
        if detail.get("edit_mode"):
            return StateResult("S12_DETAIL_EDIT", "high", ["edit mode"], STATE_ACTIONS["S12_DETAIL_EDIT"])
        if detail.get("search_open"):
            return StateResult("S13_DETAIL_SEARCH", "high", ["search open"], STATE_ACTIONS["S13_DETAIL_SEARCH"])
        tab = str(detail.get("active_tab") or "")
        if tab == "笔记" or detail.get("notes_active"):
            return StateResult("S14_DETAIL_NOTES", "high", ["notes tab"], STATE_ACTIONS["S14_DETAIL_NOTES"])
        if tab == "脑图" or detail.get("mindmap_active"):
            return StateResult("S15_DETAIL_MINDMAP", "high", ["mindmap tab"], STATE_ACTIONS["S15_DETAIL_MINDMAP"])
        return StateResult("S11_DETAIL", "high", [f"tab={tab or '导读'}"], STATE_ACTIONS["S11_DETAIL"])
    if DETAIL_URL_RE.search(url):
        return StateResult("S11_DETAIL", "medium", ["detail URL; content not detected yet"],
                           "Wait for the transcript/guide to render, then re-probe; do not click yet.")

    # 9. Audioread list: newest row decides progress.
    rows = dom.get("rows") or []
    newest = row_status(rows[0]) if rows else None
    if newest == "uploading":
        return StateResult("S3_UPLOADING", "high", [f"newest status={rows[0].get('status')}"], STATE_ACTIONS["S3_UPLOADING"])
    if newest == "processing":
        return StateResult("S4_PROCESSING", "high", [f"newest status={rows[0].get('status')}"], STATE_ACTIONS["S4_PROCESSING"])
    if newest == "failed":
        older_ready = any(row_status(r) == "ready" for r in rows[1:])
        if older_ready:
            return StateResult(
                "S5_LIST_READY", "high",
                [f"newest failed={rows[0].get('status')}", "reading older records is safe; do not retry this file"],
                STATE_ACTIONS["S5_LIST_READY"])
        return StateResult("S6_PROCESS_FAILED", "high", [f"newest status={rows[0].get('status')}"], STATE_ACTIONS["S6_PROCESS_FAILED"])

    file = dom.get("file") or {}
    if int(file.get("selected") or 0) > 0 and file.get("confirm_enabled"):
        return StateResult("S2_FILE_SELECTED", "high", [f"selected={file.get('selected')}"], STATE_ACTIONS["S2_FILE_SELECTED"])

    if any(row_status(r) == "ready" for r in rows):
        return StateResult("S5_LIST_READY", "high", [f"records={len(rows)}"], STATE_ACTIONS["S5_LIST_READY"])

    if AUDIOREAD_URL_RE.search(url) or dom.get("page") == "audioread":
        return StateResult("S1_ENTRY_IDLE", "high", ["audioread entry"], STATE_ACTIONS["S1_ENTRY_IDLE"])

    # Snapshot fallbacks for tests and partial adapters.
    if DELETE_TITLE in snap and DELETE_BODY in snap:
        return StateResult("S10_DELETE_CONFIRM", "medium", ["snapshot modal"], STATE_ACTIONS["S10_DELETE_CONFIRM"])
    if LOGIN_TEXT_RE.search(snap):
        return StateResult("S0_LOGIN_REQUIRED", "medium", ["snapshot login"], STATE_ACTIONS["S0_LOGIN_REQUIRED"])
    if "上传中" in snap:
        return StateResult("S3_UPLOADING", "medium", ["snapshot upload"], STATE_ACTIONS["S3_UPLOADING"])
    if "解析中" in snap or "转写中" in snap:
        return StateResult("S4_PROCESSING", "medium", ["snapshot process"], STATE_ACTIONS["S4_PROCESSING"])
    return StateResult("S_UNKNOWN", "low", [], STATE_ACTIONS["S_UNKNOWN"])


# ===== upload gate ========================================================

def _kind_for_ext(ext: str) -> str:
    if ext in ALLOWED_AUDIO:
        return "audio"
    if ext in ALLOWED_VIDEO:
        return "video"
    return ""


def check_upload_gate(path: str | Path, *, user_authorized: bool,
                      running_uploads: int = 0, batch_count: int = 1,
                      batch_confirmed: bool = False) -> dict:
    """Validate a local file before clicking 确认.

    user_authorized must reflect an explicit user request naming the file or
    the transcription task. Batch uploads additionally need their own
    confirmation after the file list is shown.
    """
    p = Path(path).expanduser()
    if not user_authorized:
        raise ValueError("upload not authorized by the user")
    if not p.is_file():
        raise ValueError(f"file not found: {p}")
    ext = p.suffix.lower()
    kind = _kind_for_ext(ext)
    if not kind:
        raise ValueError(f"unsupported extension: {ext or '(none)'}")
    if running_uploads:
        raise ValueError("another upload is in flight; single-flight only")
    if batch_count < 1 or batch_count > MAX_FILES:
        raise ValueError(f"batch_count must be 1..{MAX_FILES}")
    if batch_count > 1 and not batch_confirmed:
        raise ValueError("show the batch list and get explicit confirmation first")
    size = p.stat().st_size
    limit = AUDIO_LIMIT if kind == "audio" else VIDEO_LIMIT
    if size <= 0 or size > limit:
        raise ValueError(f"{kind} file size {size} exceeds limit {limit}")
    return {"path": str(p), "ext": ext, "kind": kind, "size": size, "limit": limit,
            "batch_count": batch_count}


# ===== delete gate ========================================================

NEGATION_RE = re.compile(r"不要|不用|不必|别删|别动|先别|取消|算了|暂时|再考虑|吗|？|\?")
DELETE_INTENT_RE = re.compile(r"删除|删掉|移除|清理|清掉")
BROAD_SCOPE_RE = re.compile(r"所有|全部|都|这些|那些")


def _time_aliases(record_time: str) -> set[str]:
    raw = (record_time or "").strip()
    out = {_norm(raw), _norm(raw.split(" ")[0])} - {""}
    m = re.match(r"(\d{1,2})/(\d{1,2})", raw)
    if m:
        out.add(_norm(f"{int(m.group(1))}月{int(m.group(2))}日"))
    return out


def _record_matches(record_title: str, record_time: str, user_text: str) -> bool:
    text = _norm(user_text)
    title = _norm(record_title)
    if title and title in text:
        return True
    head = title[:4]
    aliases = _time_aliases(record_time)
    return bool(head and head in text and any(a and a in text for a in aliases))


def check_delete_gate(record_title: str, record_time: str, user_text: str, *,
                      modal_text: str, confirmed_after_listing: bool = False,
                      record_listed: bool = False) -> str:
    """Require the exact record, explicit intent, a fresh confirmation, and the UI modal.

    After the agent has listed the exact title+time, a short reply such as
    "清理吧" or "确认删除" is accepted when record_listed=True. Broad requests
    ("清理全部") still need the record named, or a separate batch flow.
    """
    if DELETE_TITLE not in (modal_text or "") or DELETE_BODY not in (modal_text or ""):
        raise ValueError("delete confirmation modal is not the expected one")
    if not confirmed_after_listing:
        raise ValueError("list the record (title + time) and get the user's confirmation first")
    if not (_norm(record_title) or _norm(record_time)):
        raise ValueError("record title/time is empty")
    if NEGATION_RE.search(user_text or ""):
        raise ValueError("user text looks like a negation or question; do not delete")
    if not DELETE_INTENT_RE.search(user_text or ""):
        raise ValueError("user did not ask to delete or clean up")
    named = _record_matches(record_title, record_time, user_text)
    short = len(_norm(user_text)) <= 12
    after_listing = (record_listed and confirmed_after_listing and short
                     and not BROAD_SCOPE_RE.search(user_text or ""))
    if not (named or after_listing):
        raise ValueError("user text does not name this record; show the list and ask again")
    return record_token("delete", record_title, record_time, modal_text)


# ===== rename gate ========================================================

def check_rename_gate(current_title: str, new_title: str, *, user_authorized: bool = True) -> str:
    if not user_authorized:
        raise ValueError("rename not authorized")
    new = (new_title or "").strip()
    if not new or len(new) > 100:
        raise ValueError("new title must be 1..100 characters")
    if new == (current_title or "").strip():
        raise ValueError("new title equals the current title")
    return record_token("rename", current_title, new)


# ===== export helpers =====================================================

def check_export(items: list[dict]) -> list[dict]:
    """Validate the export panel selection before clicking 导出."""
    checked = [dict(i) for i in (items or []) if i.get("checked")]
    if not checked:
        raise ValueError("no export item checked")
    for item in checked:
        title = str(item.get("title") or "")
        fmt = str(item.get("format") or "")
        if title not in EXPORT_FORMATS:
            raise ValueError(f"unknown export item: {title}")
        if fmt not in EXPORT_FORMATS[title]:
            raise ValueError(f"{title} does not support {fmt}")
    return checked


def recommended_export() -> list[dict]:
    """The three-file markdown bundle for reading a meeting."""
    return [dict(i) for i in RECOMMENDED_EXPORT]


def slugify_title(title: str, max_len: int = 60) -> str:
    text = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", title or "")
    text = re.sub(r"\s+", "_", text).strip("._ ")
    return text[:max_len].strip("._ ") or "record"


def export_dir(skill_root: str | Path, title: str, date_prefix: str = "") -> Path:
    """Self-contained result directory: <skill>/exports/<date>_<title>/."""
    root = Path(skill_root).expanduser().resolve()
    prefix = slugify_title(str(date_prefix), 20) if date_prefix else ""
    clean_title = slugify_title(title)
    if prefix:
        clean_title = re.sub(r"^\d{1,2}月\d{1,2}日_?", "", clean_title) or clean_title
    name = "_".join(p for p in [prefix, clean_title] if p)
    target = (root / EXPORT_DIRNAME / name).resolve()
    if root not in target.parents:
        raise ValueError("export path escapes the skill directory")
    return target


def export_paths(directory: str | Path) -> dict[str, Path]:
    d = Path(directory)
    return {kind: d / name for kind, name in EXPORT_FILENAMES.items()}


def write_export_meta(directory: str | Path, *, title: str, record_time: str = "",
                      record_id: str = "", files: list[str] | None = None,
                      source: str = "qianwen audioread") -> dict:
    meta = {
        "title": title,
        "record_time": record_time,
        "record_id": record_id,
        "exported_at": date.today().isoformat(),
        "source": source,
        "files": files or list(EXPORT_FILENAMES.values()),
    }
    p = Path(directory)
    p.mkdir(parents=True, exist_ok=True)
    (p / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    return meta


# ===== receipts ===========================================================

def record_token(*parts: str) -> str:
    raw = "\n".join(str(p or "") for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def write_receipt(path: str | Path, *, action: str, record: str, meta: dict | None = None) -> dict:
    token = record_token(action, record)
    receipt = {"action": action, "record": record, "token": token,
               "ts": time.time(), "used": False, "meta": meta or {}}
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(receipt, ensure_ascii=False))
    return receipt


def verify_receipt(path: str | Path, *, action: str, record: str,
                   max_age: float = 600) -> dict:
    """Consume a one-shot receipt; missing, stale, changed or used => raise."""
    p = Path(path)
    if not p.exists():
        raise ValueError("receipt missing; run the gate first")
    data = json.loads(p.read_text())
    if data.get("used"):
        raise ValueError("receipt already used")
    if data.get("action") != action or data.get("record") != record:
        raise ValueError("receipt is for a different action or record")
    if data.get("token") != record_token(action, record):
        raise ValueError("receipt token changed")
    if time.time() - float(data.get("ts") or 0) > max_age:
        raise ValueError("receipt expired")
    data["used"] = True
    p.write_text(json.dumps(data, ensure_ascii=False))
    return data


# ===== session budget & single-flight =====================================

class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Budget:
    max_uploads: int = 3
    max_opens: int = 10
    max_exports: int = 5
    max_deletes: int = 3
    max_minutes: float = 30.0
    uploads: int = 0
    opens: int = 0
    exports: int = 0
    deletes: int = 0
    started: float = field(default_factory=time.monotonic)

    def take(self, kind: str, n: int = 1) -> None:
        if (time.monotonic() - self.started) / 60 > self.max_minutes:
            raise BudgetExceeded("session time exhausted")
        limit = {"upload": self.max_uploads, "open": self.max_opens,
                 "export": self.max_exports, "delete": self.max_deletes}.get(kind)
        if limit is None:
            raise ValueError(f"unknown budget kind: {kind}")
        used = getattr(self, kind + "s", 0)
        if used + n > limit:
            raise BudgetExceeded(f"{kind} budget exhausted")
        setattr(self, kind + "s", used + n)


class SingleFlight:
    """One page, one action. A stale lock older than max_age is ignored."""

    def __init__(self, path: str | Path, max_age: float = 1800):
        self.path = Path(path)
        self.max_age = max_age

    def acquire(self) -> "SingleFlight":
        if self.path.exists():
            try:
                age = time.time() - self.path.stat().st_mtime
            except OSError:
                age = 0
            if age < self.max_age:
                raise RuntimeError(f"another action holds the lock: {self.path}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(str(time.time()))
        return self

    def release(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass

    def __enter__(self) -> "SingleFlight":
        return self.acquire()

    def __exit__(self, *exc) -> None:
        self.release()
