# 《data.json 权威字段契约》（V5.1.2 · validate / export_html 唯一对齐基准）

> 本文件是轨道产出与两个脚本（`scripts/validate_teardown.py`、`scripts/export_html.py`）之间的**唯一数据契约**。
> 交付前必须先把六大模板的内容整理成一份符合本契约的 `data.json`，再依次跑机检与 HTML 导出。
> 任何脚本读取的字段、质检校验的字段，均以本文件为准；模板 Markdown 表格只是人类阅读视图，字段名不得自行发明。
> 完整可运行样例见 `references/sample_data.json`（可直接喂给两个脚本，dual 模式 0 FAIL / 0 WARN）。

## 一、顶层结构

```json
{
  "meta": {},
  "visual_dna": {},
  "character_designs": [],
  "characters": [],
  "shots": [],
  "segments": [],
  "script_scenes": [],
  "skeleton": {},
  "transcript": []
}
```

| 顶层键 | 对应模板 | 轨道 | 必填条件 |
|---|---|---|---|
| `meta` | 稿头 | 通用 | 建议填，HTML 标题/KPI |
| `visual_dna` | `visual-distillation-template.md` | 轨道二 | visual / dual 模式必填 |
| `character_designs` | `character-design-template.md` | 轨道二 | visual / dual 模式必填（V5.1.2 升为 FAIL） |
| `shots` | `shot-prompt-template.md` | 轨道二 | visual / dual 模式**必填**（缺失 TD1 FAIL，TD6 才有校验对象） |
| `segments` | `shot-prompt-template.md` §三 | 轨道二 | 可选（15s/30s 打包视图） |
| `characters` | `teardown-script-template.md` §A | 轨道一 | script / dual 模式必填 |
| `transcript` | `teardown-script-template.md` §二 | 轨道一 | script / dual 模式**必填**（缺失 TD8 FAIL，TD9 无法校验还原率） |
| `script_scenes` | `script-restoration-template.md` | 轨道一 | script / dual 模式必填 |
| `skeleton` | `skeleton-card-template.md` | 轨道一 | script / dual 模式建议填 |

## 二、`meta` 字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `title` | string | 剧名 |
| `episode` | string | 如 `EP01` |
| `mode` | string | 如 `全量双轨（扒剧本 + 视觉/角色蒸馏）` |
| `channel` | string | 如 `通道 B（直接发视频 · 强视觉锚定）` |
| `aspect_ratio` | string | 如 `9:16 竖屏` / `16:9 横屏`，来自 `visual_stats.json` 或人工判定 |
| `duration` | string | 如 `00:15` |
| `date` | string | 拆解日期 `YYYY-MM-DD` |
| `theme` | string | 一句话题材定位（对应《骨架分析卡》卡头，HTML 稿头 chip 渲染，可选） |
| `basis` | string | 逐字稿依据：稿名 + 确认日期（对应《骨架分析卡》卡头，可选） |

## 三、`visual_dna` 字段（对应《视频视觉与画风蒸馏卡》）

| 字段 | 类型 | 说明 / 校验 |
|---|---|---|
| `one_line_vibe` | string | 一句话质感定位（物理直给，禁虚词，TD3 扫） |
| `palette` | array | **至少 3 色**（60/30/10 基线，TD2 校验），每色 `{role, name, hex, ratio, usage}`，`hex` 必须 `#RRGGBB` |
| `medium` | array<{label,value}> | 影像基底与材质肌理（对应模板 §一） |
| `lighting` | array<{label,value}> | 光影物理与色彩变奏（对应模板 §二） |
| `camera_pacing` | array<{label,value}> | 镜头语言与剪辑呼吸（对应模板 §三，含 ASL/景别分布） |
| `atmosphere` | array<{label,value}> | 氛围粒子与视觉包装（对应模板 §四） |
| `acting_sound` | array<{label,value}> | 表演质感与声音 DNA（对应模板 §五） |
| `prompt_kit` | object | 一键复用画风蒸馏包（TD4/TD5 校验），见下 |
| `contact_sheet_data_uri` | string | **仅由 `export_html.py` 注入**，无需手填；传 `--contact-sheet` 时自动生成 |

