"""在 Blender 后台重新导出并回挂单段 FBX，保存源文件与回挂件的逐帧几何误差。

适用使用 V091 导出和回挂接口的交付包。原始 Blender 文件只读。
命令与适用范围见同目录的单图角色制作任务单。
"""
import argparse
import csv
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile

import bpy
import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_func(path, function):
    spec = importlib.util.spec_from_file_location(f'package_{function}', str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, function)


def reopen(path, root):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    refs = [(lib.filepath, None) for lib in bpy.data.libraries]
    refs += [(im.filepath, im.library) for im in bpy.data.images
             if im.source == 'FILE' and not im.packed_file]
    for src, lib in refs:
        absolute = Path(bpy.path.abspath(src, library=lib)).resolve()
        require(src.startswith('//') and absolute.is_relative_to(root) and absolute.is_file(),
                f'工程迁移后有无效依赖 {src!r}')
    return bpy.context.scene


def vertices(scene, names, frame):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    coords = []
    for name in names:
        ob = scene.objects[name].evaluated_get(graph)
        verts = ob.data.vertices
        local = np.empty(len(verts) * 3, np.float32)
        verts.foreach_get('co', local)
        world = np.array(ob.matrix_world, dtype=np.float64)
        coords.append(local.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
    return np.concatenate(coords)


def run(args):
    pack, report = args.base.resolve().parent, args.csv.resolve()
    require(report.suffix.lower() == '.csv' and args.base.is_file(), '请指定基础 .blend 和结果 .csv')
    require(np.isfinite(args.tolerance) and args.tolerance >= 0, '容差须为非负有限值，单位为 BU')
    with tempfile.TemporaryDirectory(prefix='character-roundtrip-') as tmp:
        root = Path(tmp).resolve()
        base = root / args.base.name
        shutil.copy2(args.base, base)
        for name in ('Animations', 'Textures', 'Tools'):
            shutil.copytree(pack / name, root / name)
        dest = root / 'Export'
        dest.mkdir()
        export = load_func(root / 'Tools/export_action.py', 'export_action')
        attach = load_func(root / 'Tools/attach_action.py', 'attach_action')
        clips = sorted((root / 'Animations').glob('*.blend'))
        require(clips and (args.count is None or args.count == len(clips)),
                f'请核对动作清单，实际发现 {len(clips)} 份源文件')
        reopen(base, root)
        require(len(bpy.data.actions) == 0, '基础模型应无 Action')
        all_rows = []
        for path in clips:
            scene = reopen(path, root)
            rig = scene['CharacterRig']
            require([a.name for a in bpy.data.actions if a.library is None] == [path.stem]
                    and rig.animation_data and rig.animation_data.action.name == path.stem,
                    f'{path.stem} 的本地 Action 或绑定不匹配')
            meshes = sorted((o for o in scene.objects if o.type == 'MESH'), key=lambda o: o.name)
            for ob in [rig, *meshes]:
                lib = ob.data.library
                require(lib and Path(bpy.path.abspath(lib.filepath)).resolve() == base,
                        f'{ob.name} 的数据没有引用同一基础母版')
            names = [o.name for o in meshes]
            require(bool(names), '动作源中没有可比对的网格')
            frames = range(scene.frame_start, scene.frame_end + 1)
            fps = scene.render.fps / scene.render.fps_base
            source = [vertices(scene, names, f) for f in frames]
            fbx = dest / path.with_suffix('.fbx').name
            export(fbx)
            scene = reopen(base, root)
            require(len(bpy.data.actions) == 0, '回挂前基础模型应无 Action')
            attach(fbx)
            require((scene.frame_start, scene.frame_end) == (frames.start, frames.stop-1)
                    and abs(scene.render.fps / scene.render.fps_base - fps) < 1e-7
                    and scene['CharacterRig'].animation_data.action.name == path.stem,
                    f'{path.stem} 回挂后动作名、帧率或帧段不匹配')
            for f, before in zip(frames, source):
                after = vertices(scene, names, f)
                require(before.shape == after.shape, f'{path.stem} 第 {f} 帧的顶点数不同')
                err = float(np.max(np.linalg.norm(before-after, axis=1)))
                require(np.isfinite(err), f'{path.stem} 第 {f} 帧出现非有限顶点')
                all_rows.append((path.stem, f, fps, len(names), len(before), err,
                                 args.tolerance, '通过' if err <= args.tolerance else '超差'))
            del source
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open('w', encoding='utf-8-sig', newline='') as output:
            writer = csv.writer(output, lineterminator='\n')
            writer.writerow(('动作', '本地帧', 'fps', '网格数', '顶点数', '最大顶点距离_BU', '容差_BU', '几何结果'))
            writer.writerows(all_rows)
        largest = max(row[5] for row in all_rows)
        print(f'{len(clips)} 段，{len(all_rows)} 帧，最大顶点距离 {largest:.9g} BU。逐帧表已保存至 {report}')
        require(largest <= args.tolerance, '部分动作超差，见逐帧表')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base', required=True, type=Path)
    p.add_argument('--csv', required=True, type=Path)
    p.add_argument('--count', type=int, help='与本次动作清单的数量比对')
    p.add_argument('--tolerance', type=float, required=True, help='同源导出回挂的顶点最大允许误差，单位为 BU')
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    run(p.parse_args(argv))
