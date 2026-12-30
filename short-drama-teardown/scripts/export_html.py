# -*- coding: utf-8 -*-
"""
export_html.py — 短剧拉片 · 剧本还原与视频视觉蒸馏双轨版（正式版 V5.1.2 · 导演画册重构版）离线 HTML & CSV 导出器
特性：
  1. 全新导演画册级 UI（影院黑曜石暗色主题 + 画册宣纸浅色主题），4 枚顶部 KPI 概览卡 + 吸顶毛玻璃 5 频道分类导航：
     - ✨ 全部总览（四大清晰色系分区）
     - 🎨 视觉画风蒸馏（接触表 + 点击复制 Hex 色板 + 5维 DNA 卡 + 一键复用画风包）
     - 👤 人物角色设计（主要角色双列精装设定卡 + 专属色条 + 一键复制角色定妆词 + 唯一人物锁定表）
     - 🎬 分镜提示词（搜索/场次/景别筛选 + 单镜复制 + Seedance 15s/30s 段落打包 + CSV 导出）
     - 📜 剧本与叙事骨架（完整标准影视剧本复制 / 纯正文复制 + 骨架分析卡 + 逐句绑定逐字稿）
  2. 100% 离线单文件零外部依赖，兼容本地 file:// 双击打开的 Clipboard + execCommand 双通道复制。

用法：
  python export_html.py <teardown_data.json> [--contact-sheet distill/contact_sheet.jpg] [--out teardown_v5.1.2.html]
  python export_html.py --selftest
"""
import base64
import html
import io
import json
import os
import sys


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --bg: #080a0f;
    --bg-glow: radial-gradient(ellipse 80% 45% at 50% -10%, rgba(167, 139, 250, 0.14), transparent 70%),
               radial-gradient(ellipse 50% 35% at 90% 10%, rgba(56, 189, 248, 0.08), transparent 65%);
    --surface: #11151f;
    --surface-2: #171d2b;
    --surface-glass: rgba(17, 21, 31, 0.84);
    --border: rgba(255, 255, 255, 0.09);
    --border-strong: rgba(255, 255, 255, 0.16);
    --text: #eef2f8;
    --text-muted: #94a3b8;
    --c-visual: #a78bfa;
    --c-char: #f59e0b;
    --c-shot: #38bdf8;
    --c-script: #34d399;
    --c-danger: #fb7185;
    --shadow: 0 12px 32px rgba(0, 0, 0, 0.42);
    --radius: 14px;
    --radius-sm: 9px;
  }
  [data-theme="light"] {
    --bg: #f5f5f2;
    --bg-glow: radial-gradient(ellipse 80% 45% at 50% -10%, rgba(124, 58, 237, 0.07), transparent 70%);
    --surface: #ffffff;
    --surface-2: #f1f3f7;
    --surface-glass: rgba(255, 255, 255, 0.88);
    --border: rgba(15, 23, 42, 0.1);
    --border-strong: rgba(15, 23, 42, 0.18);
    --text: #0f172a;
    --text-muted: #64748b;
    --c-visual: #7c3aed;
    --c-char: #d97706;
    --c-shot: #0284c7;
    --c-script: #059669;
    --c-danger: #e11d48;
    --shadow: 0 6px 24px rgba(15, 23, 42, 0.06);
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    background-image: var(--bg-glow);
    background-attachment: fixed;
    color: var(--text);
    line-height: 1.65;
    -webkit-font-smoothing: antialiased;
  }
  .container { max-width: 1400px; margin: 0 auto; padding: 24px 24px 96px; }

  /* Hero Header */
  .hero {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 26px 28px;
    box-shadow: var(--shadow);
    margin-bottom: 18px;
  }
  .hero-top {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 18px;
    margin-bottom: 20px;
  }
  .hero-title-row { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 8px; }
  .hero h1 { margin: 0; font-size: 25px; font-weight: 800; letter-spacing: -0.02em; }
  .edition-pill {
    font-size: 11.5px; font-weight: 700; padding: 4px 11px; border-radius: 999px;
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.22), rgba(167, 139, 250, 0.22));
    color: var(--c-char); border: 1px solid rgba(245, 158, 11, 0.35);
  }
  .hero-meta { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 13px; color: var(--text-muted); }
  .meta-chip {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;
    background: var(--surface-2); border: 1px solid var(--border); color: var(--text);
  }
  .copyright-note { font-size: 12px; color: var(--text-muted); margin-top: 8px; opacity: 0.85; }
  .hero-actions { display: flex; gap: 8px; flex-wrap: wrap; }

  /* Buttons */
  .btn {
    cursor: pointer; border: 1px solid var(--border-strong); background: var(--surface-2);
    color: var(--text); padding: 8px 14px; border-radius: var(--radius-sm); font-size: 13px; font-weight: 600;
    transition: all 0.16s ease; display: inline-flex; align-items: center; gap: 6px;
  }
  .btn:hover { transform: translateY(-1px); border-color: var(--c-shot); color: var(--c-shot); }
  .btn.visual { background: rgba(167, 139, 250, 0.16); color: var(--c-visual); border-color: rgba(167, 139, 250, 0.38); }
  .btn.visual:hover { background: var(--c-visual); color: #090b10; }
  .btn.char { background: rgba(245, 158, 11, 0.15); color: var(--c-char); border-color: rgba(245, 158, 11, 0.38); }
  .btn.char:hover { background: var(--c-char); color: #090b10; }
  .btn.shot { background: rgba(56, 189, 248, 0.15); color: var(--c-shot); border-color: rgba(56, 189, 248, 0.38); }
  .btn.shot:hover { background: var(--c-shot); color: #090b10; }
  .btn.script { background: rgba(52, 211, 153, 0.15); color: var(--c-script); border-color: rgba(52, 211, 153, 0.38); }
  .btn.script:hover { background: var(--c-script); color: #090b10; }
  .btn.copied { background: var(--c-script) !important; color: #08120e !important; border-color: var(--c-script) !important; }
  .copy-mini { padding: 5px 11px; font-size: 12px; }

  /* KPI Strip */
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
  .kpi-card {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
    padding: 13px 16px; display: flex; flex-direction: column; gap: 4px;
  }
  .kpi-label { font-size: 11.5px; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi-value { font-size: 19px; font-weight: 800; color: var(--text); display: flex; align-items: center; gap: 8px; }
  .kpi-sub { font-size: 12px; color: var(--text-muted); }
  .mini-swatches { display: flex; gap: 5px; margin-top: 4px; }
  .mini-dot { width: 22px; height: 10px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.2); }

  /* Sticky Category Switcher */
  .nav-shell {
    position: sticky; top: 10px; z-index: 30;
    background: var(--surface-glass); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    border: 1px solid var(--border-strong); border-radius: 14px;
    padding: 8px 12px; margin-bottom: 22px; box-shadow: var(--shadow);
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
  }
  .tab-group { display: flex; flex-wrap: wrap; gap: 6px; }
  .tab-btn {
    cursor: pointer; border: 1px solid transparent; background: transparent;
    color: var(--text-muted); padding: 8px 15px; border-radius: 10px;
    font-size: 13.5px; font-weight: 700; transition: all 0.16s ease;
    display: inline-flex; align-items: center; gap: 7px;
  }
  .tab-btn:hover { color: var(--text); background: var(--surface-2); }
  .tab-btn .count-pill {
    font-size: 11px; padding: 1px 7px; border-radius: 999px; background: var(--surface-2); color: var(--text-muted);
  }
  .tab-btn.active { background: var(--surface-2); color: var(--text); border-color: var(--border-strong); }
  .tab-btn.active[data-tab="visual"] { color: var(--c-visual); border-color: rgba(167, 139, 250, 0.45); background: rgba(167, 139, 250, 0.12); }
  .tab-btn.active[data-tab="character"] { color: var(--c-char); border-color: rgba(245, 158, 11, 0.45); background: rgba(245, 158, 11, 0.12); }
  .tab-btn.active[data-tab="shot"] { color: var(--c-shot); border-color: rgba(56, 189, 248, 0.45); background: rgba(56, 189, 248, 0.12); }
  .tab-btn.active[data-tab="script"] { color: var(--c-script); border-color: rgba(52, 211, 153, 0.45); background: rgba(52, 211, 153, 0.12); }

  /* Category Group Banners */
  .cat-header {
    display: flex; align-items: center; gap: 12px; margin: 30px 0 14px;
    padding: 0 4px;
  }
  .cat-dot { width: 10px; height: 26px; border-radius: 999px; flex-shrink: 0; }
  .cat-header h2 { margin: 0; font-size: 19px; font-weight: 800; letter-spacing: -0.01em; }
  .cat-header span { font-size: 12.5px; color: var(--text-muted); font-weight: 500; }

  /* Cards */
  .section-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
    padding: 24px 26px; margin-bottom: 20px; box-shadow: var(--shadow);
  }
  .section-head {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
    border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 18px;
  }
  .section-head h3 { margin: 0; font-size: 17px; font-weight: 750; display: flex; align-items: center; gap: 8px; }

  /* Visual DNA */
  .vibe-banner {
    background: linear-gradient(135deg, rgba(167, 139, 250, 0.12), rgba(56, 189, 248, 0.08));
    border: 1px solid rgba(167, 139, 250, 0.28);
    border-radius: 12px; padding: 16px 18px; font-size: 14.5px; font-weight: 600;
    margin-bottom: 18px; line-height: 1.7;
  }
  .contact-sheet-wrap { margin: 14px 0 20px; }
  .contact-sheet-wrap img { width: 100%; border-radius: 10px; border: 1px solid var(--border); display: block; }
  .palette-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; margin-bottom: 20px; }
  .swatch-card {
    display: flex; align-items: center; gap: 13px; padding: 12px 14px;
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
    cursor: pointer; transition: all 0.15s ease;
  }
  .swatch-card:hover { transform: translateY(-2px); border-color: var(--c-visual); }
  .swatch-box { width: 46px; height: 46px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.22); flex-shrink: 0; box-shadow: inset 0 0 0 1px rgba(0,0,0,0.15); }
  .swatch-hex { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 800; font-size: 14px; }
  .swatch-info { font-size: 12.5px; line-height: 1.45; }

  .dna-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 14px; margin-bottom: 20px; }
  .dna-card {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 18px; border-top: 2px solid rgba(167, 139, 250, 0.5);
  }
  .dna-card h4 { margin: 0 0 10px; font-size: 14.5px; color: var(--c-visual); font-weight: 750; }
  .dna-kv { margin: 7px 0; font-size: 13.5px; }
  .dna-kv b { color: var(--text); }

  /* Character Design Gallery */
  .char-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; }
  .char-card {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 14px;
    overflow: hidden; display: flex; flex-direction: column;
    transition: border-color 0.16s ease;
  }
  .char-card:hover { border-color: rgba(245, 158, 11, 0.45); }
  .char-color-bar { display: flex; height: 6px; width: 100%; }
  .char-color-bar span { flex: 1; }
  .char-body { padding: 18px 20px; display: flex; flex-direction: column; gap: 14px; flex: 1; }
  .char-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; }
  .char-name { font-size: 18px; font-weight: 800; color: var(--text); margin: 0; }
  .role-badge {
    font-size: 11.5px; font-weight: 700; padding: 3px 10px; border-radius: 999px;
    background: rgba(245, 158, 11, 0.16); color: var(--c-char); border: 1px solid rgba(245, 158, 11, 0.35);
  }
  .char-archetype {
    font-size: 13px; color: var(--text-muted); background: var(--surface);
    padding: 8px 12px; border-radius: 8px; border-left: 3px solid var(--c-char);
  }
  .char-swatches { display: flex; flex-wrap: wrap; gap: 8px; }
  .char-swatch-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
    background: var(--surface); border: 1px solid var(--border); font-size: 12px; cursor: pointer;
  }
  .char-swatch-pill:hover { border-color: var(--c-char); }
  .char-swatch-dot { width: 12px; height: 12px; border-radius: 50%; border: 1px solid rgba(255,255,255,0.25); }
  .char-specs { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
  .spec-item {
    background: var(--surface); border: 1px solid var(--border); border-radius: 9px; padding: 10px 12px; font-size: 12.8px;
  }
  .spec-item .spec-k { font-size: 11.5px; font-weight: 700; color: var(--c-char); margin-bottom: 4px; }
  .char-prompt-wrap { margin-top: auto; padding-top: 8px; border-top: 1px dashed var(--border); }

  /* Code / Prompt boxes */
  .code-box {
    background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
    padding: 13px 15px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.8px;
    white-space: pre-wrap; word-break: break-word; line-height: 1.6;
  }
  .kit-block { margin-top: 14px; }
  .kit-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 7px; gap: 8px; flex-wrap: wrap; }
  .kit-head b { font-size: 13.8px; }

  /* Tables & Toolbar */
  .toolbar {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px;
    padding: 12px 14px; margin-bottom: 14px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
  }
  .toolbar input, .toolbar select {
    background: var(--bg); color: var(--text); border: 1px solid var(--border-strong);
    border-radius: 8px; padding: 8px 12px; font-size: 13px; outline: none;
  }
  .toolbar input:focus, .toolbar select:focus { border-color: var(--c-shot); }
  .toolbar input { min-width: 240px; flex: 1; }
  .stats-pill { font-size: 12.5px; color: var(--text-muted); margin-left: auto; font-weight: 600; }

  .table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: 10px; }
  table { width: 100%; border-collapse: collapse; font-size: 13.3px; }
  th, td { padding: 12px 14px; text-align: left; border-bottom: 1px solid var(--border); vertical-align: top; }
  th { background: var(--surface-2); font-weight: 700; color: var(--text); white-space: nowrap; font-size: 12.5px; }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: rgba(56, 189, 248, 0.04); }
  .shot-id { font-weight: 800; color: var(--c-shot); white-space: nowrap; }
  .timecode { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; white-space: nowrap; color: var(--text-muted); }
  .prompt-box {
    background: var(--bg); border: 1px solid var(--border); border-radius: 8px;
    padding: 10px 12px; font-size: 12.8px; line-height: 1.55; min-width: 280px; max-width: 440px;
    white-space: pre-wrap; word-break: break-word;
  }

  /* Script Display */
  .scene-block {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
    padding: 18px 20px; margin-bottom: 16px;
  }
  .scene-title { font-size: 15.5px; font-weight: 800; color: var(--c-script); margin-bottom: 6px; }
  .scene-cast { font-size: 12.5px; color: var(--text-muted); margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px dashed var(--border); }
  .action-line {
    background: var(--surface); border-left: 3px solid var(--c-char);
    padding: 9px 13px; border-radius: 0 8px 8px 0; margin: 9px 0; font-size: 13.5px;
  }
  .dialogue-line { margin: 9px 0 9px 10px; font-size: 14.3px; }
  .speaker { font-weight: 800; color: var(--c-script); }
  .speaker.os { color: var(--c-visual); }
  .stage-dir { font-size: 12.8px; color: var(--text-muted); margin-left: 4px; }

  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; margin-top: 16px; }
  .sub-box { background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }
  .sub-box h4 { margin: 0 0 10px; font-size: 14.5px; font-weight: 750; }
  .badge { display: inline-flex; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
  .badge.ok { background: rgba(52, 211, 153, 0.16); color: var(--c-script); }
  .badge.warn { background: rgba(245, 158, 11, 0.16); color: var(--c-char); }
  .hidden { display: none !important; }

  @media (max-width: 640px) {
    .container { padding: 14px 12px 60px; }
    .char-grid { grid-template-columns: 1fr; }
    .hero { padding: 18px; }
  }
  @media print {
    .nav-shell, .hero-actions, .toolbar, .copy-mini { display: none !important; }
    body { background: #fff; color: #000; }
    .section-card, .hero, .char-card { box-shadow: none; border-color: #ccc; break-inside: avoid; }
  }
</style>
</head>
<body>
<div class="container">
  <!-- HERO HEADER -->
  <header class="hero">
    <div class="hero-top">
      <div>
        <div class="hero-title-row">
          <h1 id="drama-title"></h1>
          <span class="edition-pill">V5.1.2 剧本 × 视觉 × 角色全维蒸馏报告</span>
        </div>
        <div class="hero-meta" id="drama-meta"></div>
        <div class="copyright-note">⚠️ 拆解学习用途 · 骨架、视觉画风与角色设计语法可迁移 · 原作台词与专有形象不可直接商用</div>
      </div>
      <div class="hero-actions">
        <button class="btn" onclick="toggleTheme()">🌓 明暗主题</button>
        <button class="btn visual" id="btn-copy-style" onclick="copyStyleKit(this)">🎨 复制画风包</button>
        <button class="btn char" id="btn-copy-chars" onclick="copyAllCharPrompts(this)">👤 复制全部角色定妆词</button>
        <button class="btn shot" id="btn-copy-prompts" onclick="copyAllPrompts(this)">🎬 复制全部分镜词</button>
        <button class="btn" id="btn-export-csv" onclick="exportCSV()">📥 导出分镜 CSV</button>
      </div>
    </div>
    <div class="kpi-grid" id="kpi-grid"></div>
  </header>

  <!-- STICKY 5-CHANNEL CATEGORY SWITCHER -->
  <nav class="nav-shell" id="nav-shell">
    <div class="tab-group" id="tab-group">
      <button class="tab-btn active" data-tab="all" onclick="switchTab('all')">✨ 全部总览</button>
      <button class="tab-btn" data-tab="visual" id="tab-visual" onclick="switchTab('visual')">🎨 视觉画风蒸馏</button>
      <button class="tab-btn" data-tab="character" id="tab-character" onclick="switchTab('character')">👤 人物角色设计</button>
      <button class="tab-btn" data-tab="shot" id="tab-shot" onclick="switchTab('shot')">🎬 分镜提示词</button>
      <button class="tab-btn" data-tab="script" id="tab-script" onclick="switchTab('script')">📜 剧本与叙事骨架</button>
    </div>
  </nav>

  <!-- ==================== 频道 1：视觉画风蒸馏 ==================== -->
  <div class="cat-group" data-group="visual" id="group-visual">
    <div class="cat-header">
      <div class="cat-dot" style="background: var(--c-visual);"></div>
      <div>
        <h2>视觉与画风蒸馏（Style &amp; Visual DNA）</h2>
        <span>提炼全片光影、色板、镜头语言、包装语法与剥离剧情的可迁移画风母版</span>
      </div>
    </div>

    <section id="sec-visual-dna" class="section-card">
      <div class="section-head">
        <h3>🎨《视频视觉与画风蒸馏卡》</h3>
        <button class="btn visual" onclick="copyStyleKit(this)">📋 一键复制完整画风蒸馏包</button>
      </div>
      <div id="visual-summary" class="vibe-banner"></div>
      <div id="contact-sheet-wrap" class="contact-sheet-wrap hidden">
        <h4 style="margin: 0 0 8px; font-size: 14px; color: var(--text-muted);">🎞️ 全片视觉采样接触表（离线内联）</h4>
        <img id="contact-sheet-img" alt="全片视觉采样接触表" />
      </div>
      <h4 style="margin: 4px 0 10px; font-size: 14px; color: var(--text-muted);">🎨 主导色板（点击色块复制 Hex 色值）</h4>
      <div id="palette-grid" class="palette-grid"></div>
      <div id="dna-grid" class="dna-grid"></div>
      <div id="style-kit-wrap"></div>
    </section>
  </div>

  <!-- ==================== 频道 2：主要角色人物设计 ==================== -->
  <div class="cat-group" data-group="character" id="group-character">
    <div class="cat-header">
      <div class="cat-dot" style="background: var(--c-char);"></div>
      <div>
        <h2>人物角色设计与视觉锁定（Character Design Bible）</h2>
        <span>核心角色 6 维美术拆解、专属色板、成品定妆生图提示词与全片防乱名锁定表</span>
      </div>
    </div>

    <section id="sec-char-designs" class="section-card">
      <div class="section-head">
        <h3>👤《主要角色深度人物设计卡》</h3>
        <button class="btn char" onclick="copyAllCharPrompts(this)">📋 复制全部角色定妆提示词</button>
      </div>
      <div id="char-designs-grid" class="char-grid"></div>
    </section>

    <section id="sec-chars" class="section-card">
      <div class="section-head">
        <h3>🪪《全集唯一出场人物视觉与称谓锁定表》</h3>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>唯一标准角色名</th><th>外貌与服装基线</th><th>同人形态归并（禁拆新角）</th><th>台词称谓证据</th><th>声线特征</th></tr></thead>
          <tbody id="chars-tbody"></tbody>
        </table>
      </div>
    </section>
  </div>

  <!-- ==================== 频道 3：分镜与提示词反推 ==================== -->
  <div class="cat-group" data-group="shot" id="group-shot">
    <div class="cat-header">
      <div class="cat-dot" style="background: var(--c-shot);"></div>
      <div>
        <h2>一镜一镜分镜与视频提示词（Cut-by-Cut Shots）</h2>
        <span>逐镜时间码、景别运镜、光影调度与 Seedance / 即梦 / 可灵 可投喂提示词</span>
      </div>
    </div>

    <section id="sec-shots" class="section-card">
      <div class="section-head">
        <h3>🎬《一镜一镜分镜 &amp; 视频提示词反推表》</h3>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn shot" onclick="copyAllPrompts(this)">📋 复制全部视频提示词</button>
          <button class="btn" onclick="exportCSV()">📥 导出 CSV</button>
        </div>
      </div>
      <div class="toolbar">
        <input type="text" id="shot-search" placeholder="🔍 搜索镜号、台词、运镜、人物或提示词..." oninput="renderShots()" />
        <select id="filter-scene" onchange="renderShots()"><option value="">全部场次</option></select>
        <select id="filter-scale" onchange="renderShots()"><option value="">全部景别</option></select>
        <span class="stats-pill" id="shot-stats"></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>镜号</th>
              <th>场次</th>
              <th>时间码 / 时长</th>
              <th>景别 · 机位 · 运镜</th>
              <th>画面主体与动作调度</th>
              <th>光影 · 色调 · 氛围</th>
              <th>台词 / OS / 音效</th>
              <th>反推视频提示词（可直接投喂）</th>
            </tr>
          </thead>
          <tbody id="shots-tbody"></tbody>
        </table>
      </div>
      <div id="segments-wrap" style="margin-top: 22px; display: none;">
        <h4 style="margin: 0 0 12px; font-size: 15px; color: var(--c-shot);">🎞️ Seedance 段落打包视图（15s / 30s 连续投喂）</h4>
        <div id="segments-container"></div>
      </div>
    </section>
  </div>

  <!-- ==================== 频道 4：剧本与叙事骨架 ==================== -->
  <div class="cat-group" data-group="script" id="group-script">
    <div class="cat-header">
      <div class="cat-dot" style="background: var(--c-script);"></div>
      <div>
        <h2>扒剧本与叙事骨架还原（Script &amp; Narrative）</h2>
        <span>开机级精细还原剧本、叙事结构公式、钩子盘点与 L1+L2 逐句 1:1 绑定逐字稿</span>
      </div>
    </div>

    <section id="sec-script" class="section-card">
      <div class="section-head">
        <h3>📜《深度还原剧本》</h3>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn script" onclick="copyScript(this, true)">📋 复制完整剧本（含稿头+人物表+统计）</button>
          <button class="btn" onclick="copyScript(this, false)">📄 仅复制纯正文</button>
        </div>
      </div>
      <div id="script-container"></div>
    </section>

    <section id="sec-skeleton" class="section-card">
      <div class="section-head">
        <h3>🧩《叙事骨架分析卡》</h3>
      </div>
      <div class="code-box" id="skeleton-formula" style="margin-bottom: 16px;"></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>集/段</th><th>钩子（秒位+手段）</th><th>冲突升级</th><th>反转/爽点（含OS）</th><th>断章钩</th><th>强度</th></tr></thead>
          <tbody id="beats-tbody"></tbody>
        </table>
      </div>
      <div class="grid-2">
        <div class="sub-box">
          <h4>🎣 钩子与画外音（OS/VO）盘点</h4>
          <div id="hooks-list"></div>
        </div>
        <div class="sub-box">
          <h4>⚖️ 可迁移 vs 不可迁移</h4>
          <div id="transfer-list"></div>
        </div>
      </div>
      <div id="skeleton-extra"></div>
    </section>

    <section id="sec-transcript" class="section-card">
      <div class="section-head">
        <h3>📝《L1+L2 逐句 1:1 画面绑定逐字稿》</h3>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>句号</th><th>时间码</th><th>台词（正字校对后）</th><th>唯一说话人 &amp; 属性</th><th>该秒画面实录与嘴型核验</th></tr></thead>
          <tbody id="transcript-tbody"></tbody>
        </table>
      </div>
    </section>
  </div>
</div>

<script>
const DATA = __JSON_DATA__;

function esc(s) {
  if (s === null || s === undefined) return '';
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
}

function flashCopied(btn) {
  if (!btn) return;
  const old = btn.innerHTML;
  btn.classList.add('copied');
  btn.innerHTML = '✅ 已复制';
  setTimeout(() => { btn.classList.remove('copied'); btn.innerHTML = old; }, 1400);
}

function copyText(text, btn) {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => flashCopied(btn)).catch(() => fallbackCopy(text, btn));
  } else {
    fallbackCopy(text, btn);
  }
}

function fallbackCopy(text, btn) {
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand('copy'); flashCopied(btn); } catch (e) {}
  document.body.removeChild(ta);
}

