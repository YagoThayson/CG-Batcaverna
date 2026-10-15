import glm

GRAVITY = 4.0   # unidades/s² (leve, para o arremesso fazer um arco longo)
SPIN = 720.0    # graus/s de giro em torno do eixo vertical do objeto


class Projectile:
    """Objeto em voo: translação (velocidade + gravidade) combinada com rotação."""

    def __init__(self, obj, velocity):
        self.obj = obj
        self.velocity = glm.vec3(velocity)

    def update(self, dt, dragger):
        """Avança o voo em dt segundos. Devolve True quando pousou no chão."""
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
