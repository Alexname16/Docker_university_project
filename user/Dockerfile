# user_client/Dockerfile
FROM python:3.9-slim

WORKDIR /app

# Устанавливаем только Flask
RUN pip install Flask

# Копируем приложение
COPY . .

# Запускаем
CMD ["python", "user_client.py"]