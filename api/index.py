import sys
from pathlib import Path

# Vercel의 Python 런타임은 리포지토리 루트를 기준으로 이 파일을 실행한다.
# 실제 FastAPI 앱은 backend/app 아래에 있으므로 import 경로에 추가한다.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.main import app  # noqa: E402,F401
