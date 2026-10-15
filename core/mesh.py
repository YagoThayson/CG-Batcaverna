import ctypes
import glm
import numpy as np
from OpenGL.GL import *


class Mesh:
    """Layout de cada vértice: posição (3) + normal (3) + uv (2)."""

    def __init__(self, vertices, indices):
        vertices = np.asarray(vertices, dtype=np.float32)
        indices = np.asarray(indices, dtype=np.uint32)
        self.index_count = len(indices)

        # caixa envolvente local (usada na seleção com o mouse)
        positions = vertices.reshape(-1, 8)[:, :3]
        self.bounds_min = glm.vec3(*positions.min(axis=0).tolist())
        self.bounds_max = glm.vec3(*positions.max(axis=0).tolist())

        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        self.ebo = glGenBuffers(1)

        glBindVertexArray(self.vao)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)

        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.ebo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)

        stride = 8 * 4  # 8 floats * 4 bytes
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(3 * 4))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(6 * 4))
        glEnableVertexAttribArray(2)

        glBindVertexArray(0)

    def draw(self, shader=None, color=None):  # shader e cor só são usados pelo Model
        glBindVertexArray(self.vao)
        glDrawElements(GL_TRIANGLES, self.index_count, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)

    @classmethod
    def quad(cls, size=1.0):
        """Quadrado no plano XZ (chão), centrado na origem, normal apontando para +Y."""
        h = size / 2.0
        vertices = [
            # pos          normal     uv
            -h, 0, -h,     0, 1, 0,   0, 0,
             h, 0, -h,     0, 1, 0,   1, 0,
             h, 0,  h,     0, 1, 0,   1, 1,
            -h, 0,  h,     0, 1, 0,   0, 1,
        ]
        indices = [0, 2, 1, 0, 3, 2]
        return cls(vertices, indices)

    @classmethod
    def from_obj(cls, path, fit_size=None):
        """Carrega um .obj. Centraliza em X/Z, apoia a base em y=0 e, se fit_size for
        dado, escala para que a maior dimensão do modelo tenha esse tamanho."""
        from core.obj_loader import load_obj

        vertices, indices = load_obj(path)
        data = np.array(vertices, dtype=np.float32).reshape(-1, 8)
        pos = data[:, :3]  # view: alterar pos altera data
        bmin, bmax = pos.min(axis=0), pos.max(axis=0)

        pos -= np.array([(bmin[0] + bmax[0]) / 2, bmin[1], (bmin[2] + bmax[2]) / 2],
                        dtype=np.float32)
        if fit_size:
            pos *= fit_size / float((bmax - bmin).max())

        return cls(data.flatten(), indices)
