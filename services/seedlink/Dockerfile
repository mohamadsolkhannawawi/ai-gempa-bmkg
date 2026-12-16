FROM python:3.8-slim

# Set the working directory in the container
WORKDIR /app

# Disable OpenBLAS threading to avoid pthread_create failures in nested containers
ENV OPENBLAS_NUM_THREADS=1
# Use non-interactive matplotlib backend to avoid thread creation in FontManager
ENV MPLBACKEND=Agg

# Copy the dependencies file to the working directory
COPY ./requirement.txt /app/requirement.txt

# Install dependencies
RUN pip install -r requirement.txt --progress-bar off

# Install system utilities (skip cron due to apt errors)
RUN apt-get update 2>/dev/null || true && \
    apt-get install -y procps nano 2>/dev/null || true

# Copy other files
COPY . .

RUN chmod 0755 /app/entrypoint.sh

# Only a newly delivered sample updates this marker, not a log line or an open socket.
HEALTHCHECK --interval=20s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import os, time, sys; sys.exit(time.time() - os.stat('/tmp/seedlink-delivered').st_mtime > 90)"
ENTRYPOINT ["/app/entrypoint.sh"]
