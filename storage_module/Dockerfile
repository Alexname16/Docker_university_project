FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install Flask requests prometheus_client
RUN mkdir -p /data
CMD ["python", "storage.py"]