function toggleTheme() {
  const htmlEl = document.documentElement;
  htmlEl.setAttribute('data-theme', htmlEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
}

function hideEl(id) {
  const el = document.getElementById(id);
  if (el) el.classList.add('hidden');
}

function switchTab(tab) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.cat-group').forEach(g => {
    if (g.dataset.empty === '1') { g.classList.add('hidden'); return; }
    g.classList.toggle('hidden', tab !== 'all' && g.dataset.group !== tab);
  });
  if (tab !== 'all') window.scrollTo({ top: 0, behavior: 'smooth' });
}

function initHeaderAndKPI() {
  const m = DATA.meta || {};
  document.getElementById('drama-title').textContent = `${m.title || '未命名视频'} · ${m.episode || 'EP01'}`;
  const chips = [];
  if (m.mode) chips.push(`<span class="meta-chip">${esc(m.mode)}</span>`);
  if (m.channel) chips.push(`<span class="meta-chip">${esc(m.channel)}</span>`);
  if (m.theme) chips.push(`<span class="meta-chip">🎭 ${esc(m.theme)}</span>`);
  if (m.date) chips.push(`<span class="meta-chip">📅 ${esc(m.date)}</span>`);
  document.getElementById('drama-meta').innerHTML = chips.join('');

  const palette = (DATA.visual_dna && DATA.visual_dna.palette) || [];
  const cdCount = (DATA.character_designs || []).length;
  const chCount = (DATA.characters || []).length;
  const shotCount = (DATA.shots || []).length;
  const lineCount = (DATA.transcript || []).length;
  const sceneCount = (DATA.script_scenes || []).length;

  const swatchesHtml = palette.slice(0, 5).map(p => {
    const hx = /^#[0-9A-Fa-f]{6}$/.test(String(p.hex || '').trim()) ? String(p.hex).trim() : '#333333';
    return `<span class="mini-dot" style="background:${esc(hx)};" title="${esc(hx)}"></span>`;
  }).join('');

  document.getElementById('kpi-grid').innerHTML = `
    <div class="kpi-card">
      <span class="kpi-label">片长与画幅</span>
      <div class="kpi-value">${esc(m.duration || '—')} <span style="font-size:13px; color:var(--c-shot);">${esc(m.aspect_ratio || '')}</span></div>
      <span class="kpi-sub">拆解通道：${esc(m.channel || '标准模式')}</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">视觉画风色板</span>
      <div class="kpi-value">${palette.length} <span style="font-size:13px; font-weight:600; color:var(--c-visual);">组核心色值</span></div>
      <div class="mini-swatches">${swatchesHtml || '<span class="kpi-sub">未启用视觉蒸馏</span>'}</div>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">人物角色资产</span>
      <div class="kpi-value">${cdCount} <span style="font-size:13px; font-weight:600; color:var(--c-char);">张深度设定卡</span></div>
      <span class="kpi-sub">全片锁定唯一人物：${chCount} 位</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">分镜与剧本还原</span>
      <div class="kpi-value">${shotCount} <span style="font-size:13px; font-weight:600; color:var(--c-shot);">镜</span> / ${lineCount} <span style="font-size:13px; font-weight:600; color:var(--c-script);">句</span></div>
      <span class="kpi-sub">完整还原场次：${sceneCount} 场</span>
    </div>
  `;
}

