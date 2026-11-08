import math
import glm

WORLD_UP = glm.vec3(0, 1, 0)


class Camera:
    def view(self):
        raise NotImplementedError

    def projection(self, aspect):
        raise NotImplementedError


class OrthoCamera(Camera):
    # Camera ortográfica, usada para visão de cima (mapa) e visão lateral (HUD).

    def __init__(self, target=(0, 0, 0), distance=30.0, size=16.0, yaw=45.0, pitch=35.0):
        self.target = glm.vec3(*target)
        self.distance = distance
        self.size = size  # metade da altura visível
        self.yaw = yaw
        self.pitch = pitch

    def view(self):
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        offset = glm.vec3(
            math.cos(pitch) * math.sin(yaw),
            math.sin(pitch),
            math.cos(pitch) * math.cos(yaw),
        ) * self.distance
        return glm.lookAt(self.target + offset, self.target, WORLD_UP)

    def projection(self, aspect):
        w = self.size * aspect
        h = self.size
        return glm.ortho(-w, w, -h, h, 0.1, 200.0)


class FirstPersonCamera(Camera):
    """Câmera em primeira pessoa (perspectiva), usada para explorar."""

    def __init__(self, position=(0, 1.7, 8), yaw=-90.0, pitch=0.0,
                 speed=4.0, sensitivity=0.1, fov=70.0):
        self.position = glm.vec3(*position)
        self.yaw = yaw
        self.pitch = pitch
        self.speed = speed
        self.sensitivity = sensitivity
        self.fov = fov

    def _front(self):
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        return glm.normalize(glm.vec3(
            math.cos(yaw) * math.cos(pitch),
            math.sin(pitch),
            math.sin(yaw) * math.cos(pitch),
        ))

    def front(self):
        """Direção para onde a câmera olha."""
        return self._front()

    def view(self):
        return glm.lookAt(self.position, self.position + self._front(), WORLD_UP)

    def projection(self, aspect):
        return glm.perspective(glm.radians(self.fov), aspect, 0.1, 200.0)

    def move(self, forward, right, dt):
        """forward/right em {-1, 0, 1}. Anda só no plano XZ (altura dos olhos fixa)."""
        front = self._front()
        flat = glm.normalize(glm.vec3(front.x, 0, front.z))
        side = glm.normalize(glm.cross(flat, WORLD_UP))
        self.position += (flat * forward + side * right) * self.speed * dt

    def rotate(self, dx, dy):
        self.yaw += dx * self.sensitivity
        self.pitch = max(-89.0, min(89.0, self.pitch - dy * self.sensitivity))
