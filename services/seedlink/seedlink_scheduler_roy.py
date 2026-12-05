import os
import warnings
import json
import sys
import time
import threading
import asyncio
import gc
import math
import pandas as pd
import logging
import obspy
from datetime import datetime
from kafka import KafkaProducer
from multiprocessing.pool import ThreadPool
from concurrent.futures import ThreadPoolExecutor
from bson.objectid import ObjectId
from dotenv import load_dotenv
from obspy.clients.seedlink.easyseedlink import EasySeedLinkClient
from obspy.io.mseed.headers import InternalMSEEDWarning

from configuration.database import get_database_connection
from configuration.redis import publish_redis_message, publish_redis_message_general, store_redis_message
from configuration.docker_conf import get_replica_id
from repositories.station_repository import station_find_by_code_and_network_repository

from concurrent.futures import ThreadPoolExecutor
from multiprocessing.pool import ThreadPool


sys.setrecursionlimit(100000)  # Adjust the recursion limit
load_dotenv("./.env")

kafka_host = os.getenv('kafka_host')
kafka_port = os.getenv('kafka_port')
seedlink_url = os.getenv('seedlink_url')
regional = os.getenv('regional')
SSH_HOST = os.getenv('ssh_host')
SSH_PORT = int(os.getenv('ssh_port'))
SSH_USERNAME = os.getenv('ssh_username')
SSH_PASSWORD = os.getenv('ssh_password')
MONGO_HOST = os.getenv('database_host')
MONGO_DB = os.getenv('database_name')
LOCAL_BIND_PORT = int(os.getenv('database_port'))
REMOTE_BIND_PORT = int(os.getenv('database_port'))

REPLICA_ID = get_replica_id()
REPLICA_COUNT = int(os.getenv('seedlink_replica_count'))

db = get_database_connection(
    SSH_HOST,
    SSH_PORT,
    SSH_USERNAME,
    SSH_PASSWORD,
    MONGO_HOST,
    MONGO_DB,
    LOCAL_BIND_PORT,
    REMOTE_BIND_PORT,
)
producer : KafkaProducer

client_threads = []
clients = []
stop_event = threading.Event()

MAX_CLIENT_PROCESS = 400
WAVEFORM_TOPIC = "waveform_seedlink"
total_core = 10
pool = ThreadPool(MAX_CLIENT_PROCESS)

if os.path.isfile("./data/station.csv") == True:
    os.remove("./data/station.csv")

if os.path.isfile("./data/station_database.csv") == True:
    os.remove("./data/station_database.csv")

class ExceptionHandler(logging.Handler):
    def _init_(self, level=logging.ERROR):
        super()._init_()
        self.level = level

    def emit(self, record):
        if record.levelno >= self.level:
            raise RuntimeError(record.getMessage())

# Configure logging to capture messages at the ERROR level and above
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger('obspy.clients.seedlink')

# Add the custom exception handler to the specific logger
logger.addHandler(ExceptionHandler())


LOCAL_STATION_LIST = []

def split_array(arr, chunk_size):
    return [arr[i:i + chunk_size] for i in range(0, len(arr), chunk_size)]

