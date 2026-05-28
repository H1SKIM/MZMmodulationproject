# 🚀 Silicon Photonics MZM Data Analysis Pipeline

본 프로젝트는 실리콘 포토닉스 **MZM(Mach-Zehnder Modulator)** 소자의 대량 측정 데이터(XML)를 일괄 처리(Batch Processing)하고, 핵심 물리적 파라미터를 추출하여 시각화 및 CSV 리포트로 자동 분류하는 파이썬(Python) 기반 자동화 파이프라인입니다.

## ✨ 주요 기능 (Key Features)

* **📂 Die별 자동 분류 로직:** 파일명 정규표현식을 분석하여 다이(Die) 번호(예: `D08`, `D24` 등)를 추출하고, 결과물(PNG, CSV)을 다이별로 자동 폴더링 및 분할 저장합니다.

* **🛡️ 강건한 파서 (Robust XML Parser):** 네임스페이스(Namespace)에 구애받지 않으며, 일부 측정 데이터가 누락되거나 손상된 XML 파일에서도 프로그램이 멈추지 않고 추출 가능한 최대한의 데이터를 안전하게 파싱합니다.

* **📈 고급 수학적 피팅 및 전처리 (Advanced Fitter):**
  * **광학 (Optical):** 레퍼런스(Grating Coupler) 데이터 3차 다항식 피팅, MZM 스펙트럼의 감소 경향성 제거(Flattening/Detrending), Linear Scale 기반 코사인(cos²) 피팅.
  * **전기 (Electrical / I-V):** 정방향 바이어스 구간의 램버트 W 함수(Lambert W) 기반 쇼클리 다이오드 피팅(직렬 저항 Rs 추출) 및 역방향 바이어스 구간의 4차 다항식 정밀 피팅.

* **📊 6-in-1 대시보드 생성:** 소자 1개당 6개의 핵심 분석 그래프(MZM Raw, Ref Fit, Normalized, Linear Fit, IV Log, IV Fit)를 2x3 Grid 형태의 고해상도 이미지로 일괄 자동 생성합니다.

---

## 📁 디렉토리 구조 (Project Structure)

프로젝트를 정상적으로 실행하기 위해 아래의 디렉토리 구조를 유지해야 합니다.

MZM_Project/
│
├── data/                  # 📥 원본 측정 데이터 (*LMZ*.xml 파일들을 이곳에 넣습니다.)
├── res/                   # 📤 (자동 생성) 분석 결과물이 저장되는 폴더
│   ├── png/               # 다이(Die)별 대시보드 이미지 저장 공간 (예: D08/, D24/)
│   └── csv/               # 추출된 파라미터 리포트 (summary_all.csv 및 다이별 분리본)
│
├── src/                   # ⚙️ 핵심 분석 모듈 소스 코드
│   ├── __init__.py
│   ├── data_parser.py     # XML 파싱 및 예외 처리
│   ├── fitter.py          # 모델링, Flattening 및 수치 해석 피팅
│   └── plotter.py         # Matplotlib 기반 2x3 대시보드 렌더링
│
├── main.py                # 🚀 최상단 메인 실행 스크립트
└── requirements.txt       # 📦 패키지 의존성 목록

---

## 🛠️ 설치 및 실행 방법 (Installation & Usage)

**1. 파이썬 가상환경 생성 및 접속 (권장)**
`python -m venv .venv`
* Windows: `.venv\Scripts\activate`
* Mac/Linux: `source .venv/bin/activate`

**2. 필수 라이브러리 설치**
`pip install -r requirements.txt`
*(요구 패키지: numpy, pandas, scipy, matplotlib)*

**3. 데이터 준비**
분석하고자 하는 XML 측정 파일들을 `data` 폴더 안에 복사해 넣습니다. (하위 폴더가 있어도 자동으로 탐색합니다.)

**4. 자동화 스크립트 실행**
프로젝트 최상단 폴더에서 아래 명령어를 실행합니다.
`python main.py`

---

## 📊 결과물 확인 (Outputs)

스크립트 실행이 완료되면 `res/` 폴더 내에 다음과 같은 결과물이 자동 생성됩니다.

1. **res/png/{Die_Name}/**
   * 분석된 각 소자의 `[파일명]_Dashboard.png` 파일.
   * 광학 스펙트럼 변화 및 전기적 특성(I-V) 피팅 결과를 한눈에 확인할 수 있습니다.

2. **res/csv/**
   * `summary_all.csv`: 분석에 성공한 모든 소자의 핵심 파라미터(Is, n, Rs, R² 등) 통합본.
   * `summary_{Die_Name}.csv`: 다이(Die)별로 그룹화되어 분할된 CSV 리포트.

---

## 👨‍💻 작성자 및 라이선스
* **작성자:** Hyunsoo
* **목적:** 학술 연구 및 반도체 소자 특성 평가 자동화
