import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MPLBACKEND'] = 'Agg'

import uvicorn

if __name__ == "__main__":
    # API_WORKERS processes share nothing in memory; every shared state lives in Mongo/Redis.
    uvicorn.run("controller_api:app",
                loop="asyncio",
                host="0.0.0.0",
                port=8003,
                workers=int(os.getenv("API_WORKERS", "2")))
