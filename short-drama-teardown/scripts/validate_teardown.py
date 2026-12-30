# -*- coding: utf-8 -*-
"""
validate_teardown.py — 短剧拉片 V5.1.2 出稿前 L3 自动质检门禁（TD1~TD10）
用途：
  - TD1（轨道完整性）：按 mode (dual / visual / script) 校验必填区块非空（视觉轨道必含 visual_dna 与 shots；剧本轨道必含 script_scenes）。
  - TD2（色板 Hex 合法性）：visual_dna.palette 至少含 3 个色块且全部为合法 #RRGGBB。
  - TD3（视觉蒸馏去玄学）：仅视觉轨道下扫描 visual_dna、character_designs 与 shots 全部文本字段，禁止抽象虚词。
  - TD4（画风包与剧情解耦）：visual_dna.prompt_kit 中严禁残留原作具体角色名（characters + character_designs）与专有道具名。
  - TD5（复用包完备性）：visual_dna.prompt_kit 必含 video_style_prefix 与 negative_prompt。
  - TD6（逐镜时间码连续性）：shots 时间码必须合法、不倒挂、相邻镜头首尾连续（空洞 > 0.5s 判 FAIL）。
  - TD7（人物防分裂）：shots/script 中严禁出现未建档临时外貌代称。
  - TD8（剧本双表闭合）：script 模式下 characters、script_scenes、transcript 齐备（缺 transcript 判 FAIL），skeleton 建议齐备。
  - TD9（剧本精细度与防压缩）：script_scenes 对有效对白还原率 >= 80% 逐字稿、逐字内容覆盖（仅统计去标点后 >= 2 字的台词，避免单字台词误伤）、每场含出场人物栏与充足 △ 动作行。
  - TD10（主要角色人物设计）：dual/visual 模式下 character_designs 必含主要角色档案、合法角色色板 Hex 与成品定妆提示词（缺档案即 FAIL），且角色卡 name 必须与 characters 人物表一致。

字段契约见 references/data-schema.md。

用法：
  python validate_teardown.py <data.json> [--mode dual|visual|script]
  python validate_teardown.py --selftest
"""
import io
import json
import re
import sys

HEX_RE = re.compile(r'^#[0-9A-Fa-f]{6}$')
TC_RE = re.compile(r'(\d{2}):(\d{2})(?:\.(\d+))?\s*[-~]\s*(\d{2}):(\d{2})(?:\.(\d+))?')
TC_GAP_TOL = 0.5  # 相邻镜头允许的取整误差（秒），超过即视为漏镜空洞
ALLOWED_MODES = ('dual', 'visual', 'script')

SLOP_TERMS = [
    '氛围感拉满', '电影感十足', '电影感拉满', '高级感', '运镜丝滑',
    '这里拍得很好', '这里很震撼', '张力拉满', '压迫感拉满', '宿命感', '破碎感',
    '绝世容颜', '霸气侧漏', '仙气飘飘',
]

SPLIT_ALIAS_PATTERNS = [
    r'灰衣女子', r'金眼女子', r'白衣女子', r'黑衣男子', r'神秘女子', r'某成员',
]

PROP_SPLIT_RE = re.compile(r'[、,，;；/｜\n]+')
NON_WORD_RE = re.compile(r'[^\u4e00-\u9fffA-Za-z0-9]+')


def _to_sec(mm, ss, frac=None):
    base = int(mm) * 60 + int(ss)
    if frac:
        base += float('0.' + frac)
    return base


def _extract_core_names(characters):
    names = []
    for c in characters or []:
        raw = str(c.get('name', '')).strip()
        if not raw:
            continue
        base = re.split(r'[（(]', raw)[0].strip()
        if len(base) >= 2:
            names.append(base)
    return names


