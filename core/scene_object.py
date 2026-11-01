import glm


class SceneObject:
    def __init__(self, mesh, position=(0, 0, 0), rotation=(0, 0, 0),
                 scale=(1, 1, 1), color=(1, 1, 1), texture=None, uv_scale=(1, 1),
                 emissive=(0, 0, 0)):
        self.mesh = mesh
        self.position = glm.vec3(*position)
        self.rotation = glm.vec3(*rotation)  # graus (x, y, z)
        self.scale = glm.vec3(*scale)
        self.color = glm.vec3(*color)
        self.emissive = glm.vec3(*emissive)
        self.is_surface = False        # outros objetos podem ser apoiados em cima dele (ex.: bancada)
        self.rests_on_surface = False  # se apoia em cima de superfícies (ex.: boneco)
        self.pickup_kind = None        # None = não pode ser pego; senão, a chave na mochila (câmera 2)
        self.opens_minigame = False    # clicar nele (sem arrastar) abre o minigame dos trajes
        self.group_id = None           # identifica objetos que devem se mover juntos
        self.visible = True            # permite objetos auxiliares usados apenas para colisão
        self.texture = texture
        self.uv_scale = glm.vec2(*uv_scale)  # quantas vezes a textura repete

    def model_matrix(self):
        m = glm.translate(glm.mat4(1.0), self.position)
        m = glm.rotate(m, glm.radians(self.rotation.y), glm.vec3(0, 1, 0))
        m = glm.rotate(m, glm.radians(self.rotation.x), glm.vec3(1, 0, 0))
        m = glm.rotate(m, glm.radians(self.rotation.z), glm.vec3(0, 0, 1))
        return glm.scale(m, self.scale)

    def draw(self, shader):
        if not self.visible:
            return
        shader.set_mat4("model", self.model_matrix())
        shader.set_vec3("objectColor", self.color)
        shader.set_vec3("emissiveColor", self.emissive)
        shader.set_vec2("uvScale", self.uv_scale)
        if self.texture:
            self.texture.bind(0)
            shader.set_int("useTexture", 1)
        else:
            shader.set_int("useTexture", 0)
        self.mesh.draw(shader, self.color)

    def world_aabb(self):
        """Caixa envolvente do objeto no mundo (já com posição, rotação e escala)."""
        lo, hi = self.mesh.bounds_min, self.mesh.bounds_max
        m = self.model_matrix()
        corners = [m * glm.vec4(x, y, z, 1.0)
                   for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        return (glm.vec3(min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)),
                glm.vec3(max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
