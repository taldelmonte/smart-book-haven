# Local Ollama RAG Deployment

Smart Book Haven runs its AI assistant against a local Ollama service. The
assistant injects live catalog context and falls back to mock responses only
when Ollama is unavailable.

## Prerequisites

- Docker Desktop running with the WSL 2 backend on Windows.
- The backend configured through `backend/.env`.

Set these values in `backend/.env`:

```env
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
OLLAMA_TIMEOUT_SECONDS=120
```

## Start Ollama

From the repository root:

```powershell
docker compose up -d ollama
```

The compose configuration binds Ollama only to `127.0.0.1`, so it is not
exposed to other devices on the network. Model files persist in the
`ollama_models` Docker volume.

Check the service:

```powershell
docker compose ps
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

## Download the project model

Download the configured lightweight multilingual model once:

```powershell
docker compose --profile setup run --rm ollama-model
```

Confirm that it is available:

```powershell
docker compose exec ollama ollama list
```

## Start Smart Book Haven

Restart the FastAPI backend after changing `backend/.env`, then start the
desktop application:

```powershell
py -3 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

```powershell
py -3 frontend/app.py
```

`qwen2.5:1.5b` is recommended for CPU-only laptops such as a Lenovo T480.
Open the AI assistant and ask a catalog question. A successful local model
response is marked `Answer source: ollama`; `mock` means Ollama is unavailable
or the configured model has not been downloaded.

## Diagnostics

```powershell
docker compose logs ollama
docker compose restart ollama
docker compose down
```

`docker compose down` stops the service without deleting downloaded models.
To remove models as well, run:

```powershell
docker compose down -v
```

## Optional NVIDIA GPU

The default compose file works on CPU. For NVIDIA GPU acceleration, configure
Docker Desktop with current NVIDIA Windows/WSL drivers, then add the relevant
GPU device reservation for your Docker Desktop version before starting the
service. Keep the same `OLLAMA_BASE_URL` and model configuration.
