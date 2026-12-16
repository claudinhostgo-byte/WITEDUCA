# -*- coding: utf-8 -*-
"""Genera assets/og-witeduca.png, la imagen que aparece al compartir un enlace.

La usan todas las paginas del sitio, asi que el texto describe la unidad
completa y no una pagina en particular.

Uso:  python tools/og/build-og.py     (requiere Pillow y Segoe UI, o sea Windows)
"""
import os

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(RAIZ, 'assets')
FUENTES = 'C:/Windows/Fonts/'

NAVY = (27, 58, 80)
VERDE = (84, 186, 0)
X = 80


def fuente(archivo, px):
    return ImageFont.truetype(FUENTES + archivo, px)


img = Image.new('RGB', (1200, 630), NAVY)
d = ImageDraw.Draw(img)
for y in range(14, 630, 28):
    for x in range(14, 1200, 28):
        d.point((x, y), fill=(38, 68, 89))

logo = Image.open(os.path.join(ASSETS, 'logo-white.png')).convert('RGBA')
logo = logo.crop(logo.getbbox())
logo = logo.resize((round(logo.width * 120 / logo.height), 120), Image.LANCZOS)
img.paste(logo, (X, 80), logo)
d.text((X + logo.width + 28, 122), 'ADOPCIÓN Y FORMACIÓN', font=fuente('seguisb.ttf', 26), fill=(200, 214, 224), anchor='lm')

d.rectangle((X, 270, X + 64, 276), fill=VERDE)

titulo = fuente('seguisb.ttf', 64)
d.text((X, 350), 'Formación en ', font=titulo, fill='white', anchor='ls')
d.text((X + d.textlength('Formación en ', font=titulo), 350), 'Copilot y Claude', font=titulo, fill=VERDE, anchor='ls')
d.text((X, 426), 'para empresas y personas', font=titulo, fill='white', anchor='ls')

texto = fuente('segoeui.ttf', 27)
d.text((X, 492), 'También Dynamics 365, Power Platform y gobernanza de IA.', font=texto, fill=(215, 225, 232), anchor='ls')
d.text((X, 566), 'witeduca.cl', font=fuente('seguisb.ttf', 26), fill=VERDE, anchor='ls')

img.save(os.path.join(ASSETS, 'og-witeduca.png'), optimize=True)
