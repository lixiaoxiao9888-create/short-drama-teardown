# -*- coding: utf-8 -*-
"""
batch_prep.py — 短剧拉片 V5.1.2 本地零 Token 预处理、逐句 1:1 画面绑定 & 视觉画风蒸馏抽帧工具
功能：
  1. 【V5.1.2 视觉画风蒸馏抽帧】`--distill-frames <video.mp4> [--count 12] [--out-dir ./distill]`
     - 用 ffprobe 自动探测分辨率、画幅比、帧率、总时长；
     - 自动检测并剔除上下/左右电影黑边（Letterbox/Pillarbox），防止黑边污染主色板与亮度均值；
     - 在全片 4%~96% 区间均匀抽取 N 张代表帧，拼出全局接触表 `contact_sheet.jpg`；
     - 客观提取全片主色调 Hex 色板（Top 6）+ 独立高饱和点缀色候选（`accent_candidates`，精准抓小面积亮色焦点）；
     - 用 ffmpeg 场景变化探测估算切镜点与平均镜头时长（ASL），全部写入 `visual_stats.json`。
  2. 【通道B防乱人】`--bind-frames <video.mp4> <sub.srt|json> [--out-dir ./line_frames]`
  3. 【批量轻音频】`--audio-dir <视频目录> [--out-dir <输出目录>]`
  4. 【定点单帧】`--grab-frame <视频.mp4> --time 12.5 [--out frame.jpg]`
  5. 【4fps 底部字幕带】`--crop-sub <视频.mp4> [--out sub_strip.mp4]`
  6. 【自检】`--selftest`
"""
import collections
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

VIDEO_EXTS = ('.mp4', '.mov', '.mkv', '.flv', '.ts', '.webm')


def _need_arg(flag, offset=1):
    """安全读取命令行参数值，缺失时给出明确提示而非 IndexError"""
    if flag not in sys.argv:
        return None
    idx = sys.argv.index(flag) + offset
    if idx >= len(sys.argv) or sys.argv[idx].startswith('--'):
        print(f"错误：参数 {flag} 缺少取值")
        sys.exit(2)
    return sys.argv[idx]


def has_ffmpeg():
    return shutil.which('ffmpeg') is not None


def has_ffprobe():
    return shutil.which('ffprobe') is not None


def probe_video_info(video_path):
    """用 ffprobe 获取视频时长、分辨率、画幅比与帧率"""
    info = {
        'duration': 0.0,
        'width': 0,
        'height': 0,
        'aspect_ratio': '未知',
        'fps': 0.0,
    }
    if not has_ffprobe():
        return info
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', video_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        return info
    try:
        data = json.loads(res.stdout.decode('utf-8', errors='replace'))
        fmt = data.get('format', {})
        if fmt.get('duration'):
            info['duration'] = round(float(fmt['duration']), 2)
        for st in data.get('streams', []):
            if st.get('codec_type') == 'video':
                w = int(st.get('width', 0) or 0)
                h = int(st.get('height', 0) or 0)
                info['width'] = w
                info['height'] = h
                if w > 0 and h > 0:
                    ratio = w / h
                    if abs(ratio - 16 / 9) < 0.08:
                        info['aspect_ratio'] = '16:9 横屏'
                    elif abs(ratio - 9 / 16) < 0.08:
                        info['aspect_ratio'] = '9:16 竖屏'
                    elif abs(ratio - 4 / 3) < 0.08:
                        info['aspect_ratio'] = '4:3'
                    elif abs(ratio - 1.0) < 0.08:
                        info['aspect_ratio'] = '1:1 方屏'
                    elif ratio > 2.1:
                        info['aspect_ratio'] = f'{ratio:.2f}:1 宽银幕'
                    else:
                        info['aspect_ratio'] = f'{w}x{h} ({ratio:.2f}:1)'
                r_fps = st.get('r_frame_rate', '0/1')
                if '/' in r_fps:
                    num, den = r_fps.split('/', 1)
                    if float(den) > 0:
                        info['fps'] = round(float(num) / float(den), 2)
                break
    except Exception:
        pass
    return info


