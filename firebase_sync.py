"""
Firebase Realtime Database Synchronization Module for QuizSphere Desktop App.
Uses Python standard library HTTP/JSON clients (no native compiled dependencies)
for 1:1 cloud parity with the Web PWA (assets/js/firebase-config.js).
"""

import os
import re
import sys
import json
import time
import threading
import urllib.request
import urllib.error
from urllib.parse import quote

DEFAULT_FIREBASE_RTDB_URL = "https://quiz-40602-default-rtdb.asia-southeast1.firebasedatabase.app"
CLOUD_CONFIG_PATH = "cloud_config.json"
DEMO_USERNAMES = {"admin", "faculty", "student"}


class FirebaseCloudSync:
    """Offline-first bidirectional Firebase Realtime Database client."""

    def __init__(self, config_path=CLOUD_CONFIG_PATH, force=False):
        self.config_path = config_path
        self.force = force
        self.last_sync_at = None
        self.last_error = None
        self._config = self._load_config()

    def _is_test_suppressed(self):
        if self.force:
            return False
        if os.environ.get("QUIZSPHERE_DISABLE_CLOUD") == "1":
            return True
        if "pytest" in sys.modules:
            return True
        return False

    @staticmethod
    def normalize_base_url(raw):
        val = (raw or "").strip()
        if not val:
            return DEFAULT_FIREBASE_RTDB_URL
        if not val.lower().startswith(("http://", "https://")):
            if "." not in val:
                val = f"https://{val}-default-rtdb.firebaseio.com"
            else:
                val = f"https://{val}"
        return val.rstrip("/")

    def _load_config(self):
        default_cfg = {
            "database_url": DEFAULT_FIREBASE_RTDB_URL,
            "api_key": "",
            "enabled": True,
            "last_sync_at": None,
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    parsed = json.load(f)
                if isinstance(parsed, dict):
                    url = self.normalize_base_url(parsed.get("database_url") or DEFAULT_FIREBASE_RTDB_URL)
                    return {
                        "database_url": url,
                        "api_key": str(parsed.get("api_key") or "").strip(),
                        "enabled": bool(parsed.get("enabled", True)),
                        "last_sync_at": parsed.get("last_sync_at"),
                    }
            except Exception:
                pass
        return default_cfg

    def get_config(self):
        return dict(self._config)

    def save_config(self, database_url=None, api_key=None, enabled=None):
        if database_url is not None:
            self._config["database_url"] = self.normalize_base_url(database_url)
        if api_key is not None:
            self._config["api_key"] = str(api_key).strip()
        if enabled is not None:
            self._config["enabled"] = bool(enabled)
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2)
        except Exception:
            pass
        return self.get_config()

    def reset_default_config(self):
        return self.save_config(database_url=DEFAULT_FIREBASE_RTDB_URL, api_key="", enabled=True)

    def is_enabled(self):
        if self._is_test_suppressed():
            return False
        return bool(self._config.get("enabled", True) and self._config.get("database_url"))

    @staticmethod
    def safe_key(val):
        return re.sub(r"[.#$\[\]/]", "_", str(val or "item"))

    def build_endpoint(self, path="", query_params=""):
        base = self._config.get("database_url") or DEFAULT_FIREBASE_RTDB_URL
        clean = str(path or "").strip("/")
        suffix = f"/quizsphere/{clean}.json" if clean else "/quizsphere.json"
        params = []
        if query_params:
            params.append(query_params)
        api_key = (self._config.get("api_key") or "").strip()
        if api_key and not api_key.startswith("AIza"):
            params.append(f"auth={quote(api_key)}")
        qs = f"?{'&'.join(params)}" if params else ""
        return f"{base}{suffix}{qs}"

    def request(self, path="", method="GET", data=None, query_params="", timeout=8):
        if not self.is_enabled():
            return False, "Cloud sync disabled"
        url = self.build_endpoint(path, query_params=query_params)
        body_bytes = None
        headers = {}
        if data is not None and method not in ("GET", "DELETE"):
            body_bytes = json.dumps(data).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw_text = resp.read().decode("utf-8", errors="replace")
                parsed = json.loads(raw_text) if raw_text else None
                self.last_error = None
                return True, parsed
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="replace")
            except Exception:
                pass
            self.last_error = f"HTTP {e.code}: {err_body or e.reason}"
            return False, self.last_error
        except Exception as e:
            self.last_error = str(e)
            return False, self.last_error

    def test_connection(self):
        t0 = time.perf_counter()
        ok, res = self.request("quizzes", method="GET", query_params="shallow=true", timeout=8)
        latency_ms = max(1, int(round((time.perf_counter() - t0) * 1000)))
        if ok:
            self.last_sync_at = time.strftime("%Y-%m-%dT%H:%M:%S")
            self.save_config()
            return True, latency_ms, f"Connected ({latency_ms} ms)"
        return False, latency_ms, str(res)

    def push_async(self, fn, *args):
        if not self.is_enabled():
            return
        t = threading.Thread(target=fn, args=args, daemon=True)
        t.start()

    # Push primitives
    def push_quiz(self, quiz):
        if quiz and quiz.get("id"):
            return self.request(f"quizzes/{self.safe_key(quiz['id'])}", method="PUT", data=quiz)
        return False, "Invalid quiz"

    def delete_quiz(self, quiz_id):
        if quiz_id:
            return self.request(f"quizzes/{self.safe_key(quiz_id)}", method="DELETE")
        return False, "Invalid quiz_id"

    def push_attempt(self, attempt):
        if attempt and attempt.get("id"):
            return self.request(f"attempts/{self.safe_key(attempt['id'])}", method="PUT", data=attempt)
        return False, "Invalid attempt"

    def push_user(self, user):
        if user and user.get("id"):
            return self.request(f"users/{self.safe_key(user['id'])}", method="PUT", data=user)
        return False, "Invalid user"

    def push_group(self, group):
        if group and group.get("id"):
            return self.request(f"groups/{self.safe_key(group['id'])}", method="PUT", data=group)
        return False, "Invalid group"

    def push_group_message(self, group_id, msg):
        if group_id and msg and msg.get("id"):
            return self.request(
                f"group_messages/{self.safe_key(group_id)}/{self.safe_key(msg['id'])}",
                method="PUT",
                data=msg,
            )
        return False, "Invalid message"

    def sync_all_with_db(self, db):
        """Bidirectionally merges quizzes, attempts, users, groups, and group_messages."""
        if not self.is_enabled():
            return False, {"error": "Cloud sync disabled"}

        ok, root = self.request("", method="GET", timeout=10)
        if not ok:
            return False, {"error": str(root)}

        if not isinstance(root, dict):
            root = {}

        # 1. Quizzes
        cloud_quizzes = root.get("quizzes") or {}
        if not isinstance(cloud_quizzes, dict):
            cloud_quizzes = {}
        local_quizzes = db.get_all_quizzes()
        cloud_quiz_ids = {q.get("id") for q in cloud_quizzes.values() if isinstance(q, dict) and q.get("id")}
        for cq in cloud_quizzes.values():
            if isinstance(cq, dict) and cq.get("id") and isinstance(cq.get("questions"), list):
                db.save_quiz(cq, sync_cloud=False)
        for lq in local_quizzes:
            if lq.get("id") not in cloud_quiz_ids:
                self.push_quiz(lq)

        # 2. Attempts
        cloud_attempts = root.get("attempts") or {}
        if not isinstance(cloud_attempts, dict):
            cloud_attempts = {}
        local_attempts = db.get_teacher_reports()
        cloud_attempt_ids = {a.get("id") for a in cloud_attempts.values() if isinstance(a, dict) and a.get("id")}
        for ca in cloud_attempts.values():
            if isinstance(ca, dict) and ca.get("id"):
                db.record_attempt_if_missing(ca)
        for la in local_attempts:
            if la.get("id") not in cloud_attempt_ids:
                self.push_attempt(la)

        # 3. Users (excluding static demo usernames)
        cloud_users = root.get("users") or {}
        if not isinstance(cloud_users, dict):
            cloud_users = {}
        local_users = db.get_all_users_raw()
        cloud_usernames = {
            str(u.get("username", "")).lower()
            for u in cloud_users.values()
            if isinstance(u, dict) and u.get("username")
        }
        for cu in cloud_users.values():
            if isinstance(cu, dict) and cu.get("username") and str(cu["username"]).lower() not in DEMO_USERNAMES:
                db.upsert_cloud_user(cu)
        for lu in local_users:
            uname = str(lu.get("username", "")).lower()
            if uname and uname not in DEMO_USERNAMES and uname not in cloud_usernames:
                self.push_user(lu)

        # 4. Groups
        cloud_groups = root.get("groups") or {}
        if not isinstance(cloud_groups, dict):
            cloud_groups = {}
        local_groups = db.get_user_groups(role="admin")
        cloud_group_ids = {g.get("id") for g in cloud_groups.values() if isinstance(g, dict) and g.get("id")}
        for cg in cloud_groups.values():
            if isinstance(cg, dict) and cg.get("id"):
                db.upsert_cloud_group(cg)
        for lg in local_groups:
            if lg.get("id") not in cloud_group_ids:
                self.push_group(lg)

        # 5. Group Messages
        cloud_msgs_root = root.get("group_messages") or {}
        msg_count = 0
        if isinstance(cloud_msgs_root, dict):
            for g_id, msgs_obj in cloud_msgs_root.items():
                if not isinstance(msgs_obj, dict):
                    continue
                for cm in msgs_obj.values():
                    if isinstance(cm, dict) and cm.get("id"):
                        if not cm.get("groupId"):
                            cm["groupId"] = g_id
                        db.upsert_cloud_group_message(cm)
                        msg_count += 1

        # Push local group messages missing from cloud
        for lg in db.get_user_groups(role="admin"):
            gid = lg["id"]
            c_group_msgs = cloud_msgs_root.get(self.safe_key(gid)) or cloud_msgs_root.get(gid) or {}
            c_mids = set(c_group_msgs.keys()) if isinstance(c_group_msgs, dict) else set()
            for lm in db.get_group_messages(gid):
                if self.safe_key(lm["id"]) not in c_mids and lm["id"] not in c_mids:
                    self.push_group_message(gid, lm)

        self.last_sync_at = time.strftime("%Y-%m-%dT%H:%M:%S")
        self._config["last_sync_at"] = self.last_sync_at
        self.save_config()

        return True, {
            "quizzes": len(db.get_all_quizzes()),
            "attempts": len(db.get_teacher_reports()),
            "users": len(db.get_all_users_raw()),
            "groups": len(db.get_user_groups(role="admin")),
            "messages": msg_count,
            "synced_at": self.last_sync_at,
        }
