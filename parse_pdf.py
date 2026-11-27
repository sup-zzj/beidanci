# -*- coding: utf-8 -*-
"""解析考研英语真题高频词汇 PDF → 结构化词条 (word, pos, meaning)"""
import pdfplumber
import json
import re

PDF = r'c:\Users\22105\.trae-cn\attachments\3c803238-3c9d-480f-a952-4d346c63e05d_c8214b8b-03ed-42c4-966b-d879ab138dd3_考研英语真题高频词汇.pdf'

# 词性行: 行首 ':' 后紧跟字母, 由 [a-zA-Z. ,&<>\s[\]…/-] 组成, 呈 "词+点" 序列(每个词性缩写都带点)
POS_RE = re.compile(r'^:\s?[a-zA-Z]+\.(?:[.,&<>\s\[\]…\-/]*[a-zA-Z]+\.)*[.,\s…]*$')
NUM_RE = re.compile(r'^:\s?\d')
EN_LINE_RE = re.compile(r'^:\s?[A-Za-z]')
POS_FRAG_RE = re.compile(r'^\.\s?[a-zA-Z]+\.\s?$')  # 词性残片, 如 '. n.' '. vi.'
KNOWN_POS = set('art prep adv adj n v vt vi conj det pron aux num int abbr vaux modal phr interj'.split())

def extract_columns(page):
    """每页切成左右两栏, 每栏返回按 top 排序的 (top, line) 列表"""
    cols = []
    for x0, x1 in [(82, 322), (320, 545)]:
        crop = page.crop((x0, 0, x1, page.height))
        rows = {}
        for c in crop.chars:
            if not c['text'].strip():
                continue
            top = round(c['top'] / 3.0)
            rows.setdefault(top, []).append((c['x0'], c['x1'], c['text']))
        lines = []
        for top in sorted(rows):
            items = sorted(rows[top])
            s = ''
            last = None
            last_text = ''
            for x0, x1, t in items:
                gap = 1.2
                if last is not None:
                    # 中日韩字符之间以更小间距判空(修复 "事 情" 这类断词)
                    if is_cjk(last_text) and is_cjk(t):
                        gap = 1.6
                if last is not None and (x0 - last) > gap:
                    s += ' '
                s += t
                last = x1
                last_text = t
            lines.append((top, s))
        cols.append(lines)
    return cols

def is_cjk(ch):
    return '\u4e00' <= ch <= '\u9fff' or '\u3000' <= ch <= '\u303f'

def is_word_row(line):
    """单词行: 纯字母(可含 - / ' 空格)"""
    return bool(re.fullmatch(r"[a-zA-Z][a-zA-Z'\-/ ]{0,40}", line.strip()))

def is_card_head(lines, i):
    """判断第 i 行是否为卡片单词行: 下一行含 '英' 且具备 '美'/'词频' 等卡片第二行特征"""
    if i + 1 >= len(lines):
        return False
    if not is_word_row(lines[i][2]):
        return False
    nxt = lines[i + 1][2]
    if '英' not in nxt:
        return False
    return ('美' in nxt) or ('词频' in nxt) or len(nxt) <= 4

def next_card_start(lines, i):
    """从 i 行开始找下一张卡片的单词行。找不到返回 len(lines)"""
    n = len(lines)
    while i < n:
        if is_card_head(lines, i):
            return i
        i += 1
    return n

def parse_card(lines, start):
    n = len(lines)
    word = lines[start][2].strip()
    end = next_card_start(lines, start + 1)  # 下一张卡片
    # 收集卡片内所有行
    card_lines = lines[start:end]
    pos_parts = []
    meaning_lines = []
    in_meaning = False
    for item in card_lines[1:]:
        s = item[2].strip()
        if not s:
            continue
        if s.startswith('释义'):
            in_meaning = True
            rest = s.replace('释义', '', 1).strip()
            if rest:
                meaning_lines.append(rest)
            continue
        if s.startswith('例句') or s.startswith('变形'):
            in_meaning = False
            continue
        if NUM_RE.match(s):
            continue
        if s.startswith('['):  # 音标行
            continue
        if re.fullmatch(r':\s?[.,…]+', s):  # 孤立标点的词性残行
            continue
        if is_punct_only(s):  # 孤立标点行(如 ', ,' '.') —— 不进入释义
            continue
        # 从行内提取词性缩写(如 prep. adv. n.) 并判断是否为词性行
        is_pos_row = bool(re.match(r'^:\s?[a-zA-Z]+\.', s)) or bool(POS_FRAG_RE.match(s))
        for tok in re.findall(r'[a-zA-Z]+\.', s):
            if tok[:-1].lower() in KNOWN_POS and tok not in pos_parts:
                pos_parts.append(tok)
        if in_meaning and not EN_LINE_RE.match(s) and not is_pos_row:
            meaning_lines.append(s)
    pos = merge_pos(pos_parts)
    meaning = ' '.join(meaning_lines)
    meaning = clean_meaning(meaning)
    return {'word': word, 'pos': pos, 'meaning': meaning}, end

def merge_pos(parts):
    """把 [':art. .', ':prep. .adv. .'] 合并成 'art prep adv'"""
    return ' '.join(parts)

def is_punct_only(s):
    """判断一行是否只含标点(无中文英文数字)"""
    return not re.search(r'[\u4e00-\u9fffA-Za-z0-9]', s)

