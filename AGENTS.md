# 角色制作入口

在本仓库收到一张或两张角色效果图并要求沿用现有标准制作时，使用项目技能 [`$maid-character-pipeline`](.agents/skills/maid-character-pipeline/SKILL.md)。它直接引用[三视角角色设计与制作手册](live2d/制作文档/三视角角色设计与制作手册.md)与[制作流程图](live2d/制作文档/角色制作流程图.svg)。由制作人复制[任务单](live2d/制作文档/角色制作模板/单图角色制作任务单.md)，区分原图可见、推定和补画。拆图调用本机 `sofunny-image` 的 `gemini-nano-banana-3`。

角色局部迭代按用户指定的范围执行，只复查该改动及受影响的引用。场景、车辆、敌人、玩法和操作体验各有自己的制作文档。

新角色从空场景创建独立的 `live2d/Characters/<角色ID>/<角色ID>_Base.blend`。旧角色工程只读作规格参照，车载工程副本用于验收。换皮才从指定角色母版派生。

# 场景与车辆制作入口

在本仓库收到场景概念图并要求制作环境时，调用 [`$maid-scene-pipeline`](.agents/skills/maid-scene-pipeline/SKILL.md)，按[场景制作手册](live2d/制作文档/场景制作.md)建立独立场景母版。车辆按已有资产引用或占位。

用户要求制作、改装车辆或重做车身材质时，调用 [`$maid-vehicle-pipeline`](.agents/skills/maid-vehicle-pipeline/SKILL.md)，按[车辆制作手册](live2d/制作文档/车辆制作.md)交付独立车辆母版。明确委托两项时分别建档，在验收副本检查装配。

# 僵尸制作入口

收到感染者概念图并要求制作单体、动作或群体表现时，调用 [`$maid-zombie-pipeline`](.agents/skills/maid-zombie-pipeline/SKILL.md)，按[僵尸制作手册](live2d/制作文档/僵尸制作.md)建立独立敌人资产，链接到三车道验收副本。
