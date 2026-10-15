"""Gera os ícones do inventário (icones/*.png) renderizando os próprios modelos 3D.

Uso (na pasta do projeto):   python ferramentas/gerar_icones.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import glfw
import glm
import numpy as np
from OpenGL.GL import *
from PIL import Image, ImageDraw

from core.scene_object import SceneObject
from main import App

ICON = 64         # tamanho final do ícone (px)
RENDER = 512      # tamanho da renderização (px)
KEY = (255, 0, 255)  # cor de fundo que vira transparente


def render_object(app, obj, direction):
    """Renderiza o objeto com câmera ortográfica olhando de 'direction' e recorta o fundo."""
    lo, hi = obj.world_aabb()
    center = (lo + hi) / 2
    radius = glm.length(hi - lo) / 2 * 1.05
    eye = center + glm.normalize(glm.vec3(*direction)) * 10.0
    view = glm.lookAt(eye, center, glm.vec3(0, 1, 0))
    proj = glm.ortho(-radius, radius, -radius, radius, 0.1, 50.0)

    glViewport(0, 0, RENDER, RENDER)
    glClearColor(KEY[0] / 255, KEY[1] / 255, KEY[2] / 255, 1.0)
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    app.shader.use()
    app.shader.set_mat4("view", view)
    app.shader.set_mat4("projection", proj)
    app.shader.set_vec3("lightDir", glm.vec3(-0.4, -0.8, -0.6))
    obj.draw(app.shader)
    glFinish()

    data = glReadPixels(0, 0, RENDER, RENDER, GL_RGB, GL_UNSIGNED_BYTE)
    rgb = np.frombuffer(data, dtype=np.uint8).reshape(RENDER, RENDER, 3)[::-1]
    is_bg = (np.abs(rgb.astype(int) - np.array(KEY)).sum(axis=2) < 24)
    return np.dstack([rgb, np.where(is_bg, 0, 255).astype(np.uint8)])


def finish(rgba):
    """Recorta nas bordas do desenho, deixa quadrado com folga e reduz (alpha pré-multiplicado)."""
    img = Image.fromarray(rgba, "RGBA")
    img = img.crop(img.getchannel("A").getbbox())
    side = int(max(img.size) * 1.12)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    return canvas.convert("RGBa").resize((ICON, ICON), Image.Resampling.LANCZOS).convert("RGBA")


def card_icon():
    card = Image.open(ROOT / "texturas" / "carta_coringa.png").convert("RGBA")
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, card.width - 1, card.height - 1), radius=20, fill=255)
    card.putalpha(mask)
    return finish(np.asarray(card))


if __name__ == "__main__":
    app = App(RENDER, RENDER, "gerar icones")
    out = ROOT / "icones"
    out.mkdir(exist_ok=True)

    lego = next(it for it in app.catalog if it.pickup_kind == "boneco")
    finish(render_object(app, SceneObject(lego.model, color=lego.color), (0.55, 0.30, 1.0))).save(out / "boneco.png")

    bat = app.held_item
    # material muito escuro: clareia só no ícone, para aparecer no fundo do slot
    finish(render_object(app, SceneObject(bat.model, color=(4.2, 4.2, 4.5)), (0.0, 1.0, 0.55))).save(out / "batarangue.png")

    card_icon().save(out / "carta.png")
    glfw.terminate()
    print("ícones gerados em", out)