def clean_meaning(m):
    m = m.strip()
    # 保留原文中文/英文标点, 仅合并多余空白与连续标点
    m = re.sub(r'\s+', ' ', m)
    # 去掉重复的孤立标点(如 ", ," 拼接残留)
    m = re.sub(r'([，。；、：；])\1+', r'\1', m)
    m = re.sub(r'([.,;:])\s+\1', r'\1', m)
    m = re.sub(r'\s+([，。；、：])', r'\1', m)   # 标点前不留空格
    m = re.sub(r'([，。；、：])\s+', r'\1', m)   # 标点后不留空格
    m = re.sub(r'\s+', ' ', m)
    return m.strip()

# 词性行提取不完整的少数词条, 手工补全词性
POS_FIX = {
    'should': 'aux modal', 'were': 'v aux', 'times': 'n v', 'areas': 'n',
    'cannot': 'aux v', 'changed': 'v adj', 'addressed': 'v adj', 'harvard': 'n',
    'ai': 'abbr n', 'toa': 'n', 'onl': 'abbr n', 'lq': 'abbr n', 'bj': 'abbr n',
    'actions': 'n',
}

# 释义为空/缺失的少数词条, 手工补全释义
MEANING_FIX = {
    'cannot': '不能，不可以',
    'actions': '行动，行为，动作（action 的复数）',
}

# 释义后处理: 去掉水印/页码/孤立词性缩写等残留
WATERMARK_WORDS = {'https', 'github', 'liut969', 'com', 'www'}
POS_ALONE = {'n', 'v', 'vt', 'vi', 'adj', 'adv', 'prep', 'conj', 'art', 'det', 'pron', 'aux', 'num', 'modal', 'int', 'abbr', 'phr'}

def polish_meaning(m):
    toks = m.split()
    out = []
    for t in toks:
        tl = t.lower().strip('.,;:…')
        if not tl:
            continue
        # 精确过滤水印/页码/孤立词性(避免误删 common 等含 'com' 的正常词)
        if tl in WATERMARK_WORDS or re.fullmatch(r'\d+', tl) or tl in POS_ALONE:
            continue
        # 水印 URL 型 token: 含 '://' / 'github' / 'liut969' / 'https', 或含 '/' 的短 token
        if ('://' in tl or 'github' in tl or 'liut969' in tl or 'https' in tl
                or (tl.startswith('/') and len(tl) < 20) or (tl.endswith('/') and len(tl) < 20)):
            continue
        out.append(t)
    m = ' '.join(out)
    # 释义去重: 整段重复 / 对称重复 / 相邻重复块
    m = dedupe_meaning(m)
    return m

def dedupe_meaning(m):
    """检测释义重复(整段/对称/相邻重复块), 只保留一份"""
    half = len(m) // 2
    if half >= 3 and m[:half] == m[half:]:
        return m[:half]
    parts = m.split(' ')
    if len(parts) == 2 and parts[0] == parts[1]:
        return parts[0]
    # 相邻重复块: "A A ..." 或 "... A A ..." 去掉重复
    if len(parts) >= 3:
        out = []
        i = 0
        while i < len(parts):
            if i + 1 < len(parts) and parts[i] == parts[i + 1]:
                out.append(parts[i])
                i += 2
            else:
                out.append(parts[i])
                i += 1
        return ' '.join(out)
    return m

def main():
    entries = []
    seen = set()
    with pdfplumber.open(PDF) as pdf:
        # 将全书按 页内先左栏后右栏 的顺序拼成一个大流(卡片可跨栏跨页流动)
        stream = []
        for pno in range(3, len(pdf.pages)):
            page = pdf.pages[pno]
            for lines in extract_columns(page):
                for t, l in lines:
                    if l.strip():
                        stream.append((pno, t, l))
        i = 0
        n = len(stream)
        while i < n:
            if is_card_head(stream, i):
                card, ni = parse_card(stream, i)
                if card and card['word']:
                    key = card['word'].lower()
                    if key not in seen:
                        seen.add(key)
                        entries.append(card)
                i = ni
            else:
                i += 1
    print('总词条数:', len(entries))
    # 后处理: 补词性 + 清理释义残留
    for e in entries:
        if not e['pos']:
            e['pos'] = POS_FIX.get(e['word'].lower(), '')
        e['meaning'] = polish_meaning(e['meaning'])
        if not e['meaning']:
            e['meaning'] = MEANING_FIX.get(e['word'].lower(), '')
    no_pos = [e for e in entries if not e['pos']]
    print('无词性:', len(no_pos), [e['word'] for e in no_pos][:40])
    # 释义含异常标记
    bad = [e for e in entries if re.search(r':\d|github|https', e['meaning'])]
    print('释义含水印残留:', len(bad), [e['word'] for e in bad][:20])
    empty = [e for e in entries if not e['meaning']]
    print('空释义:', len(empty), [e['word'] for e in empty][:20])
    with open(r'C:\Users\22105\Documents\Trae-CN\temp_20261014_01\vocab.json', 'w', encoding='utf-8') as f:
        json.dump(entries, f, ensure_ascii=False, indent=1)
    for e in entries[:25]:
        print(e)

if __name__ == '__main__':
    main()
