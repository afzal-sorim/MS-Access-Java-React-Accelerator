#!/usr/bin/env sh
# Starts the migrated application. Requires: JDK and PostgreSQL (psql on PATH).
set -e
DB_HOST="${DB_HOST:-localhost}"; DB_PORT="${DB_PORT:-5432}"; DB_NAME="${DB_NAME:-peoplemanager1}"; DB_USERNAME="${DB_USERNAME:-postgres}"
export PGPASSWORD="${DB_PASSWORD:-}"
if [ -z "$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USERNAME" -tAc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'")" ]; then
  createdb -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USERNAME" "$DB_NAME"; echo "Created database $DB_NAME"
fi
export DB_URL="jdbc:postgresql://$DB_HOST:$DB_PORT/$DB_NAME" DB_USERNAME
cd "$(dirname "$0")/backend"
JAR="$(ls target/*.jar 2>/dev/null | grep -v original | head -n1 || true)"
if [ -z "$JAR" ]; then
  command -v mvn >/dev/null 2>&1 || { echo "No built jar in backend/target and Maven is not installed." >&2; exit 1; }
  mvn -q -DskipTests package; JAR="$(ls target/*.jar | grep -v original | head -n1)"
fi
echo "Starting $JAR -> http://localhost:8080"
exec java -jar "$JAR"
