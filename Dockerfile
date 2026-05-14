FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir --no-deps .
ENTRYPOINT ["python", "-m", "sarna_mcp"]
