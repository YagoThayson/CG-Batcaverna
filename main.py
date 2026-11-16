import math
import random
from pathlib import Path

import glfw
import glm
from OpenGL.GL import *

from core.camera import OrthoCamera, FirstPersonCamera
from core.hud import ITEM_NAMES, FirstPersonHUD
from core.interaction import ObjectDragger
from core.inventory import Inventory
from core.menu import CatalogMenu, CatalogItem, YELLOW
from core.minigame import SuitMinigame
from core.mesh import Mesh
from core.model import Model
from core.picking import ray_aabb
from core.player_collision import PlayerCollision
from core.projectile import Projectile
from core.reactor import build_reactor
from core.scene_object import SceneObject
from core.shader import Shader
from core.texture import Texture
from core.ui import UIRenderer

BASE_DIR = Path(__file__).parent
ROOM_SIZE = 35.0  # lado da sala (chão quadrado)
ROTATION_STEP = 90.0  # graus por "clique" do scroll
THROW_SPEED = 14.0    # velocidade inicial do arremesso (unidades/s)
THROW_COOLDOWN = 0.4  # tempo até poder arremessar de novo (s)
TOTAL_CARDS = 10      # cartas do Coringa espalhadas pela sala
START_BATARANGS = 5   # batarangues no inventário ao começar
PICKUP_RANGE = 3.5    # distância máxima para pegar um item (câmera 2)
INTERACT_RANGE = 6.0  # distância máxima para clicar no armário (câmera 2)
CLICK_TOLERANCE = 8.0 # px: soltar o mouse a menos que isso do ponto do clique conta como clique

# Item na mão (câmera 2): posição no espaço da câmera, rotação em x e rotação base em y
HELD_POSES = {
    "batarangue": ((0.85, -0.38, -1.0), 80.0, 0.0),
    "boneco": ((0.78, -0.60, -1.0), 0.0, 0.0),
    "carta": ((0.88, -0.30, -1.0), 80.0, 0.0),
}


