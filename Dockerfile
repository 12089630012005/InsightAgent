FROM python:3.12-slim
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-advanced.txt
COPY app ./app
COPY migrations ./migrations
COPY static ./static
RUN useradd --uid 10001 --create-home insight && mkdir -p /app/runtime && chown -R insight:insight /app/runtime
USER insight
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
