"""Re-export FastAPI app. Requires `pip install -e .` so `sku_intel` is importable.

Run: `uvicorn sku_intel.api.main:app --reload --app-dir src`
"""

from sku_intel.api.main import app

__all__ = ["app"]
