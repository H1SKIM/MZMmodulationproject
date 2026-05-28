import matplotlib.pyplot as plt
import numpy as np


def save_dashboard(file_name, raw_data, fit_data, output_path):
    fig, axs = plt.subplots(2, 3, figsize=(18, 10))
    fig.suptitle(f'Device Analysis Report: {file_name}', fontsize=16, fontweight='bold')

    # 1. MZM Raw Data
    ax = axs[0, 0]
    for bias, (wl, il) in raw_data['mzm_sweeps'].items():
        ax.plot(wl, il, label=f'{bias}V', alpha=0.7)
    ax.set_title('1. MZM Raw Data')
    ax.set_xlabel('Wavelength [nm]');
    ax.set_ylabel('Transmission [dB]')
    ax.grid(True, alpha=0.3)

    # 2. Reference Fitting
    ax = axs[0, 1]
    ref_wl, ref_il = raw_data['ref_wl'], raw_data['ref_il']
    ax.plot(ref_wl, ref_il, 'gray', label='Ref Raw', alpha=0.5)
    mask_ref = (ref_wl >= 1530) & (ref_wl <= 1580)
    ax.plot(ref_wl[mask_ref], fit_data['p_ref_func'](ref_wl[mask_ref]), 'r--', linewidth=2, label='3rd Poly Fit')
    ax.set_title('2. Reference Fitting')
    ax.legend();
    ax.grid(True, alpha=0.3)

    # 3. Normalized MZM
    ax = axs[0, 2]
    for bias, (wl_f, norm_il) in fit_data['normalized_sweeps'].items():
        ax.plot(wl_f, norm_il, alpha=0.7)
    ax.set_title('3. Normalized MZM (Ref Subtracted & Flattened)')
    ax.set_xlabel('Wavelength [nm]');
    ax.set_ylabel('Normalized [dB]')
    ax.grid(True, alpha=0.3)

    # 4. Linear Scale Fitting
    ax = axs[1, 0]
    ax.plot(fit_data['wl_fit'], fit_data['trans_linear'], 'b.', alpha=0.3, label='Linear Data')
    if fit_data['opt_r2'] > 0:
        ax.plot(fit_data['wl_fit'], fit_data['fit_linear'], 'r-', linewidth=2,
                label=f"Fit (R²={fit_data['opt_r2']:.3f})")
    ax.set_title(f"4. Linear Fit ({fit_data['target_bias']}V)")
    ax.legend();
    ax.grid(True, alpha=0.3)

    # 5. I-V Raw Plot (Log Scale)
    ax = axs[1, 1]
    v_raw, abs_i = raw_data['v_raw'], np.abs(raw_data['i_raw'])
    ax.plot(v_raw, abs_i, 'k-o', markersize=3, alpha=0.6)
    ax.axvline(0, color='gray', linewidth=0.5)
    ax.set_yscale('log')
    ax.set_ylim(1e-12, 1e-1)
    ax.set_title('5. I-V Raw Plot (Log Scale)')
    ax.set_xlabel('Voltage [V]');
    ax.set_ylabel('Absolute Current [A]')
    ax.grid(True, alpha=0.3)

    # 6. I-V Fitting (Semi-log) 💡 [수정] 역바이어스 피팅 곡선 플롯 추가
    ax = axs[1, 2]
    ax.plot(v_raw, abs_i, 'o', color='gray', markersize=3, alpha=0.4, label='Measured Data')

    # 💡 [추가된 부분] 역바이어스 구간 4차 다항식 피팅 실선 시각화 (청록색)
    if fit_data.get('p_rev_func') is not None:
        ax.plot(fit_data['v_rev_plot'], fit_data['i_rev_plot'], 'c-', linewidth=2.5, label='Rev Fit (4th Poly)')

    # 정방향 3구간 쇼클리 피팅 실선 시각화 (적색)
    if fit_data.get('iv_rs', 0) > 0:
        ax.plot(fit_data['v3_plot'], fit_data['i3_plot'], 'r-', linewidth=2.5,
                label=f"Fwd Fit (Rs={fit_data['iv_rs']:.1f}Ω)")

    ax.set_yscale('log')
    ax.set_ylim(1e-12, 1e-1)
    ax.set_title('6. I-V Fitting (Semi-Log)')
    ax.legend(loc='lower left', fontsize=9)
    ax.grid(True, alpha=0.3)

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    plt.savefig(output_path, dpi=150)
    plt.close(fig)