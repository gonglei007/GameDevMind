FROM ubuntu:24.04
ENV PG_BINDIR=/usr/lib/postgresql/16/bin PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    postgresql-16 redis-server python3-redis python3-psycopg2 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
COPY workers.py verify.py run.py ./
USER postgres
ENTRYPOINT ["python3", "run.py", "--output", "-"]
