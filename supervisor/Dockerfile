FROM python:3.13-alpine

WORKDIR /app

ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/checkpoints /app/results

EXPOSE 8080

CMD ["python", "app/main.py"]