`prompt_kit` 子字段（**严禁残留原作人名与专有道具名**，TD4 校验）：

| 字段 | 类型 | 说明 |
|---|---|---|
| `video_style_prefix` | string | 视频生成全局画风前缀（TD5 必填 FAIL） |
| `character_img_template` | string | 同款画风角色生图母版（TD5 缺则 WARN） |
| `scene_img_template` | string | 同款画风场景空镜母版（TD5 缺则 WARN） |
| `negative_prompt` | string | 负面防漂移提示词（TD5 必填 FAIL） |
| `transfer_guide` | string | 跨题材迁移建议 |

> **解耦红线**：`prompt_kit` 里不得出现 `characters[].name` 的核心名（去括号后），也不得出现 `character_designs[].props` / `characters[].props` 里的专有道具名。角色专属定妆词只能放在 `character_designs[].design_prompt`。

## 四、`character_designs` 字段（对应《主要角色深度人物设计卡》，V5.1.2 新增）

| 字段 | 类型 | 说明 / 校验 |
|---|---|---|
| `name` | string | 唯一标准角色名，与 `characters[].name` 一致 |
| `role_tag` | string | 如 `核心女主` / `核心男主` |
| `archetype` | string | 一句话人设与反差定位 |
| `palette` | array<{hex,name}> | 角色专属 2~3 色，TD10 校验 Hex 合法 |
| `face_hair` | string | 面容五官、妆容、发型头饰动态件 |
| `costume` | string | 服装轮廓与面料肌理 |
| `props` | string | 随身标志性道具（TD4 提取专有道具名用于解耦扫描） |
| `variants` | string | 形态/情绪状态变体（同人归并） |
| `voice_acting` | string | 声线质感与表演记忆点 |
| `design_prompt` | string | **成品定妆生图提示词，TD10 必填 FAIL** |

> `face_hair` / `costume` / `archetype` 等描述同样受 TD3 去虚词约束（禁「绝世容颜」「霸气侧漏」「仙气飘飘」等）。

