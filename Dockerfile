FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
# Usuario sin privilegios: buena práctica que ZAP y Sonar no reportan como hallazgo.
RUN useradd --create-home tienda
USER tienda
EXPOSE 8000
CMD ["uvicorn", "tienda.app.asgi:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