function renderVisualDNA() {
  const v = DATA.visual_dna;
  if (!v || Object.keys(v).length === 0) {
    hideEl('sec-visual-dna');
    hideEl('btn-copy-style');
    return false;
  }
  document.getElementById('visual-summary').textContent = v.one_line_vibe || '暂无一句话质感定位';

  if (v.contact_sheet_data_uri) {
    const wrap = document.getElementById('contact-sheet-wrap');
    document.getElementById('contact-sheet-img').src = v.contact_sheet_data_uri;
    wrap.classList.remove('hidden');
  }

  const palette = v.palette || [];
  const pGrid = document.getElementById('palette-grid');
  pGrid.innerHTML = palette.map(p => {
    const safeHex = /^#[0-9A-Fa-f]{6}$/.test(String(p.hex || '').trim()) ? String(p.hex).trim() : '#333333';
    return `
      <div class="swatch-card" data-hex="${esc(safeHex)}" title="点击复制 ${esc(safeHex)}">
        <div class="swatch-box" style="background:${esc(safeHex)};"></div>
        <div class="swatch-info">
          <div class="swatch-hex">${esc(safeHex)} <span style="font-weight:500; color:var(--text-muted); font-size:12px;">${esc(p.ratio || '')}</span></div>
          <div><b>${esc(p.role || '')}</b> · ${esc(p.name || '')}</div>
          <div style="color:var(--text-muted);">${esc(p.usage || '')}</div>
        </div>
      </div>
    `;
  }).join('') || '<p style="color:var(--text-muted);">未提供色板数据</p>';

  pGrid.querySelectorAll('.swatch-card').forEach(card => {
    card.addEventListener('click', () => {
      copyText(card.dataset.hex || '', null);
      card.style.borderColor = 'var(--c-script)';
      setTimeout(() => { card.style.borderColor = ''; }, 900);
    });
  });

  const sections = [
    { title: '🖼️ 影像基底与材质肌理', items: v.medium || [] },
    { title: '💡 光影物理与色彩变奏', items: v.lighting || [] },
    { title: '🎥 镜头语言与剪辑呼吸', items: v.camera_pacing || [] },
    { title: '🌫️ 氛围粒子与视觉包装', items: v.atmosphere || [] },
    { title: '🎭 表演质感与声音 DNA', items: v.acting_sound || [] },
  ].filter(s => s.items && s.items.length > 0);

  document.getElementById('dna-grid').innerHTML = sections.map(s => `
    <div class="dna-card">
      <h4>${s.title}</h4>
      ${s.items.map(kv => `<div class="dna-kv"><b>${esc(kv.label)}：</b>${esc(kv.value)}</div>`).join('')}
    </div>
  `).join('');

  const kit = v.prompt_kit || {};
  const kitBlocks = [];
  if (kit.video_style_prefix) kitBlocks.push({ id: 'kit-video-prefix', title: '🎬 视频生成全局画风前缀（Seedance / 即梦 / 可灵 / HappyWan 通用）', text: kit.video_style_prefix });
  if (kit.character_img_template) kitBlocks.push({ id: 'kit-char-img', title: '👤 同款画风 · 角色生图母版', text: kit.character_img_template });
  if (kit.scene_img_template) kitBlocks.push({ id: 'kit-scene-img', title: '🏞️ 同款画风 · 场景空镜生图母版', text: kit.scene_img_template });
  if (kit.negative_prompt) kitBlocks.push({ id: 'kit-neg', title: '🚫 负面防漂移提示词（Negative Prompt）', text: kit.negative_prompt });
  if (kit.transfer_guide) kitBlocks.push({ id: 'kit-transfer', title: '🔄 跨题材迁移建议（换故事不换“味道”）', text: kit.transfer_guide });

  document.getElementById('style-kit-wrap').innerHTML = kitBlocks.length ? `
    <h4 style="margin: 18px 0 8px; font-size: 15px; color: var(--c-visual);">🧪 一键复用：可迁移画风蒸馏包（已剥离原作剧情）</h4>
    ${kitBlocks.map(b => `
      <div class="kit-block">
        <div class="kit-head">
          <b>${b.title}</b>
          <button class="btn copy-mini" onclick="copyText(document.getElementById('${b.id}').textContent, this)">📋 复制</button>
        </div>
        <div class="code-box" id="${b.id}">${esc(b.text)}</div>
      </div>
    `).join('')}
  ` : '';
  return true;
}

