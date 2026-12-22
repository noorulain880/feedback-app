FROM mysql:8.0

# Default database name (can be overridden by docker-compose / Kubernetes)
ENV MYSQL_DATABASE=feedback_db

# Every .sql file in this folder is run automatically the FIRST time
# MySQL starts with an empty data directory.
COPY init.sql /docker-entrypoint-initdb.d/init.sql

EXPOSE 3306