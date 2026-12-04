FROM python:3.10-slim

WORKDIR /app
ENV OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg PYTHONUNBUFFERED=1

COPY ./requirements.txt /app/requirements.txt
RUN pip install -r requirements.txt --progress-bar off --default-timeout=100

COPY . .

# seisra_pipeline is mounted from ai/shared at /opt/seisra (compose.yaml)
CMD ["python3", "runner.py"]
