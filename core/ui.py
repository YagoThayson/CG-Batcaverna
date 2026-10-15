import ctypes
from pathlib import Path

import glm
import numpy as np
from OpenGL.GL import *
from PIL import Image, ImageDraw, ImageFont


FONT_PATH = Path(__file__).parent.parent / "fontes" / "DejaVuSans.ttf"


def load_font(size_px):
    """DejaVu Sans (vem no projeto, suporta acentos). Se faltar, cai na fonte padrão."""
    try:
        return ImageFont.truetype(str(FONT_PATH), size_px)
    except OSError:
        return ImageFont.load_default(size=size_px)


class TextTexture:
    """Texto rasterizado com Pillow e enviado à GPU como textura (branca, com alpha)."""

    def __init__(self, text, size_px):
        font = load_font(size_px)
        _, _, right, bottom = font.getbbox(text)
        self.width = int(right) + 2
        self.height = int(bottom) + 2

        image = Image.new("RGBA", (self.width, self.height), (255, 255, 255, 0))
        ImageDraw.Draw(image).text((0, 0), text, font=font, fill=(255, 255, 255, 255))

        self.id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, self.width, self.height,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, image.tobytes())


class ImageTexture:
    """Imagem (ex.: ícone) enviada à GPU para ser desenhada em 2D pelo UIRenderer."""

    def __init__(self, path):
        image = Image.open(path).convert("RGBA")
        self.id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, image.width, image.height,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, image.tobytes())


class UIRenderer:
    """Desenha retângulos e textos 2D por cima da cena. As coordenadas são em
    pixels da janela (origem no canto superior esquerdo), as mesmas do cursor."""

    def __init__(self, shader):
        self.shader = shader
        self.dpi = 1.0
        self._text_cache = {}

        # quad unitário: posição (2) + uv (2)
        data = np.array([0, 0, 0, 0,
                         1, 0, 1, 0,
                         1, 1, 1, 1,
                         0, 1, 0, 1], dtype=np.float32)
        indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)

        self.vao = glGenVertexArrays(1)
        vbo, ebo = glGenBuffers(2)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glEnableVertexAttribArray(1)
        glBindVertexArray(0)

    def begin(self, win_w, win_h, dpi):
        self.dpi = dpi  # pixels do framebuffer por pixel da janela (telas HiDPI)
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self.shader.use()
        self.shader.set_vec2("uScreen", glm.vec2(win_w, win_h))

    def end(self):
        glDisable(GL_BLEND)
        glEnable(GL_CULL_FACE)
        glEnable(GL_DEPTH_TEST)

    def rect(self, x, y, w, h, color):
        self._quad(x, y, w, h, color, None)

    def _text_texture(self, text, size):
        key = (text, round(size * self.dpi))
        tex = self._text_cache.get(key)
        if tex is None:
            tex = self._text_cache[key] = TextTexture(text, key[1])  # nítido em telas HiDPI
        return tex

    def image(self, tex, x, y, w, h):
        self._quad(x, y, w, h, (1.0, 1.0, 1.0, 1.0), tex.id)

    def text_width(self, text, size):
        """Largura do texto, em pixels da janela (para centralizar)."""
        return self._text_texture(text, size).width / self.dpi

    def text(self, text, x, y, size, color):
        tex = self._text_texture(text, size)
        self._quad(x, y, tex.width / self.dpi, tex.height / self.dpi, color, tex.id)

    def _quad(self, x, y, w, h, color, tex_id):
        self.shader.set_vec2("uPos", glm.vec2(x, y))
        self.shader.set_vec2("uSize", glm.vec2(w, h))
        self.shader.set_vec4("uColor", glm.vec4(*color))
        if tex_id is not None:
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, tex_id)
            self.shader.set_int("uUseTex", 1)
        else:
            self.shader.set_int("uUseTex", 0)
        glBindVertexArray(self.vao)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)