class App:
    def __init__(self, width=1280, height=720, title="Batcaverna"):
        if not glfw.init():
            raise RuntimeError("Falha ao iniciar GLFW")

        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)

        self.window = glfw.create_window(width, height, title, None, None)
        if not self.window:
            glfw.terminate()
            raise RuntimeError("Falha ao criar a janela")

        glfw.make_context_current(self.window)
        glfw.swap_interval(1)
        glfw.set_key_callback(self.window, self._on_key)
        glfw.set_cursor_pos_callback(self.window, self._on_mouse)
        glfw.set_mouse_button_callback(self.window, self._on_click)
        glfw.set_scroll_callback(self.window, self._on_scroll)
        glfw.set_framebuffer_size_callback(self.window, self._on_resize)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)  # paredes só aparecem vistas de dentro da sala
        glClearColor(0.05, 0.05, 0.08, 1.0)

        self.shader = Shader(BASE_DIR / "shaders" / "vertex_shader.glsl",
                             BASE_DIR / "shaders" / "fragment_shader.glsl")

        # Cena: chão + 4 paredes. Os objetos entram pelo menu (catálogo).
        self.objects = self._build_room(ROOM_SIZE)
        # O reator agora é criado pelo catálogo, como os demais objetos.
        self.reactor_objects = []
        self.reactor_anchor = None
        self.reactor_light_pos = glm.vec3(0.0, 0.0, 0.0)
        self.movables = []
        self.dragger = ObjectDragger(ROOM_SIZE / 2.0)

        # Menu (HUD 2D) com o catálogo de objetos
        self.catalog = self._build_catalog()
        self.menu = CatalogMenu(self.catalog)
        self.minigame = SuitMinigame(BASE_DIR / "minigame")
        self._press = (0.0, 0.0)  # onde o botão do mouse foi apertado (distingue clique de arrasto)
        self._cursor_mode = glfw.CURSOR_NORMAL

        # O armário de trajes já começa na sala, encostado na parede do fundo
        self._spawn(next(it for it in self.catalog if it.opens_minigame))
        wardrobe = self.movables[-1]
        wardrobe.position.x = -5.0
        wardrobe.position.z += (-ROOM_SIZE / 2 + 0.05) - wardrobe.world_aabb()[0].z

        # Batarangue: existe só na câmera 2 (primeira pessoa), arremessado a partir do inventário
        self.held_item = self._build_batarang_item()
        self.flying = []        # projéteis em voo (lista de Projectile)

        # Itens que podem ser pegos na câmera 2
        self.cards = self._scatter_cards()
        self.objects += self.cards

        # Inventário (hotbar de 9 slots, estilo Minecraft) e item mostrado na mão
        self.inventory = Inventory()
        self.inventory.add("batarangue", START_BATARANGS)
        self._scroll_acc = 0.0
        self.held_objs = {
            "batarangue": SceneObject(self.held_item.model, color=self.held_item.color,
                                      scale=(0.5, 0.5, 0.5)),
            "boneco": SceneObject(next(it for it in self.catalog if it.pickup_kind == "boneco").model,
                                  scale=(0.5, 0.5, 0.5)),
            "carta": SceneObject(self.card_mesh, texture=self.card_texture, uv_scale=(1, -1),
                                 scale=(0.30, 1, 0.45)),
        }
        self.hud = FirstPersonHUD(BASE_DIR / "icones")
        self.last_throw = -10.0
        self.ui = UIRenderer(Shader(BASE_DIR / "shaders" / "ui_vertex.glsl",
                                    BASE_DIR / "shaders" / "ui_fragment.glsl"))

        # Câmeras
        self.ortho_cam = OrthoCamera()
        self.fp_cam = FirstPersonCamera()
        self.player_collision = PlayerCollision(ROOM_SIZE / 2.0)  # colisão do personagem (câmera 2)
        self.camera = self.ortho_cam

        self.light_dir = glm.vec3(-0.4, -1.0, -0.3)
        self.last_x = 0.0
        self.last_y = 0.0
        self.first_mouse = True

    # ---------- cena ----------
    def _build_room(self, size=20.0, height=8.0):
        quad = Mesh.quad(1.0)
        half = size / 2.0
        mid = height / 2.0
        floor_tex = Texture(BASE_DIR / "texturas" / "chao_tile.png")
        wall_tex = Texture(BASE_DIR / "texturas" / "parede_tile.png")
        wall_side_tex = Texture(BASE_DIR / "texturas" / "parede_tile_lado.png")  # girada 90°
        white = (1, 1, 1)  # cor neutra: a textura é multiplicada pela cor

        tile = 4.0       # tamanho (unidades do mundo) de cada repetição do chão
        wall_tile = 6.0  # idem para as paredes
        fl = size / tile             # chão: repetições por lado
        wl = size / wall_tile        # parede: repetições ao longo do comprimento
        wh = height / wall_tile      # parede: repetições ao longo da altura

        return [
            SceneObject(quad, scale=(size, 1, size), color=white,
                        texture=floor_tex, uv_scale=(fl, fl)),
            SceneObject(quad, position=(0, mid, -half), rotation=(90, 0, 0),
                        scale=(size, 1, height), color=white,
                        texture=wall_tex, uv_scale=(wl, wh)),    # fundo
            SceneObject(quad, position=(0, mid, half), rotation=(-90, 0, 0),
                        scale=(size, 1, height), color=white,
                        texture=wall_tex, uv_scale=(wl, wh)),    # frente
            SceneObject(quad, position=(-half, mid, 0), rotation=(0, 0, -90),
                        scale=(height, 1, size), color=white,
                        texture=wall_side_tex, uv_scale=(wh, wl)),    # esquerda
            SceneObject(quad, position=(half, mid, 0), rotation=(0, 0, 90),
                        scale=(height, 1, size), color=white,
                        texture=wall_side_tex, uv_scale=(wh, wl)),    # direita
        ]

    def _build_catalog(self):
        # fit_size = maior dimensão do modelo, em unidades do mundo.
        # textures: nome do material no .obj -> textura dele (os outros usam a cor do .mtl).
        tex = BASE_DIR / "texturas" / "batmobile"
        batmobile = Model.from_obj(
            BASE_DIR / "modelos" / "batmobile.obj",
            textures={
                "02 - Default": Texture(tex / "Batmobile_diffuse_tga.png"),  # carroceria
                "07 - Default": Texture(tex / "tyer_tga.png"),               # pneus
            },
            fit_size=8.0,
        )
        bancada = Model.from_obj(BASE_DIR / "modelos" / "bancada_teste.obj", fit_size=4.0)

        batwing = Model.from_obj(
            BASE_DIR / "modelos" / "batwing.obj",
            fit_size=6.0,
        )

        lego = BASE_DIR / "texturas" / "lego"
        batman_lego = Model.from_obj(
            BASE_DIR / "modelos" / "lego_batman.obj",
            textures={
                "cape": Texture(lego / "capa.jpg"),
                "textured": Texture(lego / "peito_boca.png"),
            },
            fit_size=0.9,
        )

        armario = Model.from_obj(BASE_DIR / "modelos" / "armario.obj", fit_size=4.2)

        # Modelos adicionais convertidos de GLB para OBJ para usar o carregador atual.
        bat_ski_boat = Model.from_obj(
            BASE_DIR / "modelos" / "bat_ski_boat.obj",
            fit_size=6.0,
        )

        bat_signal = Model.from_obj(
            BASE_DIR / "modelos" / "bat_signal.obj",
            textures={
                "BatSignalMaterial": Texture(
                    BASE_DIR / "texturas" / "bat_signal" / "bat_signal_basecolor.png"
                ),
            },
            fit_size=4.5,
        )

        return [
            CatalogItem("Batmóvel", batmobile),
            CatalogItem("Batwing", batwing),
            CatalogItem("Bancada (teste)", bancada, color=(0.7, 0.7, 0.75), is_surface=True),
            CatalogItem("Boneco Batman (LEGO)", batman_lego, rests_on_surface=True,
                        pickup_kind="boneco"),
            CatalogItem("Armário de trajes", armario, opens_minigame=True),
            CatalogItem("Bat-Sinal", bat_signal),
            CatalogItem("Bat-Ski-Boat", bat_ski_boat),
            CatalogItem("Reator", None, spawn_factory=build_reactor),
        ]

    def _build_batarang_item(self):
        model = Model.from_obj(BASE_DIR / "modelos" / "batarangue.obj", fit_size=1.2)
        # cor > 1 só clareia o material (muito escuro); some quando houver iluminação Phong
        return CatalogItem("Batarangue", model, color=(2.2, 2.2, 2.2))

    def _spawn(self, item):
        # Alguns itens, como o reator, são compostos por várias malhas agrupadas.
        if item.spawn_factory is not None:
            if any(obj.group_id == "reator" for obj in self.movables):
                print("Este objeto já existe nesta cena!")
                return

            group_objects, light_pos = item.spawn_factory()
            self.reactor_objects = group_objects
            self.reactor_anchor = group_objects[0]  # volume de colisão e referência de posição
            self.reactor_anchor.collision_shape = "circle"  # cilindro: o personagem contorna como círculo
            self.reactor_light_pos = light_pos
            self.movables.extend(group_objects)
            self.objects.extend(group_objects)
            self.dragger.settle_all(self.movables)
            return

        # Impede duplicar modelos comuns do catálogo.
        if any(obj.mesh is item.model for obj in self.movables):
            print("Este objeto já existe nesta cena!")
            return
        obj = SceneObject(item.model, color=item.color)
        obj.is_surface = item.is_surface
        obj.rests_on_surface = item.rests_on_surface
        obj.pickup_kind = item.pickup_kind
        obj.opens_minigame = item.opens_minigame
        self.movables.append(obj)
        self.objects.append(obj)
        self.dragger.settle(obj, self.movables)

    # ---------- callbacks ----------
    def _on_key(self, window, key, scancode, action, mods):
        if self.minigame.active:  # com o minigame aberto, só as teclas dele valem
            if action == glfw.PRESS:
                if key == glfw.KEY_ESCAPE:
                    self.minigame.close()
                elif key in (glfw.KEY_ENTER, glfw.KEY_KP_ENTER):
                    self.minigame.check()
                elif key == glfw.KEY_R:
                    self.minigame.restart()
            return
        if action != glfw.PRESS:
            return
        if key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window, True)
        elif key == glfw.KEY_F1:
            self._set_camera(self.ortho_cam)
        elif key == glfw.KEY_F2:
            self._set_camera(self.fp_cam)
        elif glfw.KEY_1 <= key <= glfw.KEY_9:  # 1..9 escolhem o slot da hotbar (câmera 2)
            if self.camera is self.fp_cam:
                self.inventory.selected = key - glfw.KEY_1
        elif key in (glfw.KEY_DELETE, glfw.KEY_BACKSPACE):
            self._remove_object()
        elif key == glfw.KEY_E:
            self._collect()

    def _on_mouse(self, window, x, y):
        if self.minigame.active:
            self.minigame.mouse_move(x, y)
            return
        if self.camera is self.ortho_cam:
            self.menu.update_hover(x, y)
            if self.dragger.active:
                origin, direction = self._cursor_ray(x, y)
                self.dragger.drag(origin, direction)
                return
        if self.camera is not self.fp_cam:
            return
        if self.first_mouse:
            self.last_x, self.last_y = x, y
            self.first_mouse = False
        self.fp_cam.rotate(x - self.last_x, y - self.last_y)
        self.last_x, self.last_y = x, y

    def _on_click(self, window, button, action, mods):
        if button != glfw.MOUSE_BUTTON_LEFT:
            return
        if self.minigame.active:
            x, y = glfw.get_cursor_pos(window)
            if action == glfw.PRESS:
                self.minigame.mouse_press(x, y, glfw.get_window_size(window))
            elif action == glfw.RELEASE:
                self.minigame.mouse_release(x, y, glfw.get_window_size(window))
            return
        if self.camera is self.fp_cam:  # câmera 2: clique abre o armário (se mirado) ou arremessa
            if action == glfw.PRESS:
                if self._find_wardrobe_target() is not None:
                    self._open_minigame()
                else:
                    self._throw()
            return
        # Seleção e movimento só na câmera aberta (ortográfica)
        if action == glfw.PRESS:
            x, y = glfw.get_cursor_pos(window)
            if self.menu.contains(x, y):  # clique no painel não atravessa pra cena
                index = self.menu.item_at(x, y)
                if index is not None:
                    self._spawn(self.catalog[index])
                return
            self._press = (x, y)
            origin, direction = self._cursor_ray(x, y)
            self.dragger.begin(origin, direction, self.movables)
        elif action == glfw.RELEASE:
            selected = self.dragger.selected
            if selected is not None and selected.opens_minigame:  # clique (sem arrastar) no armário
                x, y = glfw.get_cursor_pos(window)
                if math.hypot(x - self._press[0], y - self._press[1]) < CLICK_TOLERANCE:
                    self._open_minigame()
            self.dragger.end()

    def _on_scroll(self, window, x_offset, y_offset):
        if self.minigame.active:
            return
        if self.camera is self.fp_cam:  # câmera 2: scroll troca o item selecionado (hotbar)
            self._scroll_acc += y_offset
            while abs(self._scroll_acc) >= 1.0:
                step = -1 if self._scroll_acc > 0 else 1   # rolar pra baixo = próximo slot
                self.inventory.scroll(step)
                self._scroll_acc += step
            return
        """Scroll gira (em torno do eixo vertical) o objeto que está sendo arrastado
        ou, se nenhum, o que estiver embaixo do cursor."""
        target = self._target_under_cursor()
        if target is None:
            return

        target.rotation.y = (target.rotation.y + y_offset * ROTATION_STEP) % 360.0
        self.dragger.clamp_to_room(target)  # girar pode encostar o objeto na parede
        self.dragger.settle_all(self.movables)

    def _throw(self):
        now = glfw.get_time()
        if self.inventory.selected_kind() != "batarangue" or now - self.last_throw < THROW_COOLDOWN:
            return
        self.last_throw = now
        self.inventory.remove("batarangue")

        cam = self.fp_cam
        front = cam.front()
        start = cam.position + front * 0.8 + glm.vec3(0, -0.25, 0)  # sai da "mão"
        obj = SceneObject(self.held_item.model, color=self.held_item.color,
                          position=(start.x, start.y, start.z))
        obj.pickup_kind = "batarangue"
        self.flying.append(Projectile(obj, front * THROW_SPEED + glm.vec3(0, 1.5, 0)))
        self.objects.append(obj)

    def _update(self, dt):
        self._sync_cursor()
        for p in self.flying[:]:
            if p.update(dt, self.dragger):   # pousou: vira um objeto comum da sala
                self.flying.remove(p)
                self.movables.append(p.obj)

    def _draw_held_item(self):
        """Desenha o item do slot selecionado no canto da tela, fixo em relação à câmera."""
        kind = self.inventory.selected_kind()
        obj = self.held_objs.get(kind)
        if obj is None:
            return
        if kind == "batarangue" and glfw.get_time() - self.last_throw < THROW_COOLDOWN:
            return  # acabou de arremessar: a mão fica vazia por um instante

        position, rot_x, rot_y = HELD_POSES[kind]
        glClear(GL_DEPTH_BUFFER_BIT)                   # nunca atravessa as paredes
        self.shader.set_mat4("view", glm.mat4(1.0))    # coordenadas no espaço da câmera
        sway = math.sin(glfw.get_time() * 1.5) * 25.0  # balanço suave
        obj.position = glm.vec3(*position)
        obj.rotation = glm.vec3(rot_x, rot_y + sway, 0.0)
        obj.draw(self.shader)

    def _scatter_cards(self):
        """Espalha as cartas do Coringa em posições e giros aleatórios (o jogador não escolhe)."""
        self.card_mesh = Mesh.quad(1.0)
        self.card_texture = Texture(BASE_DIR / "texturas" / "carta_coringa.png")
        limit = ROOM_SIZE / 2.0 - 1.5
        cards = []
        while len(cards) < TOTAL_CARDS:
            x, z = random.uniform(-limit, limit), random.uniform(-limit, limit)
            if any(math.hypot(x - c.position.x, z - c.position.z) < 2.0 for c in cards):
                continue  # não deixa duas cartas coladas
            card = SceneObject(self.card_mesh, position=(x, 0.02, z), rotation=(0, random.uniform(0, 360), 0),
                               scale=(0.6, 1, 0.9), texture=self.card_texture, uv_scale=(1, -1))
            card.pickup_kind = "carta"
            cards.append(card)
        return cards

    def _find_pickup_target(self):
        """Item pegável que está sob a mira da câmera 2 e ao alcance (ou None)."""
        cam = self.fp_cam
        origin, direction = cam.position, cam.front()
        margin = glm.vec3(0.12)  # folga: itens finos (cartas) ficam mais fáceis de mirar
        best, best_t = None, PICKUP_RANGE
        for obj in [o for o in self.movables if o.pickup_kind] + self.cards:
            lo, hi = obj.world_aabb()
            t = ray_aabb(origin, direction, lo - margin, hi + margin)
            if t is not None and t <= best_t:
                best, best_t = obj, t
        return best

    def _find_wardrobe_target(self):
        """Armário sob a mira da câmera 2 e ao alcance (ou None)."""
        cam = self.fp_cam
        origin, direction = cam.position, cam.front()
        best, best_t = None, INTERACT_RANGE
        for obj in self.movables:
            if obj.opens_minigame:
                lo, hi = obj.world_aabb()
                t = ray_aabb(origin, direction, lo, hi)
                if t is not None and t <= best_t:
                    best, best_t = obj, t
        return best

    def _fp_prompt(self):
        """Texto do aviso central da câmera 2 (o que dá pra fazer com o que está na mira)."""
        item = self._find_pickup_target()
        if item is not None:
            return f"[E] pegar: {ITEM_NAMES[item.pickup_kind]}"
        if self._find_wardrobe_target() is not None:
            return "[Clique] abrir o armário de trajes"
        return None

    def _collect(self):
        if self.camera is not self.fp_cam:
            return
        target = self._find_pickup_target()
        if target is None:
            return
        if not self.inventory.add(target.pickup_kind):
            return  # hotbar cheia
        self.objects.remove(target)
        if target in self.cards:
            self.cards.remove(target)
        else:
            self.movables.remove(target)
            self.dragger.settle_all(self.movables)  # o que estava em cima volta pro chão

    def _world_to_window(self, point):
        """Posição de um ponto do mundo na janela (pixels, origem no canto superior esquerdo)."""
        win_w, win_h = glfw.get_window_size(self.window)
        fb_w, fb_h = glfw.get_framebuffer_size(self.window)
        s = glm.project(point, self.camera.view(), self.camera.projection(fb_w / fb_h),
                        glm.vec4(0, 0, fb_w, fb_h))
        return s.x * win_w / fb_w, (fb_h - s.y) * win_h / fb_h

    def _draw_wardrobe_labels(self):
        """Rótulo fixo acima de cada armário, para ele nunca passar despercebido (câmera 1)."""
        text = "Armário de trajes (clique)"
        w = self.ui.text_width(text, 14)
        for obj in self.movables:
            if obj.opens_minigame:
                lo, hi = obj.world_aabb()
                x, y = self._world_to_window(glm.vec3((lo.x + hi.x) / 2, hi.y + 0.2, (lo.z + hi.z) / 2))
                self.ui.rect(x - w / 2 - 8, y - 32, w + 16, 24, (0, 0, 0, 0.75))
                self.ui.rect(x - w / 2 - 8, y - 32, 3, 24, YELLOW)
                self.ui.text(text, x - w / 2, y - 28, 14, YELLOW)

    def _hover_hint(self):
        """Dica ao passar o mouse sobre um objeto interativo (câmera 1)."""
        if self.dragger.active:
            return None
        x, y = glfw.get_cursor_pos(self.window)
        if self.menu.contains(x, y):
            return None
        origin, direction = self._cursor_ray(x, y)
        obj, _ = self.dragger.pick(origin, direction, self.movables)
        if obj is not None and obj.opens_minigame:
            return "Clique para abrir o armário de trajes"
        return None

    def _target_under_cursor(self):
        """Objeto alvo das ações de teclado/scroll: o que está sendo arrastado ou,
        se nenhum, o que está sob o cursor. Só vale na câmera ortográfica."""
        if self.camera is not self.ortho_cam:
            return None
        x, y = glfw.get_cursor_pos(self.window)
        if self.menu.contains(x, y):
            return None
        if self.dragger.selected is not None:
            return self.dragger.selected
        origin, direction = self._cursor_ray(x, y)
        target, _ = self.dragger.pick(origin, direction, self.movables)
        return target

    def _remove_object(self):
        target = self._target_under_cursor()
        if target is None:
            return

        # Se o alvo pertence a um grupo, remove todas as peças de uma vez.
        group_id = target.group_id
        if group_id is not None:
            removed = [obj for obj in self.movables if obj.group_id == group_id]
        else:
            removed = [target]

        if self.dragger.selected in removed:
            self.dragger.end()

        for obj in removed:
            if obj in self.movables:
                self.movables.remove(obj)
            if obj in self.objects:
                self.objects.remove(obj)

        # A luz pontual só existe enquanto o grupo do reator estiver na cena.
        if group_id == "reator":
            self.reactor_objects = []
            self.reactor_anchor = None
            self.reactor_light_pos = glm.vec3(0.0, 0.0, 0.0)

        self.dragger.settle_all(self.movables)  # o que estava em cima volta pro chão

    def _cursor_ray(self, x, y):
        """Raio (origem, direção) no mundo que passa pelo pixel (x, y) do cursor."""
        win_w, win_h = glfw.get_window_size(self.window)
        fb_w, fb_h = glfw.get_framebuffer_size(self.window)
        px = x * fb_w / win_w
        py = fb_h - y * fb_h / win_h          # o GLFW conta o y de cima pra baixo
        view = self.camera.view()
        proj = self.camera.projection(fb_w / fb_h)
        viewport = glm.vec4(0, 0, fb_w, fb_h)
        near = glm.unProject(glm.vec3(px, py, 0.0), view, proj, viewport)
        far = glm.unProject(glm.vec3(px, py, 1.0), view, proj, viewport)
        return near, glm.normalize(far - near)

    def _on_resize(self, window, width, height):
        glViewport(0, 0, width, height)

    def _set_camera(self, camera):
        self.dragger.end()
        self.camera = camera
        self.first_mouse = True
        if camera is self.fp_cam:
            self._resolve_player()  # se algo foi colocado em cima do personagem, ele é empurrado para fora
        self._sync_cursor()

    def _sync_cursor(self):
        """Cursor livre na câmera 1 e no minigame; preso (mira) na câmera 2."""
        want = (glfw.CURSOR_NORMAL if self.minigame.active or self.camera is self.ortho_cam
                else glfw.CURSOR_DISABLED)
        if want == self._cursor_mode:
            return
        self._cursor_mode = want
        glfw.set_input_mode(self.window, glfw.CURSOR, want)
        self.first_mouse = True
        if want == glfw.CURSOR_NORMAL:  # centraliza, pois o cursor "virtual" da câmera 2 pode estar longe
            win_w, win_h = glfw.get_window_size(self.window)
            glfw.set_cursor_pos(self.window, win_w / 2, win_h / 2)

    def _open_minigame(self):
        self.minigame.open()
        self._sync_cursor()

    # ---------- loop ----------
    def _process_input(self, dt):
        if self.camera is not self.fp_cam:
            return
        w = self.window
        forward = int(glfw.get_key(w, glfw.KEY_W) == glfw.PRESS) - int(glfw.get_key(w, glfw.KEY_S) == glfw.PRESS)
        right = int(glfw.get_key(w, glfw.KEY_D) == glfw.PRESS) - int(glfw.get_key(w, glfw.KEY_A) == glfw.PRESS)
        if forward or right:
            self._move_player(forward, right, dt)

    def _player_obstacles(self):
        """Objetos que bloqueiam o personagem. Em um grupo com volume de colisão invisível
        (o reator), só o volume conta: as peças visíveis estão dentro dele."""
        grouped = {o.group_id for o in self.movables if o.group_id is not None and not o.visible}
        return [o for o in self.movables if o.group_id not in grouped or not o.visible]

    def _resolve_player(self):
        pos = self.fp_cam.position
        pos.x, pos.z = self.player_collision.resolve(pos.x, pos.z, self._player_obstacles())

    def _move_player(self, forward, right, dt):
        self.fp_cam.move(forward, right, dt)
        self._resolve_player()

    def _render(self):
        fb_w, fb_h = glfw.get_framebuffer_size(self.window)
        aspect = fb_w / fb_h if fb_h else 1.0

        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        if self.minigame.active:  # tela 2D do minigame no lugar da cena 3D
            win_w, win_h = glfw.get_window_size(self.window)
            if win_w and win_h:
                self.ui.begin(win_w, win_h, fb_w / win_w)
                self.minigame.draw(self.ui, win_w, win_h)
                self.ui.end()
            return

        self.shader.use()
        self.shader.set_mat4("view", self.camera.view())
        self.shader.set_mat4("projection", self.camera.projection(aspect))
        self.shader.set_vec3("lightDir", self.light_dir)
        camera_world = glm.inverse(self.camera.view()) * glm.vec4(0, 0, 0, 1)
        self.shader.set_vec3("viewPos", glm.vec3(camera_world))
        # A luz acompanha o reator; sem reator, sua intensidade fica zerada.
        if self.reactor_anchor is not None:
            self.reactor_light_pos = glm.vec3(
                self.reactor_anchor.position.x,
                self.reactor_anchor.position.y + 1.55,
                self.reactor_anchor.position.z
            )
            light_intensity = 5.0
        else:
            self.reactor_light_pos = glm.vec3(0.0, 0.0, 0.0)
            light_intensity = 0.0

        self.shader.set_vec3("pointLightPos", self.reactor_light_pos)
        self.shader.set_vec3("pointLightColor", glm.vec3(0.18, 0.72, 1.0))
        self.shader.set_float("pointLightIntensity", light_intensity)

        for obj in self.objects:
            obj.draw(self.shader)

        if self.camera is self.fp_cam:
            self._draw_held_item()

        win_w, win_h = glfw.get_window_size(self.window)
        if win_w and win_h:
            self.ui.begin(win_w, win_h, fb_w / win_w)
            if self.camera is self.ortho_cam:  # menu só na câmera de organização
                self.menu.draw(self.ui)
                self._draw_wardrobe_labels()
                hint = self._hover_hint()
                if hint:
                    mx, my = glfw.get_cursor_pos(self.window)
                    w = self.ui.text_width(hint, 14)
                    self.ui.rect(mx + 14, my + 18, w + 16, 26, (0, 0, 0, 0.7))
                    self.ui.text(hint, mx + 22, my + 22, 14, YELLOW)
            else:                              # mira, aviso de item e mochila na câmera 2
                self.hud.draw(self.ui, win_w, win_h, self.inventory, TOTAL_CARDS, self._fp_prompt())
            self.ui.end()

    def run(self):
        """Loop principal: eventos, atualização da cena e renderização."""
        last_time = glfw.get_time()

        try:
            while not glfw.window_should_close(self.window):
                # Delta time evita que o movimento dependa da taxa de quadros.
                now = glfw.get_time()
                dt = min(now - last_time, 0.05)
                last_time = now

                # 1. Processa eventos do teclado e do mouse.
                glfw.poll_events()

                # 2. Atualiza os elementos da cena.
                self._process_input(dt)
                self._update(dt)

                # 3. Desenha e apresenta o quadro.
                self._render()
                glfw.swap_buffers(self.window)
        finally:
            # Encerra o GLFW mesmo se ocorrer um erro durante o loop.
            glfw.terminate()


def main():
    """Ponto de entrada da aplicação."""
    app = App()
    app.run()


if __name__ == "__main__":
    main()