function copyStyleKit(btn) {
  const v = DATA.visual_dna || {};
  const kit = v.prompt_kit || {};
  const parts = [];
  if (v.one_line_vibe) parts.push(`【视觉质感总括】\n${v.one_line_vibe}`);
  if (kit.video_style_prefix) parts.push(`【视频生成全局画风前缀】\n${kit.video_style_prefix}`);
  if (kit.character_img_template) parts.push(`【角色生图画风母版】\n${kit.character_img_template}`);
  if (kit.scene_img_template) parts.push(`【场景空镜画风母版】\n${kit.scene_img_template}`);
  if (kit.negative_prompt) parts.push(`【负面防漂移提示词】\n${kit.negative_prompt}`);
  copyText(parts.join('\n\n'), btn);
}

function renderCharacterDesigns() {
  const list = DATA.character_designs || [];
  if (list.length === 0) {
    hideEl('sec-char-designs');
    hideEl('btn-copy-chars');
    return false;
  }
  const grid = document.getElementById('char-designs-grid');
  grid.innerHTML = list.map((c, idx) => {
    const pal = (c.palette || []).map(p => ({
      hex: /^#[0-9A-Fa-f]{6}$/.test(String(p.hex || '').trim()) ? String(p.hex).trim() : '#475569',
      name: p.name || ''
    }));
    const barHtml = pal.length
      ? pal.map(p => `<span style="background:${esc(p.hex)};"></span>`).join('')
      : '<span style="background:var(--c-char);"></span>';
    const pillsHtml = pal.map(p => `
      <span class="char-swatch-pill" data-hex="${esc(p.hex)}" title="点击复制 ${esc(p.hex)}">
        <span class="char-swatch-dot" style="background:${esc(p.hex)};"></span>
        <b>${esc(p.hex)}</b> ${esc(p.name)}
      </span>
    `).join('');

    const specs = [
      { k: '面容五官与发型头饰', v: c.face_hair },
      { k: '服装轮廓与材质肌理', v: c.costume },
      { k: '随身标志性道具', v: c.props },
      { k: '形态/状态变体归并', v: c.variants },
      { k: '声线与表演记忆点', v: c.voice_acting },
    ].filter(x => x.v);

    return `
      <article class="char-card">
        <div class="char-color-bar">${barHtml}</div>
        <div class="char-body">
          <div class="char-top">
            <h4 class="char-name">${esc(c.name)}</h4>
            ${c.role_tag ? `<span class="role-badge">${esc(c.role_tag)}</span>` : ''}
          </div>
          ${c.archetype ? `<div class="char-archetype"><b>人设反差定位：</b>${esc(c.archetype)}</div>` : ''}
          ${pillsHtml ? `<div class="char-swatches">${pillsHtml}</div>` : ''}
          <div class="char-specs">
            ${specs.map(sp => `<div class="spec-item"><div class="spec-k">${sp.k}</div><div>${esc(sp.v)}</div></div>`).join('')}
          </div>
          ${c.design_prompt ? `
            <div class="char-prompt-wrap">
              <div class="kit-head">
                <b style="color:var(--c-char);">✨ 成品角色定妆生图提示词</b>
                <button class="btn char copy-mini" onclick="copyText(document.getElementById('char-p-${idx}').textContent, this)">📋 复制定妆词</button>
              </div>
              <div class="code-box" id="char-p-${idx}">${esc(c.design_prompt)}</div>
            </div>
          ` : ''}
        </div>
      </article>
    `;
  }).join('');

  grid.querySelectorAll('.char-swatch-pill').forEach(pill => {
    pill.addEventListener('click', () => {
      copyText(pill.dataset.hex || '', null);
      pill.style.borderColor = 'var(--c-script)';
      setTimeout(() => { pill.style.borderColor = ''; }, 900);
    });
  });
  return true;
}

