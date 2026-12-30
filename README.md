<div align="center">

# 🎬 漫剧老李 · AI短剧蒸馏 Skill

**扒剧本 × 扒视频 —— 双轨拉片，把一部爆款剧拆成「能复用的方法论」**

`V5.1.2` 正式版

![Version](https://img.shields.io/badge/%E7%89%88%E6%9C%AC-V5.1.2-6a5acd?style=for-the-badge)
![Track](https://img.shields.io/badge/%E5%8F%8C%E8%BD%A8-%E6%89%92%E5%89%A7%E6%9C%AC%20%7C%20%E8%A7%86%E8%A7%89%E8%92%B8%E9%A6%8F-8e44ad?style=for-the-badge)
![QC](https://img.shields.io/badge/%E6%9C%BA%E6%A3%80-TD1~TD10-ff6b6b?style=for-the-badge)
![Report](https://img.shields.io/badge/%E6%8A%A5%E5%91%8A-%E7%A6%BB%E7%BA%BF%205%20%E9%A2%91%E9%81%93%20HTML-00b4d8?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-ffca3a?style=for-the-badge)

</div>

> **一句话**：给一部短剧 / 风格化视频，它拆成两条独立轨道 —— **轨道一**还你逐句 1:1 绑定的还原剧本与骨架卡；**轨道二**蒸馏出风格 DNA、角色设计卡与一镜一镜的分镜提示词。

---

## 🧭 这是什么

把爆款短剧或任意风格化视频拆成**两大独立轨道**，可全量双跑，也可按需单跑一轨：

| 轨道 | 交付 | 模板 |
|:---|:---|:---|
| **① 扒剧本** | 唯一人物锁定表 · 逐句 1:1 画面绑定逐字稿 · 开机级深度还原剧本 · 叙事骨架分析卡 | `teardown-script-template.md` / `script-restoration-template.md` / `skeleton-card-template.md` |
| **② 扒视频内容（视觉蒸馏）** | 视频视觉与画风蒸馏卡（Style DNA）· 主要角色深度人物设计卡（专属色板 + 成品定妆提示词）· 一镜一镜分镜与视频提示词反推表 | `visual-distillation-template.md` / `character-design-template.md` / `shot-prompt-template.md` |

> **定位**：专攻「视觉画风蒸馏 + 角色设计卡 + 分镜提示词反推」双轨，支持全量双跑或按需单跑一轨。

## 🚪 进场双门禁锁（开工第一铁律）

1. **未收到素材**：不许盲跑，先一次问清两件事 ——
   - 进场通道：**A. 发视频链接** / **B. 直接发视频文件**
   - 拆解模式：**1. 全量双轨** / **2. 仅扒剧本** / **3. 仅扒视频内容**
2. **已收到素材**：默认**模式 1 全量双轨**；第一行必须声明 `【门禁已锁定（V5.1.2 双轨版）：通道 A/B ｜ 模式 1/2/3】`

## 🔒 关键防错铁律

**扒剧本 · 防乱人三把锁**

- **同人归并锁**：同一张脸 / 同一套主体服装出现瞳色、特效或战损变化，100% 归为同一人，禁拆假名字
- **称谓反向锁名锁**：扫全片台词称谓，锁定唯一标准角色名，禁用「灰衣女子 / 金眼女子」类临时代称
- **逐句 1:1 嘴型硬绑定**：逐句中点抽帧 —— 张嘴=对白，闭嘴=OS

**扒视频 · 视觉蒸馏四铁律**

- **先客观抽帧测色再下结论**：均匀抽代表帧，自动裁黑边统计真实主色 Hex、高饱和点缀色与切镜 ASL
- **物理直给，绝对去废话**：只写色温 / 光比 / 焦段 / 材质 / 粒子 / 可执行运镜
- **先锁基准再写变奏**：区分全片 70%+ 镜头共用的画风基准与高潮 / 闪回的特殊变奏
- **画风包与剧情彻底解耦**：一键复用画风包内严禁残留原作人名与专有道具名

## 🛠 脚本工具链

| 脚本 | 用途 | 命令 |
|:---|:---|:---|
| `batch_prep.py` | 蒸馏抽帧 + 去黑边 Hex 色板 + 切镜 ASL + 接触表 | `python scripts/batch_prep.py --distill-frames ep01.mp4 --count 12 --out-dir ./distill` |
| `batch_prep.py` | 16kHz 音轨 + 逐句中点 1:1 抽帧绑定 + 4FPS 字幕带 | `python scripts/batch_prep.py --bind-frames ep01.mp4 ep01.srt` |
| `srt_to_script.py` | SRT / VTT / BCC / 剪映 JSON → L1 逐字稿（防吞句 + 断层预警 + 同音纠偏 + OS 初标） | `python scripts/srt_to_script.py ep01.srt --merge 0 --gap-warn 3.5` |
| `validate_teardown.py` | **出稿前 L3 机检 TD1~TD10**（色板 / 去虚词 / 解耦 / 时间码 / 防分裂 / 防压缩 / 角色设计） | `python scripts/validate_teardown.py data.json --mode dual` |
| `export_html.py` | 生成 V5.1.2 分类离线单页 HTML（5 频道 + 角色画廊 + 剧本一键复制 + CSV） | `python scripts/export_html.py data.json --contact-sheet ./distill/contact_sheet.jpg --out report.html` |

> `--mode` 只接受 `dual` / `visual` / `script`；`--contact-sheet` 与 `--distill-frames` 统一用 `./distill` 目录。

## 🧪 四步交付流程

1. **整理 `data.json`**：严格按 `references/data-schema.md` 字段结构（可照抄 `references/sample_data.json` 起步），六大模板内容填成 JSON；`shots`、`transcript` 在 dual/script 模式必填
2. **L3 机检**：`validate_teardown.py` 跑到 `status=PASS`（0 FAIL 才放行）
3. **封装离线 HTML**：`export_html.py` 生成五大频道 —— 全部总览 / 视觉画风 / 角色设计 / 分镜反推 / 剧本骨架
4. **出稿红线**：报告顶部注明「拆解学习用途 · 骨架与视觉画风语法可迁移 · 原作台词与专有设定不可照搬」

## 🎙️ 防漏字与画外音（OS/VO）四维推导

- 默认 `--merge 0` 不吞句；相邻台词间隔 ≥3.5s 自动预警并在 `△` 动作行与分镜表补齐无对白镜头
- 画外音判定：**闭嘴特写** = 角色名（OS）· **对话流零回应** = 角色名（OS）· **独处张嘴自语** = 角色名 · **镜头拍听众/远景** = 角色名（画外）

## 📦 结构

```
short-drama-teardown/
├── SKILL.md                    主控：双门禁 · 双轨拆解 · 防错铁律 · 工具链
├── references/                 7 份模板与契约
│   ├── data-schema.md          data.json 权威字段契约
│   ├── sample_data.json        起步样例
│   ├── visual-distillation-template.md   视觉画风蒸馏卡模板
│   ├── character-design-template.md      角色设计卡模板
│   ├── script-restoration-template.md    深度还原剧本模板
│   ├── teardown-script-template.md       扒剧本模板
│   ├── skeleton-card-template.md         叙事骨架卡模板
│   └── shot-prompt-template.md           分镜提示词反推模板
└── scripts/
    ├── batch_prep.py           抽帧 / 色板 / ASL / 绑定
    ├── srt_to_script.py        字幕 → 逐字稿
    ├── validate_teardown.py    TD1~TD10 机检
    └── export_html.py          离线 HTML / CSV 导出
```

## ⚖️ 版权与用途红线

产物仅限**拆解学习与视听语言研究**；逐字稿与还原剧本含原作台词，**禁止直接照搬商用**。

## 📄 License

[MIT](./LICENSE)

---

<div align="center">

# 🇬🇧 English Overview

## Manju Laoli · AI Short-Drama Distillation Skill

**Two tracks from one video — restore the script, distill the visuals.**

`V5.1.2` Official Release

</div>

**What it is**: a dual-track teardown skill for hit short dramas or any stylised video, runnable as a full dual pass or a single track.

- **Track 1 · Script restoration**: locked character roster · line-by-line 1:1 transcript · production-grade restored screenplay · narrative skeleton card
- **Track 2 · Visual distillation**: Style DNA card (60/30/10 palette in exact Hex, lighting physics, lens & editing rhythm) · main-character design bible with per-character palette and ready-to-paste portrait prompts · cut-by-cut storyboard & prompt reverse-engineering table

**Entry gates**: without footage the skill must ask two things first — delivery channel (link vs file) and mode (dual / script-only / visual-only). With footage it defaults to dual and states the lock on the first line.

**Anti-blunder locks**: merge the same face into one identity; lock one canonical name per character from dialogue forms of address; bind each subtitle line to its mid-point frame (mouth open = dialogue, closed = OS). Distillation must be measured (frames, black-bar-cropped palette, ASL) before any conclusion, written only in physical terms, and the reusable style pack must be free of original character and prop names.

**Toolchain**: `batch_prep.py` (frame extraction, palette, ASL, contact sheet, line binding) · `srt_to_script.py` (SRT/VTT/BCC/Jianying JSON → L1 transcript) · `validate_teardown.py` (TD1–TD10 lint) · `export_html.py` (offline 5-channel HTML report + CSV).

**Scope**: study, audiovisual-language research and member-internal sharing only; original dialogue and proprietary settings must not be reused commercially. **License**: MIT.
