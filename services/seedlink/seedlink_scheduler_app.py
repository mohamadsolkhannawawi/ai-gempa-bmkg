import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MPLBACKEND'] = 'Agg'

import asyncio

from seedlink_scheduler_roy import main


if __name__ == "__main__":
    asyncio.run(main())
