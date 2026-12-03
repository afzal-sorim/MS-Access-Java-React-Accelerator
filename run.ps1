# Starts the migrated application. Requires: JDK and PostgreSQL (psql on PATH).
param(
  [string]$DbHost = $(if ($env:DB_HOST) { $env:DB_HOST } else { "localhost" }),
  [string]$DbPort = $(if ($env:DB_PORT) { $env:DB_PORT } else { "5432" }),
  [string]$DbName = "peoplemanager1",
  [string]$DbUser = $(if ($env:DB_USERNAME) { $env:DB_USERNAME } else { "postgres" })
)
$ErrorActionPreference = "Stop"
$env:PGPASSWORD = $env:DB_PASSWORD
$exists = & psql -h $DbHost -p $DbPort -U $DbUser -tAc "SELECT 1 FROM pg_database WHERE datname='$DbName'"
if (-not $exists) { & createdb -h $DbHost -p $DbPort -U $DbUser $DbName; Write-Host "Created database $DbName" }
$env:DB_URL = "jdbc:postgresql://${DbHost}:${DbPort}/${DbName}"
$env:DB_USERNAME = $DbUser
Set-Location (Join-Path $PSScriptRoot "backend")
$jar = Get-ChildItem target -Filter *.jar -ErrorAction SilentlyContinue | Where-Object { $_.Name -notmatch 'original' } | Select-Object -First 1
if (-not $jar) {
  if (Get-Command mvn -ErrorAction SilentlyContinue) { & mvn -q -DskipTests package; $jar = Get-ChildItem target -Filter *.jar | Where-Object { $_.Name -notmatch 'original' } | Select-Object -First 1 }
  else { throw "No built jar in backend/target and Maven is not installed. Build the jar where Maven is available." }
}
Write-Host "Starting $($jar.Name) -> http://localhost:8080"
& java -jar $jar.FullName
