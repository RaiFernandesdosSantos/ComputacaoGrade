FROM python:3.13-alpine as base

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY . /app

RUN pip install --no-cahe-dir -r requirements.txt

RUN mkdir -p /app/checkpoints

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
