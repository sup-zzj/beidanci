# -*- coding: utf-8 -*-
"""解析 lazynote.html: 提取考研英语高频词(单词 + 完整释义), 清洗后写 vocab.json"""
import re, json, html

SRC = r'C:\Users\22105\Documents\Trae-CN\temp_20261014_01\lazynote.html'
OUT = r'C:\Users\22105\Documents\Trae-CN\temp_20261014_01\vocab.json'

s = open(SRC, encoding='utf-8', errors='replace').read()

# 每个词条块
rows = re.findall(r'<li role="row" class="freqrow".*?</li>', s, re.DOTALL)
print('找到词条块数:', len(rows))

# 解析单行: 词 / 释义 / 句频
pat_word = re.compile(r'class="freqrow__word".*?<a[^>]*>([^<]+)</a>', re.DOTALL)
pat_def = re.compile(r'class="freqrow__def"[^>]*>\s*(.*?)\s*</span>', re.DOTALL)
pat_freq = re.compile(r'class="freqrow__c num"[^>]*>\s*([\d,]+)\s*</span>', re.DOTALL)

POS_KNOWN = set(['n.', 'v.', 'vt.', 'vi.', 'adj.', 'adv.', 'aux.', 'det.',
                 'pron.', 'prep.', 'conj.', 'num.', 'interj.', 'int.', 'art.',
                 'modal v.', 'modal.', 'abbr.', 'n', 'v', 'a.', 'ad.', 'prep'])

def extract_pos(seg):
    m = re.match(r'^([A-Za-z]+\s*\.)\s*(.*)$', seg)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, seg.strip()

def clean_def(text):
    text = html.unescape(text)
    text = re.sub(r'\s+', ' ', text).strip()          # 合并空白
    text = re.sub(r'\s*([；;，,。．·])\s*', r'\1', text)  # 去标点周围空格
    # 词性分隔符 | 归一为 ｜
    text = re.sub(r'\s*\|\s*', '｜', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

vocab = []
seen = set()
for r in rows:
    mw = pat_word.search(r)
    md = pat_def.search(r)
    if not mw or not md:
        continue
    word = html.unescape(mw.group(1)).strip()
    def_txt = clean_def(md.group(1))
    if not word or not def_txt:
        continue
    if word.lower() in seen:
        continue
    seen.add(word.lower())

    # 提取各词性及释义
    segs = [s.strip() for s in def_txt.split('｜') if s.strip()]
    poses = []
    senses = []
    for seg in segs:
        p, rest = extract_pos(seg)
        if p:
            poses.append(p)
        senses.append(rest if rest else seg)

    pos = ' '.join(poses) if poses else ''
    meaning = '｜'.join([x for x in senses if x])
    freq = 0
    mf = pat_freq.search(r)
    if mf:
        freq = int(mf.group(1).replace(',', ''))

    vocab.append({'word': word, 'pos': pos, 'meaning': meaning})

print('解析词条数:', len(vocab))
print('前3条示例:')
for v in vocab[:3]:
    print(json.dumps(v, ensure_ascii=False))

# 检查词性标记是否都从释义中提取到
no_pos = [v['word'] for v in vocab if not v['pos']]
print('无词性词条数:', len(no_pos), no_pos[:20])

json.dump(vocab, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('已写入', OUT)