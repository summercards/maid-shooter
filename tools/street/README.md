# 海滨公路与 Lark 皮卡

运行游戏只需 `public/street/coast.glb`。以下过程用于母版更新后重新打包，原工程按只读方式打开。已验证 Blender 5.2.2、FFmpeg 7.1（含 libwebp）、Node.js 24 与 pnpm 11。

在仓库根目录运行，临时目录每次新建，以免复用上次的贴图。

```sh
pnpm --dir tools/street --ignore-workspace install --frozen-lockfile
work=$(mktemp -d)
blender -b --factory-startup -t 2 --disable-autoexec \
  live2d/V109_CoastalRun/CoastalRun_V109.blend \
  --python-exit-code 1 -P tools/street/extract.py -- "$work"
node tools/street/pack.mjs "$work"
```

在这台 Mac 上可以将 `blender` 替换为 `~/Applications/Blender.app/Contents/MacOS/Blender`。打包脚本写完后回读模型并核对网格批次数。成功后可删除该临时目录。

- 保留车体及车轮几何、四个独立轮轴、车身底色与法线、海岸全景、街景立面、棕榈、废车、接地阴影等。车身以原悬挂节点为原点，Y 向上，−Z 为行驶方向，单位为米。
- 保留原工程道路中央双黄线与 ±3.5 米的白色虚线。三条可玩车道的判定中心为 −2.5、0、2.5 米。
- 取原工程 3 至 249 米的街道，分成四组，每组 61.5 米，共有 18 辆废车、3 辆停靠车及 39 组残骸。大跨度路面、护栏与远景保持固定，沥青纹理和道具按里程滚动。车窗反射参考原版双渐变，根据视角与玻璃高度实时计算。仅在近距离公路接收主光投影。材质、灯光及滚动代码在 `src/street.ts`。
- GLB 合并同材质网格并压缩贴图和几何，保留独立轮轴。依赖 Three.js 的 MeshoptDecoder、WebP 纹理解码及 WebGL2。场景中角色、敌人和 HUD 分别由运行时代码提供。
