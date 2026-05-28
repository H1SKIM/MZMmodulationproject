import numpy as np
from scipy.optimize import curve_fit
from scipy.special import lambertw

Vt = 0.02585  # 열전압 (300K)


def mzm_model_linear(x, a, b, c, d):
    return c + d * np.cos(a * x + b)


def shockley_anchored(V_array, v_anchor, i_anchor, n, Rs):
    Is_forced = i_anchor * np.exp(-(v_anchor - i_anchor * Rs) / (n * Vt))
    Z = (Is_forced * Rs / (n * Vt)) * np.exp(V_array / (n * Vt))
    W = np.real(lambertw(Z))
    I_model = (n * Vt / Rs) * W
    return np.log(np.maximum(I_model, 1e-15))


def process_fits(raw_data):
    fit_data = {}

    if not raw_data.get('mzm_sweeps') or raw_data.get('v_raw') is None:
        raise ValueError("MZM 또는 IV 데이터가 누락되어 피팅을 진행할 수 없습니다.")

    # 💡 [핵심 수정 1] 자동 파장 대역 감지 (O-band vs C-band)
    # 데이터의 중간 파장을 읽어들여 1310 대역인지 1550 대역인지 스스로 판단합니다.
    sample_wl = list(raw_data['mzm_sweeps'].values())[0][0]
    wl_center = np.median(sample_wl)

    # 중심 파장을 기준으로 좌우 25nm씩 동적 마스킹(잘라내기) 구간 설정
    wl_min = wl_center - 25.0
    wl_max = wl_center + 25.0

    # 💡 [핵심 수정 2] 조교님 힌트 적용: 파장 대역별 FSR 초기 추정치 분기
    if wl_center < 1400:
        fsr_guess = 9.87  # LMZO (1310nm 대역)
    else:
        fsr_guess = 14.3  # LMZC (1550nm 대역)

    # 1. 레퍼런스 3차 다항식 피팅
    ref_wl, ref_il = raw_data['ref_wl'], raw_data['ref_il']

    if ref_wl is not None and ref_il is not None and len(ref_wl) > 5:
        # 하드코딩 1530~1580 대신, 감지된 동적 파장 범위 사용
        mask_ref = (ref_wl >= wl_min) & (ref_wl <= wl_max)
        if np.sum(mask_ref) < 10:
            mask_ref = (ref_wl >= np.min(ref_wl)) & (ref_wl <= np.max(ref_wl))
        p_ref = np.polyfit(ref_wl[mask_ref], ref_il[mask_ref], 3)
        p_ref_func = np.poly1d(p_ref)
    else:
        p_ref_func = lambda x: np.zeros_like(x)

    fit_data['p_ref_func'] = p_ref_func

    # 2. 레퍼런스 제거 (Normalization) 및 감소 경향성 제거 (Flattening)
    normalized_sweeps = {}
    for bias, (wl, il) in raw_data['mzm_sweeps'].items():
        mask = (wl >= wl_min) & (wl <= wl_max)
        wl_f = wl[mask]

        if len(wl_f) < 5:
            wl_f = wl
            norm_il = il - p_ref_func(wl_f)
        else:
            norm_il = il[mask] - p_ref_func(wl_f)

        if len(wl_f) > 1:
            trend_poly = np.polyfit(wl_f, norm_il, 1)
            trend_line = np.poly1d(trend_poly)(wl_f)
            norm_il_flat = norm_il - trend_line
        else:
            norm_il_flat = norm_il

        normalized_sweeps[bias] = (wl_f, norm_il_flat)

    fit_data['normalized_sweeps'] = normalized_sweeps

    # 3. MZM Linear 피팅 (-1.0V 기준)
    target_bias = -1.0 if -1.0 in normalized_sweeps else list(normalized_sweeps.keys())[-1]
    wl_fit, norm_db_flat = normalized_sweeps[target_bias]

    norm_db_shifted = norm_db_flat - np.max(norm_db_flat)
    trans_linear = 10 ** (norm_db_shifted / 10)

    fit_data.update({'target_bias': target_bias, 'wl_fit': wl_fit, 'trans_linear': trans_linear})

    try:
        # 💡 [핵심 수정 3] 대역별로 정확히 지정된 FSR 초기값(9.87 or 14.3) 투입
        popt_mzm, _ = curve_fit(mzm_model_linear, wl_fit, trans_linear,
                                p0=[(2 * np.pi) / fsr_guess, 0, 0.5, 0.5],
                                bounds=([0.1, -np.inf, 0, 0], [2.0, np.inf, 1, 1]))
        fit_linear = mzm_model_linear(wl_fit, *popt_mzm)
        ssr = np.sum((trans_linear - fit_linear) ** 2)
        sst = np.sum((trans_linear - np.mean(trans_linear)) ** 2)
        fit_data['opt_r2'] = 1 - (ssr / sst)
        fit_data['opt_c'], fit_data['opt_d'] = popt_mzm[2], popt_mzm[3]
        fit_data['fit_linear'] = fit_linear
    except:
        fit_data.update({'opt_r2': 0, 'opt_c': 0, 'opt_d': 0, 'fit_linear': np.zeros_like(trans_linear)})

    # 4. I-V 분석 및 역바이어스 구간 4차 다항식 피팅
    v_raw = raw_data['v_raw']
    abs_i = np.abs(raw_data['i_raw'])
    ln_I = np.log(np.maximum(abs_i, 1e-15))

    m_rev = (v_raw <= 0)
    if np.sum(m_rev) >= 5:
        p_rev = np.polyfit(v_raw[m_rev], ln_I[m_rev], 4)
        fit_data['p_rev_func'] = np.poly1d(p_rev)
        fit_data['v_rev_plot'] = np.linspace(min(v_raw), 0, 100)
        fit_data['i_rev_plot'] = np.exp(fit_data['p_rev_func'](fit_data['v_rev_plot']))
    else:
        fit_data['p_rev_func'] = None

    idx_start = np.argmin(np.abs(v_raw - 0.25))
    idx_end = np.argmin(np.abs(v_raw - 0.50))
    v_start, v_anchor = v_raw[idx_start], v_raw[idx_end]
    i_anchor = np.exp(ln_I[idx_end])

    fit_data.update({'v_start': v_start, 'v_anchor': v_anchor, 'i_anchor': i_anchor})

    m1 = (v_raw > 0) & (v_raw <= v_start)
    m3 = (v_raw >= v_anchor)
    fit_data['m1'], fit_data['m3'] = m1, m3

    if np.sum(m1) > 2:
        fit_data['p1_func'] = np.poly1d(np.polyfit(v_raw[m1], ln_I[m1], 3))
    else:
        fit_data['p1_func'] = None

    try:
        popt_iv, _ = curve_fit(lambda v, n, rs: shockley_anchored(v, v_anchor, i_anchor, n, rs),
                               v_raw[m3], ln_I[m3], p0=[1.5, 50.0], bounds=([0.5, 1.0], [5.0, 1000.0]))
        fit_data['iv_n'], fit_data['iv_rs'] = popt_iv
        fit_data['iv_is'] = i_anchor * np.exp(-(v_anchor - i_anchor * fit_data['iv_rs']) / (fit_data['iv_n'] * Vt))
        fit_data['v3_plot'] = np.linspace(v_anchor, max(v_raw), 50)
        fit_data['i3_plot'] = np.exp(
            shockley_anchored(fit_data['v3_plot'], v_anchor, i_anchor, fit_data['iv_n'], fit_data['iv_rs']))
    except:
        fit_data.update({'iv_n': 0, 'iv_rs': 0, 'iv_is': 0})

    return fit_data