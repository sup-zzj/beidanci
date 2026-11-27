# -*- coding: utf-8 -*-
"""生成背单词应用的 PWA 图标(纯色底 + 白色「词」字)"""
from PIL import Image, ImageDraw, ImageFont
import os

OUT = os.path.dirname(os.path.abspath(__file__))
BG = (22, 24, 29)      # --ink
FG = (255, 255, 255)

FONT_CANDIDATES = [
    r'C:\Windows\Fonts\msyhbd.ttc',
    r'C:\Windows\Fonts\msyh.ttc',
    r'C:\Windows\Fonts\simhei.ttf',
]

def load_font(px):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, px)
    return None

def make(size, path, radius_ratio=0.0):
    img = Image.new('RGBA', (size, size), BG + (255,))
    d = ImageDraw.Draw(img)
    font = load_font(int(size * 0.6))
    text = '词'
    if font:
        box = d.textbbox((0, 0), text, font=font)
        w, h = box[2] - box[0], box[3] - box[1]
        d.text(((size - w) / 2 - box[0], (size - h) / 2 - box[1]), text, font=font, fill=FG)
    else:
        d.rectangle([size * .3, size * .3, size * .7, size * .7], fill=FG)
    img.save(path)
    print('saved', path, size)

make(192, os.path.join(OUT, 'icon-192.png'))
make(512, os.path.join(OUT, 'icon-512.png'))
make(180, os.path.join(OUT, 'apple-touch-icon.png'))
