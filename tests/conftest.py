import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture()
def client(tmp_path):
    import app.main as main
    from fastapi.testclient import TestClient

    main.DB_PATH = str(tmp_path / "test.db")
    main.CHAOS_ENABLED = True
    main.faults.clear()
    with TestClient(main.app) as c:
        yield c
    main.faults.clear()
