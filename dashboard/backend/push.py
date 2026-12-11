"""Web Push: tells a guest's phone the order is almost ready, even with the page closed or the screen locked.

Keys: set VAPID_PRIVATE_KEY (base64url raw key or PEM) on the server to keep subscriptions valid across
restarts. If it is not set, a fresh key pair is made in memory at start-up. That is fine for the demo,
because the mock adapter also forgets orders on restart. No keys are stored in code.
"""
import base64
import json
import logging
import os
import threading

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid

log = logging.getLogger("push")

try:
    from pywebpush import WebPushException, webpush
except ImportError:          # the app still runs without push
    webpush = None


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


class Push:
    def __init__(self):
        key = os.getenv("VAPID_PRIVATE_KEY", "").strip()
        if key.startswith("-----BEGIN"):
            self.vapid = Vapid.from_pem(key.encode())
        elif key:
            self.vapid = Vapid.from_raw(key.encode())
        else:
            self.vapid = Vapid()
            self.vapid.generate_keys()
        raw = self.vapid.public_key.public_bytes(serialization.Encoding.X962,
                                                 serialization.PublicFormat.UncompressedPoint)
        self.public_key = _b64url(raw)
        self.subject = os.getenv("VAPID_SUBJECT", "")
        self._subs = {}          # order_id -> list of subscription dicts
        self._lock = threading.Lock()

    @property
    def enabled(self):
        return webpush is not None

    def subscribe(self, order_id, subscription, site_url):
        if not isinstance(subscription, dict) or not subscription.get("endpoint", "").startswith("https://") \
                or not isinstance(subscription.get("keys"), dict):
            raise ValueError("Invalid push subscription")
        if not self.subject:
            self.subject = site_url.rstrip("/")     # push services want a contact URL or mailto
        with self._lock:
            subs = self._subs.setdefault(order_id, [])
            if all(s["endpoint"] != subscription["endpoint"] for s in subs):
                subs.append({"endpoint": subscription["endpoint"], "keys": subscription["keys"]})
        return {"ok": True, "subscriptions": len(self._subs[order_id])}

    def notify(self, order_id, title, body, url):
        """Sends in a background thread so the cashier's click is never slowed down."""
        if not self.enabled:
            return 0
        with self._lock:
            subs = list(self._subs.get(order_id, []))
        if subs:
            payload = json.dumps({"title": title, "body": body, "url": url, "tag": order_id}, ensure_ascii=False)
            threading.Thread(target=self._send, args=(order_id, subs, payload), daemon=True).start()
        return len(subs)

    def _send(self, order_id, subs, payload):
        for s in subs:
            try:
                webpush(s, payload, vapid_private_key=self.vapid,
                        vapid_claims={"sub": self.subject or "mailto:noreply@example.invalid"},
                        ttl=900, timeout=10, headers={"Urgency": "high"})
            except WebPushException as e:
                code = getattr(e.response, "status_code", None)
                log.warning("push to %s failed: %s", order_id, code or e)
                if code in (404, 410):       # the phone unsubscribed: forget it
                    with self._lock:
                        self._subs[order_id] = [x for x in self._subs.get(order_id, []) if x["endpoint"] != s["endpoint"]]
            except Exception as e:           # network etc.: never crash the server
                log.warning("push to %s failed: %s", order_id, e)

    def forget(self, order_id):
        with self._lock:
            self._subs.pop(order_id, None)
