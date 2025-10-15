# Docker Build Optimization

## Problem
Docker builds were taking 10+ minutes because pip was re-downloading large dependencies (PyTorch, sentence-transformers with NVIDIA CUDA libraries) on every build.

## Solution
We've optimized the build process to use Docker BuildKit with cache mounts:

### What Changed
1. **Dockerfile**: Changed from `--no-cache-dir` to BuildKit cache mount
2. **Build Speed**: Reduced from 10+ minutes to **under 10 seconds** for rebuilds

### How to Build with Cache

#### Option 1: Use the Helper Script (Recommended)
```powershell
.\docker_build.bat api
```

#### Option 2: Manual Build with BuildKit
```powershell
# PowerShell
$env:DOCKER_BUILDKIT=1; docker-compose build api

# Bash/Linux
DOCKER_BUILDKIT=1 docker-compose build api
```

#### Option 3: Enable BuildKit Globally
```powershell
# Add to your PowerShell profile or set permanently
[System.Environment]::SetEnvironmentVariable('DOCKER_BUILDKIT', '1', 'User')
```

### Performance Comparison
- **First build**: ~13 minutes (downloads all dependencies)
- **Subsequent builds**: ~10 seconds (uses cached pip downloads)
- **Speedup**: **~78x faster** for rebuilds!

### How It Works
The Dockerfile now uses BuildKit's cache mount feature:
```dockerfile
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt
```

This mounts a persistent cache volume at `/root/.cache/pip` that survives across builds, so pip packages are downloaded once and reused.

### Benefits
- ✅ **Much faster rebuilds** when requirements.txt changes
- ✅ **Instant rebuilds** when only code changes (Docker layer caching)
- ✅ **Saves bandwidth** by not re-downloading large packages
- ✅ **Caches NVIDIA CUDA libraries** (PyTorch, sentence-transformers)

### Troubleshooting

#### Cache Not Working?
Make sure BuildKit is enabled:
```powershell
echo $env:DOCKER_BUILDKIT  # Should output: 1
```

#### Need to Clear Cache?
```powershell
docker builder prune --all
```

#### Want to Force Fresh Install?
```powershell
docker-compose build --no-cache api
```
