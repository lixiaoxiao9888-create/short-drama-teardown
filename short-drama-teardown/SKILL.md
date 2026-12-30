---
name: short-drama-teardown
description: 【短剧拉片 · 剧本还原与视频视觉蒸馏双轨 Skill（正式版 V5.1.2）】把爆款短剧或任意风格化视频拆解为两大独立轨道：① 扒剧本部分（唯一人物锁定表、逐句1:1绑定逐字稿、开机级深度还原剧本、叙事骨架分析卡）；② 扒视频内容/视觉蒸馏部分（视频视觉与画风蒸馏卡 Style DNA、主要角色深度人物设计卡含专属色板与成品定妆生图提示词、一镜一镜分镜与视频提示词反推表），内置 TD1~TD10 出稿质检与分类清晰的高颜值离线单页 HTML 报告。支持全量双轨或按需单跑一轨。本技能专攻「视觉画风蒸馏 + 角色设计卡 + 分镜提示词反推」双轨。触发词：短剧蒸馏、扒剧拉片、双核拉片、蒸馏视频画风、反推画风和画面、扒视频内容、拆解人物设计、剧本加分镜还原、一镜一镜反推提示词。
version: 5.1.2
file_names:
    - SKILL.md
    - scripts/batch_prep.py
    - scripts/srt_to_script.py
    - scripts/validate_teardown.py
    - scripts/export_html.py
    - references/data-schema.md
    - references/sample_data.json
    - references/visual-distillation-template.md
    - references/character-design-template.md
    - references/script-restoration-template.md
    - references/teardown-script-template.md
    - references/skeleton-card-template.md
    - references/shot-prompt-template.md
agent_created: true
---
# 短剧拉片 · 剧本还原与视频视觉蒸馏双轨 Skill（正式版 V5.1.2）

> 进场门禁与拆解模式锁 -> 【轨道一 · 扒剧本】逐句绑画面 / 开机级深度还原剧本 / 叙事骨架 -> 【轨道二 · 扒视频内容】视觉画风蒸馏卡（Style DNA）/ 主要角色深度人物设计卡 / 一镜一镜分镜提示词 -> TD1~TD10 出稿质检 -> 离线高颜值分类 HTML 报告 & CSV

## 〇、进场双门禁锁（开工第一铁律）

1. **未收到素材时（主动询问上锁）**：
   - 若用户尚未提供视频或链接，**禁止直接盲跑**，必须先一次性确认两件事：
     > 「开工前确认两项设置：
     > 1. **进场通道**：**【A. 发视频链接】** 还是 **【B. 直接发视频文件】**？
     > 2. **拆解模式**（默认全量双轨）：**【1. 全量双轨（扒剧本 + 扒视频画风/角色设计/分镜）】** / **【2. 仅扒剧本部分】** / **【3. 仅扒视频内容（画风蒸馏 + 角色设计 + 分镜反推）】**？
     > 确认后我将输出完整拆解，并封装成 **100% 离线高颜值分类 HTML 报告**。」
2. **已收到素材时（自动识别并声明上锁）**：
   - 若用户未指定模式，默认按**模式 1（全量双轨）**执行；若用户明确说「只要画风/蒸馏视频感觉」或「只要剧本」，则按对应单轨执行。
   - 开工第一行必须显式声明：`【门禁已锁定（V5.1.2 双轨版）：通道 A/B ｜ 模式 1（全量双轨）/ 2（仅扒剧本）/ 3（仅扒视频蒸馏）】`。

---

## 一、双轨拆解架构（扒剧本 × 扒视频内容）

### 轨道一：扒剧本部分（Narrative & Script Track）
- **交付模块**（模板见 `references/teardown-script-template.md`、`references/script-restoration-template.md`、`references/skeleton-card-template.md`）：
  1. **《全集唯一出场人物视觉与称谓锁定表》+《逐句 1:1 画面绑定逐字稿》**：先锁人、再分词、防乱名。
  2. **《深度还原剧本》**（开机级颗粒度·严禁梗概化压缩）：必含每场 `出场人物` 栏、逐句完整对白与 OS/VO（还原率 ≥80% 逐字稿，禁合并偷懒）、每 1~2 句配精细 `△` 动作/微表情/音效调度与时间码，支持一键复制含稿头+人物表+统计的完整标准剧本。
  3. **《叙事骨架分析卡》**：结构公式、节拍表、钩子与 OS 爽点盘点、可迁移 vs 不可迁移。

### 轨道二：扒视频内容 / 视觉与人物资产蒸馏（Visual & Character Distillation Track）
- **交付模块**（模板见 `references/visual-distillation-template.md`、`references/character-design-template.md`、`references/shot-prompt-template.md`）：
  1. **《视频视觉与画风蒸馏卡（Style & Visual DNA Bible）》**：
     - 影像基底与材质、60/30/10 主导色板（去黑边精确 Hex + 独立高饱和点缀色）与光影物理、镜头语言与剪辑呼吸（切镜与 ASL）、氛围粒子与视觉包装、表演与声音 DNA。
     - **一键复用画风蒸馏包（剥离原作剧情）**：视频全局画风前缀、角色/场景生图母版、负面防漂移词、跨题材迁移建议。
  2. **《主要角色深度人物设计卡（Main Character Design Bible）》**（V5.1.2 新增）：
     - 为核心主要角色拆解：人设反差定位、角色专属 2~3 色 Hex 色板、面容五官与发型头饰动态件、服装轮廓与面料肌理、随身标志道具、多形态变体归并、声线与表演记忆点，并附带**可直接复制投喂生图模型的成品角色定妆提示词**。
  3. **《一镜一镜分镜与视频提示词反推表（Cut-by-Cut）》**：
     - 凡景别、机位或主体切换必拆新行（`S01`, `S02`…），承接上方蒸馏画风锚点，支持可选 15s/30s 连续段落打包。

