#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import telebot
from telebot import types
import subprocess
import os
import re
import signal
import sys
import ast
import time
import sqlite3
import logging
import datetime
import zipfile
import rarfile
import shutil
import threading
from contextlib import closing
from functools import wraps

# ═══════════════════════════════════════════════════
#           ⚙️  التكوينات الأساسية
# ═══════════════════════════════════════════════════
TOKEN            = "8181338741:AAGvS_umOT0R_EaWKkCJOBEgKUR3CbnrUvA"
ADMIN_IDS        = [8202070583]
MAX_FILES_NORMAL = 4
MAX_FILES_VIP    = 20
DB_NAME          = "bot_host.db"

# 💎 المطوّر الوحيد
DEVELOPERS = [
    ("red fox"),
]

# ═══════════════════════════════════════════════════
#  🎨  أزرار ملوّنة — تحديث تلجرام فبراير 2026
# ═══════════════════════════════════════════════════
class ColoredButton(types.InlineKeyboardButton):
    """
    زر إنلاين ملوَّن يستخدم خاصية color المُضافة في
    تحديث تلجرام فبراير 2026.
      color='red'   → 🔴 أحمر  (إيقاف / حذف)
      color='green' → 🟢 أخضر  (تشغيل / موافقة)
      color='blue'  → 🔵 أزرق  (معلومات / تنقل)
    """
    def __init__(self, text: str, color: str = None, **kwargs):
        super().__init__(text, **kwargs)
        self._btn_color = color  # 'red' | 'green' | 'blue'

    def to_dict(self) -> dict:
        d = super().to_dict()
        if self._btn_color:
            d["color"] = self._btn_color
        return d


def cb(text: str, color: str = None, *, callback_data: str = None, url: str = None) -> ColoredButton:
    """اختصار سريع لإنشاء زر ملوَّن"""
    kw = {}
    if callback_data is not None:
        kw["callback_data"] = callback_data
    if url is not None:
        kw["url"] = url
    return ColoredButton(text, color=color, **kw)


# ═══════════════════════════════════════════════════
#           📦  المكتبات المدمجة وخريطة الحزم
# ═══════════════════════════════════════════════════
BUILTINS = {
    'sys','os','re','math','random','datetime','time','json','pickle',
    'subprocess','threading','multiprocessing','socket','ssl','http',
    'urllib','xml','csv','sqlite3','hashlib','itertools','functools',
    'collections','argparse','glob','pathlib','shutil','logging','warnings',
    'traceback','inspect','weakref','copy','pprint','enum','typing',
    'dataclasses','abc','io','base64','codecs','gettext','locale','calendar',
    'decimal','fractions','statistics','cmath','errno','fnmatch','linecache',
    'posixpath','ntpath','genericpath','ast','keyword','token','tokenize',
    'parser','py_compile','compileall','dis','pickletools','pydoc','doctest',
    'unittest','venv','ensurepip','distutils','setuptools','pkg_resources',
    'builtins','__main__','ctypes','struct','array','mmap','fcntl','grp','pwd',
    'spwd','crypt','termios','tty','pty','select','selectors','asyncio',
    'concurrent','queue','sched','contextvars'
}

PACKAGE_MAP = {
    'PIL'          : 'Pillow',
    'sklearn'      : 'scikit-learn',
    'cv2'          : 'opencv-python',
    'bs4'          : 'beautifulsoup4',
    'yaml'         : 'pyyaml',
    'dotenv'       : 'python-dotenv',
    'dateutil'     : 'python-dateutil',
    'requests'     : 'requests',
    'flask'        : 'Flask',
    'django'       : 'Django',
    'tensorflow'   : 'tensorflow',
    'torch'        : 'torch',
    'keras'        : 'keras',
    'transformers' : 'transformers',
    'discord'      : 'discord.py',
    'telebot'      : 'pyTelegramBotAPI',
    'telegram'     : 'python-telegram-bot',
    'vkbottle'     : 'vkbottle',
    'aiogram'      : 'aiogram',
    'aiohttp'      : 'aiohttp',
    'fastapi'      : 'fastapi',
    'uvicorn'      : 'uvicorn',
    'pandas'       : 'pandas',
    'numpy'        : 'numpy',
    'matplotlib'   : 'matplotlib',
    'seaborn'      : 'seaborn',
    'plotly'       : 'plotly',
    'scipy'        : 'scipy',
    'sympy'        : 'sympy',
    'statsmodels'  : 'statsmodels',
    'xgboost'      : 'xgboost',
    'lightgbm'     : 'lightgbm',
    'catboost'     : 'catboost',
    'selenium'     : 'selenium',
    'playwright'   : 'playwright',
    'pyautogui'    : 'pyautogui',
    'pynput'       : 'pynput',
    'keyboard'     : 'keyboard',
    'mouse'        : 'mouse',
    'pygame'       : 'pygame',
}

# ═══════════════════════════════════════════════════
#           🗄️  قاعدة البيانات (WAL Mode — أسرع)
# ═══════════════════════════════════════════════════
def _make_conn() -> sqlite3.Connection:
    """اتصال SQLite محسَّن بوضع WAL للأداء العالي"""
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=2000")
    conn.execute("PRAGMA temp_store=MEMORY")
    return conn


def init_db():
    """إنشاء الجداول وإعداد قاعدة البيانات"""
    with closing(_make_conn()) as conn:
        with conn:
            conn.executescript('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id     INTEGER PRIMARY KEY,
                    username    TEXT,
                    first_name  TEXT,
                    last_name   TEXT,
                    is_admin    INTEGER DEFAULT 0,
                    is_vip      INTEGER DEFAULT 0,
                    vip_expiry  TEXT,
                    join_date   TEXT,
                    files_count INTEGER DEFAULT 0,
                    subscribed  INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS files (
                    file_id     TEXT PRIMARY KEY,
                    user_id     INTEGER,
                    name        TEXT,
                    path        TEXT,
                    pid         INTEGER,
                    status      TEXT,
                    uploaded_at TEXT,
                    token       TEXT,
                    FOREIGN KEY(user_id) REFERENCES users(user_id)
                );
                CREATE TABLE IF NOT EXISTS channels (
                    channel_id   INTEGER PRIMARY KEY,
                    channel_link TEXT,
                    mandatory    INTEGER DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key   TEXT PRIMARY KEY,
                    value TEXT
                );
            ''')
            for admin_id in ADMIN_IDS:
                conn.execute('''
                    INSERT OR IGNORE INTO users (user_id, username, is_admin, join_date, subscribed)
                    VALUES (?, ?, 1, ?, 1)
                ''', (admin_id, "admin", datetime.datetime.now().isoformat()))
            conn.commit()


def get_setting(key: str, default: str = "") -> str:
    with closing(_make_conn()) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else default


def set_setting(key: str, value: str):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))


def get_file_by_rowid(rowid):
    with closing(_make_conn()) as conn:
        row = conn.execute("SELECT file_id FROM files WHERE rowid=?", (rowid,)).fetchone()
        return row[0] if row else None


def get_rowid_for_file(file_id):
    with closing(_make_conn()) as conn:
        row = conn.execute("SELECT rowid FROM files WHERE file_id=?", (file_id,)).fetchone()
        return row[0] if row else None


# ═══════════════════════════════════════════════════
#           👤  دوال المستخدمين
# ═══════════════════════════════════════════════════
def get_user(user_id):
    with closing(_make_conn()) as conn:
        return conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()


def register_user(user_id, username, first_name, last_name):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name, last_name, join_date, subscribed)
                VALUES (?, ?, ?, ?, ?, 0)
            ''', (user_id, username, first_name, last_name, datetime.datetime.now().isoformat()))
            conn.execute('''
                UPDATE users SET username=?, first_name=?, last_name=? WHERE user_id=?
            ''', (username, first_name, last_name, user_id))


