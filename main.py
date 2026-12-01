import pygame
import sys
import random
import math
import array
import os

# Инициализация Pygame и микшера для процедурных звуков
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

# Положи свой аудиофайл рядом с main.py и назови его music.mp3.
# При необходимости поменяй только имя файла в этой строке.
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MUSIC_FILE = os.path.join(BASE_DIR, "assets/music.mp3")

# Константы экрана
WIDTH, HEIGHT = 1050, 650
VIEW_W = 760  # Ширина 3D-окна (справа 290px под панель UI)
VIEW_CX = VIEW_W // 2
VIEW_CY = HEIGHT // 2
FOV = 520
NEAR_PLANE = 0.2

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Симулятор Хаты 3D")
clock = pygame.time.Clock()

# Цвета
WHITE = (245, 245, 245)
BLACK = (15, 15, 18)
GRAY = (100, 100, 105)
LIGHT_GRAY = (175, 175, 180)
DARK_GRAY = (45, 45, 50)
PANEL_BG = (28, 30, 36)
RED = (210, 45, 45)
GREEN = (45, 195, 75)
BLUE = (50, 130, 220)
YELLOW = (235, 200, 40)
ORANGE = (235, 130, 30)
PURPLE = (155, 65, 215)
BROWN = (115, 75, 45)
DARK_BROWN = (75, 48, 28)
SKIN_MAXIM = (235, 195, 165)
SKIN_SEVA = (195, 210, 190)

# Шрифты
font_small = pygame.font.SysFont("arial", 16)
font_med = pygame.font.SysFont("arial", 20, bold=True)
font_large = pygame.font.SysFont("arial", 34, bold=True)
font_title = pygame.font.SysFont("arial", 44, bold=True)


# --- ПРОЦЕДУРНЫЙ ГЕНЕРАТОР ЗВУКОВ ---
def make_sound(freq_start, freq_end, duration, vol=0.25, wave="sine", noise=0.0):
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    buf = array.array("h")
    phase = 0.0
    for i in range(n_samples):
        t = i / n_samples
        freq = freq_start + (freq_end - freq_start) * t
        phase += 2.0 * math.pi * freq / sample_rate
        if wave == "sine":
            val = math.sin(phase)
        elif wave == "square":
            val = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "saw":
            val = 2.0 * ((phase / (2 * math.pi)) % 1.0) - 1.0
        else:
            val = 0.0
        if noise > 0:
            val = val * (1.0 - noise) + (random.random() * 2.0 - 1.0) * noise
        env = 1.0 - t
        if i < 400:
            env *= i / 400.0
        sample = int(max(-1.0, min(1.0, val * env * vol)) * 32767)
        buf.append(sample)
    return pygame.mixer.Sound(buffer=buf)


try:
    SND_CLICK = make_sound(600, 900, 0.07, 0.2, "sine")
    SND_GOOD = make_sound(380, 760, 0.16, 0.25, "sine")
    SND_BAD = make_sound(240, 90, 0.35, 0.35, "saw", noise=0.2)
    SND_SLAP = make_sound(180, 60, 0.14, 0.4, "square", noise=0.6)
    SND_SMOKE = make_sound(120, 80, 0.4, 0.25, "sine", noise=0.85)
    SND_ALARM = make_sound(520, 480, 0.22, 0.25, "square")
    SND_WIN = make_sound(440, 880, 0.45, 0.3, "sine")
    SND_SCRUB = make_sound(300, 420, 0.12, 0.2, "sine", noise=0.75)
    SND_CHIFIR = make_sound(260, 520, 0.18, 0.22, "sine", noise=0.25)
    SND_SNORE = make_sound(95, 70, 0.45, 0.25, "saw", noise=0.35)
    SND_PHONE = make_sound(880, 1120, 0.09, 0.2, "square")
    SOUND_ENABLED = True
except Exception:
    SOUND_ENABLED = False


def play_snd(snd):
    if SOUND_ENABLED and snd:
        snd.play()


def format_time(seconds):
    mins = int(seconds) // 60
    secs = seconds % 60
    return f"{mins:02d}:{secs:05.2f}"


# --- ПРЕДРАСЧЕТ ШЕЙДЕРНЫХ ТЕКСТУР (ВИНЬЕТКА, СВЕЧЕНИЕ) ---
def create_vignette_surface(w, h):
    surf = pygame.Surface((w, h))
    cx, cy = w / 2.0, h / 2.0
    max_dist = math.hypot(cx, cy)
    sw, sh = w // 4, h // 4
    small = pygame.Surface((sw, sh))
    for y in range(sh):
        for x in range(sw):
            dx = (x * 4 - cx) / max_dist
            dy = (y * 4 - cy) / max_dist
            d = math.hypot(dx, dy)
            v = max(0.32, min(1.0, 1.08 - (d ** 1.85) * 0.78))
            small.set_at((x, y), (int(250 * v), int(252 * v), int(255 * v)))
    return pygame.transform.smoothscale(small, (w, h))


def create_glow_sprite(radius, color):
    size = radius * 2
    surf = pygame.Surface((size, size))
    for r in range(radius, 0, -2):
        t = 1.0 - (r / radius)
        intensity = t ** 2.2
        c = (
            min(255, int(color[0] * intensity)),
            min(255, int(color[1] * intensity)),
            min(255, int(color[2] * intensity)),
        )
        pygame.draw.circle(surf, c, (radius, radius), r)
    return surf


VIGNETTE_SURF = create_vignette_surface(VIEW_W, HEIGHT)
GLOW_WARM = create_glow_sprite(110, (120, 95, 45))
GLOW_WINDOW = create_glow_sprite(135, (45, 75, 115))
GLOW_RED = create_glow_sprite(115, (140, 25, 25))


# Загадки от Максима (когда играешь за Севу)
RIDDLES = [
    {
        "q": "Лежит на столе мыло и хлеб. Что возьмешь?",
        "opts": ["1. Хлеб (мыло на столе — западло)", "2. Мыло (гигиена важна)", "3. Оба предмета сразу"],
        "correct": 0,
    },
    {
        "q": "Новичок зашел в хату и кинул полотенце на пол у входа. Как поступишь?",
        "opts": ["1. Вытру об него ноги", "2. Перешагну или подниму", "3. Пну полотенце в угол"],
        "correct": 1,
    },
    {
        "q": "Упала ложка со стола прямо возле параши. Твои действия?",
        "opts": ["1. Помою с мылом и буду есть", "2. Подниму и продую", "3. Не трогать — она уже зашкварена"],
        "correct": 2,
    },
    {
        "q": "Тебе предлагают сыграть в карты «под интерес». Согласишься?",
        "opts": ["1. Да, вдруг повезет!", "2. Откажусь — не знаешь броду, не лезь", "3. Поставлю на кон шконку Максима"],
        "correct": 1,
    },
]

# --- КОЛЛАЙДЕРЫ МЕБЕЛИ (x, z, half_w, half_d) ---
FURNITURE_COLLIDERS = [
    (-3.7, 2.2, 1.15, 1.65),   # Шконка Максима
    (0.0, 0.3, 1.0, 1.0),      # Общак (Стол)
    (-4.2, -3.8, 0.7, 0.7),    # Нычка в стене
    (4.0, -3.8, 0.7, 0.7),     # Параша
    (3.15, 2.2, 0.95, 1.45),   # Вторая шконка с магнитофоном
]

# Мягкие тени на полу под объектами (x, z, w, d)
STATIC_FLOOR_SHADOWS = [
    (-3.7, 2.2, 2.2, 3.2),     # Под шконкой
    (0.0, 0.3, 1.9, 1.9),      # Под столом
    (-4.2, -3.8, 1.2, 1.2),    # Под нычкой
    (4.0, -3.8, 1.25, 1.25),   # Под парашей
    (3.15, 2.2, 1.8, 2.7),     # Под второй шконкой
]


class Button:
    def __init__(self, x, y, w, h, text, color, hover_color, text_color=WHITE):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color

    def draw(self, surface, mouse_pos):
        is_hover = self.rect.collidepoint(mouse_pos)
        c = self.hover_color if is_hover else self.color
        pygame.draw.rect(surface, c, self.rect, border_radius=8)
        pygame.draw.rect(surface, WHITE if is_hover else LIGHT_GRAY, self.rect, 2, border_radius=8)
        txt_surf = font_med.render(self.text, True, self.text_color)
        txt_rect = txt_surf.get_rect(center=self.rect.center)
        surface.blit(txt_surf, txt_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)