function copyAllCharPrompts(btn) {
  const txt = (DATA.character_designs || [])
    .filter(c => c.design_prompt)
    .map(c => `【${c.name}${c.role_tag ? ' · ' + c.role_tag : ''}】\n${c.design_prompt}`)
    .join('\n\n');
  copyText(txt, btn);
}

function initFilters() {
  const shots = DATA.shots || [];
  const scenes = [...new Set(shots.map(s => s.scene).filter(Boolean))];
  const scales = [...new Set(shots.map(s => (s.scale || '').split('·')[0].trim()).filter(Boolean))];
  const sSel = document.getElementById('filter-scene');
  scenes.forEach(sc => { const o = document.createElement('option'); o.value = sc; o.textContent = sc; sSel.appendChild(o); });
  const scSel = document.getElementById('filter-scale');
  scales.forEach(sc => { const o = document.createElement('option'); o.value = sc; o.textContent = sc; scSel.appendChild(o); });
}

function renderShots() {
  const shots = DATA.shots || [];
  if (shots.length === 0) {
    hideEl('sec-shots');
    hideEl('btn-export-csv');
    hideEl('btn-copy-prompts');
    return false;
  }
  const q = (document.getElementById('shot-search').value || '').toLowerCase();
  const fScene = document.getElementById('filter-scene').value;
  const fScale = document.getElementById('filter-scale').value;
  const filtered = shots.filter(s => {
    if (fScene && s.scene !== fScene) return false;
    if (fScale && !(s.scale || '').includes(fScale)) return false;
    if (q) {
      const hay = [s.shot_id, s.scene, s.timecode, s.scale, s.action, s.lighting, s.audio, s.prompt].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
  document.getElementById('shot-stats').textContent = `显示 ${filtered.length} / ${shots.length} 镜`;
  document.getElementById('shots-tbody').innerHTML = filtered.map((s, idx) => `
    <tr>
      <td class="shot-id">${esc(s.shot_id)}</td>
      <td style="white-space:nowrap;">${esc(s.scene)}</td>
      <td class="timecode">${esc(s.timecode)}<br/>(${esc(s.duration)})</td>
      <td>${esc(s.scale)}</td>
      <td>${esc(s.action)}</td>
      <td>${esc(s.lighting)}</td>
      <td>${esc(s.audio)}</td>
      <td>
        <div class="prompt-box" id="prompt-${idx}">${esc(s.prompt)}</div>
        <button class="btn copy-mini" onclick="copyText(document.getElementById('prompt-${idx}').textContent, this)">📋 复制提示词</button>
      </td>
    </tr>
  `).join('');

  const segs = DATA.segments || [];
  if (segs.length > 0) {
    document.getElementById('segments-wrap').style.display = 'block';
    document.getElementById('segments-container').innerHTML = segs.map((seg, idx) => `
      <div class="kit-block">
        <div class="kit-head">
          <b>${esc(seg.title)}</b>
          <button class="btn shot copy-mini" onclick="copyText(document.getElementById('seg-p-${idx}').textContent, this)">📋 复制整段</button>
        </div>
        <div class="code-box" id="seg-p-${idx}">${esc(seg.prompt)}</div>
      </div>
    `).join('');
  }
  return true;
}

function copyAllPrompts(btn) {
  const txt = (DATA.shots || []).map(s => `[${s.shot_id} | ${s.timecode}]\n${s.prompt}`).join('\n\n');
  copyText(txt, btn);
}

function exportCSV() {
  const headers = ['镜号', '场次', '时间码', '时长', '景别机位运镜', '画面主体与动作', '光影氛围', '台词OS音效', '反推视频提示词'];
  const rows = (DATA.shots || []).map(s => [
    s.shot_id, s.scene, s.timecode, s.duration, s.scale, s.action, s.lighting, s.audio, s.prompt
  ].map(v => '"' + String(v || '').replace(/"/g, '""') + '"').join(','));
  const csv = '\uFEFF' + headers.join(',') + '\n' + rows.join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${(DATA.meta && DATA.meta.title) || 'teardown_v5.1.2'}_shots.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

function renderScript() {
  const scenes = DATA.script_scenes || [];
  if (scenes.length === 0) {
    hideEl('sec-script');
    return false;
  }
  document.getElementById('script-container').innerHTML = scenes.map(sc => {
    const castHtml = sc.characters ? `<div class="scene-cast"><b>出场人物：</b>${esc(sc.characters)}</div>` : '';
    const blocks = (sc.blocks || []).map(b => {
      const tcTag = b.timecode ? `<span class="timecode" style="margin-right:6px;">[${esc(b.timecode)}]</span>` : '';
      if (b.type === 'action') return `<div class="action-line">${tcTag}△ ${esc(b.text)}</div>`;
      const isOS = (b.speaker || '').includes('OS') || (b.speaker || '').includes('VO');
      return `<div class="dialogue-line">${tcTag}<span class="speaker ${isOS ? 'os' : ''}">${esc(b.speaker)}</span>${b.direction ? `<span class="stage-dir">（${esc(b.direction)}）</span>` : ''}：${esc(b.text)}</div>`;
    }).join('');
    return `<div class="scene-block"><div class="scene-title">${esc(sc.header)}</div>${castHtml}${blocks}</div>`;
  }).join('');
  return true;
}

function copyScript(btn, fullFormat = true) {
  const m = DATA.meta || {};
  const scenes = DATA.script_scenes || [];
  const chars = DATA.characters || [];
  const parts = [];

  if (fullFormat) {
    parts.push('拆解学习用途 · 骨架与视听结构可迁移 · 原作台词不可照搬');
    parts.push(`《${m.title || '未命名短剧'}》${m.episode || 'EP01'} 深度还原剧本`);
    parts.push(`总时长：${m.duration || '未知'} ｜ 画幅：${m.aspect_ratio || '未知'} ｜ 进场通道：${m.channel || '通道 B'}`);
    if (m.basis) parts.push(`逐字稿依据：${m.basis}`);
    if (chars.length > 0) {
      parts.push('');
      parts.push('【唯一出场人物视觉与称谓锁定表】');
      chars.forEach((c, idx) => {
        parts.push(`${idx + 1}. ${c.name}：${c.appearance}${c.voice ? '（声线：' + c.voice + '）' : ''}`);
      });
    }
    parts.push('');
    parts.push('【剧本正文】');
  }

  let dialogueCount = 0;
  let osCount = 0;
  let actionCount = 0;
  const sceneSummary = [];

  scenes.forEach(sc => {
    sceneSummary.push(sc.header);
    const lines = [sc.header];
    if (sc.characters) lines.push(`人物：${sc.characters}`);
    lines.push('');
    (sc.blocks || []).forEach(b => {
      const tcPrefix = b.timecode ? `[${b.timecode}] ` : '';
      if (b.type === 'action') {
        actionCount++;
        lines.push(`${tcPrefix}△ ${b.text}`);
      } else {
        dialogueCount++;
        if ((b.speaker || '').includes('OS') || (b.speaker || '').includes('VO')) osCount++;
        lines.push(`${tcPrefix}${b.speaker}${b.direction ? '（' + b.direction + '）' : ''}`);
        lines.push(b.text);
      }
      lines.push('');
    });
    parts.push(lines.join('\n').trimEnd());
  });

  if (fullFormat) {
    parts.push('');
    parts.push('【稿尾统计】');
    parts.push(`场次清单（共 ${scenes.length} 场）：${sceneSummary.join(' / ')}`);
    parts.push(`动作调度行（△）：${actionCount} 处 ｜ 台词总句数：${dialogueCount} 句（其中 OS/VO ${osCount} 处）`);
  }

  copyText(parts.join('\n\n'), btn);
}

function renderSkeleton() {
  const sk = DATA.skeleton;
  const hasExtra = ['cross_episode_matrix', 'dialogue_function', 'strengths'].some(k => (sk && (sk[k] || []).length > 0));
  const hasLists = sk && (((sk.transferable || []).length > 0) || ((sk.non_transferable || []).length > 0));
  if (!sk || (!sk.formula && !(sk.beats || []).length && !(sk.hooks || []).length && !hasExtra && !hasLists)) {
    hideEl('sec-skeleton');
    return false;
  }
  document.getElementById('skeleton-formula').textContent = sk.formula || '暂无结构公式';
  document.getElementById('beats-tbody').innerHTML = (sk.beats || []).map(b => `
    <tr>
      <td><b>${esc(b.unit)}</b></td>
      <td>${esc(b.hook)}</td>
      <td>${esc(b.escalation)}</td>
      <td>${esc(b.twist)}</td>
      <td>${esc(b.cliffhanger)}</td>
      <td>${esc(b.intensity)}</td>
    </tr>
  `).join('');
  document.getElementById('hooks-list').innerHTML = (sk.hooks || []).map(h => `
    <p><b>${esc(h.type)}</b>：${esc(h.method)}<br/><span style="color:var(--text-muted); font-size:12.5px;">原样证据：${esc(h.evidence)}</span></p>
  `).join('') || '<p style="color:var(--text-muted);">暂无</p>';
  document.getElementById('transfer-list').innerHTML = `
    <p><span class="badge ok">可迁移骨架</span></p>
    <ul>${(sk.transferable || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
    <p><span class="badge warn">不可迁移表达</span></p>
    <ul>${(sk.non_transferable || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
  `;
  // 可选扩展段（模板 §二补 / §四 / §六），有数据才渲染，避免静默丢失
  const extra = [];
  if ((sk.cross_episode_matrix || []).length) {
    extra.push(`
      <h4 style="margin:20px 0 10px; font-size:15px;">📊 跨集卡点矩阵（全剧一表）</h4>
      <div class="table-wrap"><table>
        <thead><tr><th>集号</th><th>性质</th><th>卡点秒数</th><th>钩子类型</th><th>轮换规律</th></tr></thead>
        <tbody>${sk.cross_episode_matrix.map(r => `<tr><td><b>${esc(r.episode)}</b></td><td>${esc(r.nature)}</td><td>${esc(r.second)}</td><td>${esc(r.type)}</td><td>${esc(r.rotation)}</td></tr>`).join('')}</tbody>
      </table></div>
    `);
  }
  if ((sk.dialogue_function || []).length) {
    extra.push(`
      <h4 style="margin:20px 0 10px; font-size:15px;">🗣️ 台词与画外音功能层</h4>
      <div class="table-wrap"><table>
        <thead><tr><th>时间码</th><th>属性</th><th>台词</th><th>功能</th></tr></thead>
        <tbody>${sk.dialogue_function.map(r => `<tr><td class="timecode">${esc(r.timecode)}</td><td>${esc(r.attribute)}</td><td>${esc(r.text)}</td><td>${esc(r.function)}</td></tr>`).join('')}</tbody>
      </table></div>
    `);
  }
  if ((sk.strengths || []).length) {
    extra.push(`
      <h4 style="margin:20px 0 10px; font-size:15px;">✅ 优点盘点（值得学的点）</h4>
      <div class="table-wrap"><table>
        <thead><tr><th>#</th><th>优点</th><th>证据（引逐字稿）</th><th>所属层</th></tr></thead>
        <tbody>${sk.strengths.map(r => `<tr><td>${esc(r.index)}</td><td>${esc(r.point)}</td><td>${esc(r.evidence)}</td><td>${esc(r.layer)}</td></tr>`).join('')}</tbody>
      </table></div>
    `);
  }
  document.getElementById('skeleton-extra').innerHTML = extra.join('');
  return true;
}

function renderCharactersAndTranscript() {
  const chars = DATA.characters || [];
  let hasChars = false;
  if (chars.length === 0) {
    hideEl('sec-chars');
  } else {
    hasChars = true;
    document.getElementById('chars-tbody').innerHTML = chars.map(c => `
      <tr>
        <td><b>${esc(c.name)}</b></td>
        <td>${esc(c.appearance)}</td>
        <td>${esc(c.variants)}</td>
        <td>${esc(c.evidence)}</td>
        <td>${esc(c.voice)}</td>
      </tr>
    `).join('');
  }
  const trans = DATA.transcript || [];
  let hasTrans = false;
  if (trans.length === 0) {
    hideEl('sec-transcript');
  } else {
    hasTrans = true;
    document.getElementById('transcript-tbody').innerHTML = trans.map(t => `
      <tr>
        <td>${esc(t.index)}</td>
        <td class="timecode">${esc(t.timecode)}</td>
        <td>${esc(t.text)}</td>
        <td><b>${esc(t.speaker)}</b></td>
        <td>${esc(t.frame_note)}</td>
      </tr>
    `).join('');
  }
  return { hasChars, hasTrans };
}

initHeaderAndKPI();
initFilters();
const hasVisualDNA = renderVisualDNA();
const hasCharDesigns = renderCharacterDesigns();
const hasShots = renderShots();
const hasScript = renderScript();
const hasSkeleton = renderSkeleton();
const { hasChars, hasTrans } = renderCharactersAndTranscript();

function markGroup(groupId, tabId, hasAny) {
  const g = document.getElementById(groupId);
  if (!hasAny) {
    if (g) { g.dataset.empty = '1'; g.classList.add('hidden'); }
    hideEl(tabId);
  }
}
markGroup('group-visual', 'tab-visual', hasVisualDNA);
markGroup('group-character', 'tab-character', hasCharDesigns || hasChars);
markGroup('group-shot', 'tab-shot', hasShots);
markGroup('group-script', 'tab-script', hasScript || hasSkeleton || hasTrans);
</script>
</body>
</html>
"""


def encode_image_data_uri(img_path: str) -> str:
    if not img_path or not os.path.exists(img_path):
        return ""
    ext = os.path.splitext(img_path)[1].lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/jpeg"
    raw = open(img_path, "rb").read()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_html(data: dict, contact_sheet_path: str = None) -> str:
    payload = json.loads(json.dumps(data, ensure_ascii=False))
    # 仅在视觉轨道确有内容时注入接触表，避免 script 模式凭空生成空 visual_dna 触发空白频道
    vd = payload.get("visual_dna")
    if contact_sheet_path and os.path.exists(contact_sheet_path) and isinstance(vd, dict) and vd:
        vd["contact_sheet_data_uri"] = encode_image_data_uri(contact_sheet_path)
    meta = payload.get("meta", {})
    title = f"{meta.get('title', '短剧拉片')} · {meta.get('episode', 'EP01')} — V5.1.2 全维蒸馏报告"
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    out = HTML_TEMPLATE.replace("__PAGE_TITLE__", html.escape(title))
    out = out.replace("__JSON_DATA__", safe_json)
    return out


def selftest():
    demo = {
        "meta": {
            "title": "示例短剧",
            "episode": "EP01",
            "mode": "全量双轨（扒剧本 + 视觉/角色蒸馏）",
            "channel": "通道 B（直接发视频 · 强视觉锚定）",
            "aspect_ratio": "16:9 横屏",
            "duration": "00:15",
            "date": "2026-12-30",
        },
        "visual_dna": {
            "one_line_vibe": "16:9 暗调写实雨夜电影感｜冷青灰暗影(#1E262E) + 警示红点缀(#D93829)。",
            "palette": [
                {"role": "主色", "name": "冷青灰暗影", "hex": "#1E262E", "ratio": "60%", "usage": "夜色车厢"},
                {"role": "辅色", "name": "暖米白", "hex": "#D8CFC2", "ratio": "30%", "usage": "人物受光面"},
                {"role": "点缀色", "name": "警示红", "hex": "#D93829", "ratio": "10%", "usage": "启动键红圈"},
            ],
            "prompt_kit": {
                "video_style_prefix": "16:9 横屏实拍电影质感，暗调冷青灰影调。",
                "negative_prompt": "禁止塑料磨皮。",
            },
        },
        "character_designs": [
            {
                "name": "老师傅",
                "role_tag": "核心男主",
                "archetype": "粗犷外表 × 极度专业救场修车大师",
                "palette": [{"hex": "#1E3A5F", "name": "深蓝工装"}, {"hex": "#8B5A2B", "name": "古铜肤色"}],
                "face_hair": "短寸灰黑发、微皱眉头、手背青筋分明",
                "costume": "深蓝色厚帆布连体修车工装、袖口微卷",
                "props": "金属扳手、手电筒",
                "variants": "全程统一工装",
                "voice_acting": "沉稳低哑中年男声，语速果断",
                "design_prompt": "电影实拍剧照质感，中年修车师傅穿深蓝厚帆布工装，短寸发、肤质真实无磨皮，暗调冷青雨夜侧光。",
            }
        ],
        "characters": [{"name": "老师傅", "appearance": "深蓝工装", "variants": "统一", "evidence": "00:01", "voice": "沉稳男声"}],
        "transcript": [{"index": 1, "timecode": "00:01-00:04", "text": "别碰！松手！", "speaker": "老师傅", "frame_note": "攥住手腕"}],
        "script_scenes": [{"header": "第1场", "characters": "老师傅", "blocks": [{"type": "action", "text": "暴雨夜车内。"}]}],
        "skeleton": {"formula": "3场戏", "beats": [], "hooks": [], "transferable": ["前3秒拦截"], "non_transferable": ["台词"],
                     "cross_episode_matrix": [{"episode": "EP-SENTINEL-01", "nature": "头部全量", "second": "0", "type": "悬念", "rotation": "动作钩起手"}],
                     "dialogue_function": [{"timecode": "00:01-00:04", "attribute": "对白", "text": "别碰！松手！", "function": "冲突"}],
                     "strengths": [{"index": "1", "point": "断章钩停在动作最高点", "evidence": "00:04", "layer": "L1"}]},
        "shots": [{"shot_id": "S01", "scene": "第1场", "timecode": "00:00-00:01", "duration": "1s", "scale": "特写", "action": "按钮亮红圈", "lighting": "冷暗光", "audio": "雨声", "prompt": "16:9 特写缓慢推镜。"}],
    }
    html_out = build_html(demo)
    assert "<!DOCTYPE html>" in html_out
    assert "switchTab(" in html_out
    assert "renderCharacterDesigns(" in html_out
    assert "copyAllCharPrompts(" in html_out
    edge = {
        "meta": {"title": "测试<script>alert(1)</script>", "mode": "仅扒视频视觉蒸馏"},
        "visual_dna": {"one_line_vibe": "单轨测试", "palette": [{"hex": "';alert(1);//"}]},
    }
    html_edge = build_html(edge)
    assert "<script>alert(1)</script>" not in html_edge
    # 用示例数据哨兵值验证 skeleton 扩展段确实进入 payload（而非仅存在于静态模板字符串里）
    assert "EP-SENTINEL-01" in html_out and "skeleton-extra" in html_out
    # 无视觉轨道时传接触表不得凭空注入 visual_dna
    script_only = {"meta": {"title": "仅剧本"}, "script_scenes": [{"header": "第1场"}]}
    h_script = build_html(script_only, contact_sheet_path=__file__)
    assert '"visual_dna"' not in h_script[h_script.find('const DATA = '):h_script.find('const DATA = ') + 400]
    print("selftest OK (V5.1.2 studio UI:", len(html_out), "chars; XSS/edge-safe + skeleton扩展段哨兵 + 接触表注入隔离 verified)")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)

    def _opt_value(flag):
        if flag not in sys.argv:
            return None
        idx = sys.argv.index(flag) + 1
        if idx >= len(sys.argv) or sys.argv[idx].startswith("--"):
            print(f"错误：参数 {flag} 缺少取值", file=sys.stderr)
            sys.exit(2)
        return sys.argv[idx]

    cs_path = _opt_value("--contact-sheet")
    out_html = _opt_value("--out") or "teardown_v5.1.2.html"
    if cs_path and not os.path.exists(cs_path):
        print(f"警告：接触表文件不存在，跳过内嵌（请核对 --distill-frames 的 --out-dir 是否为 ./distill）：{cs_path}", file=sys.stderr)
    skip_vals = {v for v in (cs_path, out_html) if v}
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in skip_vals]
    if not args:
        print(__doc__)
        sys.exit(2)
    in_json = args[0]
    data = json.loads(io.open(in_json, encoding="utf-8").read())
    html_str = build_html(data, contact_sheet_path=cs_path)
    io.open(out_html, "w", encoding="utf-8").write(html_str)
    print(f"已生成 V5.1.2 全维蒸馏高颜值离线 HTML 报告 -> {out_html}")
