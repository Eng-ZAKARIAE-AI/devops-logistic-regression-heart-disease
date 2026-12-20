FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api api
COPY src src
COPY example.json .
COPY artifacts artifacts
USER 10001
EXPOSE 5000
CMD ["gunicorn","api.server:app","--bind","0.0.0.0:5000","--workers","1","--threads","4"]
