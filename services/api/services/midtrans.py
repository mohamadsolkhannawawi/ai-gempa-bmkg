"""Midtrans Snap Redirect for explicitly enabled demo organizations only."""
import hashlib
import hmac
import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests
from bson import ObjectId

from utils.errors import ApiError, not_found

PROVIDER = "midtrans_sandbox"
SNAP = "https://app.sandbox.midtrans.com"
STATUS = "https://api.sandbox.midtrans.com/v2"
KEY_PATH = Path("/run/secrets/midtrans_sandbox_server_key")


def allowed(org_id):
    return str(org_id) in os.getenv("MIDTRANS_SANDBOX_ORG_IDS", "").split(",")


def origin():
    url = os.getenv("MIDTRANS_SANDBOX_ORIGIN", "").rstrip("/")
    return url if re.fullmatch(r"https://[a-zA-Z0-9.-]+(:[0-9]+)?", url) else ""


def server_key():
    try:
        value = KEY_PATH.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""
    return value if re.fullmatch(r"SB-Mid-server-[!-9;-~]+", value) else ""


def enabled(org_id):
    return allowed(org_id) and bool(origin() and server_key())


def unavailable():
    return ApiError(503, "SANDBOX_DISABLED", "Midtrans Sandbox belum dikonfigurasi untuk organisasi ini.")


def gateway_error():
    return ApiError(502, "MIDTRANS_ERROR", "Midtrans belum dapat dikonfirmasi. Cek kembali di halaman Invoice.")


def _request(method, url, **kwargs):
    key = server_key()
    if not key:
        raise unavailable()
    try:
        response = requests.request(method, url, auth=(key, ""), timeout=(4, 12), allow_redirects=False, **kwargs)
        if method == "GET" and response.status_code == 404:
            return None  # Snap has not yet registered a payment method.
        if 200 <= response.status_code < 300:
            data = response.json()
            if isinstance(data, dict):
                return data
    except (requests.RequestException, ValueError):
        pass
    raise gateway_error()


def invoice_for(db, invoice_id, org_id):
    if not enabled(org_id):
        raise unavailable()
    doc = db.invoices.find_one({"_id": invoice_id, "org_id": org_id, "provider": PROVIDER})
    if not doc:
        raise not_found()
    return doc


def redirect(db, invoice):
    if invoice["status"] != "pending":
        raise ApiError(409, "INVOICE_NOT_PENDING", "Invoice sudah diproses.")
    url = invoice.get("snap_url")
    if not url:
        payload = {
            "enabled_payments": ["echannel"],
            "transaction_details": {"order_id": invoice["provider_ref"], "gross_amount": invoice["amount_idr"]},
            "callbacks": {"finish": origin() + "/config/billing?invoice=" + str(invoice["_id"])},
        }
        response = _request("POST", SNAP + "/snap/v1/transactions", json=payload, headers={
            "Accept": "application/json",
            "X-Override-Notification": origin() + "/api/v1/billing/webhook/midtrans",
        })
        url = response.get("redirect_url")
        if not isinstance(url, str) or not url.startswith(SNAP + "/snap/"):
            raise gateway_error()
        saved = db.invoices.update_one(
            {"_id": invoice["_id"], "org_id": invoice["org_id"], "status": "pending", "provider": PROVIDER},
            {"$set": {"snap_url": url}})
        if not saved.matched_count:
            raise ApiError(409, "INVOICE_NOT_PENDING", "Invoice sudah diproses.")
    return url


def notification_invoice(db, body):
    key = server_key()
    if not key:
        raise unavailable()
    fields = [body.get(k) for k in ("order_id", "status_code", "gross_amount", "signature_key")]
    if not all(isinstance(v, str) and 0 < len(v) <= 160 for v in fields):
        raise ApiError(400, "INVALID_NOTIFICATION", "Notifikasi tidak lengkap.")
    order, code, amount, signature = fields
    expected = hashlib.sha512((order + code + amount + key).encode()).hexdigest()
    if not re.fullmatch(r"[a-f0-9]{128}", signature):
        raise ApiError(403, "INVALID_SIGNATURE", "Tanda tangan tidak valid.")
    if not re.fullmatch(r"seisra-[a-f0-9]{24}", order):
        raise not_found()
    ids = [ObjectId(s) for s in os.getenv("MIDTRANS_SANDBOX_ORG_IDS", "").split(",") if ObjectId.is_valid(s)]
    doc = db.invoices.find_one({"_id": ObjectId(order[7:]), "org_id": {"$in": ids},
                                "provider_ref": order, "provider": PROVIDER})
    if not doc:
        raise not_found()
    if not hmac.compare_digest(expected, signature):
        # Pin the signature to this exact transaction via authenticated GET Status.
        # The callback itself never supplies the status used to grant credits.
        verified = _request("GET", f"{STATUS}/{order}/status") or {}
        if (not body.get("transaction_id") or
                any(verified.get(k) != body.get(k) for k in
                    ("transaction_id", "order_id", "status_code", "gross_amount", "transaction_status")) or
                not hmac.compare_digest(signature, str(verified.get("signature_key", "")))):
            raise ApiError(403, "INVALID_SIGNATURE", "Tanda tangan tidak valid.")
    return doc


def _validate_amount(data, expected):
    # Snap may charge a customer fee on top of the invoice. Only trust the
    # breakdown returned by GET Status, never amounts reported by a browser.
    try:
        total = Decimal(str(data["gross_amount"]))
        info = ((data.get("metadata") or {}).get("extra_info") or {}).get("gross_amount_info")
        if info is None:
            if total.is_finite() and total == expected:
                return
        else:
            base = Decimal(str(info["original_amount"]))
            fee = Decimal(str(info["customer_imposed_payment_fee"]))
            gross = Decimal(str(info["gross_amount"]))
            if (all(x.is_finite() and x == x.to_integral_value() for x in (base, fee, gross, total))
                    and base == expected and fee >= 0 and base + fee == total == gross):
                return
    except (InvalidOperation, KeyError, AttributeError, TypeError):
        pass
    raise gateway_error()


def registered(invoice) -> bool:
    """Whether the buyer ever chose a payment method, so Midtrans may still receive money for it."""
    data = _request("GET", f"{STATUS}/{invoice['provider_ref']}/status")
    return data is not None and str(data.get("status_code")) != "404"


def confirmed_status(invoice):
    """Only GET Status can authorize settlement. Never trust browser or webhook status."""
    order = invoice["provider_ref"]
    data = _request("GET", f"{STATUS}/{order}/status")
    if data is None or str(data.get("status_code")) == "404":
        return "pending"
    _validate_amount(data, invoice["amount_idr"])
    if data.get("order_id") != order or data.get("currency") != "IDR":
        raise gateway_error()
    state = data.get("transaction_status")
    if state in ("expire", "cancel"):
        return "void"
    if state in ("settlement", "capture") and str(data.get("status_code")) == "200":
        if data.get("fraud_status", "accept" if state == "settlement" else None) == "accept":
            return "paid"
    return "pending"