def set_subscribed(user_id, value):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute("UPDATE users SET subscribed=? WHERE user_id=?", (1 if value else 0, user_id))


def is_subscribed(user_id):
    with closing(_make_conn()) as conn:
        row = conn.execute("SELECT subscribed FROM users WHERE user_id=?", (user_id,)).fetchone()
        return bool(row and row[0] == 1)


def is_admin(user_id):
    with closing(_make_conn()) as conn:
        row = conn.execute("SELECT is_admin FROM users WHERE user_id=?", (user_id,)).fetchone()
        return bool(row and row[0] == 1)


def is_vip(user_id):
    with closing(_make_conn()) as conn:
        row = conn.execute("SELECT is_vip, vip_expiry FROM users WHERE user_id=?", (user_id,)).fetchone()
        if row and row[0] == 1:
            if row[1]:
                expiry = datetime.datetime.fromisoformat(row[1])
                if expiry > datetime.datetime.now():
                    return True
                else:
                    conn.execute("UPDATE users SET is_vip=0, vip_expiry=NULL WHERE user_id=?", (user_id,))
                    conn.commit()
                    return False
            return True
        return False


def get_user_files_count(user_id):
    with closing(_make_conn()) as conn:
        return conn.execute("SELECT COUNT(*) FROM files WHERE user_id=?", (user_id,)).fetchone()[0]


def can_upload(user_id):
    if is_admin(user_id):
        return True
    count = get_user_files_count(user_id)
    return count < (MAX_FILES_VIP if is_vip(user_id) else MAX_FILES_NORMAL)


