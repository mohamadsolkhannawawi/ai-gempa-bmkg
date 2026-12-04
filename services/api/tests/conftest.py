"""Test setup: the API modules connect to Mongo at import time, so the environment and
the Mongo client are replaced before the app is imported."""
import os
import sys
from pathlib import Path

import mongomock
import pymongo
import pytest

API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

os.environ.update(
    {
        "JWT_SECRET_KEY": "test-secret",
        "database_host": "localhost",
        "database_port": "27017",
        "database_name": "seisra-test",
        "ssh_port": "22",
        "redis_host": "127.0.0.1",  # nothing listens here: status lookups fail fast
        "redis_port": "6390",
    }
)
_mongo = mongomock.MongoClient()
pymongo.MongoClient = lambda *args, **kwargs: _mongo  # every route module shares one fake server

from fastapi.testclient import TestClient  # noqa: E402

import controller_api  # noqa: E402
from services.user_service import pwd_context  # noqa: E402
from utils.util import get_password_hash  # noqa: E402

db = _mongo[os.environ["database_name"]]


@pytest.fixture(autouse=True)
def clean_db():
    for name in db.list_collection_names():
        db.drop_collection(name)
    yield


@pytest.fixture
def client():
    return TestClient(controller_api.app)


def make_user(username="alice", password="secret-pass", role="user", **extra):
    doc = {
        "username": username,
        "password": get_password_hash(pwd_context, password),
        "region": "Indonesia",
        "role": role,
        "modules": [],
        "stations": [],
        "disable_stations": [],
        **extra,
    }
    doc["_id"] = db.user.insert_one(doc).inserted_id
    return doc


def make_org(name="Org A"):
    """An organization with the free plan and default pipeline (the new-org hooks run)."""
    from services.org_service import create_org

    return create_org(db, name)


def member(client, org, username, role, password="member-pass"):
    """Create a user in `org` and return an Authorization header for them."""
    make_user(username, password, role=role, org_id=org["_id"])
    return {"Authorization": f"Bearer {login(client, username, password)}"}


def login(client, username="alice", password="secret-pass"):
    res = client.post("/api/v1/user/login", json={"username": username, "password": password})
    return res.json()["data"]["access_token"]


@pytest.fixture
def user_token(client):
    make_user()
    return login(client)


@pytest.fixture
def admin_token(client):
    make_user("root", "root-pass", role="superadmin")
    return login(client, "root", "root-pass")
