# 女仆射击 2.3　油门到底

[第一关实玩](../../releases/女仆射击-2.3-油门到底-第1关.mp4)　·　[纯音乐试听](../../releases/女仆射击-2.3-油门到底-纯音乐.m4a)　·　[声音引擎](../../src/sound.ts)　·　[采样切片表](../../src/foley.ts)

## 编曲与录音来源

《油门到底》为本游戏编写，升 F 小调，168 BPM。主段共 40 小节，依次为 4 小节切分开场、8 小节主奏、8 小节副歌、4 小节半速过桥、8 小节变奏和 8 小节副歌再现。首领段另有 12 小节的双踩和双吉他。乐器来自下列两套 CC0 单音采样，原始出处写入 [licenses.txt](../../public/licenses.txt)。

- [FreePats FSBS clean bridge](https://freepats.zenvoid.org/ElectricGuitar/clean-electric-guitar.html) 的电吉他录音经过音高、揉弦、闷音、失真和箱体处理。左右节奏吉他用独立的拨弦时刻和音色，低八度经独立放大器处理作为贝斯。详见 [rock.py](rock.py)。
- [Virtuosity Drums](https://versilian-studios.com/virtuosity-drums/) 由 Austin McMahon 演奏。使用 [套鼓采样镜像](https://github.com/backmeupplz/drumkit-kits/tree/04c2ad754456ce48c75b01e8a508ed73a2ec082c/virtuosity-jazz) 中 33 个实录采样，包括力度变化的底鼓、军鼓、通鼓和镲。节拍、过门和力度由 [kit.py](kit.py) 编排。

| 48 kHz OGG 文件 | 时长 | 用途 |
|---|---:|---|
| clutch.ogg | 57.143 秒 | 双轨节奏吉他、低音和鼓组 |
| solo.ogg | 57.143 秒 | 同步主奏与和声，补给段收低 |
| burnout.ogg | 17.143 秒 | 首领战合奏 |
| foley.ogg | 13.033 秒 | 15 个合成拟音，包含枪械、攻击、车辆、僵尸 |

每次发射只播放一次枪口声。萝丝轮换三次采样，琥珀与罗莎莉娅使用不同武器。命中按材质区分，爆破、碎冰、标记分开触发。门充能音逐级升高，转正和穿门各有提示。五件连续补给依序上行。音乐源共用 Web Audio 时钟，暂停记录循环位置、淡出并停止，继续时恢复。静音与退出会释放循环音源。

## 重建与验收

已包含运行资源，正常构建从 pnpm build 开始。重建音乐需要 Python 3.10+、numpy、scipy、soundfile、curl 和 bsdtar。脚本首次运行会在 /tmp/beat23 缓存并校验采样，下载原始采样无需在玩家设备执行。2.2 版的配乐保存在 v22 子目录。

```sh
python3 tools/audio/kit.py
python3 tools/audio/rock.py
python3 tools/audio/foley.py
pnpm build
node tests/audio.mjs
pnpm playtest
STAGE=1 node --experimental-strip-types tests/action-video.mjs
node tests/action-mix.mjs
```

录制需要本机 Chrome 和带 libx264、AAC 的 FFmpeg。两个录制步骤共用环境变量 CAPTURE_DIR，默认 /tmp/beat23。脚本在临时副本中按 30 fps 操作第一关，战斗逻辑为 60 Hz。画面事件和预演逐项比对，再用正式 Sound 在双声道 OfflineAudioContext 中按同一时间线渲染。首关视频为 4897 帧，1280×720，AAC 48 kHz。

## 运行资源 SHA-256

```
e6fb8b9b7f54321d8bd5c693188a82e491a2d20fd59874828da14832a773757b  public/audio/burnout.ogg
7b7a2c5b60f968f197d756f6dac4ceeaa5d34b0a36b14c6409ef24b68fe4617a  public/audio/clutch.ogg
a235b589d2808257becd203d06afec333beb474327abc56954855e9f553efbcc  public/audio/foley.ogg
09526d48c9038f34107ae70e2e58260b508a1566fe1d72b4af16ff17ff533d94  public/audio/solo.ogg
```