### 终极质检与封装：整理 data.json -> TD1~TD10 绿灯过闸 -> 离线分类 HTML 报告 & CSV
0. **先按权威契约整理 `data.json`**：**必须**严格遵循 `references/data-schema.md` 的字段结构（可照抄 `references/sample_data.json` 起步），把六大模板内容填成 JSON。字段名不得自造；`shots`、`transcript` 在 dual/script 模式均为必填；`transcript` 只放真实台词、不得混入 `〔时间断层〕` 预警锚点。
1. **再过 L3 机检**：执行 `python scripts/validate_teardown.py <data.json> --mode dual|visual|script`（`--mode` 仅接受这三个值，拼错直接报错退出），确认 `status=PASS`（0 FAIL）。缺 `shots`、缺 `transcript`、TD10 角色设计卡缺失或角色卡名与人物表不一致、TD4 画风包残留人名/专有道具名、TD6 时间码格式异常/空洞、TD9 逐字覆盖不足均为 FAIL，不得放行。
2. **最后封装离线 HTML**：执行 `python scripts/export_html.py <data.json> --contact-sheet ./distill/contact_sheet.jpg --out <片名_V5.1.2双轨报告.html>`，生成支持「全部总览 / 视觉画风 / 角色设计 / 分镜反推 / 剧本骨架」五大清晰频道一键切换的离线报告。`--distill-frames` 与 `--contact-sheet` 统一使用 `./distill` 目录。

---

## 二、通道 B 核心防错铁律（直接发视频必守）

### 1. 扒剧本防乱人三把铁锁
- **同人归并锁**：同一张脸/同一套主体服装出现瞳色、特效或战损变化时，100% 归并为同一人，严禁拆出假名字。
- **称谓反向锁名锁**：扫描全片台词称谓，全篇锁定唯一标准角色名，禁用「灰衣女子/金眼女子」等临时外貌代称。
- **逐句 1:1 画面嘴型硬绑定锁**：执行 `python scripts/batch_prep.py --bind-frames <视频.mp4> <字幕.srt>` 在每句中点抽帧，张嘴=对白、闭嘴=OS。

### 2. 扒视频视觉与角色蒸馏四条铁律
- **先客观抽帧测色，再下结论**：执行 `python scripts/batch_prep.py --distill-frames <视频.mp4> --count 12` 均匀抽取代表帧、自动裁黑边统计真实主色 Hex、高饱和点缀色与切镜 ASL。
- **物理直给，绝对去废话**：禁止写抽象虚词，全部写成色温、光比、焦段、材质、粒子、服装结构与可执行运镜。
- **先锁基准，再写变奏**：明确区分全片 70%+ 镜头共用的画风基准与高潮/闪回时的特殊视觉变奏。
- **画风包与剧情彻底解耦**：《一键复用画风蒸馏包》严禁残留原作人名与专有道具名（角色卡内的专属定妆词独立归入角色设计区）。

---

## 三、工具链与脚本清单

| 工具 / 脚本 | 用途 | 核心命令 |
|---|---|---|
| `scripts/batch_prep.py` | 视觉蒸馏抽帧 + 去黑边 Hex 主色/点缀色 + 切镜 ASL + 接触表 | `python scripts/batch_prep.py --distill-frames ep01.mp4 --count 12 --out-dir ./distill` |
| `scripts/batch_prep.py` | 16kHz 极轻音轨提取 + 逐句中点 1:1 抽帧绑定 + 4FPS 字幕带裁剪 | `python scripts/batch_prep.py --bind-frames ep01.mp4 ep01.srt` |
| `scripts/srt_to_script.py` | SRT / VTT / 剪映 JSON 转 L1 逐字稿（防吞句 + 断层预警 + 同音纠偏 + OS初标） | `python scripts/srt_to_script.py ep01.srt --merge 0 --gap-warn 3.5` |
| `scripts/validate_teardown.py` | **出稿前 L3 自动化质检（TD1~TD10：色板/去虚词/解耦/时间码/防分裂/防压缩/角色设计）** | `python scripts/validate_teardown.py data.json --mode dual` |
| `scripts/export_html.py` | 生成 **V5.1.2 分类高颜值离线单页 HTML 报告**（5 频道切换 + 角色设计画廊 + 完整剧本复制 + CSV） | `python scripts/export_html.py data.json --contact-sheet ./distill/contact_sheet.jpg --out report_v5.1.2.html` |

---

## 四、防漏字与画外音（OS/VO）四维推导

- 默认 `--merge 0` 不吞句；相邻台词间隔 `>= 3.5s` 自动预警并在 `△` 动作行与分镜表中补齐无对白镜头动作。
- 画外音判定：**闭嘴特写** = `角色名（OS）`；**对话流零回应** = `角色名（OS）`；**独处张嘴自语** = `角色名`；**镜头拍听众/远景** = `角色名（画外）`。

---

## 五、版权与用途红线

- 产物仅限**拆解学习、视听语言研究与学习交流**；逐字稿与还原剧本含原作台词，**禁止直接照搬商用**。
- 每次交付及离线 HTML 报告顶部均须注明：「拆解学习用途 · 骨架与视觉画风语法可迁移 · 原作台词与专有设定不可照搬」。
