import os
import tempfile

import pytest

# 앱을 import 하기 전에 테스트 전용 DB/시크릿을 환경변수로 고정한다.
# app.config.settings는 모듈 최초 import 시점에 한 번 생성되므로 순서가 중요하다.
_fd, _TEST_DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["JWT_SECRET"] = "test-secret-key"
os.environ["JWT_EXPIRE_HOURS"] = "24"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_db():
    """매 테스트마다 테이블을 비워 테스트 간 데이터가 섞이지 않게 한다."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def pytest_sessionfinish(session, exitstatus):
    try:
        os.remove(_TEST_DB_PATH)
    except OSError:
        pass
