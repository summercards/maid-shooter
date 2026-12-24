"""按固定格位核对一张 RGBA8 彩页与一张 RGBA16 部件 ID 页。只读输入。

用法与判定范围见同目录任务单。依赖 numpy 和 opencv-python 或 opencv-python-headless。
"""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

import cv2
import numpy as np


def read_rgba(path, depth):
    raw = path.read_bytes()
    if (raw[:8] != b'\x89PNG\r\n\x1a\n' or raw[12:16] != b'IHDR'
            or raw[24:26] != bytes((depth, 6))):
        raise ValueError(f'{path.name} 需要 {depth} 位 RGBA PNG')
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None or image.ndim != 3 or image.shape[2] != 4:
        raise ValueError(f'无法解码 {path.name}')
    return cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)


def read_slots(path, page):
    fields = ('部件', '图集页', '左px', '上px', '宽px', '高px', '区域ID高8位')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.DictReader(stream)
        missing = set(fields) - set(rows.fieldnames or ())
        if missing:
            raise ValueError(f'格位表缺少字段 {sorted(missing)}')
        selected = [row for row in rows if (row['图集页'] or '').strip() == page]
    if not selected:
        raise ValueError(f'格位表中没有第 {page} 页')
    return selected


def audit(color_path, ids_path, table, page, size, padding):
    color = read_rgba(color_path, 8)
    data = read_rgba(ids_path, 16)
    if color.shape != data.shape or color.shape[:2] != (size, size):
        raise ValueError(f'两页都应为 {size} × {size}，实际为 {color.shape[:2]} 和 {data.shape[:2]}')
    slots = read_slots(table, page)
    alpha = color[:, :, 3]
    id_alpha = data[:, :, 3]
    seen = (alpha > 0) | (id_alpha > 0)
    rgb = data[:, :, :3].astype(np.uint32) >> 8
    keys = (rgb[:, :, 0] << 16) | (rgb[:, :, 1] << 8) | rgb[:, :, 2]
    areas = np.zeros(seen.shape, dtype=bool)
    allowed = np.zeros(seen.shape, dtype=bool)
    palette = set()
    errors = []
    alpha_bad = int(np.count_nonzero(alpha.astype(np.uint16) * 257 != id_alpha))
    if alpha_bad:
        errors.append(f'{alpha_bad} 个像素的 Alpha 不一致')
    for row in slots:
        name = row['部件']
        x, y, w, h = (int(row[k]) for k in ('左px', '上px', '宽px', '高px'))
        code = row['区域ID高8位'].strip()
        if not name or not re.fullmatch(r'#[0-9a-fA-F]{6}', code):
            raise ValueError(f'格位名称或 ID 无效 {name!r} {code!r}')
        if min(x, y) < 0 or min(w, h) <= 0 or x+w > size or y+h > size:
            raise ValueError(f'{name} 的格位越界')
        key = int(code[1:], 16)
        if key in palette:
            errors.append(f'{name} 重复登记 ID {code}，同一物理格位的引用应合并为一行')
        palette.add(key)
        core = np.s_[y:y+h, x:x+w]
        if areas[core].any():
            errors.append(f'{name} 与另一个格位矩形重叠')
        areas[core] = True
        belongs = keys[core] == key
        wrong = int(np.count_nonzero(seen[core] & ~belongs))
        if wrong or not np.any(seen[core] & belongs):
            errors.append(f'{name} 格内错误 ID 像素数为 {wrong}，本格必须含自己的有效像素')
        border = np.s_[max(0, y-padding):min(size, y+h+padding),
                       max(0, x-padding):min(size, x+w+padding)]
        allowed[border] |= keys[border] == key
    outside = int(np.count_nonzero(seen & ~allowed))
    if outside:
        errors.append(f'{outside} 个可见像素无法归入自己的格位或允许的边距')
    count = int(np.count_nonzero(alpha))
    inner = int(np.count_nonzero((alpha > 0) & areas))
    return {'页': page, '边长px': size, '格位数': len(slots), '边距px': padding,
            '矩形占整页比例': round(float(areas.mean()), 6),
            '格内彩页有效像素': inner, '含边距彩页有效像素': count,
            '格内有效像素占整页比例': round(inner / alpha.size, 6),
            '含边距有效像素占整页比例': round(count / alpha.size, 6),
            'Alpha差异像素': alpha_bad, '无法归属的可见像素': outside,
            '通过': not errors, '错误': errors}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--color', type=Path, required=True)
    p.add_argument('--id', type=Path, required=True)
    p.add_argument('--slots', type=Path, required=True)
    p.add_argument('--page', required=True)
    p.add_argument('--size', type=int, default=1024)
    p.add_argument('--padding', type=int, default=0, help='装箱时实际预留的边距，单位为像素')
    a = p.parse_args()
    if a.size <= 0 or a.padding < 0:
        p.error('图集边长须为正数，边距不能为负')
    try:
        result = audit(a.color, a.id, a.slots, a.page, a.size, a.padding)
    except (OSError, UnicodeError, ValueError, TypeError, AttributeError, csv.Error, cv2.error) as exc:
        p.exit(2, f'无法核对图集。{exc}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['通过'] else 1


if __name__ == '__main__':
    sys.exit(main())
