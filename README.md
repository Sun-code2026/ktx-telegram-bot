# KTX 텔레그램 봇

KTX/SRT 좌석 알림 및 시간표 조회 텔레그램 봇

## 기능

### 1. 좌석 가용성 알림
- 원하는 날짜, 시간대, 노선 설정
- 주기적으로 잔여 좌석 확인 (기본 30초)
- 좌석 발생 시 즉시 텔레그램 알림

### 2. 시간표 관리
- KTX 시간표 조회 (대전↔서울)
- 즐겨찾기 시간대 저장
- 출발 N분 전 리마인더

## 명령어

| 명령어 | 설명 | 예시 |
|--------|------|------|
| `/start` | 봇 시작 | |
| `/시간표 [날짜]` | 날짜별 시간표 | `/시간표 2026-05-10` |
| `/시간표 [날짜] [시간]` | 특정 시간 이후 시간표 | `/시간표 2026-05-10 14:00` |
| `/알림설정 [날짜] [시간범위]` | 좌석 모니터링 시작 | `/알림설정 2026-05-10 14:00-18:00` |
| `/알림목록` | 활성 모니터링 목록 | |
| `/알림취소 [번호]` | 모니터링 취소 | `/알림취소 1` |
| `/즐겨찾기` | 즐겨찾기 목록 | |
| `/즐겨찾기추가 [요일] [시간]` | 즐겨찾기 추가 | `/즐겨찾기추가 월 14:00` |
| `/리마인더 [분]` | 출발 N분 전 알림 설정 | `/리마인더 30` |
| `/도움말` | 전체 명령어 안내 | |

## 설치 및 실행

### 사전 요구사항
- Docker & Docker Compose
- 코레일 멤버십 ID/PW
- 텔레그램 봇 토큰 ([BotFather](https://t.me/BotFather) 에서 발급)

### 설정

```bash
cp .env.example .env
# .env 파일을 열어 값 입력
```

`.env` 파일:
```
TELEGRAM_BOT_TOKEN=your-bot-token
KORAIL_ID=your-korail-id
KORAIL_PW=your-korail-password
MONITOR_INTERVAL_SECONDS=30
DEFAULT_DEPARTURE=대전
DEFAULT_ARRIVAL=서울
DB_PATH=/app/data/ktx_bot.db
```

### Docker로 실행

```bash
docker-compose up -d
docker-compose logs -f
```

### 로컬 개발 실행

```bash
pip install -r requirements.txt
cp .env.example .env  # .env 편집
python -m src.main
```

## 프로젝트 구조

```
ktx-telegram-bot/
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── requirements.txt
├── src/
│   ├── main.py              # 봇 진입점
│   ├── config.py            # 환경 설정
│   ├── database/
│   │   ├── models.py        # SQLite 스키마
│   │   └── repository.py    # DB 조작
│   ├── korail/
│   │   ├── client.py        # Korail API 래퍼
│   │   └── parser.py        # 열차 데이터 파싱
│   ├── handlers/
│   │   ├── start.py         # /start, /도움말
│   │   ├── schedule.py      # /시간표
│   │   ├── monitor.py       # /알림설정, /알림목록, /알림취소
│   │   ├── favorites.py     # /즐겨찾기
│   │   └── reminder.py      # /리마인더
│   ├── services/
│   │   ├── monitor_service.py
│   │   ├── schedule_service.py
│   │   ├── reminder_service.py
│   │   └── notification.py
│   └── utils/
│       └── formatting.py
└── data/                    # SQLite DB 저장 위치
```

## 주의사항
- 코레일 API는 멤버십 로그인이 필요합니다
- 과도한 API 호출 시 차단될 수 있으니 모니터링 간격을 너무 짧게 설정하지 마세요 (최소 30초 권장)
- 봇 재시작 시 활성 모니터링 작업이 자동으로 복구됩니다