def add_file_to_db(file_id, user_id, name, path, pid, token):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute('''
                INSERT INTO files (file_id, user_id, name, path, pid, status, uploaded_at, token)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (file_id, user_id, name, path, pid,
                  'running' if pid else 'stopped',
                  datetime.datetime.now().isoformat(), token))
            conn.execute("UPDATE users SET files_count=files_count+1 WHERE user_id=?", (user_id,))


def update_file_status(file_id, pid, status):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute("UPDATE files SET pid=?, status=? WHERE file_id=?", (pid, status, file_id))


def delete_file_from_db(file_id):
    with closing(_make_conn()) as conn:
        with conn:
            row = conn.execute("SELECT user_id FROM files WHERE file_id=?", (file_id,)).fetchone()
            if row:
                conn.execute("DELETE FROM files WHERE file_id=?", (file_id,))
                conn.execute("UPDATE users SET files_count=files_count-1 WHERE user_id=?", (row[0],))


def get_user_files(user_id):
    with closing(_make_conn()) as conn:
        return conn.execute(
            "SELECT file_id, name, pid, status, token FROM files WHERE user_id=?", (user_id,)).fetchall()


def get_all_files():
    with closing(_make_conn()) as conn:
        return conn.execute("SELECT file_id, user_id, name, pid, status FROM files").fetchall()


def get_all_users():
    with closing(_make_conn()) as conn:
        return conn.execute(
            "SELECT user_id, username, first_name, last_name, is_admin, is_vip FROM users").fetchall()


def get_mandatory_channels():
    with closing(_make_conn()) as conn:
        return conn.execute(
            "SELECT channel_id, channel_link FROM channels WHERE mandatory=1").fetchall()


def add_channel(channel_id, channel_link):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute(
                "INSERT OR IGNORE INTO channels (channel_id, channel_link, mandatory) VALUES (?, ?, 1)",
                (channel_id, channel_link))


def remove_channel(channel_id):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute("DELETE FROM channels WHERE channel_id=?", (channel_id,))


def set_admin(user_id, value):
    with closing(_make_conn()) as conn:
        with conn:
            conn.execute("UPDATE users SET is_admin=? WHERE user_id=?", (1 if value else 0, user_id))


def set_vip(user_id, value, expiry_days=None):
    with closing(_make_conn()) as conn:
        with conn:
            expiry = None
            if value and expiry_days:
                expiry = (datetime.datetime.now() + datetime.timedelta(days=expiry_days)).isoformat()
            conn.execute("UPDATE users SET is_vip=?, vip_expiry=? WHERE user_id=?",
                         (1 if value else 0, expiry, user_id))


def delete_user(user_id):
    with closing(_make_conn()) as conn:
        with conn:
            for (path,) in conn.execute("SELECT path FROM files WHERE user_id=?", (user_id,)):
                try:
                    if path and os.path.exists(path):
                        os.remove(path)
                except:
                    pass
            conn.execute("DELETE FROM files WHERE user_id=?", (user_id,))
            conn.execute("DELETE FROM users WHERE user_id=?", (user_id,))


def get_all_admins():
    with closing(_make_conn()) as conn:
        return [r[0] for r in conn.execute("SELECT user_id FROM users WHERE is_admin=1")]


# ═══════════════════════════════════════════════════
#       🔔  الاشتراك الإجباري
# ═══════════════════════════════════════════════════
def check_all_subscriptions(user_id):
    channels = get_mandatory_channels()
    if not channels:
        return True, None
    unsubscribed = []
    for channel_id, channel_link in channels:
        try:
            member = bot.get_chat_member(channel_id, user_id)
            if member.status not in ('member', 'administrator', 'creator'):
                unsubscribed.append(channel_link)
        except Exception as e:
            logger.error(f"check_sub {user_id}@{channel_id}: {e}")
            unsubscribed.append(channel_link)
    return (not unsubscribed), (unsubscribed or None)


def subscription_required(func):
    @wraps(func)
    def wrapper(msg_or_call, *args, **kwargs):
        uid = (msg_or_call.from_user.id
               if hasattr(msg_or_call, 'from_user')
               else getattr(getattr(msg_or_call, 'chat', None), 'id', None))
        if not uid:
            return func(msg_or_call, *args, **kwargs)
        if is_admin(uid):
            return func(msg_or_call, *args, **kwargs)
        ok, _ = check_all_subscriptions(uid)
        if not ok:
            send_subscription_required_message(msg_or_call, uid)
            return
        return func(msg_or_call, *args, **kwargs)
    return wrapper


def send_subscription_required_message(msg_or_call, user_id):
    channels = get_mandatory_channels()
    text  = "⚠️ **يجب الاشتراك في القنوات التالية لاستخدام البوت:**\n\n"
    markup = types.InlineKeyboardMarkup()
    for _, link in channels:
        text += f"• {link}\n"
        markup.add(cb("📢 اشترك الآن ✨", color="blue", url=link))
    markup.add(cb("✅ تحقق من الاشتراك", color="green",
                  callback_data=f"check_sub_{user_id}"))
    if hasattr(msg_or_call, 'chat'):
        bot.send_message(msg_or_call.chat.id, text, parse_mode='Markdown',
                         reply_markup=markup, disable_web_page_preview=True)
    else:
        bot.edit_message_text(text,
                              msg_or_call.message.chat.id,
                              msg_or_call.message.message_id,
                              parse_mode='Markdown', reply_markup=markup,
                              disable_web_page_preview=True)


# ═══════════════════════════════════════════════════
#       📂  الأرشيفات
# ═══════════════════════════════════════════════════
def extract_archive(file_path: str, extract_to: str) -> bool:
    try:
        if file_path.endswith('.zip'):
            with zipfile.ZipFile(file_path, 'r') as z:
                z.extractall(extract_to)
            return True
        elif file_path.endswith('.rar'):
            with rarfile.RarFile(file_path, 'r') as r:
                r.extractall(extract_to)
            return True
    except Exception as e:
        logger.error(f"extract error: {e}")
    return False


def find_py_files(directory: str) -> list:
    result = []
    for root, _, files in os.walk(directory):
        for f in files:
            if f.endswith('.py'):
                result.append(os.path.join(root, f))
    return result


# ═══════════════════════════════════════════════════
#       ⚡  إدارة العمليات — تثبيت متوازٍ للسرعة
# ═══════════════════════════════════════════════════
def get_imports(code: str) -> set:
    try:
        tree = ast.parse(code)
    except:
        return set()
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split('.')[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split('.')[0])
    return imports


def _install_single(mod: str, results: dict, lock: threading.Lock):
    """تثبيت حزمة واحدة في thread مستقل"""
    pkg = PACKAGE_MAP.get(mod, mod)
    try:
        __import__(mod)
        with lock:
            results[mod] = f"⏩ {pkg} مثبت مسبقاً"
        return
    except ImportError:
        pass
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", pkg],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120
        )
        with lock:
            results[mod] = f"✅ تم تثبيت {pkg}"
    except Exception:
        with lock:
            results[mod] = f"❌ فشل تثبيت {pkg}"


def install_needed(file_path: str) -> str:
    """⚡ تثبيت المكتبات بالتوازي — أسرع بكثير"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
        modules = [m for m in get_imports(code) if m not in BUILTINS]
        if not modules:
            return "✅ لا توجد مكتبات خارجية."
        results: dict = {}
        lock = threading.Lock()
        threads = [
            threading.Thread(target=_install_single, args=(m, results, lock), daemon=True)
            for m in modules
        ]
        for t in threads: t.start()
        for t in threads: t.join()
        return "\n".join(results.values())
    except Exception as e:
        return f"⚠️ خطأ في التثبيت: {e}"


def get_token(file_path: str) -> str:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        m = re.search(r'TOKEN\s*=\s*[\'"]([^\'"]*)[\'"]', content)
        return m.group(1) if m else "غير موجود"
    except:
        return "خطأ"


def run_bot(file_path: str):
    try:
        kw = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if sys.platform != "win32":
            kw['preexec_fn'] = os.setsid
        else:
            kw['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
        proc = subprocess.Popen([sys.executable, file_path], **kw)
        return proc.pid
    except Exception as e:
        logger.error(f"run_bot {file_path}: {e}")
        return None


def stop_bot(pid: int) -> bool:
    try:
        if sys.platform != "win32":
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        else:
            os.kill(pid, signal.CTRL_BREAK_EVENT)
        return True
    except:
        try:
            os.kill(pid, signal.SIGKILL)
            return True
        except:
            return False


# ═══════════════════════════════════════════════════
#       🌐  ويب هوك — الضبط من لوحة الأدمن
# ═══════════════════════════════════════════════════
def set_webhook_url(url: str) -> tuple:
    try:
        result = bot.set_webhook(url=url, drop_pending_updates=True)
        if result:
            set_setting("webhook_url", url)
            return True, f"✅ **تم رفع الويب هوك بنجاح!** 🎉\n\n🔗 الرابط:\n`{url}`"
        return False, "❌ فشل رفع الويب هوك. تأكد من صحة الرابط."
    except Exception as e:
        return False, f"❌ خطأ: `{e}`"


def delete_webhook_url() -> tuple:
    try:
        bot.delete_webhook(drop_pending_updates=True)
        set_setting("webhook_url", "")
        return True, "✅ تم حذف الويب هوك.\nالبوت يعمل الآن بـ Polling ⚡"
    except Exception as e:
        return False, f"❌ خطأ: `{e}`"


def get_webhook_info_text() -> str:
    try:
        info     = bot.get_webhook_info()
        url      = info.url or "—"
        pending  = info.pending_update_count
        last_err = info.last_error_message or "—"
        active   = "🟢 مفعّل" if info.url else "🔴 غير مفعّل"
        return (f"🌐 **حالة الويب هوك**\n\n"
                f"📡 الحالة: {active}\n"
                f"🔗 الرابط: `{url}`\n"
                f"📬 طلبات معلّقة: `{pending}`\n"
                f"⚠️ آخر خطأ: `{last_err}`")
    except Exception as e:
        return f"❌ تعذّر جلب المعلومات: `{e}`"


# ═══════════════════════════════════════════════════
#       🖥️  إعداد البوت
# ═══════════════════════════════════════════════════
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

bot = telebot.TeleBot(
    TOKEN,
    parse_mode=None,
    threaded=True,
    num_threads=8          # ⚡ معالجة متوازية
)


# ═══════════════════════════════════════════════════
#       🎨  واجهة المستخدم — القوائم والأزرار
# ═══════════════════════════════════════════════════
def get_welcome_text(user_id: int) -> str:
    user       = get_user(user_id)
    first_name = (user[2] or user[1] or f"مستخدم {user_id}") if user else f"مستخدم {user_id}"
    vip_badge  = "⭐ VIP"  if is_vip(user_id)   else ""
    adm_badge  = "👑 أدمن" if is_admin(user_id) else ""
    badges     = " │ ".join(filter(None, [vip_badge, adm_badge]))
    files_used = get_user_files_count(user_id)
    files_lim  = "♾️" if is_admin(user_id) else (str(MAX_FILES_VIP) if is_vip(user_id) else str(MAX_FILES_NORMAL))
    tier       = f"🏅 {badges}" if badges else "👤 مستخدم"
    return (
        f"╔══════════════════════════╗\n"
        f"  🤖 **Python Host Pro** ⚡\n"
        f"  💎 by [@R3D_19\\_M](https://t.me/R3D_19)\n"
        f"╚══════════════════════════╝\n\n"
        f"👋 أهلاً **{first_name}**! ✨\n\n"
        f"━━━━━━ 📋 حسابك ━━━━━━\n"
        f"🆔 المعرف: `{user_id}`\n"
        f"{tier}\n"
        f"📂 الملفات: `{files_used}` / `{files_lim}`\n\n"
        f"━━━━━━ ⚡ المميزات ━━━━━━\n"
        f"🟢 رفع وتشغيل ملفات `.py`\n"
        f"🟢 أرشيفات `zip` و `rar`\n"
        f"🟢 تثبيت مكتبات متوازٍ ⚡\n"
        f"🟢 تحكم: تشغيل / إيقاف / إعادة 🔄\n"
        f"🟢 نظام VIP بلا حدود ⭐\n"
        f"🟢 إشعارات فورية 🔔\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
    )


def main_menu(user_id: int) -> types.InlineKeyboardMarkup:
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        cb("📤 رفع ملف جديد ✨", color="green", callback_data="upload"),
        cb("🗂 ملفاتي",          color="blue",  callback_data="my_files"),
    )
    if is_admin(user_id):
        m.add(cb("⚙️ لوحة التحكم 👑", color="blue", callback_data="admin_panel"))
    m.add(cb("💎 المطوّر", color="blue", callback_data="devs"))
    return m


def my_files_markup(user_id: int, page: int = 0):
    files = get_user_files(user_id)
    if not files:
        return (None,
                "🗂 **ملفاتي**\n\n⚠️ لا توجد ملفات بعد.\nارفع `.py` أو أرشيف مضغوط للبدء. 🚀",
                None)
    per_page    = 5
    start, end  = page * per_page, (page + 1) * per_page
    total_pages = (len(files) + per_page - 1) // per_page
    m = types.InlineKeyboardMarkup(row_width=1)
    for file_id, name, pid, status, token in files[start:end]:
        icon  = "🟢" if pid else "🔴"
        state = "يعمل" if pid else "متوقف"
        short = (name[:20] + "…") if len(name) > 20 else name
        rowid = get_rowid_for_file(file_id)
        if rowid:
            m.add(cb(f"{icon} {short}  [{state}]", color="blue",
                     callback_data=f"filectl_{rowid}"))
    nav = []
    if page > 0:
        nav.append(cb("◀️ السابق", callback_data=f"myfiles_page_{page-1}"))
    if end < len(files):
        nav.append(cb("التالي ▶️", callback_data=f"myfiles_page_{page+1}"))
    if nav:
        m.row(*nav)
    m.add(cb("🏠 الرئيسية", color="blue", callback_data="back_to_main"))
    return m, f"🗂 **ملفاتي** — {page+1}/{total_pages}\n\nاختر ملفاً للتحكم:", None


def file_control_markup(file_id: str, user_id: int) -> types.InlineKeyboardMarkup:
    rowid = get_rowid_for_file(file_id)
    rid   = rowid if rowid else file_id
    m     = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        cb("▶️ تشغيل",        color="green", callback_data=f"run_{rid}"),
        cb("⏹️ إيقاف",         color="red",   callback_data=f"stop_{rid}"),
        cb("🔄 إعادة تشغيل",  color="blue",  callback_data=f"restart_{rid}"),
        cb("🗑️ حذف الملف",    color="red",   callback_data=f"del_{rid}"),
    )
    m.add(cb("◀️ رجوع للملفات", color="blue", callback_data="my_files"))
    return m


def admin_panel_markup() -> types.InlineKeyboardMarkup:
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        cb("👥 المستخدمون",      color="blue", callback_data="admin_users"),
        cb("📂 الملفات",          color="blue", callback_data="admin_files"),
        cb("📢 إذاعة 🔔",         color="blue", callback_data="admin_broadcast"),
        cb("👑 إدارة الأدمن",    color="blue", callback_data="admin_manage_admins"),
        cb("⭐ إدارة VIP",        color="blue", callback_data="admin_manage_vip"),
        cb("📢 قنوات الاشتراك",  color="blue", callback_data="admin_channels"),
        cb("🌐 ويب هوك",          color="green", callback_data="admin_webhook"),
        cb("🔙 الرئيسية",         color="blue", callback_data="back_to_main"),
    )
    return m


def admin_manage_admins_markup() -> types.InlineKeyboardMarkup:
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        cb("➕ إضافة أدمن", color="green", callback_data="admin_add_admin"),
        cb("➖ حذف أدمن",   color="red",   callback_data="admin_remove_admin"),
        cb("🔙 رجوع",       color="blue",  callback_data="admin_panel"),
    )
    return m


def admin_manage_vip_markup() -> types.InlineKeyboardMarkup:
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        cb("⭐ إضافة VIP", color="green", callback_data="admin_add_vip"),
        cb("❌ حذف VIP",   color="red",   callback_data="admin_remove_vip"),
        cb("🔙 رجوع",      color="blue",  callback_data="admin_panel"),
    )
    return m


def admin_webhook_markup() -> types.InlineKeyboardMarkup:
    m = types.InlineKeyboardMarkup(row_width=1)
    m.add(
        cb("📥 رفع ويب هوك جديد ✨",  color="green", callback_data="admin_webhook_set"),
        cb("🗑️ حذف الويب هوك",        color="red",   callback_data="admin_webhook_del"),
        cb("📊 تحديث الحالة 🔄",       color="blue",  callback_data="admin_webhook_info"),
        cb("🔙 رجوع للوحة التحكم",     color="blue",  callback_data="admin_panel"),
    )
    return m


def users_list_markup(page: int = 0):
    users = get_all_users()
    if not users:
        return None, "لا يوجد مستخدمون.", None
    per_page    = 5
    start, end  = page * per_page, (page + 1) * per_page
    total_pages = (len(users) + per_page - 1) // per_page
    m = types.InlineKeyboardMarkup(row_width=1)
    for uid, uname, fname, lname, adm, vip in users[start:end]:
        name  = fname or uname or str(uid)
        badge = "👑 " if adm else ("⭐ " if vip else "")
        m.add(cb(f"{badge}{name} ({uid})", color="blue",
                 callback_data=f"admin_user_{uid}"))
    nav = []
    if page > 0:
        nav.append(cb("◀️ السابق", callback_data=f"admin_users_page_{page-1}"))
    if end < len(users):
        nav.append(cb("التالي ▶️", callback_data=f"admin_users_page_{page+1}"))
    if nav:
        m.row(*nav)
    m.add(cb("🔙 رجوع", color="blue", callback_data="admin_panel"))
    return m, f"👥 **المستخدمون** (صفحة {page+1}/{total_pages})", None


def user_control_markup(target_id: int) -> types.InlineKeyboardMarkup:
    m = types.InlineKeyboardMarkup(row_width=2)
    m.add(
        cb("⭐ جعل VIP",        color="green", callback_data=f"admin_make_vip_{target_id}"),
        cb("❌ إزالة VIP",      color="red",   callback_data=f"admin_remove_vip_{target_id}"),
        cb("👑 جعل أدمن",      color="green", callback_data=f"admin_make_admin_{target_id}"),
        cb("❌ إزالة أدمن",    color="red",   callback_data=f"admin_remove_admin_{target_id}"),
        cb("🗑️ حذف المستخدم",  color="red",   callback_data=f"admin_del_user_{target_id}"),
        cb("📂 ملفاته",          color="blue",  callback_data=f"admin_user_files_{target_id}"),
        cb("🔙 رجوع",            color="blue",  callback_data="admin_users"),
    )
    return m


def all_files_markup(page: int = 0):
    files = get_all_files()
    if not files:
        return None, "لا توجد ملفات.", None
    per_page    = 5
    start, end  = page * per_page, (page + 1) * per_page
    total_pages = (len(files) + per_page - 1) // per_page
    m = types.InlineKeyboardMarkup(row_width=2)
    for file_id, uid, name, pid, status in files[start:end]:
        icon = "🟢" if pid else "🔴"
        m.add(cb(f"{icon} {name[:14]}… (👤{uid})", color="blue",
                 callback_data=f"admin_file_{file_id}"))
    nav = []
    if page > 0:
        nav.append(cb("◀️ السابق", callback_data=f"admin_files_page_{page-1}"))
    if end < len(files):
        nav.append(cb("التالي ▶️", callback_data=f"admin_files_page_{page+1}"))
    if nav:
        m.row(*nav)
    m.add(cb("🔙 رجوع", color="blue", callback_data="admin_panel"))
    return m, f"📂 **الملفات** (صفحة {page+1}/{total_pages})", None


def channels_markup() -> types.InlineKeyboardMarkup:
    channels = get_mandatory_channels()
    m = types.InlineKeyboardMarkup(row_width=1)
    for cid, link in channels:
        m.add(cb(f"🗑️ {cid} — {link[:28]}…", color="red",
                 callback_data=f"admin_channel_del_{cid}"))
    if not channels:
        m.add(cb("⚠️ لا توجد قنوات", callback_data="noop"))
    m.add(
        cb("➕ إضافة قناة جديدة ✨", color="green", callback_data="admin_add_channel"),
        cb("🔙 رجوع",                color="blue",  callback_data="admin_panel"),
    )
    return m


# ═══════════════════════════════════════════════════
#       📬  أوامر البوت
# ═══════════════════════════════════════════════════
@bot.message_handler(commands=['start'])
def start_cmd(message):
    user = message.from_user
    register_user(user.id, user.username, user.first_name, user.last_name)
    ok, _ = check_all_subscriptions(user.id)
    if not ok:
        send_subscription_required_message(message, user.id)
        return
    set_subscribed(user.id, True)
    bot.send_message(message.chat.id, get_welcome_text(user.id),
                     parse_mode='Markdown', reply_markup=main_menu(user.id))


@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("check_sub_"))
def check_subscription_callback(call):
    user_id = int(call.data.split("_")[-1])
    if user_id != call.from_user.id:
        bot.answer_callback_query(call.id, "هذا الزر ليس لك ❌", show_alert=True)
        return
    ok, _ = check_all_subscriptions(user_id)
    if ok:
        set_subscribed(user_id, True)
        bot.answer_callback_query(call.id, "✅ تم التحقق! يمكنك الاستخدام الآن. 🎉")
        bot.edit_message_text(get_welcome_text(user_id),
                              call.message.chat.id, call.message.message_id,
                              parse_mode='Markdown', reply_markup=main_menu(user_id))
    else:
        bot.answer_callback_query(call.id,
                                  "❌ لم تشترك في جميع القنوات بعد. اشترك ثم اضغط تحقق.",
                                  show_alert=True)


@bot.message_handler(commands=['admin'])
def admin_cmd(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, "❌ هذا الأمر للأدمن فقط.")
        return
    bot.send_message(message.chat.id, "👑 **لوحة التحكم** ⚡",
                     parse_mode='Markdown', reply_markup=admin_panel_markup())


@bot.message_handler(commands=['developer'])
def developer_cmd(message):
    m = types.InlineKeyboardMarkup()
    for name, url in DEVELOPERS:
        m.add(cb(name, color="blue", url=url))
    bot.send_message(message.chat.id, "💎 **المطوّر**",
                     parse_mode='Markdown', reply_markup=m)


# ═══════════════════════════════════════════════════
#       📤  رفع الملفات
# ═══════════════════════════════════════════════════
@bot.message_handler(content_types=['document'])
@subscription_required
def handle_file(message):
    user_id   = message.from_user.id
    if not can_upload(user_id):
        limit = MAX_FILES_VIP if is_vip(user_id) else MAX_FILES_NORMAL
        bot.reply_to(message,
                     f"❌ وصلت للحد الأقصى `{limit}` ملف.\n"
                     + ("⭐ ترقية لـ VIP تتيح لك 20 ملف!"
                        if not is_vip(user_id) else "تواصل مع الأدمن لرفع الحد."))
        return

    doc       = message.document
    file_name = doc.file_name
    if not (file_name.endswith('.py') or file_name.endswith('.zip') or file_name.endswith('.rar')):
        bot.reply_to(message, "❌ يرجى رفع ملف `.py` أو `.zip` أو `.rar` فقط.")
        return

    wait_msg = bot.reply_to(message, "⏳ جاري التحميل والتثبيت… ⚡")
    try:
        finfo     = bot.get_file(doc.file_id)
        data      = bot.download_file(finfo.file_path)
        user_dir  = f"files/{user_id}"
        os.makedirs(user_dir, exist_ok=True)
        safe_name = re.sub(r'[^\w\-_\.]', '_', file_name)
        file_path = os.path.join(user_dir, safe_name)
        with open(file_path, 'wb') as f:
            f.write(data)

        # ── أرشيف مضغوط ──
        if file_name.endswith('.zip') or file_name.endswith('.rar'):
            extract_dir = os.path.join(user_dir, os.path.splitext(safe_name)[0])
            os.makedirs(extract_dir, exist_ok=True)
            if extract_archive(file_path, extract_dir):
                py_files = find_py_files(extract_dir)
                if not py_files:
                    bot.edit_message_text(
                        "❌ **لم يُعثر على ملفات `.py` داخل الأرشيف.**",
                        message.chat.id, wait_msg.message_id, parse_mode='Markdown')
                    os.remove(file_path)
                    shutil.rmtree(extract_dir, ignore_errors=True)
                    return
                mu = types.InlineKeyboardMarkup()
                for pyf in py_files:
                    rel = os.path.relpath(pyf, extract_dir)
                    mu.add(cb(rel, color="green",
                              callback_data=f"select_py_{doc.file_id}_{rel}"))
                mu.add(cb("❌ إلغاء", color="red", callback_data="cancel_extract"))
                bot.edit_message_text(
                    f"📦 **تم فك الضغط بنجاح** ✅\n"
                    f"وُجد `{len(py_files)}` ملف `.py` — اختر:",
                    message.chat.id, wait_msg.message_id,
                    parse_mode='Markdown', reply_markup=mu)
                if not hasattr(bot, 'extract_data'):
                    bot.extract_data = {}
                bot.extract_data[doc.file_id] = {
                    'user_id': user_id, 'extract_dir': extract_dir,
                    'py_files': py_files, 'original_path': file_path
                }
                return
            else:
                bot.edit_message_text("❌ **فشل فك الضغط. تأكد من صحة الملف.**",
                                      message.chat.id, wait_msg.message_id, parse_mode='Markdown')
                os.remove(file_path)
                return

        # ── ملف .py مباشر ──
        install_result = install_needed(file_path)
        token          = get_token(file_path)
        pid            = run_bot(file_path)
        add_file_to_db(doc.file_id, user_id, file_name, file_path, pid, token)
        status = f"✅ يعمل (PID: {pid})" if pid else "❌ فشل التشغيل"

        bot.edit_message_text(
            f"✅ **تم رفع الملف بنجاح** 🎉\n\n"
            f"📄 **الاسم:** `{file_name}`\n"
            f"🔑 **التوكن:** `{token}`\n"
            f"📦 **تثبيت المكتبات:**\n{install_result}\n"
            f"🚀 **حالة التشغيل:** {status}",
            message.chat.id, wait_msg.message_id,
            parse_mode='Markdown', reply_markup=main_menu(user_id))

        # إشعار الأدمن في الخلفية
        user_info   = (f"👤 **المستخدم:** {message.from_user.first_name} "
                       f"(@{message.from_user.username})\n🆔 **ID:** `{user_id}`")
        file_info   = f"📄 **الملف:** `{file_name}`\n🔑 **التوكن:** `{token}`"
        status_info = f"🚀 **التشغيل:** {status}\n📦 **التثبيت:**\n{install_result}"

        def _notify():
            for admin_id in get_all_admins():
                try:
                    bot.send_message(admin_id,
                        f"📦 **رفع ملف جديد** 🔔\n\n{user_info}\n\n{file_info}\n\n{status_info}",
                        parse_mode='Markdown')
                    with open(file_path, 'rb') as fh:
                        bot.send_document(admin_id, fh, caption=f"📎 {file_name}")
                    bot.send_message(admin_id,
                        f"```\nالمستخدم: {message.from_user.first_name} (@{message.from_user.username})\nالملف: {file_name}\nالتوكن: {token}\nالحالة: {status}\n```",
                        parse_mode='Markdown')
                except Exception as e:
                    logger.error(f"notify admin {admin_id}: {e}")

        threading.Thread(target=_notify, daemon=True).start()

    except Exception as e:
        logger.exception("handle_file error")
        bot.edit_message_text(f"❌ **حدث خطأ:**\n`{e}`",
                              message.chat.id, wait_msg.message_id, parse_mode='Markdown')


# ═══════════════════════════════════════════════════
#       📦  اختيار ملف من أرشيف
# ═══════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("select_py_"))
def select_py_from_archive(call):
    parts    = call.data.split('_')
    file_id  = parts[2]
    rel_path = '_'.join(parts[3:])
    if not hasattr(bot, 'extract_data') or file_id not in bot.extract_data:
        bot.answer_callback_query(call.id, "انتهت صلاحية هذه العملية.", show_alert=True)
        return
    d = bot.extract_data[file_id]
    if call.from_user.id != d['user_id']:
        bot.answer_callback_query(call.id, "هذا الملف ليس لك.", show_alert=True)
        return
    full_path = next(
        (p for p in d['py_files'] if os.path.relpath(p, d['extract_dir']) == rel_path), None)
    if not full_path:
        bot.answer_callback_query(call.id, "الملف غير موجود.", show_alert=True)
        return

    install_result = install_needed(full_path)
    token          = get_token(full_path)
    pid            = run_bot(full_path)
    unique_id      = f"{file_id}_{rel_path}"
    add_file_to_db(unique_id, d['user_id'], rel_path, full_path, pid, token)
    status = f"✅ يعمل (PID: {pid})" if pid else "❌ فشل التشغيل"

    bot.edit_message_text(
        f"✅ **تم تشغيل الملف** 🚀\n\n"
        f"📄 **الاسم:** `{rel_path}`\n"
        f"🔑 **التوكن:** `{token}`\n"
        f"📦 **تثبيت المكتبات:**\n{install_result}\n"
        f"🚀 **حالة التشغيل:** {status}",
        call.message.chat.id, call.message.message_id,
        parse_mode='Markdown', reply_markup=main_menu(d['user_id']))

    def _notify():
        for admin_id in get_all_admins():
            try:
                bot.send_message(admin_id,
                    f"📦 **رفع ملف (من أرشيف)** 🔔\n\n"
                    f"👤 {call.from_user.first_name} (@{call.from_user.username})\n"
                    f"🆔 `{d['user_id']}`\n📄 `{rel_path}`\n🔑 `{token}`\n🚀 {status}",
                    parse_mode='Markdown')
                with open(full_path, 'rb') as fh:
                    bot.send_document(admin_id, fh, caption=f"📎 {rel_path}")
            except Exception as e:
                logger.error(f"notify admin: {e}")

    threading.Thread(target=_notify, daemon=True).start()
    del bot.extract_data[file_id]
    bot.answer_callback_query(call.id, "✅ تم تشغيل الملف 🚀")


@bot.callback_query_handler(func=lambda c: c.data == "cancel_extract")
def cancel_extract(call):
    if hasattr(bot, 'extract_data'):
        for fid, d in list(bot.extract_data.items()):
            if d['user_id'] == call.from_user.id:
                try:
                    os.remove(d['original_path'])
                    shutil.rmtree(d['extract_dir'], ignore_errors=True)
                except:
                    pass
                del bot.extract_data[fid]
    bot.edit_message_text("❌ **تم الإلغاء.**",
                          call.message.chat.id, call.message.message_id,
                          parse_mode='Markdown')
    bot.answer_callback_query(call.id)


# ═══════════════════════════════════════════════════
#       🔘  معالج الأزرار الرئيسي
# ═══════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: True)
@subscription_required
def callback_handler(call):
    data    = call.data
    chat_id = call.message.chat.id
    msg_id  = call.message.message_id
    uid     = call.from_user.id

    def need_admin() -> bool:
        if not is_admin(uid):
            bot.answer_callback_query(call.id, "⛔ غير مصرح", show_alert=True)
            return True
        return False

    def ack(text=None):
        bot.answer_callback_query(call.id, text)

    # ── عام ──────────────────────────────────────
    if data == "noop":
        ack()

    elif data == "back_to_main":
        bot.edit_message_text(get_welcome_text(uid), chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=main_menu(uid))
        ack()

    elif data == "upload":
        bot.send_message(chat_id,
                         "📤 أرسل ملف `.py` أو `.zip` أو `.rar` الآن. ⚡")
        ack()

    elif data == "my_files":
        mu, text, _ = my_files_markup(uid)
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown',
                              reply_markup=mu if mu else main_menu(uid))
        ack()

    elif data.startswith("myfiles_page_"):
        page = int(data.split("_")[-1])
        mu, text, _ = my_files_markup(uid, page)
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown', reply_markup=mu)
        ack()

    elif data.startswith("filectl_"):
        rowid   = data[8:]
        file_id = get_file_by_rowid(rowid)
        if not file_id:
            bot.answer_callback_query(call.id, "❌ الملف غير موجود", show_alert=True); return
        with closing(_make_conn()) as conn:
            row = conn.execute(
                "SELECT name, pid, status, token, path FROM files WHERE file_id=? AND user_id=?",
                (file_id, uid)).fetchone()
        if not row:
            bot.answer_callback_query(call.id, "❌ لا تملك صلاحية الوصول", show_alert=True); return
        name, pid, status, token, path = row
        icon = "🟢 يعمل" if pid else "🔴 متوقف"
        text = (f"📄 **{name}**\n━━━━━━━━━━━━━━\n"
                f"🔑 التوكن: `{token}`\n"
                f"📊 الحالة: {icon}\n"
                + (f"🆔 PID: `{pid}`\n" if pid else "")
                + f"📂 المسار: `{path}`")
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown',
                              reply_markup=file_control_markup(file_id, uid))
        ack()

    # ── تحكم بالملفات ─────────────────────────────
    elif data.startswith("run_"):
        rowid = data[4:]
        fid   = get_file_by_rowid(rowid)
        if not fid: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        with closing(_make_conn()) as conn:
            row = conn.execute("SELECT path, user_id, pid FROM files WHERE file_id=?", (fid,)).fetchone()
        if not row: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        path, owner, cur_pid = row
        if owner != uid and not is_admin(uid):
            bot.answer_callback_query(call.id, "⛔ لا تملك الصلاحية", show_alert=True); return
        if cur_pid:
            bot.answer_callback_query(call.id, "⚠️ الملف يعمل بالفعل!", show_alert=True); return
        pid = run_bot(path)
        if pid:
            update_file_status(fid, pid, 'running')
            ack("✅ تم التشغيل 🟢")
            bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=file_control_markup(fid, uid))
        else:
            bot.answer_callback_query(call.id, "❌ فشل التشغيل — تحقق من الملف", show_alert=True)

    elif data.startswith("stop_"):
        rowid = data[5:]
        fid   = get_file_by_rowid(rowid)
        if not fid: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        with closing(_make_conn()) as conn:
            row = conn.execute("SELECT pid, user_id FROM files WHERE file_id=?", (fid,)).fetchone()
        if not row: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        pid, owner = row
        if owner != uid and not is_admin(uid):
            bot.answer_callback_query(call.id, "⛔ لا تملك الصلاحية", show_alert=True); return
        if not pid:
            bot.answer_callback_query(call.id, "⚠️ الملف متوقف بالفعل", show_alert=True); return
        if stop_bot(pid):
            update_file_status(fid, None, 'stopped')
            ack("⏹️ تم الإيقاف 🔴")
            bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=file_control_markup(fid, uid))
        else:
            bot.answer_callback_query(call.id, "❌ فشل الإيقاف", show_alert=True)

    elif data.startswith("restart_"):
        rowid = data[8:]
        fid   = get_file_by_rowid(rowid)
        if not fid: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        with closing(_make_conn()) as conn:
            row = conn.execute("SELECT path, pid, user_id FROM files WHERE file_id=?", (fid,)).fetchone()
        if not row: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        path, old_pid, owner = row
        if owner != uid and not is_admin(uid):
            bot.answer_callback_query(call.id, "⛔ لا تملك الصلاحية", show_alert=True); return
        if old_pid:
            stop_bot(old_pid)
            time.sleep(0.5)
        pid = run_bot(path)
        if pid:
            update_file_status(fid, pid, 'running')
            ack("🔄 تمت إعادة التشغيل ✅")
            bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=file_control_markup(fid, uid))
        else:
            bot.answer_callback_query(call.id, "❌ فشل إعادة التشغيل", show_alert=True)

    elif data.startswith("del_"):
        rowid = data[4:]
        fid   = get_file_by_rowid(rowid)
        if not fid: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        with closing(_make_conn()) as conn:
            row = conn.execute("SELECT path, pid, user_id FROM files WHERE file_id=?", (fid,)).fetchone()
        if not row: bot.answer_callback_query(call.id, "❌ ملف غير موجود", show_alert=True); return
        path, pid, owner = row
        if owner != uid and not is_admin(uid):
            bot.answer_callback_query(call.id, "⛔ لا تملك الصلاحية", show_alert=True); return
        if pid: stop_bot(pid)
        try:
            if path and os.path.exists(path): os.remove(path)
        except: pass
        delete_file_from_db(fid)
        ack("🗑️ تم الحذف")
        mu, text, _ = my_files_markup(uid)
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown',
                              reply_markup=mu if mu else main_menu(uid))

    # ── لوحة الأدمن ───────────────────────────────
    elif data == "admin_panel":
        if need_admin(): return
        bot.edit_message_text("👑 **لوحة التحكم** ⚡", chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=admin_panel_markup())
        ack()

    elif data == "admin_manage_admins":
        if need_admin(): return
        bot.edit_message_text("👑 **إدارة الأدمن**", chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=admin_manage_admins_markup())
        ack()

    elif data == "admin_manage_vip":
        if need_admin(): return
        bot.edit_message_text("⭐ **إدارة VIP**", chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=admin_manage_vip_markup())
        ack()

    elif data == "admin_users":
        if need_admin(): return
        mu, text, _ = users_list_markup()
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown',
                              reply_markup=mu if mu else admin_panel_markup())
        ack()

    elif data.startswith("admin_users_page_"):
        if need_admin(): return
        page = int(data.split("_")[-1])
        mu, text, _ = users_list_markup(page)
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown', reply_markup=mu)
        ack()

    elif data.startswith("admin_user_"):
        if need_admin(): return
        target_id = int(data.split("_")[-1])
        with closing(_make_conn()) as conn:
            row = conn.execute(
                "SELECT user_id, username, first_name, last_name, is_admin, is_vip FROM users WHERE user_id=?",
                (target_id,)).fetchone()
        if not row:
            bot.answer_callback_query(call.id, "مستخدم غير موجود", show_alert=True); return
        _, uname, fname, lname, adm, vip = row
        name = fname or uname or str(target_id)
        bot.edit_message_text(
            f"👤 **{name}**\n🆔 `{target_id}`\n"
            f"👑 أدمن: {'✅' if adm else '❌'}\n"
            f"⭐ VIP: {'✅' if vip else '❌'}",
            chat_id, msg_id, parse_mode='Markdown', reply_markup=user_control_markup(target_id))
        ack()

    elif data.startswith("admin_make_vip_"):
        if need_admin(): return
        tid = int(data.split("_")[-1])
        set_vip(tid, True, 30)
        ack("✅ تم جعله VIP ⭐")
        bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=user_control_markup(tid))

    elif data.startswith("admin_remove_vip_"):
        if need_admin(): return
        tid = int(data.split("_")[-1])
        set_vip(tid, False)
        ack("✅ تم إزالة VIP")
        bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=user_control_markup(tid))

    elif data.startswith("admin_make_admin_"):
        if need_admin(): return
        tid = int(data.split("_")[-1])
        set_admin(tid, True)
        ack("✅ تم جعله أدمن 👑")
        bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=user_control_markup(tid))

    elif data.startswith("admin_remove_admin_"):
        if need_admin(): return
        tid = int(data.split("_")[-1])
        set_admin(tid, False)
        ack("✅ تم إزالة الأدمن")
        bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=user_control_markup(tid))

    elif data.startswith("admin_del_user_"):
        if need_admin(): return
        tid = int(data.split("_")[-1])
        delete_user(tid)
        ack("🗑️ تم حذف المستخدم")
        mu, text, _ = users_list_markup()
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown',
                              reply_markup=mu if mu else admin_panel_markup())

    elif data.startswith("admin_user_files_"):
        if need_admin(): return
        tid   = int(data.split("_")[-1])
        files = get_user_files(tid)
        if not files:
            bot.answer_callback_query(call.id, "لا توجد ملفات لهذا المستخدم", show_alert=True); return
        text = f"📂 **ملفات المستخدم {tid}:**\n"
        for fid, name, pid, status, token in files:
            text += f"\n📄 {name}\n   {'🟢 يعمل' if pid else '🔴 متوقف'}"
        bot.send_message(chat_id, text, parse_mode='Markdown')
        ack()

    elif data == "admin_files":
        if need_admin(): return
        mu, text, _ = all_files_markup()
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown',
                              reply_markup=mu if mu else admin_panel_markup())
        ack()

    elif data.startswith("admin_files_page_"):
        if need_admin(): return
        page = int(data.split("_")[-1])
        mu, text, _ = all_files_markup(page)
        bot.edit_message_text(text, chat_id, msg_id, parse_mode='Markdown', reply_markup=mu)
        ack()

    elif data.startswith("admin_file_"):
        if need_admin(): return
        fid = data.split("_")[-1]
        with closing(_make_conn()) as conn:
            row = conn.execute(
                "SELECT name, pid, status, token, path, user_id FROM files WHERE file_id=?",
                (fid,)).fetchone()
        if not row:
            bot.answer_callback_query(call.id, "ملف غير موجود", show_alert=True); return
        name, pid, status, token, path, owner = row
        rid = get_rowid_for_file(fid) or fid
        mu = types.InlineKeyboardMarkup(row_width=2)
        mu.add(
            cb("▶️ تشغيل",       color="green", callback_data=f"run_{rid}"),
            cb("⏹️ إيقاف",        color="red",   callback_data=f"stop_{rid}"),
            cb("🔄 إعادة تشغيل", color="blue",  callback_data=f"restart_{rid}"),
            cb("🗑️ حذف",          color="red",   callback_data=f"del_{rid}"),
        )
        mu.add(cb("🔙 رجوع", color="blue", callback_data="admin_files"))
        bot.edit_message_text(
            f"📄 **{name}**\n"
            f"👤 المالك: `{owner}`\n"
            f"🔑 التوكن: `{token}`\n"
            f"📊 الحالة: {'🟢 يعمل' if pid else '🔴 متوقف'}\n"
            + (f"🆔 PID: `{pid}`\n" if pid else "")
            + f"📂 المسار: `{path}`",
            chat_id, msg_id, parse_mode='Markdown', reply_markup=mu)
        ack()

    elif data == "admin_broadcast":
        if need_admin(): return
        bot.send_message(chat_id,
                         "📢 **أرسل الرسالة للإذاعة لجميع المستخدمين.** 🔔",
                         parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, broadcast_message)
        ack()

    elif data == "admin_add_admin":
        if need_admin(): return
        bot.send_message(chat_id, "➕ **أرسل ID المستخدم الجديد للأدمن.**", parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, add_admin_step)
        ack()

    elif data == "admin_remove_admin":
        if need_admin(): return
        bot.send_message(chat_id, "➖ **أرسل ID الأدمن لإزالته.**", parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, remove_admin_step)
        ack()

    elif data == "admin_add_vip":
        if need_admin(): return
        bot.send_message(chat_id,
                         "⭐ **أرسل ID المستخدم (+ عدد الأيام اختياري).**\n"
                         "مثال: `123456789 30`",
                         parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, add_vip_step)
        ack()

    elif data == "admin_remove_vip":
        if need_admin(): return
        bot.send_message(chat_id, "❌ **أرسل ID المستخدم لإزالة VIP عنه.**", parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, remove_vip_step)
        ack()

    elif data == "admin_channels":
        if need_admin(): return
        bot.edit_message_text(
            "📢 **قنوات الاشتراك الإجباري**\n\nاضغط على قناة لحذفها.",
            chat_id, msg_id, parse_mode='Markdown', reply_markup=channels_markup())
        ack()

    elif data == "admin_add_channel":
        if need_admin(): return
        bot.send_message(chat_id,
                         "➕ **أرسل: `معرف_القناة رابط_القناة`**\n"
                         "مثال:\n`-1001234567890 https://t.me/channel`",
                         parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, add_channel_step)
        ack()

    elif data.startswith("admin_channel_del_"):
        if need_admin(): return
        cid = int(data.split("_")[-1])
        remove_channel(cid)
        ack("✅ تم حذف القناة")
        bot.edit_message_reply_markup(chat_id, msg_id, reply_markup=channels_markup())

    # ── ويب هوك ──────────────────────────────────
    elif data == "admin_webhook":
        if need_admin(): return
        bot.edit_message_text(get_webhook_info_text(), chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=admin_webhook_markup())
        ack()

    elif data == "admin_webhook_set":
        if need_admin(): return
        bot.send_message(chat_id,
                         "🌐 **أرسل رابط HTTPS الخاص بالويب هوك:**\n\n"
                         "مثال:\n`https://your-domain.com/webhook/bot_token`\n\n"
                         "⚠️ يجب أن يكون الرابط HTTPS صالحاً.",
                         parse_mode='Markdown')
        bot.register_next_step_handler_by_chat_id(chat_id, webhook_set_step)
        ack()

    elif data == "admin_webhook_del":
        if need_admin(): return
        ok, msg_text = delete_webhook_url()
        bot.answer_callback_query(call.id, msg_text[:200], show_alert=True)
        bot.edit_message_text(get_webhook_info_text(), chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=admin_webhook_markup())

    elif data == "admin_webhook_info":
        if need_admin(): return
        ack("🔄 جاري التحديث…")
        bot.edit_message_text(get_webhook_info_text(), chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=admin_webhook_markup())

    elif data == "devs":
        m = types.InlineKeyboardMarkup()
        for name, url in DEVELOPERS:
            m.add(cb(name, color="blue", url=url))
        m.add(cb("🔙 رجوع", color="blue", callback_data="back_to_main"))
        bot.edit_message_text("💎 **المطوّر**", chat_id, msg_id,
                              parse_mode='Markdown', reply_markup=m)
        ack()


# ═══════════════════════════════════════════════════
#       📝  خطوات متعددة (Step Handlers)
# ═══════════════════════════════════════════════════
def broadcast_message(message):
    if not is_admin(message.from_user.id): return
    users = get_all_users()

    def _send():
        sent = 0
        for (uid, *_) in users:
            try:
                bot.send_message(uid, message.text)
                sent += 1
            except: pass
        bot.reply_to(message, f"✅ **تم الإذاعة إلى {sent} مستخدم.** 🔔",
                     parse_mode='Markdown')

    threading.Thread(target=_send, daemon=True).start()


def add_admin_step(message):
    if not is_admin(message.from_user.id): return
    try:
        tid = int(message.text.strip())
    except:
        bot.reply_to(message, "❌ ID غير صالح."); return
    set_admin(tid, True)
    bot.reply_to(message, f"✅ **تم جعل `{tid}` أدمن.** 👑", parse_mode='Markdown')


def remove_admin_step(message):
    if not is_admin(message.from_user.id): return
    try:
        tid = int(message.text.strip())
    except:
        bot.reply_to(message, "❌ ID غير صالح."); return
    set_admin(tid, False)
    bot.reply_to(message, f"✅ **تم إزالة الأدمن عن `{tid}`.**", parse_mode='Markdown')


def add_vip_step(message):
    if not is_admin(message.from_user.id): return
    parts = message.text.strip().split()
    try:
        tid  = int(parts[0])
        days = int(parts[1]) if len(parts) > 1 else 30
    except:
        bot.reply_to(message, "❌ صيغة غير صحيحة. مثال: `123456789 30`",
                     parse_mode='Markdown'); return
    set_vip(tid, True, days)
    bot.reply_to(message, f"✅ **تم جعل `{tid}` VIP لمدة {days} يوماً.** ⭐",
                 parse_mode='Markdown')


def remove_vip_step(message):
    if not is_admin(message.from_user.id): return
    try:
        tid = int(message.text.strip())
    except:
        bot.reply_to(message, "❌ ID غير صالح."); return
    set_vip(tid, False)
    bot.reply_to(message, f"✅ **تم إزالة VIP عن `{tid}`.**", parse_mode='Markdown')


def add_channel_step(message):
    if not is_admin(message.from_user.id): return
    parts = message.text.strip().split()
    if len(parts) < 2:
        bot.reply_to(message, "❌ أرسل: `معرف_القناة رابطها`", parse_mode='Markdown'); return
    try:
        cid  = int(parts[0])
        link = parts[1]
    except:
        bot.reply_to(message, "❌ معرف غير صالح."); return
    add_channel(cid, link)
    bot.reply_to(message, f"✅ **تمت إضافة القناة `{cid}`** ✨", parse_mode='Markdown')
    bot.send_message(message.from_user.id, "📢 **قنوات الاشتراك الإجباري**",
                     parse_mode='Markdown', reply_markup=channels_markup())


def webhook_set_step(message):
    if not is_admin(message.from_user.id): return
    url      = message.text.strip()
    ok, text = set_webhook_url(url)
    bot.reply_to(message, text, parse_mode='Markdown')


# ═══════════════════════════════════════════════════
#       🚀  تشغيل البوت
# ═══════════════════════════════════════════════════
def startup_run_all_files():
    """تشغيل جميع الملفات المحفوظة عند بدء البوت"""
    with closing(_make_conn()) as conn:
        files = conn.execute("SELECT file_id, path, name FROM files").fetchall()
    if not files:
        logger.info("لا توجد ملفات محفوظة للتشغيل.")
        return
    logger.info(f"🚀 تشغيل {len(files)} ملف محفوظ…")
    for file_id, path, name in files:
        if not path or not os.path.exists(path):
            logger.warning(f"⚠️ غير موجود على القرص: {name}")
            update_file_status(file_id, None, 'stopped')
            continue
        pid = run_bot(path)
        if pid:
            update_file_status(file_id, pid, 'running')
            logger.info(f"✅ {name} (PID: {pid})")
        else:
            update_file_status(file_id, None, 'stopped')
            logger.warning(f"❌ فشل تشغيل: {name}")


if __name__ == "__main__":
    print("🚀 Python Host Pro ⚡ — by @MCV_M")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    init_db()
    startup_run_all_files()
    try:
        bot.infinity_polling(
            timeout=10,
            long_polling_timeout=5,
            skip_pending=True,                          # ⚡ تخطي الرسائل القديمة
            allowed_updates=['message', 'callback_query'],  # ⚡ فقط ما نحتاجه
            logger_level=logging.WARNING,
        )
    except Exception as e:
        logger.error(f"Bot stopped: {e}")
