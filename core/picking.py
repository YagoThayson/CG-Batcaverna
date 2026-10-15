import glm


def ray_aabb(origin, direction, bmin, bmax):
    """Interseção raio x caixa alinhada aos eixos. Devolve t (distância) ou None."""
    t_min, t_max = 0.0, float("inf")
    for i in range(3):
        if abs(direction[i]) < 1e-8:
            if origin[i] < bmin[i] or origin[i] > bmax[i]:
                return None
        else:
            t1 = (bmin[i] - origin[i]) / direction[i]
            t2 = (bmax[i] - origin[i]) / direction[i]
            if t1 > t2:
                t1, t2 = t2, t1
            t_min = max(t_min, t1)
            t_max = min(t_max, t2)
            if t_min > t_max:
                return None
    return t_min


def ray_plane_y(origin, direction, y):
    """Interseção do raio com o plano horizontal na altura y (ou None)."""
    if abs(direction.y) < 1e-8:
        return None
    t = (y - origin.y) / direction.y
    return origin + direction * t
