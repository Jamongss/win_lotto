# 🎰 Lotto 번호 추천기

동행복권 역대 당첨번호 데이터를 기반으로 가중치를 계산하여 로또 번호를 추천해주는 프로그램입니다.  
**CLI 버전**과 **Windows GUI 앱 버전** 두 가지를 지원합니다.

---

## 스크린샷

> GUI 앱 (Windows) — Glass 다크 테마, 로또 공 색상 적용

---

## 주요 기능

- 동행복권 API에서 역대 당첨번호 자동 수집 및 CSV 캐시
- 번호별 출현 빈도 가중치 계산
- 가중치 상위 10개 번호 시각화
- 번호 직접 지정 + AUTO 자동 추천 모드
- 최근 생성 히스토리 저장 (앱 재시작 후에도 유지)
- 첫 실행 후 증분 업데이트 (빠른 로딩)

---

## 버전

| 버전 | 설명 |
|------|------|
| CLI  | 터미널에서 실행하는 Python 스크립트 |
| GUI  | Windows용 설치형 앱 (Python 설치 불필요) |

---

## CLI 버전 사용법

### 요구사항

- Python 3.10+
- 인터넷 연결 (첫 실행 시 데이터 수집)

### 설치

```bash
git clone https://github.com/Jamongss/win_lotto.git
cd win_lotto
pip install -r requirements.txt
```

### 실행

```bash
python lotto
```

### 사용 방법

```
번호를 입력하세요 (AUTO: 자동, 0/exit: 종료):
> AUTO          # 완전 자동 추천
> 3 7 14        # 3, 7, 14를 포함한 번호 추천
> 0             # 종료
```

---

## Windows GUI 앱 빌드

### 빌드 요구사항

- Python 3.10+
- [Inno Setup 6](https://jrsoftware.org/isdl.php)

### 빌드 방법

```
build.bat 더블클릭
```

빌드 완료 후 `dist_package/LottoApp_Setup_1.0.0.exe` 생성됩니다.

### 설치 후 실행

- 설치 경로: `%LocalAppData%\LottoApp\`
- Python 설치 불필요 — Python + 라이브러리가 exe에 포함됨
- 인터넷 연결 선택 사항 (오프라인 시 기존 데이터로 동작)

---

## 프로젝트 구조

```
win_lotto/
├── lotto               # CLI 메인 스크립트 (확장자 없음)
├── lotto_app.py        # Windows GUI 앱 메인
├── generate_icon.py    # 앱 아이콘 생성 스크립트
├── build.bat           # PyInstaller + Inno Setup 빌드 스크립트
├── installer.iss       # Inno Setup 인스톨러 설정
├── requirements.txt    # Python 의존성
├── cfg/
│   └── config.py       # 설정 상수
├── lib/
│   └── color_logger.py # 로거 유틸리티
├── data/
│   └── lotto_history.csv  # 역대 당첨번호 캐시 (자동 생성/갱신)
└── tests/              # pytest 테스트
```

---

## 설정

`cfg/config.py`에서 주요 설정을 변경할 수 있습니다.

```python
class LottoConfig:
    use_all_rounds: bool = True   # True: 전체 역대 데이터, False: 최근 N회차만
    recent_rounds: int = 100      # use_all_rounds=False 일 때 수집할 회차 수
    api_timeout: int = 10         # API 요청 타임아웃 (초)
```

---

## 의존성

```
customtkinter>=5.2.0
Pillow>=10.0.0
requests>=2.31.0
```

---

## 참고

- 당첨번호 데이터 출처: [동행복권](https://www.dhlottery.co.kr/)
- 이 프로그램은 번호 추천 도구이며, 당첨을 보장하지 않습니다.

---

## 라이선스

[LICENSE](LICENSE) 파일을 참고하세요.
