"""Run the real inference service with ephemeral storage for Playwright."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from backend.main import Settings, create_app

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        local = Path(directory)
        (local / "operator.key").write_text(os.environ.pop("BX_FIXTURE_KEY"))
        uvicorn.run(create_app(Settings(local=local)), host="127.0.0.1",
                    port=8019, access_log=False)
