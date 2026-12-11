import os
from functools import lru_cache
from sshtunnel import SSHTunnelForwarder
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("../.env")


@lru_cache(maxsize=None)
def _client(host, port) -> MongoClient:
    """One pooled client per process and server. Each MongoClient keeps its own pool and monitor
    connections, so a client per module (12 in the API) times every worker exhausted MongoDB's
    connection limit under load (PT-03, run 20261211-165330: AutoReconnect, sockets closed 4401)."""
    return MongoClient(host=host, port=int(port))


def get_db():
    """The one shared database handle for new code (auth, org, billing, pipeline)."""
    return _client(os.getenv("database_host"), os.getenv("database_port", "27017"))[os.getenv("database_name")]

def get_database_connection(SSH_HOST,
    SSH_PORT,
    SSH_USERNAME,
    SSH_PASSWORD,
    MONGO_HOST,
    MONGO_DB,
    LOCAL_BIND_PORT,
    REMOTE_BIND_PORT,):
    # Configuration
    # tunnel = SSHTunnelForwarder(
    #     (SSH_HOST, 22),  # Remote SSH server configuration
    #     ssh_username=SSH_USERNAME,
    #     ssh_password=SSH_PASSWORD,  # or use ssh_private_key='path/to/private/key'
    #     remote_bind_address=(MONGO_HOST, REMOTE_BIND_PORT),
    #     local_bind_address=('0.0.0.0', LOCAL_BIND_PORT)
    # )
    # tunnel.start()
    client = _client(MONGO_HOST, REMOTE_BIND_PORT)
    # Access the specific database
    db = client[MONGO_DB]
    return db