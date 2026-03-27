FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/bot_v2/

ENV PYTHONPATH=/app

CMD ["python", "-m", "bot_v2.main"]
