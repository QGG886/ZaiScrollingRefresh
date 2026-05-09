FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bigmodel_trigger.py .

CMD ["python", "-u", "bigmodel_trigger.py"]
