FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir poetry==2.1.3
ENV POETRY_VIRTUALENVS_CREATE=false
COPY pyproject.toml .
RUN poetry install --only main
COPY . .
RUN chmod -R a+rX /app
USER nobody
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--access-logfile", "-", "--access-logformat", "%(m)s %(U)s %(s)s %(L)s", "--error-logfile", "-"]
