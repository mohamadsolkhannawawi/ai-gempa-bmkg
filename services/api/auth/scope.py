"""Database wrapper that limits result collections to what a user may see (F3.8).

Repositories keep taking a `db`; routes hand them `scoped(db, user)` instead. Every query
on a result collection then also matches the user's organization and live data only, so
results of another organization or of a Workbench run never leak into the live views."""

RESULT_COLLECTIONS = {"pick", "arrival", "cluster", "event"}


def result_scope(user) -> dict:
    scope = {"source": {"$ne": "sandbox"}}
    if user.get("role") != "superadmin":
        scope["org_ids"] = user.get("org_id")
    return scope


class _ScopedCollection:
    def __init__(self, collection, scope):
        self._collection = collection
        self._scope = scope

    def _merge(self, query):
        return {"$and": [query, self._scope]} if query else dict(self._scope)

    def find(self, filter=None, *args, **kwargs):
        return self._collection.find(self._merge(filter), *args, **kwargs)

    def find_one(self, filter=None, *args, **kwargs):
        return self._collection.find_one(self._merge(filter), *args, **kwargs)

    def count_documents(self, filter=None, *args, **kwargs):
        return self._collection.count_documents(self._merge(filter), *args, **kwargs)

    def update_one(self, filter, *args, **kwargs):
        return self._collection.update_one(self._merge(filter), *args, **kwargs)

    def update_many(self, filter, *args, **kwargs):
        return self._collection.update_many(self._merge(filter), *args, **kwargs)

    def delete_one(self, filter, *args, **kwargs):
        return self._collection.delete_one(self._merge(filter), *args, **kwargs)

    def aggregate(self, pipeline, *args, **kwargs):
        return self._collection.aggregate([{"$match": self._scope}] + list(pipeline), *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._collection, name)


class ScopedDB:
    def __init__(self, db, user):
        self._db = db
        self._scope = result_scope(user)

    def __getitem__(self, name):
        collection = self._db[name]
        return _ScopedCollection(collection, self._scope) if name in RESULT_COLLECTIONS else collection

    def __getattr__(self, name):
        if name in RESULT_COLLECTIONS:
            return self[name]
        return getattr(self._db, name)


def scoped(db, user):
    return ScopedDB(db, user)
