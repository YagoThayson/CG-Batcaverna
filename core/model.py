import glm
import numpy as np

from core.mesh import Mesh
from core.mtl import MIN_KD, load_mtl_colors
from core.obj_loader import load_obj_groups


class Model:
    """Conjunto de malhas (uma por material), cada uma com a sua textura ou cor.
    Pode ser usado no lugar de um Mesh dentro de um SceneObject."""

    def __init__(self, parts):
        self.parts = parts  # lista de (Mesh, Texture ou None, cor glm.vec3)
        self.bounds_min = glm.vec3(*np.min([m.bounds_min for m, _, _ in parts], axis=0).tolist())
        self.bounds_max = glm.vec3(*np.max([m.bounds_max for m, _, _ in parts], axis=0).tolist())

    def draw(self, shader, color=None):
        base = color if color is not None else glm.vec3(1.0)
        for mesh, texture, part_color in self.parts:
            shader.set_vec3("objectColor", base * part_color)
            if texture:
                texture.bind(0)
                shader.set_int("useTexture", 1)
            else:
                shader.set_int("useTexture", 0)
            mesh.draw(shader)

    @classmethod
    def from_obj(cls, path, textures=None, fit_size=None):
        """Carrega um .obj com vários materiais.
        textures: {nome_do_material: Texture}. Material com textura usa a textura;
        os demais usam a cor difusa (Kd) do .mtl que acompanha o .obj.
        Centraliza em X/Z, apoia a base em y=0 e escala a maior dimensão para fit_size."""
        textures = textures or {}
        mtl_colors = load_mtl_colors(path)
        groups = load_obj_groups(path)

        data = {name: np.array(v, dtype=np.float32).reshape(-1, 8) for name, (v, _) in groups.items()}
        all_pos = np.vstack([d[:, :3] for d in data.values()])
        bmin, bmax = all_pos.min(axis=0), all_pos.max(axis=0)

        offset = np.array([(bmin[0] + bmax[0]) / 2, bmin[1], (bmin[2] + bmax[2]) / 2], dtype=np.float32)
        scale = fit_size / float((bmax - bmin).max()) if fit_size else 1.0

        parts = []
        for name, d in data.items():
            d[:, :3] = (d[:, :3] - offset) * scale   # mesma transformação em todas as partes
            texture = textures.get(name)
            if texture:
                color = glm.vec3(1.0)                # a textura já dá a cor
            else:
                kd = mtl_colors.get(name, (1.0, 1.0, 1.0))
                color = glm.vec3(*[max(c, MIN_KD) for c in kd])
            parts.append((Mesh(d.flatten(), groups[name][1]), texture, color))
        return cls(parts)