def detect_scene_cuts(video_path, duration=0.0, threshold=0.30):
    """用 ffmpeg 场景变化滤镜估算切镜时间点与平均镜头时长（ASL）"""
    result = {'cut_times_sec': [], 'estimated_shots': 1, 'estimated_asl_sec': round(duration, 2)}
    if not has_ffmpeg() or not os.path.exists(video_path):
        return result
    cmd = [
        'ffmpeg', '-i', video_path,
        '-vf', f"select='gt(scene,{threshold})',showinfo",
        '-f', 'null', '-'
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stderr_txt = res.stderr.decode('utf-8', errors='replace')
    times = []
    for m in re.finditer(r'pts_time:([0-9]+(?:\.[0-9]+)?)', stderr_txt):
        t = round(float(m.group(1)), 2)
        if not times or (t - times[-1]) >= 0.35:
            times.append(t)
    est_shots = len(times) + 1
    asl = round(duration / est_shots, 2) if duration > 0 and est_shots > 0 else 0.0
    result['cut_times_sec'] = times
    result['estimated_shots'] = est_shots
    result['estimated_asl_sec'] = asl
    return result


def _strip_letterbox_pil(im):
    """自动裁掉图像上下/左右纯黑信箱边（Letterbox/Pillarbox），避免黑边污染色板"""
    rgb = im.convert('RGB')
    w, h = rgb.size
    if w < 16 or h < 16:
        return rgb
    small = rgb.resize((64, 64))
    px = small.load()

    def row_is_black(y):
        return sum(px[x, y][0] + px[x, y][1] + px[x, y][2] for x in range(64)) / (64 * 3) < 12

    def col_is_black(x):
        return sum(px[x, y][0] + px[x, y][1] + px[x, y][2] for y in range(64)) / (64 * 3) < 12

    top = 0
    while top < 20 and row_is_black(top):
        top += 1
    bottom = 63
    while bottom > 43 and row_is_black(bottom):
        bottom -= 1
    left = 0
    while left < 20 and col_is_black(left):
        left += 1
    right = 63
    while right > 43 and col_is_black(right):
        right -= 1

    if top > 0 or bottom < 63 or left > 0 or right < 63:
        box = (
            int(left / 64 * w),
            int(top / 64 * h),
            max(int((right + 1) / 64 * w), int(left / 64 * w) + 4),
            max(int((bottom + 1) / 64 * h), int(top / 64 * h) + 4),
        )
        return rgb.crop(box)
    return rgb


def extract_palette_from_frames(frame_paths, top_k=6):
    """
    从代表帧统计客观主色调 Hex、高饱和点缀色候选（accent_candidates）与明暗/对比度特征。
    自动裁切黑边防止 Letterbox 污染主色；优先 Pillow，无 Pillow 时退化用 ffmpeg raw RGB。
    """
    bins = collections.Counter()
    accent_bins = collections.Counter()
    lum_values = []
    sat_values = []
    letterbox_cropped = False

    def accumulate_rgb(r, g, b):
        qr = min(255, (r // 16) * 16 + 8)
        qg = min(255, (g // 16) * 16 + 8)
        qb = min(255, (b // 16) * 16 + 8)
        bins[(qr, qg, qb)] += 1
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        lum_values.append(lum)
        mx, mn = max(r, g, b), min(r, g, b)
        sat = (mx - mn) / mx if mx > 0 else 0.0
        sat_values.append(sat)
        # 独立捕获高饱和、非死黑/非纯白的点缀色焦点（如红灯、金瞳、霓虹、亮衣饰）
        if sat >= 0.45 and 45 <= lum <= 225 and (mx - mn) >= 55:
            accent_bins[(qr, qg, qb)] += 1

    used_pil = False
    try:
        from PIL import Image
        used_pil = True
        for fp in frame_paths:
            if not os.path.exists(fp):
                continue
            with Image.open(fp) as im:
                orig_size = im.size
                cropped = _strip_letterbox_pil(im)
                if cropped.size != orig_size:
                    letterbox_cropped = True
                small = cropped.resize((64, 64))
                # 用 tobytes 遍历像素，规避 Pillow 14 移除 Image.getdata 的废弃警告
                raw = small.tobytes()
                for i in range(0, len(raw) - 2, 3):
                    accumulate_rgb(raw[i], raw[i + 1], raw[i + 2])
    except Exception:
        used_pil = False

    if not used_pil and has_ffmpeg():
        for fp in frame_paths:
            if not os.path.exists(fp):
                continue
            # 无 Pillow 时安全裁去上下 12% 避开常见黑边与字幕条
            cmd = [
                'ffmpeg', '-v', 'error', '-i', fp,
                '-vf', 'crop=iw:ih*0.76:0:ih*0.12,scale=48:48',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            raw = res.stdout
            for i in range(0, len(raw) - 2, 3):
                accumulate_rgb(raw[i], raw[i + 1], raw[i + 2])

    total = sum(bins.values()) or 1
    palette = []
    for (r, g, b), cnt in bins.most_common(top_k):
        palette.append({
            'hex': f'#{r:02X}{g:02X}{b:02X}',
            'rgb': [r, g, b],
            'ratio_pct': round(cnt * 100.0 / total, 1),
        })

    # 点缀色候选：剔除大面积背景主色（占比>=8%）并按 RGB 欧氏距离>=48 去重，精准抓出小面积高饱和焦点色
    dominant_rgbs = [tuple(p['rgb']) for p in palette if p['ratio_pct'] >= 8.0]
    accents = []
    picked_rgbs = []

    def _rgb_dist(c1, c2):
        return math.sqrt((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2)

    for (r, g, b), cnt in accent_bins.most_common(24):
        pct = round(cnt * 100.0 / total, 2)
        if pct >= 8.0:
            continue
        rgb = (r, g, b)
        if any(_rgb_dist(rgb, d) < 48 for d in dominant_rgbs):
            continue
        if any(_rgb_dist(rgb, p_rgb) < 48 for p_rgb in picked_rgbs):
            continue
        picked_rgbs.append(rgb)
        accents.append({
            'hex': f'#{r:02X}{g:02X}{b:02X}',
            'rgb': [r, g, b],
            'ratio_pct': pct,
        })
        if len(accents) >= 3:
            break

    avg_lum = round(sum(lum_values) / len(lum_values), 1) if lum_values else 0.0
    if lum_values:
        mean_l = sum(lum_values) / len(lum_values)
        std_lum = round(math.sqrt(sum((x - mean_l) ** 2 for x in lum_values) / len(lum_values)), 1)
    else:
        std_lum = 0.0
    avg_sat = round((sum(sat_values) / len(sat_values)) * 100.0, 1) if sat_values else 0.0

    tone_label = '暗调低照度' if avg_lum < 85 else ('高调明亮' if avg_lum > 165 else '中灰自然影调')
    contrast_label = '高反差戏剧光比' if std_lum >= 62 else ('低反差柔光' if std_lum <= 38 else '中等自然反差')
    sat_label = '高饱和浓郁色彩' if avg_sat >= 42 else ('低饱和克制/莫兰迪倾向' if avg_sat <= 22 else '自然中等饱和度')

    return {
        'letterbox_auto_cropped': letterbox_cropped,
        'palette_top': palette,
        'accent_candidates': accents,
        'avg_luminance_0_255': avg_lum,
        'luminance_std_contrast': std_lum,
        'avg_saturation_pct': avg_sat,
        'auto_impression': {
            'key_tone': tone_label,
            'contrast': contrast_label,
            'saturation': sat_label,
        },
    }


def distill_visual_frames(video_path, count=12, out_dir='./distill'):
    """
    V5.1.2 视觉画风蒸馏预处理：
    1. 探测分辨率/画幅/时长/帧率
    2. 在全片 4%~96% 区间均匀抽取 count 张代表帧
    3. 拼接全局视觉接触表 contact_sheet.jpg
    4. 自动裁黑边统计主色调 Hex + 高饱和点缀色 + 切镜/ASL 估算 -> visual_stats.json
    """
    if not has_ffmpeg():
        print("错误：未检测到 ffmpeg，请先安装 ffmpeg")
        sys.exit(1)
    os.makedirs(out_dir, exist_ok=True)
    info = probe_video_info(video_path)
    dur = info['duration'] if info['duration'] > 0 else 15.0
    count = max(4, min(24, int(count)))

    start_t = dur * 0.04
    end_t = dur * 0.96
    step = (end_t - start_t) / max(1, count - 1) if count > 1 else 0.0

    frame_paths = []
    frame_meta = []
    for i in range(count):
        t = round(start_t + i * step, 2)
        fname = f"D{i + 1:02d}_{int(t)//60:02d}m{t%60:05.2f}s.jpg"
        fpath = os.path.join(out_dir, fname)
        grab_single_frame(video_path, t, fpath)
        if os.path.exists(fpath):
            frame_paths.append(fpath)
            frame_meta.append({'index': i + 1, 'time_sec': t, 'file': fname})

    cols = 4 if count >= 8 else 3
    rows = math.ceil(len(frame_paths) / cols) if frame_paths else 1
    sheet_path = os.path.join(out_dir, 'contact_sheet.jpg')
    if frame_paths:
        list_txt = os.path.join(out_dir, '_frames_list.txt')
        with io.open(list_txt, 'w', encoding='utf-8') as f:
            for fp in frame_paths:
                # 使用相对文件名并转义单引号，防止含空格/引号路径失效
                safe_rel = os.path.basename(fp).replace("'", "'\\''")
                f.write(f"file '{safe_rel}'\n")
        cmd = [
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.basename(list_txt),
            '-vf', f'scale=420:-1,tile={cols}x{rows}:padding=6:color=black',
            '-frames:v', '1', '-q:v', '3', os.path.basename(sheet_path)
        ]
        subprocess.run(cmd, cwd=out_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            os.remove(list_txt)
        except OSError:
            pass

    color_stats = extract_palette_from_frames(frame_paths, top_k=6)
    pacing_stats = detect_scene_cuts(video_path, duration=dur)
    report = {
        'video': os.path.basename(video_path),
        'probe': info,
        'frames_extracted': len(frame_paths),
        'contact_sheet': os.path.basename(sheet_path) if os.path.exists(sheet_path) else '',
        'frames': frame_meta,
        'pacing_and_cuts': pacing_stats,
        'color_and_lighting_stats': color_stats,
    }
    stats_path = os.path.join(out_dir, 'visual_stats.json')
    io.open(stats_path, 'w', encoding='utf-8').write(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    )
    print(f"已完成视觉蒸馏抽帧：{len(frame_paths)} 帧 -> {out_dir}")
    print(f"全局接触表：{sheet_path}")
    print(f"客观色板/切镜统计：{stats_path}")
    return report


def extract_light_audio(video_path, out_audio_path):
    """提取 16kHz 单声道 32kbps 极轻音频，适合高精度 ASR 与声纹聚类"""
    cmd = [
        'ffmpeg', '-y', '-i', video_path,
        '-vn', '-ac', '1', '-ar', '16000', '-b:a', '32k',
        out_audio_path
    ]
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def grab_single_frame(video_path, sec, out_img_path):
    """在指定秒位抽取 1 张单帧，用于核验角色嘴型（闭嘴=内心独白OS）或确认说话人"""
    cmd = [
        'ffmpeg', '-y', '-ss', f"{sec:.3f}", '-i', video_path,
        '-frames:v', '1', '-q:v', '3',
        out_img_path
    ]
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def crop_subtitle_strip(video_path, out_video_path, fps=4):
    """仅保留画面底部 28% 字幕区域并降帧至 4fps（短剧最快 0.25s 闪句也能 100% 捕获，体积缩小 90%）"""
    vf = f"fps={fps},crop=iw:ih*0.28:0:ih*0.72"
    cmd = [
        'ffmpeg', '-y', '-i', video_path,
        '-vf', vf, '-an', '-c:v', 'libx264', '-crf', '28', '-preset', 'veryfast',
        out_video_path
    ]
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def sanitize_filename(text, max_len=16):
    cleaned = re.sub(r'[\\/:*?"<>|\s\[\]【】()（）,，。！？!?.…]', '', text)
    return cleaned[:max_len] if cleaned else 'line'


def bind_frames_to_subtitles(video_path, sub_path, out_dir):
    """
    通道 B（直接发视频）核心武器：
    读取 SRT/VTT/JSON 中每一句台词的起止时间码，在每句台词正中间 (start+end)/2 抽取 1 张画面帧，
    并生成一份《逐句时间码-画面帧对位索引表.md》，彻底杜绝跨句盲猜说话人！
    """
    if not has_ffmpeg():
        print("错误：未检测到 ffmpeg，请先安装 ffmpeg")
        sys.exit(1)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import srt_to_script as s2s

    raw = io.open(sub_path, encoding='utf-8', errors='replace').read()
    items = s2s.dedup_rolling(s2s.parse_input(raw, sub_path))
    if not items:
        print(f"未在 {sub_path} 中解析到字幕行")
        sys.exit(1)

    os.makedirs(out_dir, exist_ok=True)
    md_lines = [
        '# 逐句台词 1:1 画面中点绑定表（通道 B 防乱人核验表）',
        '',
        '| 句号 | 起止时间码 | 抽帧中点秒 | 台词内容 | 绑定画面帧文件 | 画面角色与嘴型核验（张嘴对白 / 闭嘴OS） |',
        '|---|---|---|---|---|---|',
    ]
    for idx, (s, e, content) in enumerate(items, 1):
        mid = (s + e) / 2.0
        safe_txt = sanitize_filename(content)
        img_name = f"L{idx:03d}_{int(mid)//60:02d}m{mid%60:05.2f}s_{safe_txt}.jpg"
        img_path = os.path.join(out_dir, img_name)
        grab_single_frame(video_path, mid, img_path)
        md_lines.append(
            f"| {idx} | {s2s.fmt(s)}-{s2s.fmt(e)} | {mid:.2f}s | {content} | `{img_name}` | 待填（看图锁死角色+张闭嘴） |"
        )
    index_md_path = os.path.join(out_dir, 'frame_binding_index.md')
    io.open(index_md_path, 'w', encoding='utf-8').write('\n'.join(md_lines) + '\n')
    print(f"已按逐句中点完成 {len(items)} 句台词的 1:1 画面抽帧绑定 -> {out_dir}")
    print(f"对位索引表：{index_md_path}")


def batch_extract_audio(in_dir, out_dir):
    if not has_ffmpeg():
        print("错误：未检测到 ffmpeg，请先安装 ffmpeg")
        sys.exit(1)
    os.makedirs(out_dir, exist_ok=True)
    files = sorted([
        f for f in os.listdir(in_dir)
        if f.lower().endswith(VIDEO_EXTS)
    ])
    if not files:
        print(f"未在 {in_dir} 找到视频文件")
        return
    for idx, fname in enumerate(files, 1):
        in_p = os.path.join(in_dir, fname)
        stem = os.path.splitext(fname)[0]
        out_p = os.path.join(out_dir, f"{stem}_16k.mp3")
        res = extract_light_audio(in_p, out_p)
        status = "OK" if res.returncode == 0 else "FAIL"
        print(f"[{idx}/{len(files)}] {fname} -> {os.path.basename(out_p)} [{status}]")


def selftest():
    assert callable(extract_light_audio)
    assert callable(grab_single_frame)
    assert callable(crop_subtitle_strip)
    assert callable(bind_frames_to_subtitles)
    assert callable(distill_visual_frames)
    assert callable(probe_video_info)
    assert callable(extract_palette_from_frames)
    assert callable(detect_scene_cuts)
    assert sanitize_filename("瑶瑶，守好家！") == "瑶瑶守好家"
    empty_stats = extract_palette_from_frames([])
    assert 'palette_top' in empty_stats and 'accent_candidates' in empty_stats
    print(f"selftest OK (ffmpeg: {has_ffmpeg()}, ffprobe: {has_ffprobe()})")


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest()
        sys.exit(0)
    if '--distill-frames' in sys.argv:
        vp = _need_arg('--distill-frames')
        cnt_s = _need_arg('--count')
        cnt = int(cnt_s) if cnt_s else 12
        out_d = _need_arg('--out-dir') or './distill'
        distill_visual_frames(vp, count=cnt, out_dir=out_d)
    elif '--bind-frames' in sys.argv:
        vp = _need_arg('--bind-frames')
        sp = _need_arg('--bind-frames', offset=2)
        out_d = _need_arg('--out-dir') or './line_frames'
        bind_frames_to_subtitles(vp, sp, out_d)
    elif '--audio-dir' in sys.argv:
        in_d = _need_arg('--audio-dir')
        out_d = _need_arg('--out-dir') or os.path.join(in_d, 'audio_16k')
        batch_extract_audio(in_d, out_d)
    elif '--grab-frame' in sys.argv:
        vp = _need_arg('--grab-frame')
        sec_s = _need_arg('--time')
        sec = float(sec_s) if sec_s else 1.0
        out_img = _need_arg('--out') or 'frame_check.jpg'
        grab_single_frame(vp, sec, out_img)
        print(f"已抽取第 {sec}s 关键帧 -> {out_img}")
    elif '--crop-sub' in sys.argv:
        vp = _need_arg('--crop-sub')
        out_v = _need_arg('--out') or 'sub_strip.mp4'
        crop_subtitle_strip(vp, out_v)
        print(f"已生成 4fps 底部字幕带 -> {out_v}")
    else:
        print(__doc__)