## 五、`characters` 字段（对应《全集唯一出场人物视觉与称谓锁定表》）

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` | string | 唯一标准角色名（可带括号别名，如 `涂山瑶（涂山老祖宗）`；TD4/TD7 取括号前核心名） |
| `appearance` | string | 外貌与服装基线 |
| `props` | string | 随身标志性道具（可选；TD4 提取专有道具名用于画风包解耦扫描） |
| `variants` | string | 同人形态归并项（禁拆新角） |
| `evidence` | string | 台词内被称呼证据 / 声线依据 |
| `voice` | string | 声线特征 |

## 六、`shots` 与 `segments` 字段（对应《一镜一镜分镜与视频提示词反推表》）

`shots[]` 每项：

| 字段 | 类型 | 说明 / 校验 |
|---|---|---|
| `shot_id` | string | 如 `S01` |
| `scene` | string | 如 `第1场` |
| `timecode` | string | `MM:SS-MM:SS` 或 `MM:SS.mmm-MM:SS.mmm`，TD6 校验合法、不倒挂、**首尾连续** |
| `duration` | string | 如 `1s` |
| `scale` | string | `景别 · 机位 · 运镜`（筛选器按 `·` 前景别分组） |
| `action` | string | 画面主体与动作调度 |
| `lighting` | string | 光影 · 色调 · 氛围 |
| `audio` | string | 台词 / OS / 音效 |
| `prompt` | string | 反推视频提示词（TD3 扫虚词） |

> 时间码连续性：相邻镜头允许首尾相接（如 `00:00-00:03` 接 `00:03-00:06`），允许 ≤ 0.5s 的常见取整误差；超过 0.5s 的空洞视为漏镜，TD6 报 FAIL。

`segments[]`（可选，Seedance 15s/30s 打包）：`{title, prompt}`。

## 七、`script_scenes` 与 `transcript` 字段（对应《深度还原剧本》《逐句绑定逐字稿》）

`script_scenes[]` 每项：`{header, characters, blocks[]}`。
`blocks[]` 每项二选一：
- 动作行：`{"type": "action", "timecode": "00:04-00:05", "text": "△ 之后的动作调度正文"}`
- 对白行：`{"type": "dialogue", "timecode": "00:05-00:06", "speaker": "角色A", "direction": "张嘴说话", "text": "台词正文"}`
  - `speaker` 含 `OS` 或 `VO` 时，HTML 以画外音样式高亮。

`transcript[]` 每项：`{index, timecode, text, speaker, frame_note}`。script / dual 模式必填（缺失 TD8 FAIL）。
> `transcript` 只放**真实台词行**；`srt_to_script.py` 生成的 `〔时间断层 Xs〕` / `〔片头空白 Xs〕` 预警锚点是人工复核提示，**不得混入 `transcript` 数组**（否则 TD9 分母虚高导致误报）。
> 逐字覆盖校验只统计去标点后 ≥ 2 字的台词；「嗯 / 滚 / 走」这类单字台词仍计入 80% 句数下限，但不会拉低逐字内容覆盖率。

## 八、`skeleton` 字段（对应《叙事骨架分析卡》）

| 字段 | 类型 | 说明 |
|---|---|---|
| `formula` | string | 结构公式（TD8 校验） |
| `beats` | array<{unit,hook,escalation,twist,cliffhanger,intensity}> | 分集节拍表 |
| `hooks` | array<{type,method,evidence}> | 钩子与画外音爽点盘点 |
| `transferable` | array<string> | 可迁移（结构与节奏套路） |
| `non_transferable` | array<string> | 不可迁移（具体表达） |
| `cross_episode_matrix` | array<{episode,nature,second,type,rotation}> | 跨集卡点矩阵（模板 §二补，HTML 渲染） |
| `dialogue_function` | array<{timecode,attribute,text,function}> | 台词与画外音功能层（模板 §四，HTML 渲染） |
| `strengths` | array<{index,point,evidence,layer}> | 优点盘点（模板 §六，HTML 渲染） |

> 后三项为可选扩展字段，HTML 报告「剧本与叙事骨架」频道会按需渲染，避免模板内容静默丢失。
> 卡头统计（总时长 / 镜数 / 开口句数）由 `meta.duration`、`shots`、`transcript` 自动汇总，不另设字段；卡头「一句话题材定位 / 逐字稿依据」分别写入 `meta.theme` / `meta.basis`。

## 九、过程件边界（不进 data.json）

以下内容属于**拆解过程校验件**，保留在对应 Markdown 工作稿中即可，不写入 `data.json`，也不算契约丢失：
- 《本剧专有名词与同音正字表》（`teardown-script-template.md` §〇.B）：供 `srt_to_script.py --glossary` 纠偏使用；
- 《集间衔接与 T4 人工听打模板》（§三）：逐集人工听打时的衔接备忘，下集钩子结论可写入 `skeleton.beats[].cliffhanger`；
- `srt_to_script.py` 输出的 `⚠️` 时间断层预警行：仅作人工复核，不入 `transcript`。

## 十、标准执行顺序

```bash
# 1. 通道 B 可选：抽帧测色 + 切镜/ASL + 逐句中点绑定 + 字幕转写
python scripts/batch_prep.py --distill-frames ep01.mp4 --count 12 --out-dir ./distill
python scripts/batch_prep.py --bind-frames ep01.mp4 ep01.srt
python scripts/srt_to_script.py ep01.srt --merge 0 --gap-warn 3.5

# 2. 依据六大模板 + 本契约填写 data.json（字段照抄，勿自造键名）

# 3. L3 机检，必须 status=PASS（0 FAIL）
python scripts/validate_teardown.py data.json --mode dual

# 4. 封装离线 HTML 报告
python scripts/export_html.py data.json --contact-sheet ./distill/contact_sheet.jpg --out 片名_V5.1.2双轨报告.html
```
