"""로컬 SQLite에 TaskFlow 4테이블을 생성한다.

사용법 (backend/ 디렉토리에서):
    python -m scripts.init_db
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import Base, engine  # noqa: E402
from app import models  # noqa: E402,F401  (모델 등록을 위해 import)


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print(f"Tables created at: {engine.url}")


if __name__ == "__main__":
    main()
