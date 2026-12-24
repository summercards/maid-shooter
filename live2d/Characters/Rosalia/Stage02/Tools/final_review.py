"""Decode the finished 80-second review and record source, contact and transition measurements."""
import csv
import json
import subprocess
from pathlib import Path

P=Path(__file__).resolve().parents[2]
D=P/'Stage02/Review'
movie=D/'Rosalia_第二阶段_动作与衔接.mp4'
import cv2
import re
probe=cv2.VideoCapture(str(movie));assert probe.isOpened()
w,h=(int(probe.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT))
fps=probe.get(cv2.CAP_PROP_FPS);probe.release()
log=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','2','-i',str(movie),'-map','0:v:0','-progress','pipe:1','-f','null','-'],text=True)
frames=int(re.findall(r'^frame=(\d+)$',log,re.M)[-1])
assert (w,h,fps,frames)==(1440,810,24,1920)
chaptertext=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(movie),'-f','ffmetadata','-'],text=True)
chapters=[dict(z.split('=',1) for z in q.strip().splitlines() if '=' in z) for q in chaptertext.split('[CHAPTER]')[1:]]
assert len(chapters)==4
stream=dict(width=w,height=h,r_frame_rate=f'{int(fps)}/1',nb_read_frames=frames,duration=frames/fps)
meta=dict(streams=[stream],chapters=chapters)
source=json.loads((D/'动作源实测.json').read_text())
rows=list(csv.DictReader((D/'十段动作逐帧.csv').open(encoding='utf-8-sig')))
roof=json.loads((D/'左待机固定承托.json').read_text())
samples=list(csv.DictReader((D/'左待机屋面四分之一帧.csv').open(encoding='utf-8-sig')))
assert len(source)==10 and len(rows)==327 and len(samples)==145
for name,q in source.items():
    m=[i for i in rows if i['clip']==name]
    assert len(m)==q['frames'] and all(int(i['inverted_triangles'])==0 for i in m)
    assert max(float(i['sole_path_error_px']) for i in m)<.0001
    assert all(float(i['mesh_displacement_max_px'])<.001 for i in (m[0],m[-1]))
for p in samples:
    assert (float(p['pressure_px'])<=.005 or float(p['thorax_down_px'])>0)
    assert abs(float(p['edge_stop_error_px']))<.30 and float(p['noncontact_region_motion_px'])<.001
