from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
# 실행 위치와 관계없이 저장소 루트의 환경 설정을 읽는다.