class MySeedLinkClient(EasySeedLinkClient):
    def __init__(self, server_url, autoconnect=True, db_station={}):
        self.threadpool = ThreadPoolExecutor(max_workers=10)
        if db_station != None:
            self.db_station = pd.DataFrame(db_station)
        super().__init__(server_url, False)

        # Setup seedlink connection
        self.conn.timeout = 60  # required: is_connected() uses .timeout, None crashes
        self.conn.set_net_timeout(60)
        # self.conn.set_net_delay(0)
        # self.conn.set_keep_alive(30)

        self.connect()

    def player_run(self):
        pass

    def on_data(self, trace):
        try:
            print(f'Received trace for station {trace.stats.station}:')
            print(trace)
            self.threadpool.submit(self.save_stream_to_mseed, trace)

        except Exception as e:
            print(e)
            self.on_seedlink_error()

    def on_terminate(self):
        try:
            print("Stopping")
            
            return super().on_terminate()
        except Exception as e:
            print(e)
            self.on_seedlink_error()
    
    def on_seedlink_error(self):

        print("Stopping by error")
      
        
        return super().on_terminate()

    
    def acked(self, err, msg):
        if err is not None:
            print(f"Failed to deliver message: {err.str()}")
        else:
            print(f"Message produced: {msg.value()}")
        
    
    def save_stream_to_mseed(self, trace):
        try:
            today = datetime.utcnow().date()            
            path_save_day = "../archive_data/"+str(today)+"/"+trace.stats.network+"/"+trace.stats.station+"/"+trace.stats.channel+"/day_mseed"
            
            if not os.path.exists(path_save_day):
                os.makedirs(path_save_day)

            waveform2 = trace.data
            station_data = self.db_station[(self.db_station['network'] == trace.stats.network) &
                                           (self.db_station['station'] == trace.stats.station)]
            if not station_data.empty:
                station_data = station_data.iloc[0].to_dict()
            else:
                station_data = station_find_by_code_and_network_repository(db,trace.stats.station, trace.stats.network,)
        
            # Safe location: use trace location as fallback when DB has None/empty
            _loc_db = station_data.get("location") or ""
            _loc_trace = str(trace.stats.location) if trace.stats.location else ""

            json_string = {
                "date":str(today),
                "starttime":str(trace.stats.starttime),
                "endtime":str(trace.stats.endtime),
                "sampling_rate": trace.stats.sampling_rate,
                "delta": trace.stats.delta,
                "location": _loc_trace,
                "location_database":_loc_db,
                "longitude":station_data.get("longitude"),
                "latitude":station_data.get("latitude"),
                "npts": trace.stats.npts,
                "station":trace.stats.station,
                "network":trace.stats.network,
                "channel":trace.stats.channel,
                "expiration_timestamp":int(time.time()) + 1800,
                "waveform":waveform2.tolist()
            }

            # Send a message
            # keyed by station: its records stay in order on one partition while consumers scale out
            producer.send(WAVEFORM_TOPIC, json.dumps(json_string).encode(),
                          key=f"{trace.stats.network}.{trace.stats.station}".encode())
            
            # Ensure all messages are sent and then close the producer
            producer.flush()

            channel = f"{trace.stats.network}.{trace.stats.station}.{_loc_db}.{trace.stats.channel}"
            store_redis_message("ori_"+channel, json.dumps(json_string))
            
            trace = trace.interpolate(sampling_rate=5) 
            waveform3 = trace.data
            json_string = {
                "date":str(today),
                "starttime":str(trace.stats.starttime),
                "endtime":str(trace.stats.endtime),
                "sampling_rate": trace.stats.sampling_rate,
                "delta": trace.stats.delta,
                "location": _loc_trace,
                "location_database":_loc_db,
                "longitude":station_data.get("longitude"),
                "latitude":station_data.get("latitude"),
                "npts": trace.stats.npts,
                "station":trace.stats.station,
                "network":trace.stats.network,
                "channel":trace.stats.channel,
                "expiration_timestamp":int(time.time()) + 1800,
                "waveform":waveform3.tolist()
            }
           
            channel = f"{trace.stats.network}.{trace.stats.station}.{_loc_db}.{trace.stats.channel}"
            publish_redis_message(channel, json.dumps(json_string))
        except Exception as e:
            print(str(e))

def batch_run_client(arr_datas):
    # blocking: main() runs one per thread, so every SeedLink server streams at the same time
    client = None
    warnings.filterwarnings("error", category=InternalMSEEDWarning)
    is_add = False
    while True:
        try:
            client = MySeedLinkClient(server_url=arr_datas[0]['seedlink_url'], db_station=arr_datas) 
            for data in arr_datas:
                network = data['network']
                station = data['station']
                # SeedLink selector LLCCC; without a location every sensor of the station
                # (e.g. IU.DAV 00 and 10) would land on the same trace
                location = data['location'] if isinstance(data['location'], str) else ''
                for channel in data['channel']:
                    client.select_stream(network, station, location + channel)
            station = ""
            if is_add == False:
                clients.append(client)       

            client.run()  # Assuming `run` has an async equivalent
        except InternalMSEEDWarning as w:
            print("Warning caught as exception "+station+"  "+str(w))
        except Exception as e:
            print("Client run terminated with exception "+station+"  "+str(e))
        finally:
            if client:
                client.close()
                del client
            
            gc.collect()
            print("Client run method exited, reconnecting in 15 s.")
            time.sleep(15)  # public servers (EarthScope) block IPs that reconnect in a tight loop
            continue
        
