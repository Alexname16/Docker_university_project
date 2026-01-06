FROM python:3.9-slim
WORKDIR /app
COPY . .
RUN pip install Flask requests
RUN mkdir -p /shared_data
EXPOSE 5000
CMD ["python", "authorization.py"]