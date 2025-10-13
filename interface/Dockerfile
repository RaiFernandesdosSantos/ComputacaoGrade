FROM python:3.13-alpine

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY . /app

RUN pip install -r requirements.txt

EXPOSE 8500

CMD ["python", "main:app"]
