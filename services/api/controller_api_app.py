import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MPLBACKEND'] = 'Agg'

import uvicorn

if __name__ == "__main__":
    # API_WORKERS processes share nothing in memory; every shared state lives in Mongo/Redis.
    # The route handlers call pymongo synchronously, so one worker serves one request at a time:
    # with 2 workers, 50 dashboard users queued for 1.5 s on average (PT-02, 2026-12-11).
    uvicorn.run("controller_api:app",
                loop="asyncio",
                host="0.0.0.0",
                port=8003,
                workers=int(os.getenv("API_WORKERS", "8")))
