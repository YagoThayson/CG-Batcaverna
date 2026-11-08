from pathlib import Path

MIN_KD = 0.15  # preto puro some numa cena escura; este é o brilho mínimo da cor difusa


def load_mtl_colors(obj_path):
    # para ler o arquivo .mtl que acompanha um .obj e extrair as cores difusas dos materias do OBJ
    obj_path = Path(obj_path)
    mtl_name = None
    with open(obj_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("mtllib"):
                mtl_name = line.split(maxsplit=1)[1].strip()
                break
    mtl_path = obj_path.parent / mtl_name if mtl_name else None
    if mtl_path is None or not mtl_path.exists():
        return {}

    colors, current = {}, None
    with open(mtl_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "newmtl":
                current = " ".join(parts[1:])
                colors[current] = (0.8, 0.8, 0.8)
            elif parts[0] == "Kd" and current:
                colors[current] = tuple(float(c) for c in parts[1:4])
    return colors
