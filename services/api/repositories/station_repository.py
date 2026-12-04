import re

from bson.objectid import ObjectId
from pymongo import database


def station_add_repository(
    db,
    name,
    code,
    network,
    channel,
    longitude,
    latitude,
    elevation,
    server_seedlink,
    server_fdsn,
):
    station_collection = db["station"]

    station_data = {
        "name": name,
        "code": code,
        "network": network,
        "channel": channel,
        "longitude": longitude,
        "latitude": latitude,
        "elevation": elevation,
        "server_seedlink": server_seedlink,
        "server_fdsn": server_fdsn,
    }

    try:
        # Attempt to insert the user data
        result = station_collection.insert_one(station_data)
        # Assuming success if no exception is raised
        # Return True for success, and the inserted ID for reference if needed
        return True, result.inserted_id
    except Exception as e:
        # Return False and the error message if an exception occurred
        return False, str(e)


def station_update_by_id_repository(
    db,
    station_id,
    name,
    code,
    network,
    channel,
    longitude,
    latitude,
    elevation,
    server_seedlink,
    server_fdsn,
):
    station_collection = db["station"]
    document = station_collection.update_one(
        {"_id": ObjectId(station_id)},  # Query
        {
            "$set": {
                "name": name,
                "code": code,
                "network": network,
                "channel": channel,
                "longitude": longitude,
                "latitude": latitude,
                "elevation": elevation,
                "server_seedlink": server_seedlink,
                "server_fdsn": server_fdsn,
            }
        },
    )  # Update
    return document


def station_update_status_by_id_repository(db, station_id, status):
    station_collection = db["station"]
    document = station_collection.update_one(
        {"_id": ObjectId(station_id)},  # Query
        {
            "$set": {
                "status": status,
            }
        },
    )  # Update
    return document


def station_find_by_id_repository(db, station_id):
    station_collection = db["station"]

    query = {"_id": ObjectId(station_id)}

    document = station_collection.find_one(query)
    return document


def station_find_all_repository(
    db: database.Database,
    page: int | None,
    limit: int | None,
    keyword: str | None,
    station_ids: list[ObjectId] | None,
):
    station_collection = db["station"]
    query = {}

    if keyword:
        pattern = {"$regex": re.escape(keyword), "$options": "i"}
        query["$or"] = [{"name": pattern}, {"code": pattern}]

    # if station_ids != None:
    #     query["_id"] = {"$in": station_ids}

    # # Retrieve all documents in the collection except those with role 'superadmin'
    # if page is None or limit is None:
    #     stations = station_collection.find(query)
    # else:
    #     skip = (page - 1) * limit
    #     stations = station_collection.find(query).skip(skip).limit(limit)
    
    # A user's own stations, kept in the order of `station_ids`
    if station_ids is not None:
        station_ids = [ObjectId(id) if isinstance(id, str) else id for id in station_ids]
        order = {station_id: i for i, station_id in enumerate(station_ids)}
        query = {**query, "_id": {"$in": station_ids}}
        stations = sorted(station_collection.find(query), key=lambda s: order[s["_id"]])
        if page is not None and limit is not None:
            stations = stations[(page - 1) * limit : page * limit]

    else:
        # Default behavior if station_ids is not provided
        if page is None or limit is None:
            stations = list(station_collection.find(query))
        else:
            skip = (page - 1) * limit
            stations = list(station_collection.find(query).skip(skip).limit(limit))

    total = station_collection.count_documents(query)

    return stations, total


def station_delete_by_id_repository(db, station_id):
    # Select your collection
    station_collection = db["station"]

    query = {"_id": ObjectId(station_id)}

    stations = station_collection.delete_one(query)

    return stations
