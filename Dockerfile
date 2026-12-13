FROM python:3.12-alpine

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /opt/mtecmqtt

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN apk add --no-cache --virtual .build-deps build-base \
    && pip install --no-cache-dir . \
    && apk del .build-deps

COPY app/render_config.py /usr/local/bin/mtec-render-config
COPY app/run.sh /usr/local/bin/mtec-app-run
RUN chmod 0755 /usr/local/bin/mtec-render-config /usr/local/bin/mtec-app-run

ENTRYPOINT ["/usr/local/bin/mtec-app-run"]
