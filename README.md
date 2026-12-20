# Kayino

On Linux, choose the PyTorch build for your machine when syncing with uv.

```sh
uv sync --extra cpu     # CPU
uv sync --extra cu126   # CUDA 12.6 (also the default for plain uv sync)
```

Use the same extra with `uv run`, for example `uv run --extra cpu kayino`.
