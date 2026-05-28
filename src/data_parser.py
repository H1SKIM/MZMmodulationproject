import xml.etree.ElementTree as ET
import numpy as np


def parse_xml(xml_path):
    # 기본 반환 구조 세팅
    raw_data = {
        'ref_wl': None, 'ref_il': None,
        'mzm_sweeps': {},
        'v_raw': None, 'i_raw': None
    }

    # 💡 1. 문법이 완전히 깨진 손상된 XML 파일에 대한 방어
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
    except Exception:
        # 파일이 완전히 박살난 경우 에러를 무시하고 빈 데이터를 반환하여 스킵 유도
        return raw_data

    # 💡 2. 네임스페이스(Namespace)를 완벽히 무시하는 만능 탐색 헬퍼 함수
    def find_all_tags(element, name):
        return [c for c in element.iter() if c.tag.split('}')[-1] == name]

    def find_first_tag(element, name):
        tags = find_all_tags(element, name)
        return tags[0] if tags else None

    # 데이터 추출 시작
    for mod in root.iter('Modulator'):
        m_name = mod.get('Name', '')

        # [1] 레퍼런스(ALIGN) 데이터 추출 (대소문자 무시)
        if 'ALIGN' in m_name.upper():
            sweep = find_first_tag(mod, 'WavelengthSweep')
            if sweep is not None:
                l_node = find_first_tag(sweep, 'L')
                il_node = find_first_tag(sweep, 'IL')

                if l_node is not None and l_node.text and il_node is not None and il_node.text:
                    try:
                        raw_data['ref_wl'] = np.array(list(map(float, l_node.text.split(','))))
                        raw_data['ref_il'] = np.array(list(map(float, il_node.text.split(','))))
                    except ValueError:
                        pass  # 숫자 변환 실패 시 무시

        # [2] MZM 및 I-V 데이터 추출 (💡 MZMCTE, MZMOTE 등 모든 MZM 관련 소자 허용)
        elif 'MZMCTE' in m_name.upper() or 'MZMOTE' in m_name.upper() or 'MZM' in m_name.upper():

            # 2-1. MZM 광학 스윕 데이터
            for sweep in find_all_tags(mod, 'WavelengthSweep'):
                bias = float(sweep.get('DCBias', '0.0'))
                l_node = find_first_tag(sweep, 'L')
                il_node = find_first_tag(sweep, 'IL')

                if l_node is not None and l_node.text and il_node is not None and il_node.text:
                    try:
                        wl = np.array(list(map(float, l_node.text.split(','))))
                        il = np.array(list(map(float, il_node.text.split(','))))
                        raw_data['mzm_sweeps'][bias] = (wl, il)
                    except ValueError:
                        pass

            # 2-2. IV 측정 데이터
            iv_meas = find_first_tag(mod, 'IVMeasurement')
            if iv_meas is not None:
                v_node = find_first_tag(iv_meas, 'Voltage')
                i_node = find_first_tag(iv_meas, 'Current')

                if v_node is not None and v_node.text and i_node is not None and i_node.text:
                    try:
                        raw_data['v_raw'] = np.array(list(map(float, v_node.text.split(','))))
                        raw_data['i_raw'] = np.array(list(map(float, i_node.text.split(','))))
                    except ValueError:
                        pass

    return raw_data