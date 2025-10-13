FROM python:3.13-alpine

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY . /app

RUN pip install -r requirements.txt

ENV SUPERVISOR_URL=https://supervisor:8080 \
    WORKER_CAPACITY=2

CMD ["python", "./app/main"]