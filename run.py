import os
import glob
import pandas as pd
import warnings
import re

# 💡 수정됨: src 폴더 안에 있는 모듈들을 가져옵니다.
from src.data_parser import parse_xml
from src.fitter import process_fits
from src.plotter import save_dashboard

warnings.filterwarnings('ignore')

# ==========================================
# 0. 경로 자동 인식 세팅
# ==========================================
# 💡 수정됨: 현재 main.py가 있는 최상단 폴더를 기준(BASE_DIR)으로 잡습니다.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 핵심 디렉토리 설정 (최상단 폴더 바로 아래에 있음)
DATA_DIR = os.path.join(BASE_DIR, 'data')
RES_DIR = os.path.join(BASE_DIR, 'res')
PNG_DIR = os.path.join(RES_DIR, 'png')
CSV_DIR = os.path.join(RES_DIR, 'csv')

# res/png, res/csv 기본 폴더 자동 생성
os.makedirs(PNG_DIR, exist_ok=True)
os.makedirs(CSV_DIR, exist_ok=True)

# ==========================================
# 1. 대상 파일 탐색
# ==========================================
file_pattern = os.path.join(DATA_DIR, '**', '*LMZ*.xml')
xml_files = glob.glob(file_pattern, recursive=True)

print(f"📁 총 {len(xml_files)}개의 파일을 찾았습니다. 다이(Die)별 자동 분류 처리를 시작합니다...\n")

results_data = []

# ==========================================
# 2. 일괄 처리 루프
# ==========================================
for file_idx, xml_path in enumerate(xml_files, 1):
    file_name = os.path.basename(xml_path)

    # 💡 파일명에서 다이(Die) 이름 추출 (예: HY202103_D08_... -> D08)
    die_match = re.search(r'(D\d{2})', file_name)
    die_name = die_match.group(1) if die_match else 'Unknown_Die'

    # 해당 다이 전용 png 저장 폴더 생성 (예: res/png/D08)
    die_png_dir = os.path.join(PNG_DIR, die_name)
    os.makedirs(die_png_dir, exist_ok=True)

    print(f"[{file_idx}/{len(xml_files)}] 분석 중 [{die_name}]: {file_name}")

    try:
        # [Step 1] 파싱
        raw_data = parse_xml(xml_path)

        # [Step 2] 피팅
        fit_data = process_fits(raw_data)

        # [Step 3] 다이 폴더 안에 플로팅 이미지 저장
        img_save_path = os.path.join(die_png_dir, f"{file_name.replace('.xml', '')}_Dashboard.png")
        save_dashboard(file_name, raw_data, fit_data, img_save_path)

        # [Step 4] 결과 데이터 취합 (Die 정보 추가)
        results_data.append({
            'Die': die_name,
            'Filename': file_name,
            'IV_Ideality_n': fit_data.get('iv_n', 0),
            'IV_SatCurrent_Is': fit_data.get('iv_is', 0),
            'IV_SeriesRes_Rs': fit_data.get('iv_rs', 0),
            'Opt_LinearFit_R2': fit_data.get('opt_r2', 0),
            'Opt_MZM_Offset_c': fit_data.get('opt_c', 0),
            'Opt_MZM_Amplitude_d': fit_data.get('opt_d', 0)
        })

    except Exception as e:
        print(f"  -> ⚠️ 처리 실패 ({file_name}): {e}")

# ==========================================
# 3. 최종 CSV 분류 및 저장
# ==========================================
if results_data:
    df_results = pd.DataFrame(results_data)

    # 3-1. 전체 통합 CSV 저장
    all_csv_path = os.path.join(CSV_DIR, 'summary_all.csv')
    df_results.to_csv(all_csv_path, index=False, encoding='utf-8-sig')

    # 3-2. 다이(Die)별로 그룹화하여 각각의 CSV 생성
    grouped = df_results.groupby('Die')
    for die_key, df_die in grouped:
        die_csv_path = os.path.join(CSV_DIR, f'summary_{die_key}.csv')
        df_die.to_csv(die_csv_path, index=False, encoding='utf-8-sig')

    print(f"\n🎉 처리가 완료되었습니다!")
    print(f"👉 그래프 확인: res/png/ 다이별 폴더")
    print(f"👉 CSV 확인: res/csv/ (통합본 및 다이별 분리본)")
else:
    print("\n⚠️ 처리할 수 있는 정상적인 데이터가 없습니다.")