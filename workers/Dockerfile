FROM python:3.13-alpine as base

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

ENV SUPERVISOR_URL=https://supervisor:8080 \
    WORKER_CAPACITY=2

CMD ["uvircorn", "main:app", "--host", "0.0.0.0", "--port", "${WORKER_PORT}"]