import numpy as np


def load_obj_groups(path):
    """Lê um .obj (v, vt, vn, f, usemtl) e devolve {material: (vertices, indices)}.
    Cada vértice tem o layout do Mesh: posição (3) + normal (3) + uv (2).
    Faces com mais de 3 vértices são triangularizadas em leque; se a face não tiver
    normais, usa a normal plana. Faces antes de qualquer usemtl ficam no grupo ''."""
    positions, uvs, normals = [], [], []
    groups = {}  # material -> {"vertices": [], "indices": [], "cache": {}}
    current = ""

    def resolve(token, count):
        i = int(token)
        return i - 1 if i > 0 else count + i  # suporta índices negativos

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            tag = parts[0]

            if tag == "v":
                positions.append(tuple(float(p) for p in parts[1:4]))
            elif tag == "vt":
                uvs.append((float(parts[1]), float(parts[2])))
            elif tag == "vn":
                normals.append(tuple(float(p) for p in parts[1:4]))
            elif tag == "usemtl":
                current = " ".join(parts[1:])
            elif tag == "f":
                refs = []
                for token in parts[1:]:
                    f_ = token.split("/")
                    vi = resolve(f_[0], len(positions))
                    ti = resolve(f_[1], len(uvs)) if len(f_) > 1 and f_[1] else None
                    ni = resolve(f_[2], len(normals)) if len(f_) > 2 and f_[2] else None
                    refs.append((vi, ti, ni))

                flat = None
                if any(r[2] is None for r in refs):
                    p0, p1, p2 = (np.array(positions[r[0]]) for r in refs[:3])
                    n = np.cross(p1 - p0, p2 - p0)
                    length = np.linalg.norm(n)
                    flat = tuple(float(c) for c in (n / length if length > 0 else (0, 1, 0)))

                g = groups.setdefault(current, {"vertices": [], "indices": [], "cache": {}})
                face = []
                for vi, ti, ni in refs:
                    normal = normals[ni] if ni is not None else flat
                    uv = uvs[ti] if ti is not None else (0.0, 0.0)
                    key = (vi, uv, normal)
                    idx = g["cache"].get(key)
                    if idx is None:
                        idx = len(g["vertices"]) // 8
                        g["vertices"].extend(positions[vi])
                        g["vertices"].extend(normal)
                        g["vertices"].extend(uv)
                        g["cache"][key] = idx
                    face.append(idx)

                for i in range(1, len(face) - 1):
                    g["indices"].extend((face[0], face[i], face[i + 1]))

    if not groups:
        raise ValueError(f"Nenhuma face encontrada em {path}")
    return {name: (g["vertices"], g["indices"]) for name, g in groups.items()}


def load_obj(path):
    """Versão de malha única: junta todos os materiais em (vertices, indices)."""
    vertices, indices = [], []
    for v, i in load_obj_groups(path).values():
        offset = len(vertices) // 8
        vertices.extend(v)
        indices.extend(idx + offset for idx in i)
    return vertices, indices