def _extract_prop_names(character_designs, characters):
    """提取角色专属道具名，用于 TD4 画风包解耦扫描（拆开顿号/逗号并列项）"""
    props = set()
    sources = []
    for c in character_designs or []:
        sources.append(c.get('props', ''))
    for c in characters or []:
        sources.append(c.get('props', ''))
    for src in sources:
        for tok in PROP_SPLIT_RE.split(str(src or '')):
            tok = tok.strip()
            if len(tok) >= 2 and tok != '〔空〕':
                props.add(tok)
    return sorted(props)


def _norm_text(s):
    return NON_WORD_RE.sub('', str(s or ''))


def validate_data(data: dict, mode: str = 'dual') -> dict:
    if mode not in ALLOWED_MODES:
        raise ValueError(f"不支持的 mode：{mode!r}（仅允许 {' / '.join(ALLOWED_MODES)}）")
    findings = []

    def add(code, level, msg, fix):
        findings.append({'code': code, 'level': level, 'message': msg, 'fix': fix})

    need_visual = mode in ('dual', 'visual')
    need_script = mode in ('dual', 'script')

    vd = data.get('visual_dna') or {}
    cd = data.get('character_designs') or []
    shots = data.get('shots') or []
    chars = data.get('characters') or []
    scenes = data.get('script_scenes') or []
    skeleton = data.get('skeleton') or {}
    transcript = data.get('transcript') or []
    segments = data.get('segments') or []

    # TD1: 轨道完整性（严格按 mode 隔离，视觉轨道缺失不误伤 script 模式）
    if need_visual and not vd:
        add('TD1', 'FAIL', 'visual_dna 缺失（未产出《视频视觉与画风蒸馏卡》）', '按 references/visual-distillation-template.md 补齐 visual_dna 字段。')
    if need_visual and not shots:
        add('TD1', 'FAIL', 'shots 缺失（未产出《一镜一镜分镜与视频提示词反推表》）', '按 references/shot-prompt-template.md 补齐 shots 后再交付。')
    if need_script and not scenes:
        add('TD1', 'FAIL', 'script_scenes 缺失（未产出《深度还原剧本》）', '按 references/script-restoration-template.md 补齐 script_scenes。')

    # TD2: 色板 Hex 合法性（仅视觉轨道）
    if need_visual and vd:
        palette = vd.get('palette') or []
        if len(palette) < 3:
            add('TD2', 'FAIL', f'visual_dna.palette 仅 {len(palette)} 色，不足 60/30/10 三色基线', '至少提供主色/辅色/点缀色 3 组色板数据。')
        bad_hex = [p.get('hex') for p in palette if not HEX_RE.match(str(p.get('hex', '')).strip())]
        if bad_hex:
            add('TD2', 'FAIL', f'色板存在非法 Hex 值：{bad_hex}', '所有色值须为标准 6 位十六进制格式（如 #1E262E）。')

    # TD3: 视觉蒸馏、角色设计与分镜去玄学（模式隔离：仅视觉轨道扫描）
    if need_visual:
        slop_hits = []
        if vd:
            vd_text = json.dumps(vd, ensure_ascii=False)
            for term in SLOP_TERMS:
                if term in vd_text:
                    slop_hits.append(f'visual_dna:{term}')
        for c in cd:
            c_txt = json.dumps(c, ensure_ascii=False)
            for term in SLOP_TERMS:
                if term in c_txt:
                    slop_hits.append(f"char_design:{c.get('name', '?')}:{term}")
        for s in shots:
            # 扫描分镜全部文本字段（不含 ID/时间码），覆盖 action / lighting / audio / prompt
            s_txt = ' '.join(str(v) for k, v in s.items() if k not in ('shot_id', 'timecode'))
            for term in SLOP_TERMS:
                if term in s_txt:
                    slop_hits.append(f"{s.get('shot_id', '?')}:{term}")
        for seg in segments:
            seg_txt = str(seg.get('prompt', ''))
            for term in SLOP_TERMS:
                if term in seg_txt:
                    slop_hits.append(f"segment:{seg.get('title', '?')}:{term}")
        if slop_hits:
            add('TD3', 'FAIL', f'命中 {len(slop_hits)} 处不可执行的抽象虚词：{slop_hits[:6]}', '全部替换为色温(K)、光比、焦段、材质、服装结构或可见物理动作。')

    # TD4: 画风蒸馏包与原作剧情解耦（角色名 + 专有道具名）
    kit = vd.get('prompt_kit') or {}
    if need_visual and kit:
        kit_text = '\n'.join(str(v) for v in kit.values())
        leak_names = list(dict.fromkeys(_extract_core_names(chars) + _extract_core_names(cd)))
        leaked = [nm for nm in leak_names if nm in kit_text]
        leaked_props = [p for p in _extract_prop_names(cd, chars) if p in kit_text]
        if leaked or leaked_props:
            add(
                'TD4', 'FAIL',
                f'一键复用画风包 prompt_kit 中残留原作角色名：{leaked} 或专有道具名：{leaked_props}',
                '彻底剥离原作人名与专有道具名，改为通用画风描述；角色专属定妆词与道具归入 character_designs。'
            )

    # TD5: 复用包完备性
    if need_visual and vd:
        if not kit.get('video_style_prefix') or not kit.get('negative_prompt'):
            add('TD5', 'FAIL', 'prompt_kit 缺少 video_style_prefix 或 negative_prompt', '补齐视频全局画风前缀与负面防漂移提示词。')
        if not kit.get('character_img_template') or not kit.get('scene_img_template'):
            add('TD5', 'WARN', 'prompt_kit 缺少角色或场景生图画风母版', '建议补齐 character_img_template 与 scene_img_template。')

    # TD6: 逐镜时间码连续性（合法 + 不倒挂 + 首尾连续，空洞 > 0.5s 判 FAIL）
    prev_end = -1.0
    prev_id = None
    for s in shots:
        tc = str(s.get('timecode', ''))
        m = TC_RE.search(tc)
        if not m:
            add('TD6', 'FAIL', f"{s.get('shot_id', '?')} 时间码格式异常：{tc}", '统一使用 MM:SS-MM:SS 格式（如 00:00-00:03）。')
            prev_end = -1.0  # 链式校验断点，避免对后续镜头产生级联假空洞
            prev_id = s.get('shot_id', '?')
            continue
        st = _to_sec(m.group(1), m.group(2), m.group(3))
        ed = _to_sec(m.group(4), m.group(5), m.group(6))
        if ed < st:
            add('TD6', 'FAIL', f"{s.get('shot_id', '?')} 时间码结束早于开始：{tc}", '修正起止时间码。')
            prev_end = -1.0  # 倒挂时间码不可作为下一镜的参照点
            prev_id = s.get('shot_id', '?')
            continue
        if prev_end >= 0 and st + 0.05 < prev_end:
            add('TD6', 'FAIL', f"{s.get('shot_id', '?')} 时间码倒挂（{tc} 早于前镜结束 {prev_end:.2f}s）", '按时间顺序校对镜头起止秒位。')
        elif prev_end >= 0 and st - prev_end > TC_GAP_TOL:
            add('TD6', 'FAIL', f"{s.get('shot_id', '?')} 与 {prev_id} 之间时间码空洞 {st - prev_end:.2f}s（{prev_end:.2f}s → {st:.2f}s），疑似漏镜", '按分镜铁律补齐漏掉的镜头，使相邻镜头首尾时间码连续。')
        prev_end = ed
        prev_id = s.get('shot_id', '?')

    # TD7: 防人物分裂代称
    check_blob = json.dumps({'shots': shots, 'script_scenes': scenes, 'transcript': transcript}, ensure_ascii=False)
    alias_hits = [pat for pat in SPLIT_ALIAS_PATTERNS if re.search(pat, check_blob)]
    if alias_hits:
        add('TD7', 'FAIL', f'正文中残留未建档临时外貌代称：{alias_hits}', '全部替换为《唯一出场人物锁定表》的标准角色名。')

    # TD8: 剧本轨道闭环检查
    if need_script:
        if not chars:
            add('TD8', 'FAIL', '缺少《唯一出场人物锁定表》(characters)', '补齐全集唯一人物表后再交付。')
        if not skeleton or not skeleton.get('formula'):
            add('TD8', 'WARN', '缺少《叙事骨架分析卡》结构公式 (skeleton.formula)', '补齐 skeleton.formula。')
        if not transcript:
            add('TD8', 'FAIL', '缺少《逐句绑定逐字稿》(transcript)，无法执行 TD9 还原率与逐字覆盖校验', '补齐 L1+L2 逐字稿（只放真实台词行，预警锚点不入数组）。')

    # TD9: 剧本还原精细度与防压缩门禁
    if need_script and scenes:
        # 剔除 srt_to_script.py 生成的时间断层/片头空白预警锚点，避免分母虚高
        real_transcript = [
            t for t in transcript
            if str(t.get('index', '')).strip() != '⚠️'
            and not str(t.get('text', '')).startswith('〔')
        ]
        if len(real_transcript) < len(transcript):
            add('TD9', 'WARN', f'transcript 含 {len(transcript) - len(real_transcript)} 条时间断层预警锚点，已自动排除出还原率分母', '预警锚点仅作人工复核，不应写入 transcript 数组（见 references/data-schema.md §七）。')
        if transcript and not real_transcript:
            add('TD9', 'FAIL', 'transcript 无有效台词行（仅含预警锚点或空文本），无法校验 80% 还原率与逐字覆盖', 'transcript 只保留真实台词行，预警锚点放入人工复核记录。')
        dlg_cnt = 0
        act_cnt = 0
        missing_cast = []
        script_dlg_norm = []
        for idx, sc in enumerate(scenes, 1):
            if not sc.get('characters'):
                missing_cast.append(sc.get('header', f'第{idx}场'))
            for b in sc.get('blocks') or []:
                if b.get('type') == 'action':
                    act_cnt += 1
                elif b.get('type') == 'dialogue':
                    dlg_cnt += 1
                    script_dlg_norm.append(_norm_text(b.get('text', '')))
        if real_transcript and dlg_cnt < int(len(real_transcript) * 0.8):
            add(
                'TD9', 'FAIL',
                f'剧本对白被过度压缩：逐字稿有 {len(real_transcript)} 句，但 script_scenes 仅还原 {dlg_cnt} 句对白（低于 80% 下限）',
                '严禁将多句台词合并成概要，必须按逐字稿完整逐句还原每句对白与 OS/VO。'
            )
        # 逐字内容覆盖校验：仅统计去标点后 >= 2 字的台词（单字台词如「嗯/滚/走」无法做内容改写判定，
        # 不参与覆盖率分母，避免 100% 逐字还原的稿子被单字台词拉低误杀）；限定句必须能在剧本对白串中找到
        if real_transcript and script_dlg_norm:
            script_blob = ''.join(script_dlg_norm)
            eligible = [n for n in (_norm_text(t.get('text', '')) for t in real_transcript) if len(n) >= 2]
            if eligible:
                covered = sum(1 for n in eligible if n in script_blob)
                ratio = covered / len(eligible)
                if ratio < 0.8:
                    add(
                        'TD9', 'FAIL',
                        f'剧本逐字内容覆盖率仅 {ratio * 100:.0f}%（命中 {covered}/{len(eligible)} 句，{len(eligible) - covered} 句未在剧本对白中找到），疑似梗概化改写',
                        '按逐字稿原句还原对白，仅允许正字纠偏，不得改写或省略台词内容。'
                    )
        if act_cnt < len(scenes) * 2:
            add(
                'TD9', 'WARN',
                f'剧本 △ 动作调度偏简略（共 {len(scenes)} 场仅 {act_cnt} 条 △ 动作行，建议每场 >= 2 条）',
                '补足人物站位、微表情、视线、肢体动作与关键声效/转场 △ 行。'
            )
        if missing_cast:
            add(
                'TD9', 'WARN',
                f'部分场次缺少出场人物栏 (characters)：{missing_cast[:3]}',
                '为每场补齐 characters 字段，便于一键复制完整标准剧本。'
            )

    # TD10: 主要角色深度人物设计门禁（缺档案升为 FAIL）
    if need_visual:
        if not cd:
            add('TD10', 'FAIL', '缺少《主要角色深度人物设计卡》(character_designs)', '按 references/character-design-template.md 补齐主要角色设计卡与定妆生图提示词。')
        else:
            for c in cd:
                cname = c.get('name', '未命名角色')
                if not str(c.get('name', '')).strip():
                    add('TD10', 'FAIL', '角色设计卡缺少 name 字段', '补齐唯一标准角色名，与《唯一出场人物锁定表》一致。')
                if not c.get('design_prompt'):
                    add('TD10', 'FAIL', f'角色设计卡 [{cname}] 缺少成品定妆生图提示词 (design_prompt)', '补齐可直接投喂生图模型的 design_prompt。')
                cpal = c.get('palette') or []
                bad_ch = [p.get('hex') for p in cpal if not HEX_RE.match(str(p.get('hex', '')).strip())]
                if bad_ch:
                    add('TD10', 'FAIL', f'角色设计卡 [{cname}] 色板存在非法 Hex：{bad_ch}', '修正为标准 #RRGGBB 格式。')
                if len(cpal) < 2:
                    add('TD10', 'WARN', f'角色设计卡 [{cname}] 专属色板不足 2 色', '按角色设计模板补齐 2~3 色专属 Hex 色板。')
            # 角色卡与人物锁定表一致性（data-schema §四：name 必须与 characters[].name 一致）
            char_names = _extract_core_names(chars)
            if char_names:
                design_names = _extract_core_names(cd)
                unknown = [n for n in design_names if n not in char_names]
                if unknown:
                    add(
                        'TD10', 'FAIL',
                        f'角色设计卡名称与《唯一出场人物锁定表》不一致：{unknown}',
                        '统一为 characters[].name 的同一核心名（可带括号别名），不得自造角色名。'
                    )

    fails = sum(1 for f in findings if f['level'] == 'FAIL')
    warns = sum(1 for f in findings if f['level'] == 'WARN')
    status = 'PASS' if fails == 0 else 'FAIL'
    return {
        'status': status,
        'mode': mode,
        'fail_count': fails,
        'warn_count': warns,
        'findings': findings,
    }