assert all(abs(float(v[k]))<.001 for v in [samples[0],samples[-1]] for k in ['pressure_px','spread_px','thorax_down_px'])
meta['source_samples']=len(rows)
meta['contact_quarter_samples']=len(samples)
meta['source_seconds']=327/24
meta['maximum_sole_path_error_px']=max(q['max_sole_path_error_px'] for q in source.values())
meta['smallest_signed_triangle_area_ratio']=min(q['min_triangle_area'] for q in source.values())
meta['movie_bytes']=movie.stat().st_size
(D/'验收片解码复核.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
z=roof
vec=', '.join(f'{v:.6f}' for v in z['point_vehicle_local'])
timing=[]
for name in ('Idle_Left','Idle_Right','Fire_Left','Fire_Right','Settle_Left','Settle_Right'):
    m=[i for i in rows if i['clip']==name]
    def extrema(k):
        a=min(m,key=lambda r: float(r[k])); b=max(m,key=lambda r: float(r[k]))
        return f"F{a['frame']} {float(a[k]):+.2f} / F{b['frame']} {float(b[k]):+.2f}"
    timing.append(f"| {name} | {extrema('main_relative_px')} | {extrema('lower_relative_px')} |")
timing='\n'.join(timing)
report=f"""# 罗莎莉娅 · 第二阶段验收

[动作与衔接视频](Rosalia_第二阶段_动作与衔接.mp4) 为 1440 × 810、24 fps、80 秒。全片解码得到 1,920 帧。[视频解码记录](验收片解码复核.json)

| 时间 | 内容 |
| --- | --- |
| 00–05 秒 | 第一阶段三姿定稿和动作源 F1 同位叠化 |
| 05–20 秒 | 左待机、左攻击、左转正背，每段 5 秒 |
| 20–35 秒 | 正背待机、正背攻击、正背转右，每段 5 秒 |
| 35–55 秒 | 右待机、右攻击、左右到位回摆，每段 5 秒 |
| 55–75 秒 | 正背慢移往左／右、快移往左／右，接同侧表演 |
| 75–80 秒 | 原车原机位左待机，左列自由、右列固定屋面承托，同步原速和半速 |

## 动作源与接点

[十个独立工程](../Animations/) 在场景属性 `CharacterRig` 保存可编辑的骨架库覆盖。每份只有一个本地 Action，相对引用同一份[第二阶段母版](../Rosalia_Base.blend)。三段待机各 F1–37，三段攻击各 F1–12，两段转向各 F1–55，两段回摆各 F1–35。[十段动作源实测](动作源实测.json)

每段两端相对相应定姿的全体可见顶点位移小于 0.001 px。将八个原地动作首尾和两段转向的四个端点逐对比较，12 对 1086 × 611 的 RGBA 实渲均逐像素一致。[首尾实渲差值](十二组首尾实渲.csv)

慢移在原速抵达后接同侧待机与攻击，快移以两倍速抵达后接 35 帧同侧回摆，再接攻击。八段原地动作的鞋底位移均为零。两段换向中双鞋按首尾注册脚位推进，距预设轨迹的最大误差为 {meta['maximum_sole_path_error_px']:.6f} px。327 帧可见网格没有三角翻面，最小有向面积／静置面积为 {meta['smallest_signed_triangle_area_ratio']:.4f}。[逐帧测量](十段动作逐帧.csv)

初版在换向中点有旧角度头发、腿与新角度裙装叠置。修订后让承重腿、裙装、肩臂、头发与道具在同一源帧 F29 交接，独立腰链在 F30 跟入。转场两端的身体和双脚持续位移，中点能看出三张角度画稿间的分格换角。正放和倒放共享同组关键帧。[F29 修前修后](左转正背F29_遮挡修前修后.jpg) · [两转场中段连续帧](转场中段_正反放同帧.jpg)

## 局部动作

左视主体骨和下缘骨为 `Bust`、`Bust.Lower`；右视加 `R.` 前缀。下面给出相对同帧胸廓的最小和最大垂直位移，单位为正交原图像素，正值向下。攻击时分别在 F7、F8 到达正峰值。回摆依次在 F12、F14 到达正峰值。正背轮廓由衣装与后发遮挡。

| 动作 | 主体最小 / 最大 | 下缘最小 / 最大 |
| --- | --- | --- |
{timing}

三段攻击的枪口事件在 F3–4 开启。弹壳轨迹在 F4–9 播放，F10 清场。正背图中武器与手臂受躯干遮挡，最终可见范围遵循该视角的图层顺序。[三视角事件抽帧](三视角攻击事件.jpg)

## 固定屋面

使用 V107 车辆和 F1 相机。由衣身下缘的已登记色域取 49 个采样点，对 F1 原车承托面作单次相交。后续 145 个四分之一帧采样使用同一车辆局部点 `({vec})` BU 和屋面切线。静止间隙 {z['neutral_clearance_px']:.3f} px，首次接触 F{z['first_contact']:g}，压缩峰值 F{z['maximum_contact']:g}，恢复无压 F{z['released']:g}。

最大压缩 {z['peak_compression_px']:.3f} px，最大切向外展参数 {z['max_spread_px']:.3f} px。受压后下缘沿固定切线的最大停点残差 {z['maximum_edge_error_px']:.4f} px，容限 0.30 px。受压范围外的附加位移为 {z['outside_envelope_max_px']:.4f} px。车辆局部承托点固定，F1 和 F37 的承托修正均为零。[原车同帧与曲线](左待机原车承托_接触曲线.jpg) · [四分之一帧记录](左待机屋面四分之一帧.csv) · [承托面与坐标](左待机固定承托.json)

第三阶段主片在片尾机位 F1141 另行标定实际车顶面 31，车辆局部点为 (−0.218807, 0.466863, 1.794596) BU。该机位的最大压缩为 3.921 px。原车透视、游戏时序与镜头运动在 [第三阶段独立镜头](../../CoastalRun_V107/) 中继续复核。第二阶段数值使用 1672 × 941 角色正交基准，验收片的车顶画面为原镜头局部裁切。
"""
report=report.replace('；','，')
(D/'验收记录.md').write_text(report)
print(stream,flush=True)
