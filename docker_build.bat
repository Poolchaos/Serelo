@echo off
REM Fast Docker build with BuildKit cache enabled
REM This caches pip downloads for 10x faster rebuilds

set DOCKER_BUILDKIT=1
docker-compose build %*
