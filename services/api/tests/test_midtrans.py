import hashlib
from unittest.mock import Mock

import pytest

from conftest import db, make_org, member
from services import billing_service, midtrans
from utils.errors import ApiError

BASE = "/api/v1/billing"


def test_sandbox_checkout(client, monkeypatch, tmp_path, admin_token):
    org = make_org()
    admin = member(client, org, "buyer", "org_admin")
    other = make_org("Other")
    stranger = member(client, other, "other", "org_admin")
    path = tmp_path / "test"
    monkeypatch.setattr(midtrans, "KEY_PATH", path)
    monkeypatch.setenv("MIDTRANS_SANDBOX_ORIGIN", "https://test.example")
    monkeypatch.setenv("MIDTRANS_SANDBOX_ORG_IDS", str(org["_id"]))
    key = "SB-Mid-server-" + "test-only"
    path.write_text(key)
    q = client.post(BASE + "/quote", headers=admin, json={"topup_credits": 10000}).json()["data"]
    assert q["sandbox"] == "ready"
    body = {"quote_id": q["quote_id"], "amount_idr": 1}
    inv = client.post(BASE + "/checkout", headers=admin, json=body).json()["data"]
    assert inv["provider"] == midtrans.PROVIDER
    assert billing_service.get_provider(org["_id"], 100000, "manual").name == midtrans.PROVIDER
    assert billing_service.get_provider(org["_id"], 0).name == "manual"
    url = BASE + "/invoices/" + inv["_id"]
    assert client.post(url + "/pay", headers=stranger).status_code == 503
    monkeypatch.setenv("MIDTRANS_SANDBOX_ORG_IDS", str(org["_id"]) + "," + str(other["_id"]))
    assert client.post(url + "/sync", headers=stranger).status_code == 404
    assert client.post(url + "/mark", headers={"Authorization": "Bearer " + admin_token},
                       json={"status": "paid"}).status_code == 409
    send = Mock(return_value={"redirect_url": midtrans.SNAP + "/snap/v4/redirection/example"})
    monkeypatch.setattr(midtrans, "_request", send)
    for _ in range(2):
        assert client.post(url + "/pay", headers=admin).status_code == 200
    assert send.call_count == 1
    assert send.call_args.kwargs["json"]["enabled_payments"] == ["echannel"]
    assert send.call_args.kwargs["json"]["transaction_details"]["gross_amount"] == 75000
    assert "redirect_url" not in client.get(BASE + "/invoices", headers=admin).text
    order = inv["provider_ref"]
    data = dict(order_id=order, status_code="200", gross_amount="75000.00", currency="IDR", transaction_status="settlement")
    hook = BASE + "/webhook/midtrans"
    assert client.post(hook, json=dict(data, signature_key="bad")).status_code == 403
    data["signature_key"] = hashlib.sha512((order + "20075000.00" + key).encode()).hexdigest()
    send.return_value = dict(data, transaction_status="pending")
    assert client.post(hook, json=data).status_code == 200
    assert billing_service.balance(db, org["_id"])["topup_left"] == 0
    send.return_value = data
    assert client.post(hook, json=data).status_code == 200
    assert client.post(hook, json=data).status_code == 200
    assert client.post(url + "/sync", headers=admin).json()["data"]["status"] == "paid"
    assert billing_service.balance(db, org["_id"])["topup_left"] == 10000000
    assert db.credit_ledger.count_documents({"type": "topup"}) == 1


@pytest.mark.parametrize("override,expected", [
    ({"order_id": "wrong"}, "reject"), ({"gross_amount": "1"}, "reject"), ({"currency": "USD"}, "reject"),
    ({"transaction_status": "capture", "fraud_status": "challenge"}, "pending"),
    ({"transaction_status": "capture", "fraud_status": "accept"}, "paid"),
    ({"transaction_status": "expire"}, "void"), ({"transaction_status": "cancel"}, "void"),
    ({"transaction_status": "deny"}, "pending"),
])
def test_status(monkeypatch, override, expected):
    data = dict(order_id="id", status_code="200", currency="IDR", gross_amount="500.00", transaction_status="settlement")
    monkeypatch.setattr(midtrans, "_request", Mock(return_value={**data, **override}))
    invoice = {"provider_ref": "id", "amount_idr": 500}
    if expected == "reject":
        with pytest.raises(ApiError):
            midtrans.confirmed_status(invoice)
    else:
        assert midtrans.confirmed_status(invoice) == expected

@pytest.mark.parametrize("fee", [2000, 5000])
def test_customer_fee_requires_verified_breakdown(fee):
    info = dict(original_amount="100000", gross_amount=str(100000 + fee), customer_imposed_payment_fee=str(fee))
    data = dict(gross_amount=f"{100000 + fee}.00", metadata={"extra_info": {"gross_amount_info": info}})
    midtrans._validate_amount(data, 100000)
    with pytest.raises(ApiError):
        midtrans._validate_amount(data, 99999)
    with pytest.raises(ApiError):
        midtrans._validate_amount({"gross_amount": data["gross_amount"]}, 100000)
    for field in info:
        with pytest.raises(ApiError):
            midtrans._validate_amount(dict(data, metadata={"extra_info": {"gross_amount_info": {**info, field: "1"}}}), 100000)


def test_alternate_signature_requires_same_authenticated_transaction(monkeypatch):
    oid = make_org()["_id"]
    monkeypatch.setenv("MIDTRANS_SANDBOX_ORG_IDS", str(oid))
    monkeypatch.setattr(midtrans, "server_key", lambda: "test")
    order = "seisra-" + str(oid)
    db.invoices.insert_one(dict(_id=oid, org_id=oid, provider_ref=order, provider=midtrans.PROVIDER))
    body = dict(signature_key="f"*128, order_id=order, status_code="200", gross_amount="105000.00",
                transaction_id="test-id", transaction_status="settlement")
    monkeypatch.setattr(midtrans, "_request", Mock(return_value=body))
    assert midtrans.notification_invoice(db, body)["_id"] == oid
    for field in ["transaction_id", "gross_amount", "signature_key", "status_code", "transaction_status"]:
        with pytest.raises(ApiError):
            midtrans.notification_invoice(db, dict(body, **{field: "a"*128}))