def selftest():
    bad = {
        'characters': [{'name': '涂山瑶（老祖宗）', 'props': '青竹盲杖'}],
        'visual_dna': {
            'palette': [{'hex': 'NOT_HEX'}],
            'one_line_vibe': '氛围感拉满，高级感十足',
            'prompt_kit': {'video_style_prefix': '给涂山瑶用的暗调画风，青竹盲杖反光'},
        },
        'character_designs': [
            {'name': '涂山瑶', 'palette': [{'hex': 'BAD'}], 'face_hair': '绝世容颜'},
        ],
        'shots': [
            {'shot_id': 'S01', 'timecode': '00:00-00:08', 'prompt': '灰衣女子走来，运镜丝滑'},
            {'shot_id': 'S02', 'timecode': '00:02-00:04', 'prompt': '特写'},
        ],
        'script_scenes': [{'header': '第1场', 'blocks': []}],
        'skeleton': {'formula': '测试'},
        'transcript': [{'index': i} for i in range(1, 6)],
    }
    r_bad = validate_data(bad, mode='dual')
    codes = {f['code'] for f in r_bad['findings']}
    expected = {'TD2', 'TD3', 'TD4', 'TD5', 'TD6', 'TD7', 'TD9', 'TD10'}
    assert r_bad['status'] == 'FAIL' and expected.issubset(codes), f'Red-light failed: {codes}'
    assert '青竹盲杖' in next(f['message'] for f in r_bad['findings'] if f['code'] == 'TD4'), 'TD4 未抓到专有道具名'

    good = {
        'characters': [{'name': '林晚（主治医师）', 'props': '银色听诊器'}],
        'visual_dna': {
            'one_line_vibe': '16:9 暗调冷青灰电影写实感，1:5 侧逆光',
            'palette': [
                {'hex': '#1E262E', 'role': '主色'},
                {'hex': '#D8CFC2', 'role': '辅色'},
                {'hex': '#D93829', 'role': '点缀色'},
            ],
            'prompt_kit': {
                'video_style_prefix': '16:9 暗调冷青灰实拍电影感，1:5 侧逆光，50mm 浅景深。',
                'character_img_template': '电影实拍质感，真实皮肤纹理，冷青灰侧光。',
                'scene_img_template': '纯无人场景空镜，冷青灰主调，潮湿反光地面。',
                'negative_prompt': '禁止塑料磨皮、高饱和糖水色。',
            },
        },
        'character_designs': [
            {
                'name': '林晚（主治医师）',
                'role_tag': '核心女主',
                'archetype': '冷静克制急诊医师',
                'palette': [{'hex': '#E8ECEF', 'name': '白大褂'}, {'hex': '#2A3B4C', 'name': '深蓝内搭'}],
                'face_hair': '低马尾黑发、淡妆微带黑眼圈',
                'costume': '挺括纯棉白大褂内搭深蓝洗手衣',
                'props': '银色听诊器、胸牌',
                'variants': '常态 / 手术室口罩态',
                'voice_acting': '低沉干脆女声，说话语速利落',
                'design_prompt': '电影实拍剧照质感，青年女医师穿纯棉白大褂配深蓝洗手衣，低马尾黑发，脖挂听诊器，冷白医院走廊侧光，真实皮肤纹理无磨皮。',
            }
        ],
        'shots': [
            {'shot_id': 'S01', 'timecode': '00:00-00:03', 'prompt': '16:9 特写缓慢推镜，@林晚 低头看病历。'},
            {'shot_id': 'S02', 'timecode': '00:03-00:06', 'prompt': '16:9 近景硬切，@林晚 抬头直视前方。'},
        ],
        'script_scenes': [{'header': '第1场', 'characters': '林晚', 'blocks': [{'type': 'action', 'text': '急诊室走廊灯光冷白。'}, {'type': 'dialogue', 'speaker': '林晚', 'direction': '快步走来', 'text': '快准备。'}, {'type': 'action', 'text': '林晚推开抢救室大门。'}]}],
        'skeleton': {'formula': '3场戏快节奏推进'},
        'transcript': [{'index': 1, 'timecode': '00:01-00:03', 'text': '快准备。'}],
    }
    r_good = validate_data(good, mode='dual')
    assert r_good['status'] == 'PASS' and r_good['warn_count'] == 0, f'Green-light failed: {r_good}'
    r_vis = validate_data({'visual_dna': good['visual_dna'], 'character_designs': good['character_designs'], 'shots': good['shots']}, mode='visual')
    assert r_vis['status'] == 'PASS' and r_vis['warn_count'] == 0, f'Visual-only failed: {r_vis}'
    r_scr = validate_data({k: good[k] for k in ('characters', 'script_scenes', 'skeleton', 'transcript')}, mode='script')
    assert r_scr['status'] == 'PASS' and r_scr['warn_count'] == 0, f'Script-only failed: {r_scr}'

    # 模式隔离回归：script 模式下残留含虚词的 visual_dna 不得误报 FAIL
    leaky = dict(good)
    leaky['visual_dna'] = dict(good['visual_dna'], one_line_vibe='氛围感拉满，高级感十足')
    r_iso = validate_data(leaky, mode='script')
    assert r_iso['status'] == 'PASS' and not any(f['code'] == 'TD3' for f in r_iso['findings']), f'TD3 模式隔离失败: {r_iso}'

    # 连续性回归：镜头空洞 > 0.5s 必须 FAIL
    gap = json.loads(json.dumps(good))
    gap['shots'][1]['timecode'] = '00:10-00:12'
    r_gap = validate_data(gap, mode='visual')
    assert any(f['code'] == 'TD6' and f['level'] == 'FAIL' and '空洞' in f['message'] for f in r_gap['findings']), 'TD6 未抓到时间码空洞'

    # TD10 回归：dual/visual 缺角色设计卡必须 FAIL
    nocd = {k: v for k, v in good.items() if k != 'character_designs'}
    r_nocd = validate_data(nocd, mode='dual')
    assert any(f['code'] == 'TD10' and f['level'] == 'FAIL' for f in r_nocd['findings']), 'TD10 未把缺角色设计卡判 FAIL'

    # TD9 回归：预警锚点不虚高分母（5 条真实台词 + 2 条预警锚点，剧本还原 5 句应 PASS）
    anchors = json.loads(json.dumps(good))
    anchors['transcript'] = [{'index': i, 'text': f'第{i}句台词'} for i in range(1, 6)] + [
        {'index': '⚠️', 'text': '〔时间断层 4.5s〕'}, {'index': '⚠️', 'text': '〔片头空白 3.2s〕'}
    ]
    anchors['script_scenes'] = [{'header': '第1场', 'characters': '林晚', 'blocks': (
        [{'type': 'action', 'text': '走廊灯亮。'}] +
        [{'type': 'dialogue', 'speaker': '林晚', 'text': f'第{i}句台词'} for i in range(1, 6)] +
        [{'type': 'action', 'text': '林晚转身。'}]
    )}]
    r_anchor = validate_data(anchors, mode='script')
    assert r_anchor['status'] == 'PASS', f'TD9 预警锚点误伤分母: {r_anchor}'

    # 逐字内容覆盖回归：改写台词应被 TD9 抓到
    rewritten = json.loads(json.dumps(good))
    rewritten['script_scenes'][0]['blocks'][1]['text'] = '马上推进抢救流程。'
    r_rw = validate_data(rewritten, mode='script')
    assert any(f['code'] == 'TD9' and f['level'] == 'FAIL' and '覆盖率' in f['message'] for f in r_rw['findings']), 'TD9 未抓到逐字改写'

    # 非法 mode 必须抛错，不能静默跳过全部检查
    for bad_mode in ('Dual', 'dualx', ''):
        try:
            validate_data(good, mode=bad_mode)
            raise AssertionError(f'非法 mode {bad_mode!r} 未被拒绝')
        except ValueError:
            pass

    # 门禁闭环：dual/visual 缺 shots 必须 FAIL（TD1）
    noshots = {k: v for k, v in good.items() if k != 'shots'}
    r_noshots = validate_data(noshots, mode='dual')
    assert any(f['code'] == 'TD1' and f['level'] == 'FAIL' and 'shots' in f['message'] for f in r_noshots['findings']), 'TD1 未拦住缺 shots'

    # 门禁闭环：script 缺 transcript 必须 FAIL（TD8），仅剩预警锚点也必须 FAIL（TD9）
    notrans = {k: v for k, v in good.items() if k != 'transcript'}
    r_notrans = validate_data(notrans, mode='script')
    assert any(f['code'] == 'TD8' and f['level'] == 'FAIL' for f in r_notrans['findings']), 'TD8 未把缺 transcript 判 FAIL'
    only_anchor = json.loads(json.dumps(good))
    only_anchor['transcript'] = [{'index': '⚠️', 'text': '〔时间断层 4.5s〕'}]
    r_only_anchor = validate_data(only_anchor, mode='script')
    assert any(f['code'] == 'TD9' and f['level'] == 'FAIL' for f in r_only_anchor['findings']), 'TD9 未拦住仅含预警锚点的 transcript'

    # TD4 回归：visual 单轨无 characters 时，仍须从 character_designs 提取角色名解耦
    vis_leak = {k: json.loads(json.dumps(good[k])) for k in ('visual_dna', 'character_designs', 'shots')}
    vis_leak['visual_dna']['prompt_kit']['video_style_prefix'] += ' 林晚站在雨里。'
    r_vleak = validate_data(vis_leak, mode='visual')
    assert any(f['code'] == 'TD4' and f['level'] == 'FAIL' and '林晚' in f['message'] for f in r_vleak['findings']), 'TD4 visual 单轨未抓到角色设计卡角色名残留'

    # TD9 回归：单字台词不拉低覆盖率分母（逐字 100% 还原应 PASS）
    single = {
        'characters': [{'name': '林晚'}],
        'skeleton': {'formula': '1场戏'},
        'transcript': [
            {'index': 1, 'text': '嗯'}, {'index': 2, 'text': '滚'}, {'index': 3, 'text': '走'},
            {'index': 4, 'text': '快准备手术。'}, {'index': 5, 'text': '灯打开。'},
        ],
        'script_scenes': [{'header': '第1场', 'characters': '林晚', 'blocks': (
            [{'type': 'action', 'text': '走廊灯亮。'}] +
            [{'type': 'dialogue', 'speaker': '林晚', 'text': t['text']} for t in (
                {'text': '嗯'}, {'text': '滚'}, {'text': '走'}, {'text': '快准备手术。'}, {'text': '灯打开。'}
            )] +
            [{'type': 'action', 'text': '林晚转身。'}]
        )}],
    }
    r_single = validate_data(single, mode='script')
    assert r_single['status'] == 'PASS', f'TD9 单字台词误杀: {r_single}'

    # TD10 回归：角色设计卡名称必须与人物表一致
    misname = json.loads(json.dumps(good))
    misname['character_designs'][0]['name'] = '完全不同的人'
    r_mis = validate_data(misname, mode='dual')
    assert any(f['code'] == 'TD10' and f['level'] == 'FAIL' and '不一致' in f['message'] for f in r_mis['findings']), 'TD10 未校验角色卡与人物表一致性'

    # TD6 回归：时间码格式异常必须 FAIL，且不得对后续镜头级联误报空洞
    badtc = json.loads(json.dumps(good))
    badtc['shots'] = [
        {'shot_id': 'S01', 'timecode': '2秒左右', 'prompt': 'a'},
        {'shot_id': 'S02', 'timecode': '00:05-00:07', 'prompt': 'b'},
    ]
    r_btc = validate_data(badtc, mode='visual')
    tc_findings = [f for f in r_btc['findings'] if f['code'] == 'TD6']
    assert any(f['level'] == 'FAIL' and '格式异常' in f['message'] for f in tc_findings), 'TD6 未把时间码格式异常判 FAIL'
    assert not any('空洞' in f['message'] for f in tc_findings), f'TD6 对后续镜头级联误报空洞: {tc_findings}'

    print('selftest OK (red-light + 12 项回归：TD4道具/角色名·TD6空洞/格式·TD10角色卡/一致性·TD3隔离·TD9锚点/逐字/单字台词·mode白名单·shots/transcript必填 全过；三模式绿灯 0 FAIL / 0 WARN)')


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest()
        sys.exit(0)
    mode = 'dual'
    if '--mode' in sys.argv:
        mi = sys.argv.index('--mode')
        if mi + 1 >= len(sys.argv) or sys.argv[mi + 1].startswith('--'):
            print('错误：参数 --mode 缺少取值（仅支持 dual|visual|script）', file=sys.stderr)
            sys.exit(2)
        mode = sys.argv[mi + 1]
    if mode not in ALLOWED_MODES:
        print(f"错误：--mode 仅支持 {' / '.join(ALLOWED_MODES)}，收到 {mode!r}", file=sys.stderr)
        sys.exit(2)
    args = [
        a for i, a in enumerate(sys.argv[1:])
        if not a.startswith('--') and (i == 0 or sys.argv[i] != '--mode')
    ]
    if not args:
        print(__doc__)
        sys.exit(2)
    data = json.loads(io.open(args[0], encoding='utf-8').read())
    res = validate_data(data, mode=mode)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res['status'] == 'PASS' else 1)
