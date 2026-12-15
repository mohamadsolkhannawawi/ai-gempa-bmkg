from obspy.clients.filesystem.sds import Client
from obspy import UTCDateTime
import gc
import asyncio
import logging
from service.record_window import record_window
from kafka_module.kafka_producer import get_kafka_producer
import json
import os
import aioredis

kafka_producer = get_kafka_producer()


def get_record_stream_kafka_service(
        year:str,
        network:str,
        station:str,
        location:str,
        channel:str,
        sds_type:str,
        doy:str,
        starttime:str,
        endtime:str
):
    
    try:
        Client.FMTSTR= year+'/'+network+'/'+station+'/'+channel+'.'+sds_type+'/'+network+'.'+station+'.'+location+'.'+channel+'.'+sds_type+'.'+year+'.'+doy+'.mseed'
        client_sds = Client(sds_root='../archive')

        st = client_sds.get_waveforms(
            network=network, 
            station=station, 
            location=location, 
            channel=channel, 
            starttime=UTCDateTime(starttime), 
            endtime=UTCDateTime(endtime))
        st.merge()
        json_string = {
                "time_start":str(st[0].stats.starttime),
                "time_end":str(st[0].stats.endtime),
                "sampling_rate": st[0].stats.sampling_rate,
                    # "record_length": trace.stats.number_of_records,
                "delta": st[0].stats.delta,
                "location": st[0].stats.location,
                "npts": st[0].stats.npts,
                "station":st[0].stats.station,
                "network":st[0].stats.network,
                "channel":st[0].stats.channel,
                "waveform":(st[0].data/1000).tolist()
            }

        data = {
            "status" : True,
            "message" : "get data stream success",
            "data" :json_string
        }
        # del file_extension, img_shapes, filename, file_path, img_rgb, liveness_class, score
        gc.collect()
        data = json.dumps(data).encode('utf-8')
        kafka_producer.produce('record_stream_publish', key='key', value=data,)
        kafka_producer.poll(1)
        kafka_producer.flush()

        return 
    except Exception as e:
        data = {
            "status" : False,
            "message" : str(e),
            "data" :None
        }
        data = json.dumps(data).encode('utf-8')
        kafka_producer.produce('record_stream_publish', key='key', value=data,)
        kafka_producer.poll(1)
        kafka_producer.flush()
        # del file_extension, img_shapes, filename, file_path, img_rgb, liveness_class, score
        gc.collect()
        return data




async def get_record_stream_api_service(
        year, network, station, location, channel, sds_type, doy, starttime, endtime):
    # Read pending packets first. An archiver may publish them to disk and trim
    # the Redis queue during a request. Overlap is safer than silently losing a tail.
    key = f"ori_{network}.{station}.{location}.{channel}"
    pending = []
    try:
        client = aioredis.Redis(host=os.getenv("redis_host", "redis"),
                                port=int(os.getenv("redis_port", "6379")),
                                socket_timeout=3, socket_connect_timeout=3)
        try:
            pending = await client.lrange(key, 0, -1)
        finally:
            await client.close()
    except (aioredis.RedisError, OSError, asyncio.TimeoutError):
        logging.warning("Pending samples unavailable, using the archive")
    try:
        data = await asyncio.to_thread(record_window, "/archive", network, station, location,
                                       channel, starttime, endtime, pending)
        if data is None:
            return []
        return {"status": True, "message": "get data stream success", "data": data}
    except Exception:
        logging.exception("Could not assemble requested waveform")
        return {"status": False, "message": "waveform unavailable", "data": None}
