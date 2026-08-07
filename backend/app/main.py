from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.errors import register_error_handlers
from app.routers import auth, messages, tasks, teams


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 로컬 개발 편의를 위한 자동 테이블 생성. 운영에서는 scripts/init_db.py 또는
    # 별도 마이그레이션 도구로 스키마를 관리한다.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="TaskFlow API",
    description="TaskFlow MVP - 인증, 팀, 칸반, 채팅 API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

app.include_router(auth.router)
app.include_router(teams.router)
app.include_router(tasks.router)
app.include_router(messages.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