RELOAD_CHECK_SEC = 60


def enabled_station_ids():
    return sorted(str(i) for i in db["org_stations"].distinct("station_id", {"enabled": True}))


def exit_when_stations_change(initial):
    """The SeedLink clients block forever, so a changed station list is applied by exiting:
    the compose restart policy starts the service again with the new list (PLAN_RILIS C5)."""
    while True:
        time.sleep(RELOAD_CHECK_SEC)
        try:
            if enabled_station_ids() != initial:
                print("Enabled stations changed, restarting to reload the list")
                os._exit(0)
        except Exception as e:  # Mongo hiccup: keep streaming, check again later
            print(f"Station reload check failed: {e}")


def connect_kafka():
    producer = None
    while producer is None:
        try:
            producer = KafkaProducer(bootstrap_servers=f"{kafka_host}:{kafka_port}")
            print("Connected to Kafka")
        except Exception as e:
            print(f"Failed to connect to Kafka: {e}")
            time.sleep(5)  # Wait for 5 seconds before trying again
    return producer

async def main():
    # global client_thread
    global clients
    global client_threads
    global producer
    # global df_database_station
    # global station_total_to_close
    try:
        print(f"Kafka: {kafka_host}:{kafka_port}")
        print(f"Redis: {os.getenv('redis_host')}:{os.getenv('redis_port')}")
        producer = connect_kafka()

        # Ingest the union of stations any organization has enabled (ARCHITECTURE §4.1);
        # a change to that union restarts the service within RELOAD_CHECK_SEC
        enabled_ids = db["org_stations"].distinct("station_id", {"enabled": True})
        threading.Thread(target=exit_when_stations_change, args=(sorted(str(i) for i in enabled_ids),), daemon=True).start()
        if enabled_ids:
            station_datas = list(db["station"].find({"_id": {"$in": enabled_ids}}))
        else:
            print("No organization has enabled stations yet, processing all stations")
            station_datas = list(db["station"].find({}))

        if not os.path.isfile("./data/station.csv"):
            print("First pulling station")
            df_database_station = pd.DataFrame(station_datas)
            df_database_station.to_csv("./data/station.csv", index=False)
            print(df_database_station)

            seedlink_urls = df_database_station['server_seedlink'].unique().tolist()
            tasks = []
            for seedlink_url in seedlink_urls:
                df_filtered = df_database_station[df_database_station["server_seedlink"] == seedlink_url]
                station_will_runs = [{
                    "seedlink_url": seedlink_url,
                    "network": row["network"],
                    "station": row["code"],
                    "channel": row["channel"],
                    "location": row["location"],
                    "longitude": row["longitude"],
                    "latitude": row["latitude"],
                } for _, row in df_filtered.iterrows()]

                
                # If service is replicated, run only part of all stations according to replica id
                if REPLICA_ID != None:
                    print("Detected as replica number", REPLICA_ID)
                    station_per_replica = math.ceil(len(station_will_runs) / REPLICA_COUNT)
                    start = (int(REPLICA_ID)-1) * station_per_replica
                    end = int(REPLICA_ID) * station_per_replica
                    station_will_runs = station_will_runs[start:end]
                    print(f"Station per replica: {station_per_replica}")
                    print(f"Processing total of {end-start} from index {start} to {end}")
                else:
                    print("No replica, processing all stations")

                arr_results = split_array(station_will_runs, MAX_CLIENT_PROCESS)
                for result_chunk in arr_results:
                    tasks.append(asyncio.get_running_loop().run_in_executor(None, batch_run_client, result_chunk))

            await asyncio.gather(*tasks)
                # print(f"Server {seedlink_url} used {len(arr_results)} client!")
    except Exception as e:
         print("Terminated "+str(e))