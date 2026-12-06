import seed_admin_user
from conftest import db, make_user
from passlib.hash import pbkdf2_sha256


def seed(monkeypatch, force="false"):
    monkeypatch.setattr(seed_admin_user, "DB_NAME", db.name)
    monkeypatch.setattr(seed_admin_user, "ADMIN_USERNAME", "admin")
    monkeypatch.setattr(seed_admin_user, "ADMIN_PASSWORD", "env-password")
    monkeypatch.setenv("FORCE_SEED_ADMIN", force)
    assert seed_admin_user.seed_admin()
    return db.user.find_one({"username": "admin"})


def test_new_admin_must_change_the_seeded_password(monkeypatch):
    admin = seed(monkeypatch)
    assert admin["role"] == "superadmin" and admin["must_change_password"] is True
    assert pbkdf2_sha256.verify("env-password", admin["password"])


def test_restart_keeps_a_password_changed_in_the_app(monkeypatch):
    make_user("admin", "changed-in-app", role="superadmin")
    kept = seed(monkeypatch)["password"]
    assert not pbkdf2_sha256.verify("env-password", kept)

    reset = seed(monkeypatch, force="true")["password"]
    assert pbkdf2_sha256.verify("env-password", reset)
