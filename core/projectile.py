import glm

GRAVITY = 4.0   
SPIN = 720.0    # graus/s de giro em torno do eixo vertical do objeto


class Projectile:

    def __init__(self, obj, velocity):
        self.obj = obj
        self.velocity = glm.vec3(velocity)

    def update(self, dt, dragger):

        obj = self.obj
        self.velocity.y -= GRAVITY * dt
        obj.position = obj.position + self.velocity * dt
        obj.rotation.y = (obj.rotation.y + SPIN * dt) % 360.0

        # parede: o objeto é empurrado pra dentro e perde a velocidade nesse eixo
        before = glm.vec3(obj.position)
        dragger.clamp_to_room(obj)
        if obj.position.x != before.x:
            self.velocity.x = 0.0
        if obj.position.z != before.z:
            self.velocity.z = 0.0

        # chão: pousa apoiado nele
        low, _ = obj.world_aabb()
        if low.y <= 0.0:
            obj.position.y -= low.y
            return True
        return False
