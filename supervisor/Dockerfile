FROM python:3.13-alpine

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY . /app

RUN pip install -r requirements.txt

RUN mkdir -p /app/checkpoints

EXPOSE 8080

CMD ["python", "./app/main"]
