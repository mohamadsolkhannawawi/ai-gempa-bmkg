import io
import stat
import zipfile
from datetime import datetime, timedelta

import pytest

import services.run_service as run_service
from conftest import db, make_org, member


@pytest.fixture
def operator(client, tmp_path, monkeypatch):
    monkeypatch.setattr(run_service, "UPLOAD_ROOT", str(tmp_path))
    return member(client, make_org(), "opi", "operator")


def test_zip_with_a_symlink_is_rejected(client, operator):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        link = zipfile.ZipInfo("event.mseed")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(link, "/etc/passwd")
    res = client.post("/api/v1/runs/upload", files={"file": ("e.zip", out.getvalue(), "application/zip")}, headers=operator)
    assert res.status_code == 400 and "symlink" in res.json()["message"]


def test_upload_over_the_size_limit_is_rejected(client, operator, monkeypatch):
    monkeypatch.setattr(run_service, "MAX_UPLOAD_BYTES", 1024)
    res = client.post("/api/v1/runs/upload", files={"file": ("big.mseed", b"x" * 4096, "application/octet-stream")},
                      headers=operator)
    assert res.status_code == 413 and res.json()["code"] == "UPLOAD_TOO_LARGE"


def test_expired_invite_cannot_be_accepted(client):
    admin = member(client, make_org(), "adm", "org_admin")
    link = client.post("/api/v1/org/invites", json={"email_or_username": "late@example.org", "role": "viewer"},
                       headers=admin).json()["data"]["link"]
    db.invites.update_many({}, {"$set": {"expires_at": datetime.utcnow() - timedelta(minutes=1)}})
    res = client.post("/api/v1/auth/accept-invite",
                      json={"token": link.split("token=")[1], "username": "late", "password": "Late-pass-2026"})
    assert res.status_code == 400 and res.json()["code"] == "INVITE_INVALID"