class ToggleSwitch:
    """Красивый тумблер для главного меню (переключение бесконечного режима)."""
    def __init__(self, x, y, w, h, label):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.value = False

    def draw(self, surface, mouse_pos):
        is_hover = self.rect.collidepoint(mouse_pos)
        bg_col = (36, 48, 42) if self.value else (38, 40, 48)
        border_col = GREEN if self.value else (WHITE if is_hover else LIGHT_GRAY)
        pygame.draw.rect(surface, bg_col, self.rect, border_radius=10)
        pygame.draw.rect(surface, border_col, self.rect, 2, border_radius=10)

        # Короткая подпись слева: оставляем свободное место под ползунок.
        status_txt = "ВКЛ — без квестов" if self.value else "ВЫКЛ — квесты на время"
        txt_col = GREEN if self.value else LIGHT_GRAY

        # Сам ползунок тумблера справа
        sw_w, sw_h = 68, 30
        sw_x = self.rect.right - sw_w - 16

        lbl_surf = font_small.render(f"{self.label}: {status_txt}", True, txt_col)
        text_area = pygame.Rect(
            self.rect.x + 18, self.rect.y,
            max(0, sw_x - self.rect.x - 34), self.rect.height
        )
        old_clip = surface.get_clip()
        surface.set_clip(text_area)
        surface.blit(lbl_surf, (text_area.x, self.rect.centery - lbl_surf.get_height() // 2))
        surface.set_clip(old_clip)
        sw_y = self.rect.centery - sw_h // 2
        track_col = GREEN if self.value else DARK_GRAY
        pygame.draw.rect(surface, track_col, (sw_x, sw_y, sw_w, sw_h), border_radius=15)
        pygame.draw.rect(surface, WHITE, (sw_x, sw_y, sw_w, sw_h), 2, border_radius=15)

        knob_x = sw_x + sw_w - 15 if self.value else sw_x + 15
        pygame.draw.circle(surface, WHITE, (knob_x, self.rect.centery), 11)

    def handle_click(self, pos):
        if self.rect.collidepoint(pos):
            self.value = not self.value
            play_snd(SND_CLICK)
            return True
        return False


# --- 3D ГЕОМЕТРИЯ И BACK-FACE CULLING ---
def get_visible_box_faces(x, y, z, w, h, d, color, top_color, cx, cy, cz):
    hw, hd = w / 2.0, d / 2.0
    x0, x1 = x - hw, x + hw
    y0, y1 = y, y + h
    z0, z1 = z - hd, z + hd

    c_front = color
    c_side = (max(0, int(color[0] * 0.84)), max(0, int(color[1] * 0.84)), max(0, int(color[2] * 0.84)))
    c_top = top_color if top_color else (
        min(255, int(color[0] * 1.15)),
        min(255, int(color[1] * 1.15)),
        min(255, int(color[2] * 1.15)),
    )

    faces = []
    if cz < z0:
        faces.append(([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], c_front, (0, 0, -1)))
    elif cz > z1:
        faces.append(([(x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)], c_front, (0, 0, 1)))

    if cx < x0:
        faces.append(([(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)], c_side, (-1, 0, 0)))
    elif cx > x1:
        faces.append(([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], c_side, (1, 0, 0)))

    if cy > y1:
        faces.append(([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], c_top, (0, 1, 0)))
    elif cy < y0:
        faces.append(([(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)], c_side, (0, -1, 0)))

    return faces


def build_room_shell():
    faces = []
    step = 2.0
    for ix in range(-5, 5, 2):
        for iz in range(-5, 5, 2):
            checker = (ix + iz) % 4 == 0
            fc = (56, 58, 64) if checker else (48, 50, 56)
            faces.append(([(ix, 0, iz), (ix + step, 0, iz), (ix + step, 0, iz + step), (ix, 0, iz + step)], fc, (0, 1, 0)))
            cc = (36, 38, 44)
            faces.append(([(ix, 3.6, iz), (ix + step, 3.6, iz), (ix + step, 3.6, iz + step), (ix, 3.6, iz + step)], cc, (0, -1, 0)))

    for ix in range(-5, 5, 2):
        wc1 = (78, 82, 90) if (ix % 4 == 0) else (72, 76, 84)
        faces.append(([(ix, 0, 5), (ix + step, 0, 5), (ix + step, 3.6, 5), (ix, 3.6, 5)], wc1, (0, 0, -1)))
        faces.append(([(ix, 0, -5), (ix + step, 0, -5), (ix + step, 3.6, -5), (ix, 3.6, -5)], wc1, (0, 0, 1)))

    for iz in range(-5, 5, 2):
        wc2 = (68, 72, 80) if (iz % 4 == 0) else (63, 67, 75)
        faces.append(([(-5, 0, iz), (-5, 0, iz + step), (-5, 3.6, iz + step), (-5, 3.6, iz)], wc2, (1, 0, 0)))
        faces.append(([(5, 0, iz), (5, 0, iz + step), (5, 3.6, iz + step), (5, 3.6, iz)], wc2, (-1, 0, 0)))

    return faces


ROOM_SHELL_FACES = build_room_shell()


def build_character_3d(x, z, is_maxim, is_guard, cx, cy, cz, fear_shake=0.0):
    """Собирает 3D-модель персонажа. Если fear_shake > 0 (Сева боится Максима), его части тела трясутся."""
    faces = []
    if is_guard:
        faces.extend(get_visible_box_faces(x, 0.0, z, 0.56, 1.35, 0.36, (30, 55, 110), (45, 75, 140), cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.35, z, 0.62, 0.06, 0.38, RED, RED, cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.41, z, 0.38, 0.36, 0.36, (235, 195, 170), (235, 195, 170), cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.77, z, 0.48, 0.16, 0.48, (25, 45, 95), RED, cx, cy, cz))
    elif is_maxim:
        faces.extend(get_visible_box_faces(x, 0.0, z, 0.58, 1.28, 0.38, (25, 25, 30), (35, 35, 42), cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.28, z, 0.50, 0.08, 0.40, YELLOW, YELLOW, cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.36, z, 0.38, 0.16, 0.36, SKIN_MAXIM, SKIN_MAXIM, cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.52, z, 0.40, 0.10, 0.38, BLACK, SKIN_MAXIM, cx, cy, cz))
        faces.extend(get_visible_box_faces(x, 1.62, z, 0.38, 0.12, 0.36, SKIN_MAXIM, (70, 55, 45), cx, cy, cz))
    else:
        # Тряска Севы от страха (ноги дрожат чуть меньше, корпус и голова трясутся сильнее)
        sx_body = random.uniform(-0.045, 0.045) * fear_shake if fear_shake > 0 else 0.0
        sz_body = random.uniform(-0.045, 0.045) * fear_shake if fear_shake > 0 else 0.0
        sx_head = random.uniform(-0.075, 0.075) * fear_shake if fear_shake > 0 else 0.0
        sz_head = random.uniform(-0.075, 0.075) * fear_shake if fear_shake > 0 else 0.0

        faces.extend(get_visible_box_faces(x, 0.0, z, 0.48, 0.60, 0.32, (60, 65, 70), (75, 80, 85), cx, cy, cz))
        faces.extend(get_visible_box_faces(x + sx_body, 0.60, z + sz_body, 0.48, 0.58, 0.32, (85, 90, 95), (95, 100, 105), cx, cy, cz))
        faces.extend(get_visible_box_faces(x + sx_head, 1.18, z + sz_head, 0.34, 0.15, 0.32, SKIN_SEVA, SKIN_SEVA, cx, cy, cz))
        faces.extend(get_visible_box_faces(x + sx_head, 1.33, z + sz_head, 0.35, 0.08, 0.33, (195, 60, 60), SKIN_SEVA, cx, cy, cz))
        faces.extend(get_visible_box_faces(x + sx_head, 1.41, z + sz_head, 0.34, 0.13, 0.32, SKIN_SEVA, (130, 135, 125), cx, cy, cz))
    return faces


class Game:
    def __init__(self):
        self.state = "MENU"  # MENU, PLAY, GAMEOVER, WIN, GUARD_ANIM
        self.character = None
        self.endless_mode = False
        self.actions_count = 0

        self.authority = 50.0
        self.withdrawal = 0.0
        self.smoke = 0.0
        self.message = ""
        self.msg_timer = 0
        self.reason = ""

        # Состояние музыки магнитофона (аудиофайл задается в MUSIC_FILE вверху файла).
        self.music_loaded = False
        self.music_paused = False

        # Шейдеры включены по умолчанию (переключение на F1)
        self.shaders_enabled = True
        self.shader_time = 0.0
        self.high_boost_timer = 0

        # Вспомогательные поверхности для пост-обработки
        self.view_surf = pygame.Surface((VIEW_W, HEIGHT))
        self.bloom_small = pygame.Surface((VIEW_W // 4, HEIGHT // 4))
        self.bloom_full = pygame.Surface((VIEW_W, HEIGHT))
        self.aberration_surf = pygame.Surface((VIEW_W, HEIGHT))

        # 3D Камера игрока
        self.cam_x = 0.0
        self.cam_y = 1.7
        self.cam_z = -1.5
        self.yaw = 0.0
        self.pitch = 0.0
        self.cam_roll = 0.0
        self.bob_phase = 0.0
        self.mouse_locked = False

        # --- СИСТЕМА АНИМАЦИЙ ДЕЙСТВИЙ ОТ ПЕРВОГО ЛИЦА ---
        self.action_anim = None
        self.action_timer = 0.0
        self.action_duration = 1.0
        self.action_title = ""
        self.action_done_flag = False
        self.saved_cam_pos = (0.0, 1.7, 0.0, 0.0, 0.0)

        # Координаты, отдача и страх NPC в 3D
        self.npc_x = -2.2
        self.npc_z = 1.8
        self.npc_recoil_x = 0.0
        self.npc_recoil_z = 0.0
        self.seva_fear = 0.0  # Насколько сильно Сева трясется при приближении Максима (0.0 .. 1.0)

        # Таймер спидрана и бесконечного режима
        self.run_time = 0.0
        self.best_time = None
        self.best_endless_time = None

        # Эффекты и 3D-частицы действий
        self.shake_timer = 0
        self.smoke_particles_3d = []
        self.action_particles_3d = []

        # 3D пылинки в воздухе для шейдера объемного света
        self.dust_particles = [
            {
                "x": random.uniform(-4.4, 4.4),
                "y": random.uniform(0.3, 3.3),
                "z": random.uniform(-4.4, 4.4),
                "vy": random.uniform(-0.003, 0.003),
                "phase": random.uniform(0, 6.28),
            }
            for _ in range(42)
        ]

        # Глазок надзирателя на двери
        self.peephole_state = "CLOSED"
        self.peephole_timer = 220

        # Таракан Валера на полу
        self.roach_x = 1.5
        self.roach_z = 2.0
        self.roach_vx = 0.04
        self.roach_vz = 0.03
        self.roach_alive = True
        self.roach_respawn = 0

        # Анимация мента
        self.guard_x = 0.0
        self.guard_z = -4.8
        self.guard_phase = "ENTER"
        self.guard_wait = 0

        # Загадки от Максима (для Севы)
        self.riddle_active = False
        self.current_riddle = None
        self.riddle_timer = 0.0
        self.next_riddle_cooldown = 700
        self.riddle_buttons = []

        # Быстрое событие "Подколоть Севу" (для Максима)
        self.tease_active = False
        self.tease_timer = 0.0
        self.next_tease_cooldown = 450

        # Тумблер бесконечного режима и кнопки меню
        self.toggle_endless = ToggleSwitch(
            WIDTH // 2 - 330, 130, 660, 46, "БЕСКОНЕЧНЫЙ РЕЖИМ"
        )
        self.btn_maxim = Button(
            140, 235, 350, 215, "МАКСИМ (Блатной)", (40, 42, 52), (65, 70, 88), YELLOW
        )
        self.btn_seva = Button(
            560, 235, 350, 215, "СЕВА (Наркоман)", (40, 42, 52), (65, 70, 88), GREEN
        )
        self.btn_restart = Button(
            WIDTH // 2 - 160, 480, 320, 60, "ВЕРНУТЬСЯ В МЕНЮ", BLUE, (80, 165, 250)
        )

        # Интерактивные 3D зоны (x, y, z, radius, name, id)
        self.interact_points = [
            (-3.7, 0.45, 2.2, 1.85, "Шконка Максима", "bed_maxim"),
            (0.0, 0.65, 0.3, 1.75, "Общак (Стол с чифирем)", "table"),
            (0.0, 2.1, 4.8, 1.9, "Окно (Решетка)", "window"),
            (-4.2, 0.9, -3.8, 1.65, "Нычка в стене", "stash"),
            (4.0, 0.55, -3.8, 1.65, "Параша", "toilet"),
            (2.2, 0.1, -3.8, 1.45, "Коврик Севы у параши", "rug_seva"),
            (3.15, 0.92, 1.35, 1.75, "Магнитофон на второй шконке", "radio"),
        ]

        self.quests = {}

    def set_mouse_lock(self, locked):
        self.mouse_locked = locked
        pygame.event.set_grab(locked)
        pygame.mouse.set_visible(not locked)
        if locked:
            pygame.mouse.get_rel()

    def start_game(self, char_type):
        play_snd(SND_CLICK)
        self.character = char_type
        self.endless_mode = self.toggle_endless.value
        self.actions_count = 0
        self.state = "PLAY"
        self.smoke_particles_3d.clear()
        self.action_particles_3d.clear()
        self.shake_timer = 0
        self.high_boost_timer = 0
        self.action_anim = None
        self.cam_roll = 0.0
        self.npc_recoil_x = 0.0
        self.npc_recoil_z = 0.0
        self.seva_fear = 0.0
        self.peephole_state = "CLOSED"
        # В бесконечном режиме облавы/проверки в глазок очень редкие
        self.peephole_timer = random.randint(1200, 1900) if self.endless_mode else random.randint(200, 340)
        self.roach_alive = True
        self.run_time = 0.0

        self.riddle_active = False
        self.current_riddle = None
        self.next_riddle_cooldown = random.randint(1800, 2600) if self.endless_mode else random.randint(600, 900)
        self.tease_active = False
        self.tease_timer = 0.0
        self.next_tease_cooldown = random.randint(1300, 2000) if self.endless_mode else random.randint(360, 540)

        self.yaw = 0.0
        self.pitch = 0.0
        self.set_mouse_lock(True)

        if char_type == "MAXIM":
            self.authority = 75.0 if self.endless_mode else 70.0
            self.cam_x, self.cam_z = -1.8, 1.5
            self.npc_x, self.npc_z = 2.2, -3.5
            mode_msg = " [БЕСКОНЕЧНЫЙ РЕЖИМ]" if self.endless_mode else ""
            self.show_message(f"Ты — Максим{mode_msg}. Подойди к Севе — увидишь, как он затрясется!")
            self.quests = {
                "chifir": {"name": "Заварить чифирь на столе", "done": False},
                "window": {"name": "Крикнуть братве в окно", "done": False},
                "stash": {"name": "Сделать звонок из нычки", "done": False},
                "sleep": {"name": "Отдохнуть на шконке", "done": False},
                "slap": {"name": "Дать леща Севе (подойти к нему)", "done": False},
            }
        else:
            self.authority = 55.0 if self.endless_mode else 40.0
            self.withdrawal = 15.0 if self.endless_mode else 20.0
            self.smoke = 0.0
            self.cam_x, self.cam_z = 2.0, -2.5
            self.npc_x, self.npc_z = -2.2, 1.8
            mode_msg = " [БЕСКОНЕЧНЫЙ РЕЖИМ]" if self.endless_mode else ""
            self.show_message(f"Ты — Сева{mode_msg}. Кури на ПРОБЕЛ, следи за Глазком на двери!")
            self.quests = {
                "clean": {"name": "Отдраить парашу", "done": False},
                "stash": {"name": "Найти закладку в нычке", "done": False},
                "smoke": {"name": "Снять ломку (ПРОБЕЛ)", "done": False},
                "rug": {"name": "Поплакать на коврике", "done": False},
                "roach": {"name": "Поймать таракана Валеру на полу", "done": False},
            }

    def show_message(self, text):
        self.message = text
        self.msg_timer = 180

    def toggle_radio_music(self):
        """Включает музыку по кругу или ставит ее на паузу."""
        try:
            if self.music_paused:
                pygame.mixer.music.unpause()
                self.music_paused = False
                self.show_message("Магнитофон: музыка продолжает играть.")
            elif pygame.mixer.music.get_busy():
                pygame.mixer.music.pause()
                self.music_paused = True
                self.show_message("Магнитофон: музыка на паузе.")
            else:
                if not self.music_loaded:
                    pygame.mixer.music.load(MUSIC_FILE)
                    pygame.mixer.music.set_volume(0.55)
                    self.music_loaded = True
                pygame.mixer.music.play(-1)
                self.music_paused = False
                self.show_message("Магнитофон: музыка включена (E — пауза).")
        except (pygame.error, OSError) as exc:
            print(f"Не удалось загрузить музыку из {MUSIC_FILE}: {exc}")
            self.show_message("Нет music.mp3! Положи музыку рядом с main.py.")

    def update_endless_record(self):
        if self.endless_mode:
            if self.best_endless_time is None or self.run_time > self.best_endless_time:
                self.best_endless_time = self.run_time

    def start_action_anim(self, anim_type, duration, title):
        self.action_anim = anim_type
        self.action_timer = 0.0
        self.action_duration = duration
        self.action_title = title
        self.action_done_flag = False
        self.saved_cam_pos = (self.cam_x, self.cam_y, self.cam_z, self.yaw, self.pitch)

    def trigger_guard_arrest(self, reason_text):
        play_snd(SND_BAD)
        self.action_anim = None
        self.cam_roll = 0.0
        self.update_endless_record()
        self.state = "GUARD_ANIM"
        self.reason = reason_text
        self.riddle_active = False
        self.tease_active = False
        self.guard_x = 0.0
        self.guard_z = -4.7
        self.guard_phase = "ENTER"
        self.guard_wait = 0
        self.shake_timer = 20
        self.show_message("🚨 МЕНТ ЗАШЕЛ В ХАТУ! ТЕБЯ УВОДЯТ В КАРЦЕР! 🚨")

    def trigger_riddle(self):
        play_snd(SND_ALARM)
        self.riddle_active = True
        self.current_riddle = random.choice(RIDDLES)
        self.riddle_timer = 12.0 if self.endless_mode else 10.0
        self.set_mouse_lock(False)
        self.riddle_buttons = []
        for idx, opt_text in enumerate(self.current_riddle["opts"]):
            btn = Button(
                100,
                275 + idx * 65,
                570,
                52,
                opt_text,
                (45, 50, 65),
                (75, 85, 115),
                WHITE,
            )
            self.riddle_buttons.append(btn)

    def answer_riddle(self, choice_idx):
        if not self.riddle_active:
            return
        correct_idx = self.current_riddle["correct"]
        self.riddle_active = False
        self.current_riddle = None
        self.set_mouse_lock(True)

        if choice_idx == correct_idx:
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 10)
            self.show_message("Максим: «Грамотно толкуешь! Живи пока.» (+10 Выживание)")
        else:
            play_snd(SND_SLAP)
            self.shake_timer = 18
            self.authority /= 2.0
            if choice_idx == -1:
                self.show_message("Максим: «Чё молчишь, язык проглотил?! На леща!» (Шкала / 2)")
            else:
                self.show_message("Максим: «Неправильно по понятиям! Держи леща!» (Шкала / 2)")

        self.next_riddle_cooldown = random.randint(1800, 2800) if self.endless_mode else random.randint(600, 960)

    def trigger_tease(self):
        play_snd(SND_ALARM)
        self.tease_active = True
        self.tease_timer = 3.0 if self.endless_mode else 2.0

    def complete_tease(self, success):
        if not self.tease_active:
            return
        self.tease_active = False
        self.next_tease_cooldown = random.randint(1300, 2100) if self.endless_mode else random.randint(360, 600)
        if success:
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 8)
            phrases = [
                "Ты гаркнул: «Сева, место у параши не остыло?!» (+8 Авторитет)",
                "Ты подколол Севу: «Слышь, торчок, таракана не скури!» (+8 Авторитет)",
                "Ты цыкнул на Севу — тот вжался в коврик! (+8 Авторитет)",
            ]
            self.show_message(random.choice(phrases))
        else:
            play_snd(SND_BAD)
            self.shake_timer = 18
            self.authority /= 2.0
            self.show_message("Ты промолчал и дал слабину перед Севой! (Авторитет пополам!)")

    def can_stand_at(self, nx, nz):
        if abs(nx) > 4.35 or abs(nz) > 4.35:
            return False
        for cx, cz, hw, hd in FURNITURE_COLLIDERS:
            if abs(nx - cx) < hw and abs(nz - cz) < hd:
                return False
        if math.hypot(nx - self.npc_x, nz - self.npc_z) < 0.65:
            return False
        return True

    def find_looked_target(self):
        fx = math.sin(self.yaw) * math.cos(self.pitch)
        fy = math.sin(self.pitch)
        fz = math.cos(self.yaw) * math.cos(self.pitch)

        candidates = list(self.interact_points)
        npc_name = "Сева (Опущеный)" if self.character == "MAXIM" else "Максим (Блатной)"
        candidates.append((self.npc_x, 1.0, self.npc_z, 1.8, npc_name, "npc"))
        if self.roach_alive:
            candidates.append((self.roach_x, 0.1, self.roach_z, 1.6, "Таракан Валера", "roach"))

        best_target = None
        best_score = -1.0

        for tx, ty, tz, rad, name, obj_id in candidates:
            dx = tx - self.cam_x
            dy = ty - self.cam_y
            dz = tz - self.cam_z
            dist_3d = math.sqrt(dx * dx + dy * dy + dz * dz)
            dist_2d = math.hypot(dx, dz)
            if dist_2d > rad + 0.55 or dist_3d < 0.05:
                continue
            dot = (dx * fx + dy * fy + dz * fz) / dist_3d
            if dot > 0.78 and dot > best_score:
                best_score = dot
                best_target = (obj_id, name)

        return best_target

    def interact(self):
        if self.action_anim is not None:
            return

        target = self.find_looked_target()
        if not target:
            self.show_message("Подойди ближе и наведи прицел на объект в камере!")
            return

        obj_id, _ = target

        if obj_id == "roach" and self.roach_alive:
            play_snd(SND_CLICK)
            self.start_action_anim("ROACH", 0.95, "🪳 Ловим таракана Валеру...")
            return

        if obj_id == "radio":
            self.toggle_radio_music()
            return

        if obj_id == "npc":
            if self.character == "MAXIM":
                self.start_action_anim("SLAP", 0.75, "👋 Заряжаем сочного леща Севе...")
            else:
                play_snd(SND_BAD)
                self.shake_timer = 14
                self.authority -= 25
                self.show_message("Ты подошел слишком близко к Максиму и выхватил по шее! (-25)")
                self.check_win()
            return

        if self.character == "MAXIM":
            if obj_id == "bed_maxim":
                play_snd(SND_SNORE)
                self.start_action_anim("SLEEP", 1.7, "😴 Ложимся вздремнуть на шконку...")
            elif obj_id == "table":
                play_snd(SND_CHIFIR)
                self.start_action_anim("CHIFIR", 1.55, "☕ Завариваем и пьем крепкий чифирь...")
            elif obj_id == "window":
                play_snd(SND_GOOD)
                self.start_action_anim("WINDOW_SHOUT", 1.25, "📢 Кричим братве через решетку...")
            elif obj_id == "stash":
                play_snd(SND_PHONE)
                self.start_action_anim("STASH_PHONE", 1.45, "📱 Достаем мобилу из тайника в стене...")
            elif obj_id == "toilet":
                play_snd(SND_BAD)
                self.shake_timer = 20
                self.authority -= 50
                self.show_message("ЗАШКВАР! Блатной коснулся параши руками! Пацаны в шоке! (-50)")
            elif obj_id == "rug_seva":
                play_snd(SND_BAD)
                self.shake_timer = 15
                self.authority -= 30
                self.show_message("Зачем ты встал на коврик опущеного?! Понятия попутал?! (-30)")

        elif self.character == "SEVA":
            if obj_id == "bed_maxim":
                play_snd(SND_BAD)
                self.shake_timer = 20
                self.authority -= 45
                self.show_message("Ты сел на шконку Максима! Тебя жестко отпинали ногами! (-45)")
            elif obj_id == "table":
                play_snd(SND_CHIFIR)
                self.start_action_anim("DRINK_FORBIDDEN", 1.2, "☕ Пьем чифирь из кружки Максима...")
            elif obj_id == "window":
                play_snd(SND_SCRUB)
                self.start_action_anim("WINDOW_FAN", 1.35, "💨 Машем тряпкой и проветриваем дым в окно...")
            elif obj_id == "stash":
                play_snd(SND_SCRUB)
                self.start_action_anim("STASH_DRUG", 1.4, "🧱 Ковыряем стену и достаем закладку...")
            elif obj_id == "toilet":
                play_snd(SND_SCRUB)
                self.start_action_anim("CLEAN_TOILET", 1.6, "🧽 Драим парашу ершиком до блеска...")
            elif obj_id == "rug_seva":
                play_snd(SND_SNORE)
                self.start_action_anim("CRY_RUG", 1.5, "😢 Садимся поплакать на родном коврике...")

        self.check_win()

    def smoke_weed(self):
        if self.character != "SEVA" or self.action_anim is not None:
            return
        play_snd(SND_SMOKE)
        self.start_action_anim("SMOKE", 1.35, "🚬 Затягиваемся косяком...")

    def finish_action_effect(self):
        anim = self.action_anim
        self.actions_count += 1

        if anim == "ROACH":
            self.roach_alive = False
            self.roach_respawn = 350
            play_snd(SND_GOOD)
            if self.character == "MAXIM":
                self.authority = min(100, self.authority + 10)
                self.show_message("Ты поймал таракана Валеру и заставил его отжиматься! (+10)")
            else:
                self.authority = min(100, self.authority + 15)
                self.withdrawal = max(0, self.withdrawal - 20)
                self.quests["roach"]["done"] = True
                self.show_message("Ты скурил таракана Валеру! Торкнуло знатно! (+15 Выживание)")

        elif anim == "SLAP":
            play_snd(SND_SLAP)
            self.shake_timer = 14
            dx = self.npc_x - self.cam_x
            dz = self.npc_z - self.cam_z
            dist = max(0.1, math.hypot(dx, dz))
            self.npc_recoil_x = (dx / dist) * 0.55
            self.npc_recoil_z = (dz / dist) * 0.55
            self.authority = min(100, self.authority + 12)
            self.quests["slap"]["done"] = True
            self.show_message("ЗВУЧНЫЙ ЛЕЩ! Сева улетел в угол. (+12 Авторитет)")

        elif anim == "SLEEP":
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 10)
            self.quests["sleep"]["done"] = True
            self.show_message("Ты сладко придавил массу на коронной шконке. (+10 Авторитет)")

        elif anim == "CHIFIR":
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 15)
            self.quests["chifir"]["done"] = True
            self.show_message("Ты заварил и выпил крепкий чифирь! Уважение в хате растет. (+15)")

        elif anim == "WINDOW_SHOUT":
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 10)
            self.quests["window"]["done"] = True
            self.show_message("«Жизнь ворам!» — крикнул ты в решетку. (+10 Авторитет)")

        elif anim == "STASH_PHONE":
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 20)
            self.quests["stash"]["done"] = True
            self.show_message("Ты достал мобилу из нычки и порешал вопросики. (+20 Авторитет)")

        elif anim == "DRINK_FORBIDDEN":
            play_snd(SND_BAD)
            self.shake_timer = 30
            self.authority = 0
            self.update_endless_record()
            self.reason = "Ты попил из кружки Максима! По понятиям это мгновенный конец."
            self.state = "GAMEOVER"
            self.set_mouse_lock(False)
            return

        elif anim == "WINDOW_FAN":
            play_snd(SND_GOOD)
            self.smoke = max(0, self.smoke - 30)
            self.show_message("Ты помахал тряпкой у решетки и проветрил дым. (-30% Палево)")

        elif anim == "STASH_DRUG":
            play_snd(SND_GOOD)
            self.withdrawal = max(0, self.withdrawal - 35)
            self.authority = min(100, self.authority + 15)
            self.quests["stash"]["done"] = True
            self.show_message("Ты расковырял стену и нашел заначку! (+15 Выживание, -35% Ломка)")

        elif anim == "CLEAN_TOILET":
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 15)
            self.quests["clean"]["done"] = True
            self.show_message("Ты до блеска отдраил парашу ершиком. Максим кивнул. (+15 Выживание)")

        elif anim == "CRY_RUG":
            play_snd(SND_GOOD)
            self.authority = min(100, self.authority + 10)
            self.quests["rug"]["done"] = True
            self.show_message("Ты тихо поплакал на своем коврике. Никто тебя не трогает. (+10)")

        elif anim == "SMOKE":
            self.high_boost_timer = 180
            fx = math.sin(self.yaw)
            fz = math.cos(self.yaw)
            for _ in range(16):
                self.smoke_particles_3d.append(
                    {
                        "x": self.cam_x + fx * 0.55 + random.uniform(-0.2, 0.2),
                        "y": self.cam_y - 0.12 + random.uniform(-0.1, 0.1),
                        "z": self.cam_z + fz * 0.55 + random.uniform(-0.2, 0.2),
                        "vy": random.uniform(0.01, 0.026),
                        "life": random.randint(50, 90),
                    }
                )
            if self.peephole_state == "OPEN":
                self.trigger_guard_arrest("Ты закурил косяк прямо на глазах у надзирателя в глазке!")
                return
            self.withdrawal = max(0, self.withdrawal - 45)
            self.smoke += 25 if self.endless_mode else 35
            self.authority = min(100, self.authority + 10)
            self.quests["smoke"]["done"] = True
            self.show_message("Уфф... Хорошо пошла! Ломка ушла, но в хате дымно!")
            if self.smoke >= 100:
                self.smoke = 100
                self.trigger_guard_arrest("Дым повалил в коридор! Надзиратель ворвался в хату!")
                return

        self.check_win()

    def update_action_anim(self, dt):
        self.action_timer += dt
        p = min(1.0, self.action_timer / self.action_duration)
        sx, sy, sz, syaw, spitch = self.saved_cam_pos
        anim = self.action_anim

        envelope = math.sin(p * math.pi)

        if anim == "SLEEP":
            self.cam_x = sx + (-3.15 - sx) * envelope * 0.75
            self.cam_z = sz + (2.25 - sz) * envelope * 0.75
            self.cam_y = sy - 0.78 * envelope
            self.pitch = spitch + (0.35 - spitch) * envelope
            self.cam_roll = 0.52 * envelope

        elif anim in ("CHIFIR", "DRINK_FORBIDDEN"):
            if p < 0.6:
                self.pitch = spitch - 0.15 * math.sin((p / 0.6) * math.pi)
                if random.random() < 0.45:
                    self.action_particles_3d.append({
                        "x": 0.2 + random.uniform(-0.08, 0.08),
                        "y": 1.15,
                        "z": 0.3 + random.uniform(-0.08, 0.08),
                        "vx": random.uniform(-0.004, 0.004),
                        "vy": random.uniform(0.012, 0.024),
                        "vz": random.uniform(-0.004, 0.004),
                        "col": (220, 225, 235),
                        "rad": 14,
                        "life": 35,
                    })
            else:
                drink_t = (p - 0.6) / 0.4
                self.pitch = spitch + 0.25 * math.sin(drink_t * math.pi)

        elif anim == "CLEAN_TOILET":
            self.cam_y = sy - 0.35 * envelope
            self.pitch = spitch - 0.25 * envelope + math.sin(p * 32.0) * 0.03
            self.cam_roll = math.sin(p * 28.0) * 0.04
            if int(self.action_timer * 20) % 4 == 0 and random.random() < 0.4:
                play_snd(SND_SCRUB)
            if random.random() < 0.65:
                self.action_particles_3d.append({
                    "x": 4.05 + random.uniform(-0.25, 0.25),
                    "y": 0.58 + random.uniform(-0.05, 0.15),
                    "z": -3.8 + random.uniform(-0.25, 0.25),
                    "vx": random.uniform(-0.025, 0.025),
                    "vy": random.uniform(0.015, 0.04),
                    "vz": random.uniform(-0.025, 0.025),
                    "col": random.choice([(130, 200, 250), (235, 245, 255), (90, 175, 240)]),
                    "rad": 10,
                    "life": 22,
                })

        elif anim in ("STASH_PHONE", "STASH_DRUG"):
            self.cam_y = sy - 0.25 * envelope
            self.cam_roll = -0.08 * envelope

        elif anim == "SLAP":
            self.cam_roll = math.sin(p * math.pi * 2.0) * 0.12
            if p >= 0.45 and not self.action_done_flag:
                self.action_done_flag = True
                self.finish_action_effect()

        elif anim == "WINDOW_SHOUT":
            self.cam_y = sy + 0.12 * envelope
            self.pitch = spitch + 0.12 * envelope

        elif anim == "WINDOW_FAN":
            self.cam_roll = math.sin(p * 24.0) * 0.05

        elif anim == "CRY_RUG":
            self.cam_y = sy - 0.85 * envelope
            self.pitch = spitch - 0.35 * envelope + math.sin(p * 22.0) * 0.04
            self.cam_roll = math.sin(p * 12.0) * 0.06

        elif anim == "ROACH":
            self.cam_y = sy - 0.95 * envelope
            self.pitch = spitch - 0.45 * envelope

        elif anim == "SMOKE":
            self.pitch = spitch + 0.12 * envelope

        if self.action_timer >= self.action_duration:
            if not self.action_done_flag:
                self.action_done_flag = True
                self.finish_action_effect()
            if self.state == "PLAY":
                self.cam_x, self.cam_y, self.cam_z, self.yaw, self.pitch = self.saved_cam_pos
            self.cam_roll = 0.0
            self.action_anim = None

    def check_win(self):
        if self.state != "PLAY":
            return
        # В бесконечном режиме победы нет — игра идет сколько угодно
        if self.endless_mode:
            if self.authority > 100.0:
                self.authority = 100.0
            self.update_endless_record()
            return

        if self.authority >= 100:
            self.authority = 103.0
        all_done = all(q["done"] for q in self.quests.values())
        if all_done and int(self.authority) >= 100:
            play_snd(SND_WIN)
            self.action_anim = None
            self.cam_roll = 0.0
            self.state = "WIN"
            self.set_mouse_lock(False)
            if self.best_time is None or self.run_time < self.best_time:
                self.best_time = self.run_time

    def update(self):
        dt = clock.get_time() / 1000.0
        self.shader_time += dt

        if self.shake_timer > 0:
            self.shake_timer -= 1
        if self.high_boost_timer > 0:
            self.high_boost_timer -= 1

        self.npc_recoil_x *= 0.86
        self.npc_recoil_z *= 0.86

        # Проверяем, подошел ли Максим близко к Севе (Сева начинает трястись от страха!)
        if self.character == "MAXIM" and self.state == "PLAY":
            dist_to_seva = math.hypot(self.cam_x - self.npc_x, self.cam_z - self.npc_z)
            if dist_to_seva < 2.35:
                self.seva_fear = min(1.0, (2.35 - dist_to_seva) / 1.45)
            else:
                self.seva_fear = 0.0
        else:
            self.seva_fear = 0.0

        for p in self.smoke_particles_3d[:]:
            p["y"] += p["vy"]
            p["life"] -= 1
            if p["life"] <= 0:
                self.smoke_particles_3d.remove(p)

        for ap in self.action_particles_3d[:]:
            ap["x"] += ap["vx"]
            ap["y"] += ap["vy"]
            ap["z"] += ap["vz"]
            ap["life"] -= 1
            if ap["life"] <= 0:
                self.action_particles_3d.remove(ap)

        for d in self.dust_particles:
            d["y"] += d["vy"]
            d["x"] += math.sin(self.shader_time * 0.8 + d["phase"]) * 0.002
            if d["y"] < 0.2:
                d["y"] = 3.3
            elif d["y"] > 3.3:
                d["y"] = 0.2

        # Анимация мента в 3D
        if self.state == "GUARD_ANIM":
            if self.msg_timer > 0:
                self.msg_timer -= 1
            target_yaw = math.atan2(self.guard_x - self.cam_x, self.guard_z - self.cam_z)
            self.yaw += (target_yaw - self.yaw) * 0.1
            self.pitch *= 0.9

            if self.guard_phase == "ENTER":
                dx = self.cam_x - self.guard_x
                dz = (self.cam_z - 0.8) - self.guard_z
                dist = math.hypot(dx, dz)
                if dist > 0.4:
                    self.guard_x += (dx / dist) * 0.08
                    self.guard_z += (dz / dist) * 0.08
                else:
                    play_snd(SND_SLAP)
                    self.shake_timer = 15
                    self.guard_phase = "GRAB"
                    self.guard_wait = 35
                    self.show_message("Мент: «А ну пошли на выход, наркоман чертов!»")
            elif self.guard_phase == "GRAB":
                self.guard_wait -= 1
                if self.guard_wait <= 0:
                    self.guard_phase = "DRAG"
            elif self.guard_phase == "DRAG":
                dx = 0.0 - self.guard_x
                dz = -4.8 - self.guard_z
                dist = math.hypot(dx, dz)
                if dist > 0.3:
                    self.guard_x += (dx / dist) * 0.08
                    self.guard_z += (dz / dist) * 0.08
                    self.cam_x = self.guard_x
                    self.cam_z = self.guard_z + 0.7
                else:
                    self.state = "GAMEOVER"
                    self.set_mouse_lock(False)
            return

        if self.state != "PLAY":
            return

        self.run_time += dt
        if self.endless_mode:
            self.update_endless_record()

        if self.msg_timer > 0:
            self.msg_timer -= 1

        if self.action_anim is not None:
            if self.mouse_locked:
                pygame.mouse.get_rel()
            self.update_action_anim(dt)
            return

        if self.mouse_locked:
            mx, my = pygame.mouse.get_rel()
            self.yaw += mx * 0.0032
            self.pitch = max(-1.1, min(1.1, self.pitch - my * 0.0032))

        keys = pygame.key.get_pressed()
        fx = math.sin(self.yaw)
        fz = math.cos(self.yaw)
        rx = math.cos(self.yaw)
        rz = -math.sin(self.yaw)

        move_x, move_z = 0.0, 0.0
        speed = 0.075
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            move_x += fx * speed
            move_z += fz * speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            move_x -= fx * speed
            move_z -= fz * speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move_x += rx * speed
            move_z += rz * speed
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move_x -= rx * speed
            move_z -= rz * speed

        if move_x != 0.0 or move_z != 0.0:
            if self.can_stand_at(self.cam_x + move_x, self.cam_z):
                self.cam_x += move_x
            if self.can_stand_at(self.cam_x, self.cam_z + move_z):
                self.cam_z += move_z
            self.bob_phase += 0.22
            self.cam_y = 1.7 + math.sin(self.bob_phase) * 0.045
        else:
            self.cam_y += (1.7 - self.cam_y) * 0.2

        # Логика таракана Валеры
        if self.roach_alive:
            self.roach_x += self.roach_vx
            self.roach_z += self.roach_vz
            if random.random() < 0.04:
                self.roach_vx = random.uniform(-0.06, 0.06)
                self.roach_vz = random.uniform(-0.06, 0.06)
            if abs(self.roach_x) > 4.2:
                self.roach_vx *= -1
            if abs(self.roach_z) > 4.2:
                self.roach_vz *= -1
        else:
            self.roach_respawn -= 1
            if self.roach_respawn <= 0:
                self.roach_alive = True
                self.roach_x = random.uniform(-3.0, 3.0)
                self.roach_z = random.uniform(-3.0, 3.0)

        # Логика глазка надзирателя (в бесконечном режиме гораздо реже)
        self.peephole_timer -= 1
        if self.peephole_timer <= 0:
            if self.peephole_state == "CLOSED":
                self.peephole_state = "WARN"
                self.peephole_timer = 115 if self.endless_mode else 95
                if self.character == "SEVA":
                    play_snd(SND_ALARM)
            elif self.peephole_state == "WARN":
                self.peephole_state = "OPEN"
                self.peephole_timer = 120 if self.endless_mode else 140
                if self.character == "SEVA" and self.smoke > 65:
                    self.trigger_guard_arrest("Надзиратель открыл глазок и увидел густой дым в хате!")
                    return
            elif self.peephole_state == "OPEN":
                self.peephole_state = "CLOSED"
                self.peephole_timer = random.randint(1300, 2200) if self.endless_mode else random.randint(240, 420)

        self.check_win()
        if self.state != "PLAY":
            return

        # Пассивное падение шкалы (в бесконечном режиме в 3.5 раза медленнее)
        decay_rate = 0.007 if self.endless_mode else 0.025
        self.authority -= decay_rate

        # Событие "Подколоть Севу" для Максима
        if self.character == "MAXIM":
            if self.tease_active:
                self.tease_timer -= dt
                if self.tease_timer <= 0:
                    self.complete_tease(False)
            else:
                self.next_tease_cooldown -= 1
                if self.next_tease_cooldown <= 0:
                    self.trigger_tease()

        # Механики Севы (в бесконечном режиме ломка растет медленно)
        if self.character == "SEVA":
            w_rate = 0.022 if self.endless_mode else 0.08
            s_cool = 0.10 if self.endless_mode else 0.08
            self.withdrawal += w_rate
            self.smoke = max(0, self.smoke - s_cool)

            if self.riddle_active:
                self.riddle_timer -= dt
                if self.riddle_timer <= 0:
                    self.answer_riddle(-1)
            else:
                self.next_riddle_cooldown -= 1
                if self.next_riddle_cooldown <= 0:
                    self.trigger_riddle()

            if self.withdrawal >= 100:
                play_snd(SND_BAD)
                self.update_endless_record()
                self.reason = "Твоя ломка достигла 100%! Сердце не выдержало."
                self.state = "GAMEOVER"
                self.set_mouse_lock(False)

        if self.authority <= 0:
            play_snd(SND_BAD)
            self.update_endless_record()
            if self.character == "MAXIM":
                self.reason = "Твой авторитет упал до 0! Блатные разжаловали тебя в чушки."
            else:
                self.reason = "Уровень выживания упал до 0! Тебя окончательно забили в хате."
            self.state = "GAMEOVER"
            self.set_mouse_lock(False)

    # --- 3D ПРОЕКЦИЯ И ОТРИСОВКА СЦЕНЫ С ШЕЙДЕРАМИ ---
    def project_point(self, x, y, z, cos_y, sin_y, cos_p, sin_p, fov_mod=FOV):
        dx = x - self.cam_x
        dy = y - self.cam_y
        dz = z - self.cam_z

        rx = dx * cos_y - dz * sin_y
        rz = dx * sin_y + dz * cos_y

        ry = dy * cos_p - rz * sin_p
        rz2 = dy * sin_p + rz * cos_p

        return rx, ry, rz2

    def shade_face_color(self, base_col, verts, normal, lamp_flicker, alarm_pulse):
        if not self.shaders_enabled:
            mx = sum(v[0] for v in verts) / len(verts)
            mz = sum(v[2] for v in verts) / len(verts)
            dist = math.hypot(mx - self.cam_x, mz - self.cam_z)
            shade = max(0.32, min(1.0, 1.12 - dist * 0.065))
            return (
                int(base_col[0] * shade),
                int(base_col[1] * shade),
                int(base_col[2] * shade),
            )

        n = len(verts)
        mx = sum(v[0] for v in verts) / n
        my = sum(v[1] for v in verts) / n
        mz = sum(v[2] for v in verts) / n

        nx, ny, nz = normal

        wall_prox = max(0.0, (abs(mx) - 3.3) / 1.7) + max(0.0, (abs(mz) - 3.3) / 1.7)
        floor_prox = max(0.0, (0.45 - my) / 0.45) * 0.25 if ny == 0 else 0.0
        ao = max(0.48, 1.0 - wall_prox * 0.22 - floor_prox)

        r_light = 0.28 * ao
        g_light = 0.29 * ao
        b_light = 0.34 * ao

        lx, ly, lz = -mx, 3.4 - my, -mz
        ldist_sq = lx * lx + ly * ly + lz * lz + 0.8
        ldist = math.sqrt(ldist_sq)
        ndotl = max(0.18, (lx * nx + ly * ny + lz * nz) / ldist)
        att_lamp = (8.5 / (1.0 + 0.14 * ldist_sq)) * ndotl * lamp_flicker
        r_light += att_lamp * 1.12
        g_light += att_lamp * 0.96
        b_light += att_lamp * 0.74

        wx, wy, wz = -mx, 2.3 - my, 4.9 - mz
        wdist_sq = wx * wx + wy * wy + wz * wz + 1.2
        wdist = math.sqrt(wdist_sq)
        wndotl = max(0.1, (wx * nx + wy * ny + wz * nz) / wdist)
        att_win = (3.8 / (1.0 + 0.22 * wdist_sq)) * wndotl
        r_light += att_win * 0.55
        g_light += att_win * 0.82
        b_light += att_win * 1.25

        if alarm_pulse > 0.01:
            ax, ay, az = -mx, 1.9 - my, -4.8 - mz
            adist_sq = ax * ax + ay * ay + az * az + 1.0
            att_alarm = (5.0 / (1.0 + 0.25 * adist_sq)) * alarm_pulse
            r_light += att_alarm * 1.45
            g_light += att_alarm * 0.15
            b_light += att_alarm * 0.15

        cam_dist = math.hypot(mx - self.cam_x, mz - self.cam_z)
        fog = max(0.0, min(0.38, (cam_dist - 3.5) * 0.045))

        r = int(base_col[0] * r_light * (1.0 - fog) + 22 * fog)
        g = int(base_col[1] * g_light * (1.0 - fog) + 25 * fog)
        b = int(base_col[2] * b_light * (1.0 - fog) + 34 * fog)

        return (
            max(0, min(255, r)),
            max(0, min(255, g)),
            max(0, min(255, b)),
        )

    def clip_and_project_poly(self, verts_3d, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val):
        cam_pts = [self.project_point(vx, vy, vz, cos_y, sin_y, cos_p, sin_p, fov_val) for vx, vy, vz in verts_3d]
        clipped = []
        n = len(cam_pts)
        for i in range(n):
            p1 = cam_pts[i]
            p2 = cam_pts[(i + 1) % n]
            in1 = p1[2] >= NEAR_PLANE
            in2 = p2[2] >= NEAR_PLANE
            if in1 and in2:
                clipped.append(p2)
            elif in1 and not in2:
                t = (NEAR_PLANE - p1[2]) / (p2[2] - p1[2])
                clipped.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]), NEAR_PLANE))
            elif not in1 and in2:
                t = (NEAR_PLANE - p1[2]) / (p2[2] - p1[2])
                clipped.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]), NEAR_PLANE))
                clipped.append(p2)

        if len(clipped) < 3:
            return None

        use_roll = abs(self.cam_roll) > 0.002
        if use_roll:
            cr = math.cos(self.cam_roll)
            sr = math.sin(self.cam_roll)

        pts_2d = []
        for rx, ry, rz in clipped:
            px = (rx * fov_val) / rz
            py = -(ry * fov_val) / rz
            if use_roll:
                rpx = px * cr - py * sr
                rpy = px * sr + py * cr
                px, py = rpx, rpy
            sx = int(VIEW_CX + px) + ox
            sy = int(VIEW_CY + py) + oy
            pts_2d.append((sx, sy))
        return pts_2d

    def render_face_group(self, target_surf, faces, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse, wire_col=(24, 26, 32)):
        for verts, col, normal in faces:
            pts_2d = self.clip_and_project_poly(verts, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val)
            if pts_2d:
                shaded = self.shade_face_color(col, verts, normal, lamp_flicker, alarm_pulse)
                pygame.draw.polygon(target_surf, shaded, pts_2d)
                if wire_col:
                    pygame.draw.polygon(target_surf, wire_col, pts_2d, 1)

    # --- ОТРИСОВКА РУК И ПРЕДМЕТОВ ОТ ПЕРВОГО ЛИЦА (VIEWMODEL & ACTION ANIMS) ---
    def draw_first_person_hands_and_props(self, target_surf, ox, oy):
        skin_col = SKIN_MAXIM if self.character == "MAXIM" else SKIN_SEVA
        sleeve_col = (25, 26, 32) if self.character == "MAXIM" else (75, 80, 86)

        walk_bob_x = math.cos(self.bob_phase * 0.5) * 8.0
        walk_bob_y = abs(math.sin(self.bob_phase)) * 10.0
        jitter_x, jitter_y = 0, 0
        if self.character == "SEVA" and self.withdrawal > 35:
            j_amp = int((self.withdrawal - 35) * 0.08)
            jitter_x = random.randint(-j_amp, j_amp)
            jitter_y = random.randint(-j_amp, j_amp)

        bx = int(walk_bob_x) + jitter_x + ox
        by = int(walk_bob_y) + jitter_y + oy

        anim = self.action_anim
        p = min(1.0, self.action_timer / self.action_duration) if anim else 0.0

        def draw_arm(x_start, y_start, x_hand, y_hand, thickness=46, is_right=True):
            pygame.draw.line(target_surf, sleeve_col, (x_start, y_start), (int((x_start + x_hand) * 0.5), int((y_start + y_hand) * 0.5)), thickness + 8)
            if self.character == "SEVA":
                mx_s = int((x_start + x_hand) * 0.55)
                my_s = int((y_start + y_hand) * 0.55)
                pygame.draw.circle(target_surf, (130, 135, 140), (mx_s, my_s), thickness // 2 + 2)
            pygame.draw.line(target_surf, skin_col, (int((x_start + x_hand) * 0.5), int((y_start + y_hand) * 0.5)), (x_hand, y_hand), thickness - 6)
            pygame.draw.circle(target_surf, skin_col, (x_hand, y_hand), thickness // 2 + 2)
            pygame.draw.circle(target_surf, BLACK, (x_hand, y_hand), thickness // 2 + 2, 2)
            if self.character == "MAXIM":
                ring_x = x_hand - 8 if is_right else x_hand + 8
                pygame.draw.circle(target_surf, YELLOW, (ring_x, y_hand - 10), 6)
                pygame.draw.circle(target_surf, (40, 65, 95), (x_hand, y_hand - 8), 3)

        if anim == "CHIFIR" or anim == "DRINK_FORBIDDEN":
            if p < 0.6:
                t_stir = p / 0.6
                mug_x = VIEW_CX - 25 + ox
                mug_y = HEIGHT - 155 + int(math.sin(t_stir * math.pi * 4) * 5) + oy
                draw_arm(140, HEIGHT + 30, mug_x - 30, mug_y + 20, is_right=False)
                pygame.draw.rect(target_surf, (185, 42, 42), (mug_x - 35, mug_y - 40, 70, 82), border_radius=8)
                pygame.draw.rect(target_surf, BLACK, (mug_x - 35, mug_y - 40, 70, 82), 2, border_radius=8)
                pygame.draw.ellipse(target_surf, (42, 22, 10), (mug_x - 31, mug_y - 46, 62, 20))
                stir_x = mug_x + int(math.cos(t_stir * math.pi * 6) * 18)
                stir_y = mug_y - 38 + int(math.sin(t_stir * math.pi * 6) * 7)
                pygame.draw.line(target_surf, LIGHT_GRAY, (stir_x, stir_y), (stir_x + 25, stir_y - 65), 6)
                draw_arm(VIEW_W - 120, HEIGHT + 30, stir_x + 28, stir_y - 60, is_right=True)
            else:
                t_sip = (p - 0.6) / 0.4
                sip_lift = int(math.sin(t_sip * math.pi) * 115)
                mug_x = VIEW_CX + ox
                mug_y = HEIGHT - 140 - sip_lift + oy
                draw_arm(140, HEIGHT + 30, mug_x - 45, mug_y + 15, is_right=False)
                draw_arm(VIEW_W - 140, HEIGHT + 30, mug_x + 45, mug_y + 15, is_right=True)
                pygame.draw.rect(target_surf, (185, 42, 42), (mug_x - 48, mug_y - 50, 96, 105), border_radius=12)
                pygame.draw.ellipse(target_surf, (38, 18, 8), (mug_x - 44, mug_y - 56, 88, 28))

        elif anim == "CLEAN_TOILET":
            draw_arm(110, HEIGHT + 30, 175 + bx, HEIGHT - 70 + by, is_right=False)
            scrub_x = VIEW_CX + 40 + int(math.sin(p * math.pi * 10) * 95) + ox
            scrub_y = HEIGHT - 135 + int(math.cos(p * math.pi * 20) * 28) + oy
            brush_top_x = scrub_x - 35
            brush_top_y = scrub_y - 110
            pygame.draw.line(target_surf, (210, 215, 220), (scrub_x, scrub_y), (brush_top_x, brush_top_y), 10)
            pygame.draw.circle(target_surf, (230, 240, 250), (brush_top_x, brush_top_y), 32)
            for angle in range(0, 360, 45):
                rad_a = math.radians(angle + p * 720)
                bx_p = brush_top_x + int(math.cos(rad_a) * 28)
                by_p = brush_top_y + int(math.sin(rad_a) * 28)
                pygame.draw.circle(target_surf, (150, 215, 255), (bx_p, by_p), 9)
            draw_arm(VIEW_W - 110, HEIGHT + 30, scrub_x, scrub_y, is_right=True)

        elif anim == "SMOKE":
            draw_arm(110, HEIGHT + 30, 165 + bx, HEIGHT - 55 + by, is_right=False)
            lift = math.sin(p * math.pi)
            hand_x = int(VIEW_W - 165 - lift * 165) + ox
            hand_y = int(HEIGHT - 55 - lift * 135) + oy
            joint_tip_x = hand_x - 38
            joint_tip_y = hand_y - 28
            pygame.draw.line(target_surf, (235, 232, 220), (hand_x, hand_y), (joint_tip_x, joint_tip_y), 9)
            ember_r = 6 + int(lift * 6)
            pygame.draw.circle(target_surf, (255, 80, 20), (joint_tip_x, joint_tip_y), ember_r)
            pygame.draw.circle(target_surf, (255, 220, 90), (joint_tip_x, joint_tip_y), ember_r // 2)
            draw_arm(VIEW_W - 100, HEIGHT + 30, hand_x, hand_y, is_right=True)

        elif anim in ("STASH_PHONE", "STASH_DRUG"):
            brick_x = 195 + ox
            brick_y = HEIGHT - 120 + oy
            pygame.draw.rect(target_surf, (62, 66, 74), (brick_x - 50, brick_y - 30, 105, 58), border_radius=4)
            pygame.draw.rect(target_surf, BLACK, (brick_x - 50, brick_y - 30, 105, 58), 2, border_radius=4)
            draw_arm(95, HEIGHT + 30, brick_x - 10, brick_y + 15, is_right=False)

            lift = math.sin(p * math.pi)
            r_x = int(VIEW_W - 190 - lift * 95) + ox
            r_y = int(HEIGHT - 70 - lift * 120) + oy
            if anim == "STASH_PHONE":
                pygame.draw.rect(target_surf, (25, 28, 35), (r_x - 22, r_y - 52, 44, 78), border_radius=8)
                pygame.draw.rect(target_surf, (120, 230, 140), (r_x - 16, r_y - 44, 32, 28), border_radius=3)
            else:
                pygame.draw.circle(target_surf, (235, 240, 250), (r_x - 10, r_y - 25), 22)
                pygame.draw.circle(target_surf, PURPLE, (r_x - 10, r_y - 25), 22, 3)
            draw_arm(VIEW_W - 100, HEIGHT + 30, r_x, r_y, is_right=True)

        elif anim == "SLAP":
            draw_arm(110, HEIGHT + 30, 160 + bx, HEIGHT - 55 + by, is_right=False)
            swing = math.sin(p * math.pi)
            slap_x = int(VIEW_W - 90 - swing * 460) + ox
            slap_y = int(HEIGHT - 70 - swing * 210) + oy
            draw_arm(VIEW_W - 60, HEIGHT + 20, slap_x, slap_y, thickness=54, is_right=True)
            if 0.35 < p < 0.65:
                star_pts = []
                for i in range(10):
                    ang = i * math.pi / 5.0
                    rad_s = 65 if i % 2 == 0 else 28
                    star_pts.append((VIEW_CX + int(math.cos(ang) * rad_s), VIEW_CY + int(math.sin(ang) * rad_s)))
                pygame.draw.polygon(target_surf, YELLOW, star_pts)
                pygame.draw.polygon(target_surf, RED, star_pts, 3)

        elif anim == "WINDOW_SHOUT":
            lift = math.sin(p * math.pi)
            y_grip = int(HEIGHT - 75 - lift * 145) + oy
            draw_arm(120, HEIGHT + 30, VIEW_CX - 115 + ox, y_grip, is_right=False)
            draw_arm(VIEW_W - 120, HEIGHT + 30, VIEW_CX + 115 + ox, y_grip, is_right=True)
            wave_r = int(((p * 2.0) % 1.0) * 220) + 20
            pygame.draw.circle(target_surf, YELLOW, (VIEW_CX + ox, VIEW_CY - 30 + oy), wave_r, 2)

        elif anim == "WINDOW_FAN":
            draw_arm(110, HEIGHT + 30, 160 + bx, HEIGHT - 55 + by, is_right=False)
            wave_x = VIEW_CX + int(math.sin(p * math.pi * 8) * 140) + ox
            wave_y = VIEW_CY + 30 + int(math.cos(p * math.pi * 16) * 25) + oy
            rag_pts = [
                (wave_x, wave_y),
                (wave_x - 75, wave_y - 45),
                (wave_x - 30, wave_y - 110),
                (wave_x + 45, wave_y - 60),
            ]
            pygame.draw.polygon(target_surf, (70, 115, 165), rag_pts)
            pygame.draw.polygon(target_surf, WHITE, rag_pts, 2)
            draw_arm(VIEW_W - 100, HEIGHT + 30, wave_x, wave_y, is_right=True)

        elif anim == "CRY_RUG":
            lift = math.sin(p * math.pi)
            hy = int(HEIGHT - 65 - lift * 155) + oy
            draw_arm(130, HEIGHT + 30, VIEW_CX - 65 + ox, hy, is_right=False)
            draw_arm(VIEW_W - 130, HEIGHT + 30, VIEW_CX + 65 + ox, hy, is_right=True)
            for i in range(6):
                ty = int(((p * 380 + i * 95) % (HEIGHT - 120)) + 60)
                tx = VIEW_CX - 140 + i * 56 + int(math.sin(p * 10 + i) * 10)
                pygame.draw.circle(target_surf, (95, 185, 255), (tx, ty), 6)
                pygame.draw.polygon(target_surf, (95, 185, 255), [(tx - 6, ty), (tx + 6, ty), (tx, ty - 14)])

        elif anim == "ROACH":
            lift = math.sin(p * math.pi)
            cx_r = VIEW_CX + ox
            cy_r = int(HEIGHT - 55 - lift * 135) + oy
            draw_arm(130, HEIGHT + 30, cx_r - 38, cy_r, is_right=False)
            draw_arm(VIEW_W - 130, HEIGHT + 30, cx_r + 38, cy_r, is_right=True)
            pygame.draw.ellipse(target_surf, (75, 35, 15), (cx_r - 18, cy_r - 28, 36, 22))
            wiggle = int(math.sin(p * 50) * 10)
            pygame.draw.line(target_surf, BLACK, (cx_r - 12, cy_r - 22), (cx_r - 30, cy_r - 38 + wiggle), 2)
            pygame.draw.line(target_surf, BLACK, (cx_r + 12, cy_r - 22), (cx_r + 30, cy_r - 38 - wiggle), 2)

        elif anim == "SLEEP":
            close_amt = int(math.sin(p * math.pi) * (HEIGHT * 0.44))
            if close_amt > 0:
                pygame.draw.rect(target_surf, BLACK, (0, 0, VIEW_W, close_amt))
                pygame.draw.rect(target_surf, BLACK, (0, HEIGHT - close_amt, VIEW_W, close_amt))
            for i in range(3):
                zt = (p * 1.8 + i * 0.33) % 1.0
                zx = VIEW_CX - 40 + i * 45 + int(math.sin(zt * 6.28) * 15)
                zy = int(VIEW_CY + 40 - zt * 140)
                z_surf = font_large.render("Zzz...", True, YELLOW)
                target_surf.blit(z_surf, (zx, zy))

        else:
            draw_arm(105, HEIGHT + 35, 165 + bx, HEIGHT - 48 + by, is_right=False)
            draw_arm(VIEW_W - 105, HEIGHT + 35, VIEW_W - 165 + bx, HEIGHT - 48 - by, is_right=True)

    def render_3d_scene(self, ox, oy):
        target_surf = self.view_surf if self.shaders_enabled else screen
        target_surf.fill((18, 20, 26))

        cos_y = math.cos(self.yaw)
        sin_y = math.sin(self.yaw)
        cos_p = math.cos(self.pitch)
        sin_p = math.sin(self.pitch)

        cx, cy, cz = self.cam_x, self.cam_y, self.cam_z

        fov_val = FOV
        drug_level = 0.0
        if self.character == "SEVA":
            if self.withdrawal > 55:
                drug_level = (self.withdrawal - 55.0) / 45.0
            if self.high_boost_timer > 0:
                drug_level = max(drug_level, (self.high_boost_timer / 180.0) * 0.75)
            if self.shaders_enabled and drug_level > 0.01:
                fov_val = FOV + math.sin(self.shader_time * 4.5) * 28.0 * drug_level

        lamp_flicker = 0.94 + 0.06 * math.sin(self.shader_time * 7.0) * math.cos(self.shader_time * 17.0)
        if random.random() < 0.015:
            lamp_flicker *= 0.82

        alarm_pulse = 0.0
        if self.peephole_state == "WARN":
            alarm_pulse = 0.45 * (0.5 + 0.5 * math.sin(self.shader_time * 10.0))
        elif self.peephole_state == "OPEN" or self.state == "GUARD_ANIM":
            alarm_pulse = 0.85 * (0.6 + 0.4 * math.sin(self.shader_time * 14.0))

        # --- СЛОЙ 1: КАРКАС КОМНАТЫ ---
        shell_sorted = []
        for verts, col, normal in ROOM_SHELL_FACES:
            mx = sum(v[0] for v in verts) * 0.25
            my = sum(v[1] for v in verts) * 0.25
            mz = sum(v[2] for v in verts) * 0.25
            dist_sq = (mx - cx) ** 2 + (my - cy) ** 2 + (mz - cz) ** 2
            shell_sorted.append((dist_sq, verts, col, normal))
        shell_sorted.sort(key=lambda item: item[0], reverse=True)
        self.render_face_group(
            target_surf,
            [(v, c, n) for _, v, c, n in shell_sorted],
            cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse
        )

        # --- СЛОЙ 1.5: МЯГКИЕ ПРОЕКЦИОННЫЕ ТЕНИ НА ПОЛУ ---
        if self.shaders_enabled:
            shadow_quads = list(STATIC_FLOOR_SHADOWS)
            shadow_quads.append((self.npc_x + self.npc_recoil_x, self.npc_z + self.npc_recoil_z, 0.85, 0.85))
            if self.state == "GUARD_ANIM":
                shadow_quads.append((self.guard_x, self.guard_z, 0.9, 0.9))

            for sx, sz, sw, sd in shadow_quads:
                hw, hd = sw * 0.5, sd * 0.5
                s_verts = [
                    (sx - hw, 0.005, sz - hd),
                    (sx + hw, 0.005, sz - hd),
                    (sx + hw, 0.005, sz + hd),
                    (sx - hw, 0.005, sz + hd),
                ]
                pts_2d = self.clip_and_project_poly(s_verts, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val)
                if pts_2d:
                    pygame.draw.polygon(target_surf, (24, 25, 30), pts_2d)

        # --- СЛОЙ 2: НАСТЕННЫЕ ДЕТАЛИ И ПОТОЛОЧНАЯ ЛАМПА ---
        win_sky = [([(-1.2, 1.6, 4.98), (1.2, 1.6, 4.98), (1.2, 2.9, 4.98), (-1.2, 2.9, 4.98)], (38, 62, 105), (0, 0, -1))]
        self.render_face_group(target_surf, win_sky, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse)

        bars_faces = []
        for bx in [-0.8, -0.4, 0.0, 0.4, 0.8]:
            bars_faces.extend(get_visible_box_faces(bx, 1.6, 4.92, 0.07, 1.3, 0.07, (30, 32, 36), None, cx, cy, cz))
        self.render_face_group(target_surf, bars_faces, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse)

        door_face = [([(-0.9, 0.0, -4.98), (0.9, 0.0, -4.98), (0.9, 2.7, -4.98), (-0.9, 2.7, -4.98)], (48, 34, 24), (0, 0, 1))]
        self.render_face_group(target_surf, door_face, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse)

        if self.peephole_state == "CLOSED":
            p_col = (25, 25, 28)
        elif self.peephole_state == "WARN":
            p_col = YELLOW
        else:
            p_col = RED
        peep_faces = [
            ([(-0.18, 1.75, -4.96), (0.18, 1.75, -4.96), (0.18, 2.05, -4.96), (-0.18, 2.05, -4.96)], p_col, (0, 0, 1))
        ]
        if self.peephole_state == "OPEN":
            peep_faces.append(
                ([(-0.07, 1.85, -4.95), (0.07, 1.85, -4.95), (0.07, 1.95, -4.95), (-0.07, 1.95, -4.95)], BLACK, (0, 0, 1))
            )
        self.render_face_group(target_surf, peep_faces, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse)

        lamp_faces = []
        lamp_faces.extend(get_visible_box_faces(0.0, 3.35, 0.0, 0.05, 0.25, 0.05, (30, 30, 35), None, cx, cy, cz))
        lamp_faces.extend(get_visible_box_faces(0.0, 3.22, 0.0, 0.26, 0.13, 0.26, (255, 240, 185), (255, 245, 200), cx, cy, cz))
        self.render_face_group(target_surf, lamp_faces, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, 1.6, alarm_pulse)

        # --- СЛОЙ 3: МЕБЕЛЬ И ПЕРСОНАЖИ ---
        objects_3d = []

        # 1. Коврик Севы
        rug_faces = get_visible_box_faces(2.2, 0.0, -3.8, 1.2, 0.05, 0.9, (95, 58, 75), (115, 72, 92), cx, cy, cz)
        objects_3d.append((math.hypot(2.2 - cx, -3.8 - cz) + 0.3, rug_faces))

        # 2. Шконка Максима
        bed_faces = []
        bed_faces.extend(get_visible_box_faces(-3.7, 0.0, 2.2, 1.7, 0.55, 2.6, (50, 75, 125), (70, 100, 165), cx, cy, cz))
        bed_faces.extend(get_visible_box_faces(-3.7, 0.55, 3.0, 1.2, 0.18, 0.6, (215, 215, 225), (235, 235, 245), cx, cy, cz))
        objects_3d.append((math.hypot(-3.7 - cx, 2.2 - cz), bed_faces))

        # 2.1. Вторая шконка в правой части хаты
        second_bed_faces = []
        second_bed_faces.extend(get_visible_box_faces(3.15, 0.0, 2.2, 1.6, 0.52, 2.5, (65, 82, 68), (85, 105, 88), cx, cy, cz))
        second_bed_faces.extend(get_visible_box_faces(3.15, 0.52, 2.2, 1.42, 0.14, 2.32, (175, 175, 165), (205, 205, 195), cx, cy, cz))
        second_bed_faces.extend(get_visible_box_faces(3.15, 0.66, 2.95, 1.12, 0.16, 0.48, (210, 205, 190), (230, 225, 210), cx, cy, cz))
        objects_3d.append((math.hypot(3.15 - cx, 2.2 - cz), second_bed_faces))

        # Магнитофон стоит на краю второй шконки.
        radio_faces = []
        radio_faces.extend(get_visible_box_faces(3.15, 0.66, 1.38, 0.62, 0.34, 0.36, (48, 52, 58), (85, 90, 98), cx, cy, cz))
        # Передняя панель, динамики и кнопки.
        radio_faces.extend(get_visible_box_faces(3.15, 0.76, 1.195, 0.42, 0.13, 0.035, (22, 25, 30), (30, 34, 40), cx, cy, cz))
        radio_faces.extend(get_visible_box_faces(3.00, 0.78, 1.17, 0.095, 0.095, 0.025, (115, 125, 135), (145, 150, 155), cx, cy, cz))
        radio_faces.extend(get_visible_box_faces(3.30, 0.78, 1.17, 0.095, 0.095, 0.025, (115, 125, 135), (145, 150, 155), cx, cy, cz))
        radio_faces.extend(get_visible_box_faces(3.34, 1.00, 1.43, 0.025, 0.28, 0.025, (150, 155, 160), (175, 180, 185), cx, cy, cz))
        objects_3d.append((math.hypot(3.15 - cx, 1.38 - cz), radio_faces))

        # 3. Общак
        table_faces = []
        table_faces.extend(get_visible_box_faces(0.0, 0.0, 0.3, 1.4, 0.9, 1.4, BROWN, (135, 90, 55), cx, cy, cz))
        if self.action_anim not in ("CHIFIR", "DRINK_FORBIDDEN"):
            table_faces.extend(get_visible_box_faces(0.2, 0.9, 0.3, 0.24, 0.25, 0.24, (185, 45, 45), (50, 25, 10), cx, cy, cz))
        objects_3d.append((math.hypot(0.0 - cx, 0.3 - cz), table_faces))

        # 4. Нычка в стене
        stash_col = (20, 22, 26) if self.action_anim in ("STASH_PHONE", "STASH_DRUG") else (42, 44, 50)
        stash_faces = get_visible_box_faces(-4.4, 0.0, -3.8, 0.7, 1.2, 0.7, stash_col, (55, 58, 66), cx, cy, cz)
        objects_3d.append((math.hypot(-4.4 - cx, -3.8 - cz), stash_faces))

        # 5. Параша
        toilet_faces = []
        toilet_faces.extend(get_visible_box_faces(4.1, 0.0, -3.8, 0.85, 0.55, 0.85, (140, 145, 135), (85, 75, 45), cx, cy, cz))
        toilet_faces.extend(get_visible_box_faces(4.32, 0.55, -3.8, 0.35, 0.60, 0.75, (155, 160, 150), (170, 175, 165), cx, cy, cz))
        objects_3d.append((math.hypot(4.1 - cx, -3.8 - cz), toilet_faces))

        # 6. Таракан Валера
        if self.roach_alive and self.action_anim != "ROACH":
            roach_faces = get_visible_box_faces(
                self.roach_x, 0.0, self.roach_z, 0.24, 0.08, 0.32, (65, 32, 15), (90, 45, 20), cx, cy, cz
            )
            objects_3d.append((math.hypot(self.roach_x - cx, self.roach_z - cz), roach_faces))

        # 7. NPC (с отдачей от леща И тряской Севы от страха перед Максимом!)
        npc_is_maxim = self.character == "SEVA"
        fear_x = random.uniform(-0.04, 0.04) * self.seva_fear if self.seva_fear > 0 else 0.0
        fear_z = random.uniform(-0.04, 0.04) * self.seva_fear if self.seva_fear > 0 else 0.0
        nx_cur = self.npc_x + self.npc_recoil_x + fear_x
        nz_cur = self.npc_z + self.npc_recoil_z + fear_z
        npc_faces = build_character_3d(
            nx_cur, nz_cur, is_maxim=npc_is_maxim, is_guard=False, cx=cx, cy=cy, cz=cz, fear_shake=self.seva_fear
        )
        objects_3d.append((math.hypot(nx_cur - cx, nz_cur - cz), npc_faces))

        # 8. Надзиратель
        if self.state == "GUARD_ANIM":
            guard_faces = build_character_3d(self.guard_x, self.guard_z, is_maxim=False, is_guard=True, cx=cx, cy=cy, cz=cz)
            objects_3d.append((math.hypot(self.guard_x - cx, self.guard_z - cz), guard_faces))

        objects_3d.sort(key=lambda item: item[0], reverse=True)

        for _, obj_faces in objects_3d:
            self.render_face_group(target_surf, obj_faces, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val, lamp_flicker, alarm_pulse)

        # --- СЛОЙ 4: ШЕЙДЕРНЫЕ ЭФФЕКТЫ В МИРЕ ---
        if self.shaders_enabled:
            ray_surf = pygame.Surface((VIEW_W, HEIGHT))
            for bx in [-0.95, -0.35, 0.25, 0.85]:
                ray_verts = [
                    (bx - 0.18, 2.85, 4.90),
                    (bx + 0.18, 2.85, 4.90),
                    (bx * 1.35 + 0.32, 0.02, 1.35),
                    (bx * 1.35 - 0.32, 0.02, 1.35),
                ]
                pts_2d = self.clip_and_project_poly(ray_verts, cos_y, sin_y, cos_p, sin_p, ox, oy, fov_val)
                if pts_2d:
                    pygame.draw.polygon(ray_surf, (14, 22, 36), pts_2d)
            target_surf.blit(ray_surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            rx, ry, rz = self.project_point(0.0, 3.25, 0.0, cos_y, sin_y, cos_p, sin_p, fov_val)
            if rz > 0.3:
                lx = int(VIEW_CX + (rx * fov_val) / rz) + ox
                ly = int(VIEW_CY - (ry * fov_val) / rz) + oy
                target_surf.blit(GLOW_WARM, (lx - 110, ly - 110), special_flags=pygame.BLEND_RGB_ADD)

            wx, wy, wz = self.project_point(0.0, 2.25, 4.9, cos_y, sin_y, cos_p, sin_p, fov_val)
            if wz > 0.3:
                sx = int(VIEW_CX + (wx * fov_val) / wz) + ox
                sy = int(VIEW_CY - (wy * fov_val) / wz) + oy
                target_surf.blit(GLOW_WINDOW, (sx - 135, sy - 135), special_flags=pygame.BLEND_RGB_ADD)

            if alarm_pulse > 0.05:
                ax, ay, az = self.project_point(0.0, 1.9, -4.9, cos_y, sin_y, cos_p, sin_p, fov_val)
                if az > 0.3:
                    sx = int(VIEW_CX + (ax * fov_val) / az) + ox
                    sy = int(VIEW_CY - (ay * fov_val) / az) + oy
                    target_surf.blit(GLOW_RED, (sx - 115, sy - 115), special_flags=pygame.BLEND_RGB_ADD)

            for d in self.dust_particles:
                drx, dry, drz = self.project_point(d["x"], d["y"], d["z"], cos_y, sin_y, cos_p, sin_p, fov_val)
                if 0.3 < drz < 8.5:
                    sx = int(VIEW_CX + (drx * fov_val) / drz) + ox
                    sy = int(VIEW_CY - (dry * fov_val) / drz) + oy
                    if 0 <= sx < VIEW_W and 0 <= sy < HEIGHT:
                        in_beam = (d["z"] > 1.2 and abs(d["x"]) < 1.5) or (math.hypot(d["x"], d["z"]) < 1.8 and d["y"] > 1.5)
                        alpha_b = 185 if in_beam else 95
                        col_d = (alpha_b, alpha_b, min(255, alpha_b + 30))
                        pygame.draw.circle(target_surf, col_d, (sx, sy), 2 if drz < 3.2 else 1)

        # 3D Частицы дыма и частицы действий
        for p in self.smoke_particles_3d:
            rx, ry, rz = self.project_point(p["x"], p["y"], p["z"], cos_y, sin_y, cos_p, sin_p, fov_val)
            if rz > NEAR_PLANE:
                sx = int(VIEW_CX + (rx * fov_val) / rz) + ox
                sy = int(VIEW_CY - (ry * fov_val) / rz) + oy
                rad = max(3, int(35 / rz))
                if 0 <= sx < VIEW_W and 0 <= sy < HEIGHT:
                    pygame.draw.circle(target_surf, (175, 180, 185), (sx, sy), rad)

        for ap in self.action_particles_3d:
            rx, ry, rz = self.project_point(ap["x"], ap["y"], ap["z"], cos_y, sin_y, cos_p, sin_p, fov_val)
            if rz > NEAR_PLANE:
                sx = int(VIEW_CX + (rx * fov_val) / rz) + ox
                sy = int(VIEW_CY - (ry * fov_val) / rz) + oy
                rad = max(2, int(ap["rad"] / rz))
                if 0 <= sx < VIEW_W and 0 <= sy < HEIGHT:
                    pygame.draw.circle(target_surf, ap["col"], (sx, sy), rad)

        # --- СЛОЙ 4.5: РУКИ И ПРЕДМЕТЫ ОТ ПЕРВОГО ЛИЦА ---
        if self.state == "PLAY":
            self.draw_first_person_hands_and_props(target_surf, ox, oy)

        # --- СЛОЙ 5: ЭКРАННЫЕ ПОСТ-ШЕЙДЕРЫ ---
        if self.shaders_enabled:
            pygame.transform.smoothscale(target_surf, (VIEW_W // 4, HEIGHT // 4), self.bloom_small)
            self.bloom_small.fill((110, 110, 115), special_flags=pygame.BLEND_RGB_SUB)
            pygame.transform.smoothscale(self.bloom_small, (VIEW_W, HEIGHT), self.bloom_full)
            target_surf.blit(self.bloom_full, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            if drug_level > 0.02:
                shift = max(2, int(drug_level * 9.0 * math.sin(self.shader_time * 6.0)))
                self.aberration_surf.blit(target_surf, (0, 0))
                self.aberration_surf.fill((110, 30, 110), special_flags=pygame.BLEND_RGB_MULT)
                target_surf.blit(self.aberration_surf, (shift, 0), special_flags=pygame.BLEND_RGB_ADD)

            target_surf.blit(VIGNETTE_SURF, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            screen.blit(target_surf, (0, 0))

        # 3D-метки над важными объектами
        if self.character == "MAXIM":
            if self.seva_fear > 0.1:
                npc_label = "Сева [Трясется от страха!]"
                npc_col = ORANGE
            else:
                npc_label = "Сева (Опущеный)"
                npc_col = GREEN
        else:
            npc_label = "Максим (Блатной)"
            npc_col = YELLOW

        labels_3d = [
            (-3.7, 1.25, 2.2, "Шконка Максима", LIGHT_GRAY),
            (3.15, 1.25, 2.2, "Вторая шконка", LIGHT_GRAY),
            (3.15, 1.18, 1.38, "Магнитофон [E]", GREEN),
            (0.0, 1.45, 0.3, "Общак (Чифирь)", YELLOW),
            (0.0, 3.15, 4.8, "Окно (Решетка)", LIGHT_GRAY),
            (0.0, 2.35, -4.8, f"Дверь [Глазок: {self.peephole_state}]", RED if self.peephole_state != "CLOSED" else LIGHT_GRAY),
            (-4.2, 1.55, -3.8, "Нычка", ORANGE),
            (4.0, 1.55, -3.8, "Параша", LIGHT_GRAY),
            (2.2, 0.55, -3.8, "Коврик Севы", PURPLE),
            (nx_cur, 2.05, nz_cur, npc_label, npc_col),
        ]
        if self.roach_alive and self.action_anim != "ROACH":
            labels_3d.append((self.roach_x, 0.35, self.roach_z, "Таракан Валера", ORANGE))
        if self.state == "GUARD_ANIM":
            labels_3d.append((self.guard_x, 2.15, self.guard_z, "🚨 МЕНТ 🚨", RED))

        for lx, ly, lz, text, col in labels_3d:
            rx, ry, rz = self.project_point(lx, ly, lz, cos_y, sin_y, cos_p, sin_p, fov_val)
            if 0.4 < rz < 9.5:
                sx = int(VIEW_CX + (rx * fov_val) / rz) + ox
                sy = int(VIEW_CY - (ry * fov_val) / rz) + oy
                if 20 <= sx <= VIEW_W - 20 and 55 <= sy <= HEIGHT - 20:
                    surf = font_small.render(text, True, col)
                    rect = surf.get_rect(center=(sx, sy))
                    pygame.draw.rect(screen, (15, 16, 20), rect.inflate(8, 4), border_radius=4)
                    screen.blit(surf, rect)

        # Полоска прогресса текущей анимации ИЛИ прицел в центре экрана
        if self.action_anim is not None and self.state == "PLAY":
            prog = min(1.0, self.action_timer / self.action_duration)
            box_w, box_h = 380, 56
            box_rect = pygame.Rect(VIEW_CX - box_w // 2, HEIGHT - 135, box_w, box_h)
            pygame.draw.rect(screen, (18, 20, 26), box_rect, border_radius=8)
            pygame.draw.rect(screen, YELLOW, box_rect, 2, border_radius=8)
            txt_s = font_med.render(self.action_title, True, WHITE)
            screen.blit(txt_s, (box_rect.centerx - txt_s.get_width() // 2, box_rect.y + 8))
            pygame.draw.rect(screen, DARK_GRAY, (box_rect.x + 18, box_rect.y + 36, box_w - 36, 12), border_radius=5)
            pygame.draw.rect(screen, GREEN, (box_rect.x + 18, box_rect.y + 36, int((box_w - 36) * prog), 12), border_radius=5)
        else:
            looked = self.find_looked_target()
            cross_col = GREEN if looked else WHITE
            pygame.draw.circle(screen, cross_col, (VIEW_CX, VIEW_CY), 4, 1)
            pygame.draw.line(screen, cross_col, (VIEW_CX - 10, VIEW_CY), (VIEW_CX - 4, VIEW_CY), 1)
            pygame.draw.line(screen, cross_col, (VIEW_CX + 4, VIEW_CY), (VIEW_CX + 10, VIEW_CY), 1)
            pygame.draw.line(screen, cross_col, (VIEW_CX, VIEW_CY - 10), (VIEW_CX, VIEW_CY - 4), 1)
            pygame.draw.line(screen, cross_col, (VIEW_CX, VIEW_CY + 4), (VIEW_CX, VIEW_CY + 10), 1)

            if looked and self.state == "PLAY":
                _, target_name = looked
                hint_surf = font_med.render(f"[E / ЛКМ] Взаимодействовать: {target_name}", True, GREEN)
                hint_rect = hint_surf.get_rect(center=(VIEW_CX, VIEW_CY + 34))
                pygame.draw.rect(screen, (15, 18, 22), hint_rect.inflate(16, 8), border_radius=6)
                pygame.draw.rect(screen, GREEN, hint_rect.inflate(16, 8), 1, border_radius=6)
                screen.blit(hint_surf, hint_rect)

    # --- ОТРИСОВКА UI И ЭКРАНОВ ---
    def draw_menu(self, mouse_pos):
        screen.fill(BLACK)
        title = font_title.render("СИМУЛЯТОР ХАТЫ 3D", True, YELLOW)
        subtitle = font_med.render("Выбери режим и свою масть:", True, LIGHT_GRAY)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 28))
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 86))

        # Тумблер бесконечного режима
        self.toggle_endless.draw(screen, mouse_pos)

        # Рекорды сессии
        rec_parts = []
        if self.best_time is not None:
            rec_parts.append(f"Спидран по квестам: {format_time(self.best_time)}")
        if self.best_endless_time is not None:
            rec_parts.append(f"Рекорд бесконечной отсидки: {format_time(self.best_endless_time)}")
        if rec_parts:
            rec_txt = font_small.render("   |   ".join(rec_parts), True, GREEN)
            screen.blit(rec_txt, (WIDTH // 2 - rec_txt.get_width() // 2, 192))

        self.btn_maxim.draw(screen, mouse_pos)
        self.btn_seva.draw(screen, mouse_pos)

        m_desc = [
            "• 3D вид от первого лица с руками и перстнем",
            "• Сева трясется от страха, когда ты подходишь!",
            "• Анимации заварки чифиря, сна и леща Севе",
            "• ЗАШКВАР: трогать парашу и коврик Севы",
        ]
        for i, line in enumerate(m_desc):
            screen.blit(font_small.render(line, True, WHITE), (150, 470 + i * 26))

        s_desc = [
            "• Живет на коврике у параши в 3D-хате",
            "• Анимации мытья толкана ершиком и курения",
            "• Палит за Глазком на двери и отвечает на загадки",
            "• ЗАПРЕТ: пить из кружки Максима (смерть)",
        ]
        for i, line in enumerate(s_desc):
            screen.blit(font_small.render(line, True, WHITE), (570, 470 + i * 26))

    def draw_riddle_modal(self, mouse_pos):
        overlay = pygame.Surface((VIEW_W, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 195))
        screen.blit(overlay, (0, 0))

        box = pygame.Rect(65, 130, 640, 370)
        pygame.draw.rect(screen, PANEL_BG, box, border_radius=12)
        pygame.draw.rect(screen, YELLOW, box, 3, border_radius=12)

        header = font_med.render("🗣 МАКСИМ СПРАШИВАЕТ ПО ПОНЯТИЯМ:", True, YELLOW)
        screen.blit(header, (95, 150))

        t_col = RED if self.riddle_timer < 3.5 else GREEN
        timer_txt = font_med.render(f"Осталось: {self.riddle_timer:04.1f} сек", True, t_col)
        screen.blit(timer_txt, (490, 150))

        max_t = 12.0 if self.endless_mode else 10.0
        bar_w = int(580 * max(0.0, self.riddle_timer / max_t))
        pygame.draw.rect(screen, DARK_GRAY, (95, 185, 580, 12), border_radius=6)
        if bar_w > 0:
            pygame.draw.rect(screen, t_col, (95, 185, bar_w, 12), border_radius=6)

        q_txt = font_med.render(self.current_riddle["q"], True, WHITE)
        screen.blit(q_txt, (95, 215))

        warn_txt = font_small.render("Ответь мышкой или клавишами 1 / 2 / 3 (ошибка = шкала пополам!):", True, ORANGE)
        screen.blit(warn_txt, (95, 245))

        for btn in self.riddle_buttons:
            btn.draw(screen, mouse_pos)

    def draw_tease_prompt(self):
        box = pygame.Rect(160, 72, 450, 108)
        pygame.draw.rect(screen, (45, 20, 20), box, border_radius=10)
        pygame.draw.rect(screen, ORANGE, box, 3, border_radius=10)

        title = font_med.render("🔥 ПОДКОЛОТЬ СЕВУ! [ЖМИ ЛКМ или F] 🔥", True, YELLOW)
        screen.blit(title, (box.centerx - title.get_width() // 2, 84))

        sub = font_small.render(
            f"Успей за {self.tease_timer:03.1f} с, иначе авторитет упадет вдвое!", True, WHITE
        )
        screen.blit(sub, (box.centerx - sub.get_width() // 2, 114))

        max_t = 3.0 if self.endless_mode else 2.0
        bar_w = int(410 * max(0.0, self.tease_timer / max_t))
        pygame.draw.rect(screen, DARK_GRAY, (180, 146, 410, 16), border_radius=6)
        if bar_w > 0:
            pygame.draw.rect(screen, ORANGE, (180, 146, bar_w, 16), border_radius=6)

    def draw_play(self, mouse_pos):
        ox = random.randint(-6, 6) if self.shake_timer > 0 else 0
        oy = random.randint(-6, 6) if self.shake_timer > 0 else 0

        # 1. Рендерим 3D-сцену камеры с руками, анимациями и шейдерами
        self.render_3d_scene(ox, oy)

        # 2. Правая панель интерфейса
        pygame.draw.rect(screen, PANEL_BG, (VIEW_W, 0, WIDTH - VIEW_W, HEIGHT))
        pygame.draw.line(screen, LIGHT_GRAY, (VIEW_W, 0), (VIEW_W, HEIGHT), 3)

        # 3. Верхняя полоска статуса
        pygame.draw.rect(screen, (20, 22, 28), (0, 0, VIEW_W, 52))
        pygame.draw.line(screen, GRAY, (0, 52), (VIEW_W, 52), 2)

        bar_label = "АВТОРИТЕТ:" if self.character == "MAXIM" else "ВЫЖИВАНИЕ:"
        screen.blit(font_med.render(bar_label, True, WHITE), (15, 15))
        pygame.draw.rect(screen, BLACK, (150, 15, 200, 24), border_radius=5)
        fill_w = max(0, int(2.0 * min(100, self.authority)))
        bar_col = YELLOW if self.character == "MAXIM" else GREEN
        pygame.draw.rect(screen, bar_col, (150, 15, fill_w, 24), border_radius=5)
        pygame.draw.rect(screen, WHITE, (150, 15, 200, 24), 2, border_radius=5)
        screen.blit(font_small.render(f"{min(100, int(self.authority))}/100", True, WHITE), (358, 17))

        if self.character == "SEVA":
            screen.blit(font_small.render("ЛОМКА:", True, WHITE), (430, 6))
            pygame.draw.rect(screen, BLACK, (500, 7, 110, 15))
            pygame.draw.rect(screen, PURPLE, (500, 7, int(1.1 * min(100, self.withdrawal)), 15))
            pygame.draw.rect(screen, WHITE, (500, 7, 110, 15), 1)

            screen.blit(font_small.render("ДЫМ:", True, WHITE), (430, 27))
            pygame.draw.rect(screen, BLACK, (500, 28, 110, 15))
            s_col = RED if self.smoke > 65 else ORANGE
            pygame.draw.rect(screen, s_col, (500, 28, int(1.1 * min(100, self.smoke)), 15))
            pygame.draw.rect(screen, WHITE, (500, 28, 110, 15), 1)

        # Таймер
        pygame.draw.rect(screen, BLACK, (625, 10, 125, 32), border_radius=6)
        pygame.draw.rect(screen, GREEN if self.endless_mode else YELLOW, (625, 10, 125, 32), 1, border_radius=6)
        t_surf = font_med.render(format_time(self.run_time), True, GREEN if self.endless_mode else YELLOW)
        screen.blit(t_surf, (635, 14))

        # Квесты ИЛИ Статистика Бесконечного Режима справа
        if self.endless_mode:
            q_title = font_med.render("♾ БЕСКОНЕЧНЫЙ ЧИЛЛ:", True, GREEN)
            screen.blit(q_title, (VIEW_W + 18, 18))
            endless_lines = [
                "• Квестов нет — живи в кайф!",
                "• Темп игры замедлен в 3.5 раза",
                "• Шухер и вопросы очень редкие",
                f"• Выполнено действий: {self.actions_count}",
                f"• Рекорд: {format_time(self.best_endless_time or self.run_time)}",
            ]
            y_off = 55
            for line in endless_lines:
                screen.blit(font_small.render(line, True, LIGHT_GRAY), (VIEW_W + 18, y_off))
                y_off += 32
        else:
            q_title = font_med.render("ЗАДАЧИ ХАТЫ:", True, YELLOW)
            screen.blit(q_title, (VIEW_W + 20, 18))
            y_off = 55
            for q in self.quests.values():
                c = GREEN if q["done"] else LIGHT_GRAY
                prefix = "[✓] " if q["done"] else "[ ] "
                screen.blit(font_small.render(prefix + q["name"], True, c), (VIEW_W + 18, y_off))
                y_off += 32

        # Мини-карта (Радар 3D-камеры)
        pygame.draw.line(screen, GRAY, (VIEW_W + 15, 235), (WIDTH - 15, 235), 1)
        screen.blit(font_med.render("РАДАР КАМЕРЫ:", True, ORANGE), (VIEW_W + 20, 245))
        map_rect = pygame.Rect(VIEW_W + 55, 278, 180, 180)
        pygame.draw.rect(screen, (18, 20, 25), map_rect)
        pygame.draw.rect(screen, LIGHT_GRAY, map_rect, 2)

        def to_map(wx, wz):
            mx = int(map_rect.centerx + (wx / 5.0) * 85)
            my = int(map_rect.centery - (wz / 5.0) * 85)
            return mx, my

        pygame.draw.rect(screen, BLUE, (*to_map(-4.5, 3.4), 26, 40), 1)
        pygame.draw.rect(screen, BROWN, (*to_map(-0.7, 1.0), 24, 24), 1)
        pygame.draw.rect(screen, GRAY, (*to_map(3.5, -3.2), 18, 18), 1)
        pygame.draw.rect(screen, PURPLE, (*to_map(1.6, -3.3), 20, 15), 1)
        pygame.draw.rect(screen, GREEN, (*to_map(3.15, 2.2), 28, 42), 1)  # Вторая шконка

        nx, ny = to_map(self.npc_x + self.npc_recoil_x, self.npc_z + self.npc_recoil_z)
        if self.seva_fear > 0.1:
            nx += random.randint(-2, 2)
            ny += random.randint(-2, 2)
        pygame.draw.circle(screen, YELLOW if self.character == "SEVA" else GREEN, (nx, ny), 5)

        px, py = to_map(self.cam_x, self.cam_z)
        pygame.draw.circle(screen, WHITE, (px, py), 5)
        look_x = px + int(math.sin(self.yaw) * 18)
        look_y = py - int(math.cos(self.yaw) * 18)
        pygame.draw.line(screen, GREEN, (px, py), (look_x, look_y), 2)

        # Управление и статус шейдеров
        pygame.draw.line(screen, GRAY, (VIEW_W + 15, 470), (WIDTH - 15, 470), 1)
        sh_status = "ВКЛ (F1)" if self.shaders_enabled else "ВЫКЛ (F1)"
        screen.blit(font_small.render(f"✨ Шейдеры: {sh_status}", True, YELLOW if self.shaders_enabled else GRAY), (VIEW_W + 20, 478))

        tips = [
            "Мышь — крутить головой (360°)",
            "WASD — ходить по хате",
            "E или ЛКМ — действие / магнитофон",
            "F или ЛКМ — подколоть (Максим)",
            "ПРОБЕЛ — курить (за Севу)",
            "ESC — освободить мышь / Меню",
        ]
        y_tip = 502
        for line in tips:
            screen.blit(font_small.render(line, True, WHITE), (VIEW_W + 20, y_tip))
            y_tip += 22

        if self.peephole_state == "WARN":
            warn_surf = font_med.render("⚠ ШУХЕР! Слышны шаги у двери (смотри на Глазок)!", True, YELLOW)
            screen.blit(warn_surf, (20, 62))
        elif self.peephole_state == "OPEN":
            warn_surf = font_med.render("👁 НАДЗИРАТЕЛЬ СМОТРИТ В ГЛАЗОК! НЕ КУРИТЬ!", True, RED)
            screen.blit(warn_surf, (20, 62))

        if self.character == "MAXIM" and self.tease_active and self.state == "PLAY":
            self.draw_tease_prompt()

        if self.msg_timer > 0:
            msg_box = pygame.Rect(20, HEIGHT - 62, VIEW_W - 40, 46)
            pygame.draw.rect(screen, (18, 20, 26), msg_box, border_radius=8)
            pygame.draw.rect(screen, YELLOW, msg_box, 2, border_radius=8)
            msg_surf = font_small.render(self.message, True, WHITE)
            screen.blit(msg_surf, (msg_box.x + 14, msg_box.y + 13))

        if self.riddle_active and self.state == "PLAY":
            self.draw_riddle_modal(mouse_pos)

    def draw_end_screen(self, title_text, title_color, subtitle_text, mouse_pos):
        screen.fill(BLACK)
        t_surf = font_title.render(title_text, True, title_color)
        r_surf = font_med.render(subtitle_text, True, WHITE)
        time_surf = font_large.render(f"Время в хате: {format_time(self.run_time)}", True, YELLOW)

        screen.blit(t_surf, (WIDTH // 2 - t_surf.get_width() // 2, 150))
        screen.blit(r_surf, (WIDTH // 2 - r_surf.get_width() // 2, 230))
        screen.blit(time_surf, (WIDTH // 2 - time_surf.get_width() // 2, 305))

        if self.endless_mode and self.best_endless_time is not None:
            best_surf = font_med.render(f"Лучший рекорд бесконечного режима: {format_time(self.best_endless_time)}", True, GREEN)
            screen.blit(best_surf, (WIDTH // 2 - best_surf.get_width() // 2, 375))
        elif not self.endless_mode and self.best_time is not None:
            best_surf = font_med.render(f"Лучший рекорд спидрана: {format_time(self.best_time)}", True, GREEN)
            screen.blit(best_surf, (WIDTH // 2 - best_surf.get_width() // 2, 375))

        self.btn_restart.draw(screen, mouse_pos)

    def draw(self):
        mouse_pos = pygame.mouse.get_pos()
        if self.state == "MENU":
            self.draw_menu(mouse_pos)
        elif self.state in ("PLAY", "GUARD_ANIM"):
            self.draw_play(mouse_pos)
        elif self.state == "GAMEOVER":
            self.draw_end_screen("ПОТРАЧЕНО (КАРЦЕР)", RED, self.reason, mouse_pos)
        elif self.state == "WIN":
            win_msg = (
                "Ты держишь эту хату! Полный авторитет 100/100!"
                if self.character == "MAXIM"
                else "Ты выжил в хате, снял ломку и не спалился ментам!"
            )
            self.draw_end_screen("УСПЕХ! УВАЖЕНИЕ В ХАТЕ!", GREEN, win_msg, mouse_pos)

        pygame.display.flip()


def main():
    game = Game()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.mixer.music.stop()
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F1:
                    game.shaders_enabled = not game.shaders_enabled
                    state_str = "ВКЛЮЧЕНЫ" if game.shaders_enabled else "ВЫКЛЮЧЕНЫ"
                    game.show_message(f"✨ Шейдеры {state_str}!")
                elif game.state == "PLAY":
                    if event.key == pygame.K_ESCAPE:
                        game.action_anim = None
                        game.cam_roll = 0.0
                        game.update_endless_record()
                        game.set_mouse_lock(False)
                        game.state = "MENU"
                    elif game.riddle_active:
                        if event.key == pygame.K_1:
                            game.answer_riddle(0)
                        elif event.key == pygame.K_2:
                            game.answer_riddle(1)
                        elif event.key == pygame.K_3:
                            game.answer_riddle(2)
                    else:
                        if event.key == pygame.K_f and game.character == "MAXIM" and game.tease_active:
                            game.complete_tease(True)
                        elif event.key == pygame.K_e:
                            game.interact()
                        elif event.key == pygame.K_SPACE:
                            game.smoke_weed()

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if game.state == "MENU":
                    if game.toggle_endless.handle_click(pos):
                        pass
                    elif game.btn_maxim.is_clicked(pos):
                        game.start_game("MAXIM")
                    elif game.btn_seva.is_clicked(pos):
                        game.start_game("SEVA")
                elif game.state == "PLAY":
                    if game.riddle_active:
                        for idx, btn in enumerate(game.riddle_buttons):
                            if btn.is_clicked(pos):
                                game.answer_riddle(idx)
                                break
                    elif game.character == "MAXIM" and game.tease_active:
                        game.complete_tease(True)
                    else:
                        if not game.mouse_locked and pos[0] < VIEW_W:
                            game.set_mouse_lock(True)
                        elif game.mouse_locked:
                            game.interact()
                elif game.state in ("GAMEOVER", "WIN"):
                    if game.btn_restart.is_clicked(pos):
                        play_snd(SND_CLICK)
                        game.state = "MENU"

        game.update()
        game.draw()
        clock.tick(60)

if __name__ == "__main__":
    main()