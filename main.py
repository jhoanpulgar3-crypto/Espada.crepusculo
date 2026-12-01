import pygame
import math
import random
import io
import wave
import array

pygame.mixer.pre_init(10000, -16, 1, 512)
pygame.init()
try:
    pantalla = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
except Exception:
    pantalla = pygame.display.set_mode((0, 0))
ANCHO, ALTO = pantalla.get_size()
ANCHO_N1 = max(5800, ANCHO + 1400)
ANCHO_N2 = max(4200, ANCHO + 1200)
ANCHO_SUB = max(2180, ANCHO + 420)
ANCHO_BOSS = max(1360, ANCHO)
META_KILLS_N1 = 7
META_KILLS_N2 = 6
MAX_VIDAS = 7
reloj = pygame.time.Clock()
fuente_p = pygame.font.Font(None, 28)
fuente = pygame.font.Font(None, 36)
fuente_m = pygame.font.Font(None, 52)
fuente_g = pygame.font.Font(None, 72)

_txt_cache = {}
def render_txt(fnt, texto, col):
    clave = (id(fnt), texto, col)
    surf = _txt_cache.get(clave)
    if surf is None:
        if len(_txt_cache) > 220:
            _txt_cache.clear()
        surf = fnt.render(texto, True, col)
        _txt_cache[clave] = surf
    return surf

SR = 10000
audio_ok = False
sonido_activo = True
sfx = {}
canal_bgm = None
musica_actual = None

def _hacer_wav(muestras, sr=SR):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(muestras.tobytes())
    buf.seek(0)
    return pygame.mixer.Sound(file=buf)

def _tono(f0, f1, dur, vol=0.22, forma="square", sr=SR):
    n = int(sr * dur)
    arr = array.array("h")
    amp = int(32767 * vol)
    fase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        f = f0 + (f1 - f0) * t
        fase += 2.0 * math.pi * f / sr
        env = min(1.0, i / 35.0) * (1.0 - t * 0.8)
        if forma == "square":
            v = 1.0 if math.sin(fase) >= 0 else -1.0
        elif forma == "tri":
            p = (fase / (2.0 * math.pi)) % 1.0
            v = 4.0 * abs(p - 0.5) - 1.0
        else:
            v = math.sin(fase)
        arr.append(int(v * amp * env))
    return _hacer_wav(arr, sr)

def _secuencia(notas, vol=0.22, forma="square", sr=SR):
    arr = array.array("h")
    amp = int(32767 * vol)
    for freq, dur in notas:
        n = int(sr * dur)
        for i in range(n):
            if freq <= 0:
                arr.append(0)
            else:
                t = i / max(1, n - 1)
                env = min(1.0, i / 30.0) * (1.0 - t * 0.55)
                p = (i * freq / sr) % 1.0
                if forma == "square":
                    v = 1.0 if p < 0.35 else -1.0
                else:
                    v = 4.0 * abs(p - 0.5) - 1.0
                arr.append(int(v * amp * env))
    return _hacer_wav(arr, sr)

def _pista(mel, baj, step_s, vol_m=2100, vol_b=2500, duty=0.25, sr=SR):
    step = int(sr * step_s)
    total = sum(d for _, d in mel) * step
    arr = array.array("h", [0] * total)
    idx = 0
    for f, d in mel:
        ln = d * step
        if f > 0:
            lim_i = max(1, ln - 90)
            for i in range(lim_i):
                env = min(1.0, i / 65.0) * (1.0 - (i / ln) * 0.45)
                s = 1.0 if ((i * f / sr) % 1.0) < duty else -1.0
                arr[idx + i] += int(s * vol_m * env)
        idx += ln
    idx = 0
    for f, d in baj:
        ln = d * step
        if f > 0 and idx < total:
            lim_b = min(ln, total - idx)
            for i in range(lim_b):
                p = (i * f / sr) % 1.0
                tri = 4.0 * abs(p - 0.5) - 1.0
                arr[idx + i] += int(tri * vol_b)
        idx += ln
    return _hacer_wav(arr, sr)

try:
    if not pygame.mixer.get_init():
        pygame.mixer.init(SR, -16, 1, 512)
    sfx["salto"] = _tono(250, 560, 0.13, 0.22, "tri")
    sfx["doble"] = _tono(380, 780, 0.14, 0.22, "tri")
    sfx["resorte"] = _tono(220, 880, 0.22, 0.25, "tri")
    sfx["espada"] = _tono(440, 140, 0.10, 0.20, "square")
    sfx["sao"] = _secuencia([(660, 0.05), (990, 0.08), (1320, 0.10)], 0.24, "square")
    sfx["dash_atk"] = _secuencia([(920, 0.04), (1480, 0.06), (620, 0.08)], 0.26, "square")
    sfx["spin"] = _tono(300, 680, 0.24, 0.20, "tri")
    sfx["hit"] = _tono(180, 65, 0.11, 0.28, "square")
    sfx["slam"] = _tono(130, 42, 0.24, 0.30, "square")
    sfx["dash"] = _tono(520, 240, 0.16, 0.22, "square")
    sfx["dano"] = _tono(160, 70, 0.20, 0.28, "square")
    sfx["moneda"] = _secuencia([(988, 0.06), (1319, 0.12)], 0.20, "square")
    sfx["moneda_g"] = _secuencia([(784, 0.07), (988, 0.07), (1175, 0.08), (1568, 0.22)], 0.26, "square")
    sfx["cura"] = _secuencia([(523, 0.07), (659, 0.07), (784, 0.12)], 0.22, "tri")
    sfx["power"] = _secuencia([(440, 0.06), (554, 0.06), (659, 0.06), (880, 0.14)], 0.24, "square")
    sfx["portal"] = _secuencia([(330, 0.06), (440, 0.06), (659, 0.08), (880, 0.12)], 0.22, "tri")
    sfx["secreto"] = _secuencia([(784, 0.09), (740, 0.09), (622, 0.09), (440, 0.09), (415, 0.09), (659, 0.09), (831, 0.09), (1046, 0.24)], 0.25, "square")
    sfx["victoria"] = _secuencia([(523, 0.10), (659, 0.10), (784, 0.10), (1046, 0.28)], 0.26, "square")
    sfx["tele"] = _tono(720, 190, 0.16, 0.24, "tri")
    sfx["trueno"] = _tono(110, 38, 0.28, 0.30, "square")
    sfx["bgm"] = _pista(
        [(523,2),(659,2),(784,2),(659,2),(880,2),(784,2),(659,4),(587,2),(659,2),(784,2),(587,2),(659,4),(523,4),
         (523,2),(659,2),(784,2),(1046,2),(987,2),(880,2),(784,4),(659,2),(784,2),(880,2),(784,2),(659,2),(587,2),(523,4)],
        [(131,4),(196,4),(220,4),(165,4),(147,4),(196,4),(131,4),(196,4),(131,4),(196,4),(220,4),(196,4),(175,4),(196,4),(131,8)],
        0.13, 2100, 2400, 0.25
    )
    sfx["bgm"].set_volume(0.45)
    sfx["bgm_sub"] = _pista(
        [(330,2),(392,2),(494,2),(392,2),(440,2),(392,2),(330,4),(294,2),(330,2),(392,2),(330,2),(247,4),(330,4),
         (330,2),(494,2),(587,2),(523,2),(494,2),(440,2),(392,4),(440,2),(392,2),(330,2),(294,2),(247,4),(220,4)],
        [(110,4),(110,4),(147,4),(131,4),(98,4),(110,4),(82,4),(110,4),(110,4),(131,4),(147,4),(123,4),(98,4),(82,4),(110,8)],
        0.145, 1900, 2600, 0.20
    )
    sfx["bgm_sub"].set_volume(0.50)
    sfx["bgm_boss"] = _pista(
        [(440,2),(440,1),(523,1),(587,2),(523,2),(494,2),(440,2),(392,2),(440,2),
         (440,2),(440,1),(523,1),(659,2),(587,2),(523,2),(494,2),(523,4),
         (659,2),(659,1),(587,1),(523,2),(587,2),(659,2),(784,2),(659,2),(587,2),
         (523,2),(494,2),(440,2),(392,2),(440,4),(330,4)],
        [(110,2),(110,2),(131,2),(147,2),(131,2),(110,2),(98,2),(110,2),
         (110,2),(110,2),(131,2),(165,2),(147,2),(131,2),(123,4),
         (165,2),(165,2),(147,2),(131,2),(147,2),(165,2),(196,2),(165,2),
         (131,2),(123,2),(110,2),(98,2),(110,8)],
        0.11, 2200, 2700, 0.30
    )
    sfx["bgm_boss"].set_volume(0.48)
    sfx["bgm_cumple"] = _pista(
        [(392,2),(392,1),(440,3),(392,3),(523,3),(494,6),
         (392,2),(392,1),(440,3),(392,3),(587,3),(523,6),
         (392,2),(392,1),(784,3),(659,3),(523,3),(494,3),(440,5),(0,1),
         (698,2),(698,1),(659,3),(523,3),(587,3),(523,6)],
        [(131,6),(196,6),(131,6),(196,6),(147,6),(196,6),(131,6),(131,6),
         (131,6),(165,6),(175,6),(175,6),(131,6),(196,6),(131,6)],
        0.13, 2300, 2200, 0.35
    )
    sfx["bgm_cumple"].set_volume(0.50)
    audio_ok = True
except Exception:
    audio_ok = False

def tocar(nombre):
    if audio_ok and sonido_activo and nombre in sfx:
        try:
            sfx[nombre].play()
        except Exception:
            pass

def poner_musica(clave):
    global canal_bgm, musica_actual
    if not audio_ok or not sonido_activo or clave not in sfx:
        musica_actual = clave
        return
    try:
        if musica_actual == clave and canal_bgm is not None and canal_bgm.get_busy():
            return
        if canal_bgm is not None:
            canal_bgm.stop()
        canal_bgm = sfx[clave].play(-1)
        musica_actual = clave
    except Exception:
        pass

def alternar_sonido():
    global sonido_activo, canal_bgm
    sonido_activo = not sonido_activo
    if not audio_ok:
        return
    try:
        if sonido_activo:
            clave = musica_actual if musica_actual else "bgm"
            canal_bgm = sfx[clave].play(-1)
        else:
            pygame.mixer.stop()
            canal_bgm = None
    except Exception:
        pass

def mezclar_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t)
    )

CIELO_DIA1 = (70, 145, 240)
CIELO_DIA2 = (118, 190, 255)
CIELO_DIA3 = (158, 212, 255)
CIELO_TAR1 = (38, 28, 84)
CIELO_TAR2 = (112, 48, 124)
CIELO_TAR3 = (212, 92, 118)
NOCHE1 = (12, 14, 38)
NOCHE2 = (26, 22, 68)
NOCHE3 = (56, 30, 92)
SOL_EXT = (255, 230, 125)
SOL_INT = (255, 248, 205)
MONTANA = (85, 128, 185)
MONTANA_TAR = (62, 42, 92)
MONTANA2 = (62, 95, 148)
MONTANA2_TAR = (42, 28, 68)
NUBE = (242, 248, 255)
NUBE_TAR = (248, 186, 175)
ABISMO1 = (38, 26, 48)
ABISMO2 = (58, 28, 42)
ABISMO3 = (115, 42, 26)
ROCA_FONDO = (28, 20, 38)
SUB_FONDO1 = (12, 10, 26)
SUB_FONDO2 = (22, 16, 44)
SUB_FONDO3 = (38, 18, 58)
SUB_ROCA = (42, 38, 66)
SUB_ROCA_OSC = (24, 20, 42)
SUB_BORDE = (86, 68, 138)
TIERRA = (110, 74, 44)
TIERRA_OSC = (78, 50, 28)
TIERRA_N2 = (44, 38, 68)
TIERRA_N2_OSC = (28, 24, 48)
PASTO_N2 = (42, 125, 135)
PASTO_N2_CL = (78, 188, 188)
CUEVA_FONDO = (34, 22, 24)
PASTO = (52, 165, 65)
PASTO_CLARO = (90, 205, 90)
PIEDRA = (128, 136, 154)
PIEDRA_OSC = (80, 86, 102)
MADERA = (158, 104, 54)
MADERA_OSC = (102, 62, 30)
FRAGIL = (182, 118, 72)
LAVA = (242, 82, 24)
FUEGO = (255, 198, 42)
AZUL = (32, 90, 208)
AZUL_CLARO = (85, 155, 255)
AZUL_OSC = (20, 52, 130)
MORADO = (145, 55, 225)
MORADO_OSC = (92, 30, 150)
TURQUESA = (50, 235, 225)
TURQUESA_OSC = (22, 130, 142)
VERDE_BETIS = (30, 185, 95)
ROJO = (225, 45, 55)
ROJO_OSC = (145, 22, 32)
CARMESI = (235, 52, 95)
ROSA = (255, 110, 145)
BLANCO = (245, 245, 250)
NEGRO = (20, 20, 30)
ACERO = (78, 84, 104)
GRIS = (55, 55, 70)
PIEL = (248, 208, 174)
PIEL_SOMBRA = (224, 174, 140)
ORO = (248, 198, 55)
ORO_OSC = (188, 132, 20)
ESPADA = (232, 244, 255)
BRILLO = (95, 235, 255)
BTN_FONDO = (35, 40, 60)
BTN_ACTIVO = (85, 115, 180)
ATK_FONDO = (80, 50, 20)
ATK_ACTIVO = (195, 130, 35)
SPIN_FONDO = (25, 75, 45)
SPIN_ACTIVO = (45, 175, 95)
DASH_FONDO = (95, 22, 58)
DASH_ACTIVO = (225, 65, 115)

suelo_y = ALTO - 210
btn_izq = pygame.Rect(40, ALTO - 165, 122, 122)
btn_der = pygame.Rect(240, ALTO - 165, 122, 122)
btn_salto = pygame.Rect(ANCHO - 162, ALTO - 165, 122, 122)
btn_espada = pygame.Rect(ANCHO - 360, ALTO - 165, 122, 122)
btn_spin = pygame.Rect(ANCHO - 252, ALTO - 300, 108, 100)
btn_dash = pygame.Rect(ANCHO - 384, ALTO - 300, 108, 100)
btn_audio = pygame.Rect(ANCHO - 76, 16, 56, 50)
btn_pausa = pygame.Rect(ANCHO - 144, 16, 56, 50)
btn_cont = pygame.Rect(ANCHO // 2 - 210, ALTO // 2 + 56, 190, 58)
btn_reini = pygame.Rect(ANCHO // 2 + 20, ALTO // 2 + 56, 190, 58)
z_izq = btn_izq.inflate(24, 30)
z_der = btn_der.inflate(24, 30)
z_salto = btn_salto.inflate(20, 26)
z_espada = btn_espada.inflate(20, 26)
z_spin = btn_spin.inflate(16, 16)
z_dash = btn_dash.inflate(16, 16)
z_audio = btn_audio.inflate(16, 16)
z_pausa = btn_pausa.inflate(16, 16)

suelos_n1 = [
    pygame.Rect(0, suelo_y, 840, 380),
    pygame.Rect(1140, suelo_y, 860, 380),
    pygame.Rect(2560, suelo_y, 920, 380),
    pygame.Rect(4020, suelo_y, 800, 380),
    pygame.Rect(5200, suelo_y, ANCHO_N1 - 5200, 380)
]
pinchos_n1 = [
    pygame.Rect(1380, suelo_y - 28, 100, 28),
    pygame.Rect(3120, suelo_y - 28, 100, 28),
    pygame.Rect(4360, suelo_y - 28, 100, 28)
]
fuegos_n1 = [
    {"x": 990, "base_y": suelo_y + 225, "altura": 360, "vel": 0.048, "fase": 0.0},
    {"x": 2250, "base_y": suelo_y + 225, "altura": 370, "vel": 0.046, "fase": 1.9},
    {"x": 3755, "base_y": suelo_y + 225, "altura": 370, "vel": 0.050, "fase": 3.2},
    {"x": 5010, "base_y": suelo_y + 225, "altura": 365, "vel": 0.052, "fase": 0.8}
]
cartel = pygame.Rect(195, suelo_y - 64, 52, 64)
checkpoint_n1 = pygame.Rect(2975, suelo_y - 115, 24, 115)
portal_n1 = pygame.Rect(ANCHO_N1 - 150, suelo_y - 165, 86, 165)

muro_secreto = pygame.Rect(1785, suelo_y - 108, 34, 108)
pared_fondo_ruina = pygame.Rect(1947, suelo_y - 108, 28, 108)
entrada_sub = pygame.Rect(1861, suelo_y - 94, 62, 94)

cueva_rect = pygame.Rect(2560, suelo_y + 26, 390, 178)
cueva_piso = pygame.Rect(2548, suelo_y + 202, 405, 28)
cueva_techo = pygame.Rect(2560, suelo_y + 18, 290, 10)
cueva_pared_der = pygame.Rect(2944, suelo_y + 18, 26, 198)
cueva_pinchos = pygame.Rect(2676, suelo_y + 178, 56, 24)
cueva_resorte = {"rect": pygame.Rect(2866, suelo_y + 178, 68, 24), "timer": 0}
moneda_grande_rect = pygame.Rect(2772, suelo_y + 126, 54, 54)

suelos_sub = [
    pygame.Rect(0, suelo_y, 440, 360),
    pygame.Rect(980, suelo_y, ANCHO_SUB - 980, 360)
]
portal_sub_inicio = pygame.Rect(36, suelo_y - 140, 66, 140)
cofre_sub = pygame.Rect(1815, suelo_y - 44, 58, 44)
portal_sub_fin = pygame.Rect(1985, suelo_y - 155, 80, 155)

suelos_n2 = [
    pygame.Rect(0, suelo_y, 760, 380),
    pygame.Rect(1080, suelo_y, 820, 380),
    pygame.Rect(2280, suelo_y, 760, 380),
    pygame.Rect(3400, suelo_y, ANCHO_N2 - 3400, 380)
]
pinchos_n2 = [
    pygame.Rect(1340, suelo_y - 28, 100, 28),
    pygame.Rect(2620, suelo_y - 28, 100, 28)
]
fuegos_n2 = [
    {"x": 920, "base_y": suelo_y + 225, "altura": 370, "vel": 0.052, "fase": 0.4},
    {"x": 2090, "base_y": suelo_y + 225, "altura": 375, "vel": 0.050, "fase": 2.1},
    {"x": 3220, "base_y": suelo_y + 225, "altura": 375, "vel": 0.055, "fase": 3.8}
]
checkpoint_n2 = pygame.Rect(2370, suelo_y - 115, 24, 115)
portal_n2 = pygame.Rect(ANCHO_N2 - 150, suelo_y - 175, 92, 175)
monolito_n2 = pygame.Rect(1842, suelo_y - 96, 42, 96)
gema_lunar_rect = pygame.Rect(1840, suelo_y - 64, 46, 46)

suelos_boss = [pygame.Rect(0, suelo_y, ANCHO_BOSS, 380)]

estrellas = [(random.randint(0, ANCHO), random.randint(15, max(80, suelo_y - 110)), random.randint(2, 3), random.uniform(0, 6.28)) for _ in range(48)]
motas = [[random.randint(0, ANCHO_N1), random.randint(suelo_y - 420, suelo_y - 20), random.uniform(0.3, 1.0), random.uniform(0, 6.28)] for _ in range(44)]
esporas_sub = [[random.randint(0, ANCHO_SUB), random.randint(70, max(120, suelo_y - 25)), random.uniform(0, 6.28), TURQUESA if i % 2 == 0 else MORADO] for i in range(36)]
estalactitas = [(i * 115 + 25, random.randint(36, 98), random.randint(36, 62)) for i in range(22)]
flores = []
for _s in suelos_n1:
    for _fx in range(_s.x + 35, _s.right - 35, 95):
        if any(abs(_fx - _sp.centerx) < 68 for _sp in pinchos_n1):
            continue
        flores.append((_fx + ((_fx * 13) % 24) - 12, ORO if (_fx // 95) % 3 == 0 else (ROSA if (_fx // 95) % 3 == 1 else BLANCO)))
antorchas_n1 = [(2932, suelo_y), (portal_n1.left - 34, suelo_y), (portal_n1.right + 34, suelo_y)]
antorchas_n2 = [(320, suelo_y), (1260, suelo_y), (2325, suelo_y), (portal_n2.left - 34, suelo_y), (portal_n2.right + 34, suelo_y)]
luciernagas = [[random.randint(0, ANCHO_N2), random.randint(suelo_y - 310, suelo_y - 25), random.uniform(0, 6.28)] for _ in range(22)]
brasas_boss = [[random.randint(0, ANCHO_BOSS), random.randint(40, suelo_y), random.uniform(0.8, 2.2), random.uniform(0, 6.28)] for _ in range(34)]

CK = (1, 2, 3)

def _mk_surf(w, h, colorkey=True):
    s = pygame.Surface((w, h)).convert()
    if colorkey:
        s.fill(CK)
        s.set_colorkey(CK)
    return s

def _mk_corazon(lleno, col_lleno=ROJO):
    s = _mk_surf(34, 32)
    c = col_lleno if lleno else GRIS
    cx, cy = 17, 14
    pygame.draw.circle(s, c, (cx - 7, cy - 4), 8)
    pygame.draw.circle(s, c, (cx + 7, cy - 4), 8)
    pygame.draw.polygon(s, c, [(cx - 15, cy - 1), (cx + 15, cy - 1), (cx, cy + 14)])
    if lleno:
        pygame.draw.circle(s, BLANCO, (cx - 9, cy - 7), 2)
    return s

SURF_COR_LLENO = _mk_corazon(True, ROJO)
SURF_COR_VACIO = _mk_corazon(False, ROJO)
SURF_COR_ESC = _mk_corazon(True, TURQUESA)
SURF_COR_DROP = _mk_corazon(True, ROSA)

def _mk_nube(col):
    s = _mk_surf(166, 42)
    pygame.draw.rect(s, col, (0, 0, 165, 40), border_radius=20)
    return s

SURF_NUBE_DIA = _mk_nube(NUBE)
SURF_NUBE_TAR = _mk_nube(NUBE_TAR)

def _mk_arbol(nocturno=False):
    s = _mk_surf(104, 152)
    ax, ay, alto = 52, 152, 92
    c_tr = (42, 30, 56) if nocturno else (88, 54, 34)
    c_tr2 = (28, 20, 40) if nocturno else (64, 38, 22)
    c_h1 = (32, 74, 98) if nocturno else (34, 118, 52)
    c_h2 = (52, 138, 148) if nocturno else (54, 162, 66)
    c_h3 = TURQUESA if nocturno else (96, 205, 92)
    pygame.draw.rect(s, c_tr, (ax - 9, ay - alto, 18, alto))
    pygame.draw.rect(s, c_tr2, (ax - 9, ay - alto, 6, alto))
    cy_c = ay - alto - 8
    pygame.draw.circle(s, c_h1, (ax - 22, cy_c + 12), 26)
    pygame.draw.circle(s, c_h1, (ax + 22, cy_c + 12), 26)
    pygame.draw.circle(s, c_h2, (ax, cy_c - 6), 34)
    pygame.draw.circle(s, c_h3, (ax - 8, cy_c - 18), 14)
    return s

SURF_ARBOL_N1 = _mk_arbol(False)
SURF_ARBOL_N2 = _mk_arbol(True)

def _mk_arbusto():
    s = _mk_surf(68, 38)
    ax, ay = 34, 38
    pygame.draw.circle(s, (34, 122, 54), (ax - 13, ay - 8), 15)
    pygame.draw.circle(s, (34, 122, 54), (ax + 13, ay - 8), 15)
    pygame.draw.circle(s, PASTO, (ax, ay - 14), 19)
    pygame.draw.circle(s, PASTO_CLARO, (ax - 5, ay - 20), 8)
    return s

SURF_ARBUSTO = _mk_arbusto()

def _mk_mont(c1, c2, torre=False):
    s = _mk_surf(440, 260)
    pygame.draw.polygon(s, c1, [(0, 260), (160, 10), (380, 260)])
    pygame.draw.polygon(s, c2, [(110, 260), (290, 85), (440, 260)])
    if torre:
        pygame.draw.rect(s, (20, 16, 46), (250, 80, 56, 180))
        pygame.draw.polygon(s, (36, 26, 72), [(244, 80), (278, 35), (312, 80)])
    return s

SURF_MONT_DIA = _mk_mont(MONTANA, MONTANA2, False)
SURF_MONT_TAR = _mk_mont(MONTANA_TAR, MONTANA2_TAR, False)
SURF_MONT_N2 = _mk_mont((28, 22, 60), (20, 16, 48), True)

def _mk_lava_strip(col_base, col_ola):
    s = _mk_surf(ANCHO + 64, 36)
    pygame.draw.rect(s, col_base, (0, 12, ANCHO + 64, 24))
    for i in range(0, ANCHO + 64, 56):
        pygame.draw.circle(s, col_ola, (i + 14, 14), 12)
    return s

SURF_LAVA_N1 = _mk_lava_strip(LAVA, FUEGO)
SURF_LAVA_N2 = _mk_lava_strip(MORADO, TURQUESA)

def _mk_btn(w, h, col_f, col_b, icono, rad=22):
    s = _mk_surf(w, h)
    pygame.draw.rect(s, col_f, (0, 0, w, h), border_radius=rad)
    pygame.draw.rect(s, col_b, (0, 0, w, h), 4, border_radius=rad)
    cx, cy = w // 2, h // 2
    if icono == "izq":
        pygame.draw.polygon(s, BLANCO, [(cx - 24, cy), (cx + 18, cy - 24), (cx + 18, cy + 24)])
    elif icono == "der":
        pygame.draw.polygon(s, BLANCO, [(cx + 24, cy), (cx - 18, cy - 24), (cx - 18, cy + 24)])
    elif icono == "salto":
        pygame.draw.polygon(s, BLANCO, [(cx, cy - 24), (cx - 24, cy + 18), (cx + 24, cy + 18)])
    elif icono == "espada":
        pygame.draw.line(s, ESPADA, (cx - 18, cy + 18), (cx + 24, cy - 24), 8)
        pygame.draw.line(s, ORO, (cx - 20, cy + 2), (cx - 2, cy + 20), 6)
    elif icono == "espada_sao":
        pygame.draw.line(s, TURQUESA, (cx - 18, cy + 18), (cx + 24, cy - 24), 8)
        pygame.draw.line(s, ORO, (cx - 20, cy + 2), (cx - 2, cy + 20), 6)
    elif icono == "spin":
        pygame.draw.circle(s, col_b, (cx, cy), 22, 4)
        pygame.draw.polygon(s, col_b, [(cx + 18, cy - 16), (cx + 30, cy - 2), (cx + 12, cy - 2)])
    elif icono == "dash":
        pygame.draw.line(s, ORO, (cx - 32, cy - 10), (cx - 8, cy - 10), 4)
        pygame.draw.line(s, TURQUESA, (cx - 34, cy + 8), (cx - 6, cy + 8), 4)
        pygame.draw.polygon(s, BLANCO, [(cx - 12, cy - 12), (cx + 30, cy), (cx - 12, cy + 12), (cx - 2, cy)])
    return s

BTN_IZQ_0 = _mk_btn(122, 122, BTN_FONDO, BLANCO, "izq")
BTN_IZQ_1 = _mk_btn(122, 122, BTN_ACTIVO, BLANCO, "izq")
BTN_DER_0 = _mk_btn(122, 122, BTN_FONDO, BLANCO, "der")
BTN_DER_1 = _mk_btn(122, 122, BTN_ACTIVO, BLANCO, "der")
BTN_SAL_0 = _mk_btn(122, 122, BTN_FONDO, BLANCO, "salto")
BTN_SAL_1 = _mk_btn(122, 122, BTN_ACTIVO, BLANCO, "salto")
BTN_ESP_0 = _mk_btn(122, 122, ATK_FONDO, ORO, "espada")
BTN_ESP_1 = _mk_btn(122, 122, ATK_ACTIVO, ORO, "espada")
BTN_SAO_0 = _mk_btn(122, 122, ATK_FONDO, TURQUESA, "espada_sao")
BTN_SAO_1 = _mk_btn(122, 122, ATK_ACTIVO, TURQUESA, "espada_sao")
BTN_SPN_0 = _mk_btn(108, 100, SPIN_FONDO, ORO, "spin", 20)
BTN_SPN_1 = _mk_btn(108, 100, SPIN_ACTIVO, ORO, "spin", 20)
BTN_SPN_CD = _mk_btn(108, 100, GRIS, BLANCO, "spin", 20)
BTN_DSH_0 = _mk_btn(108, 100, DASH_FONDO, ORO, "dash", 20)
BTN_DSH_1 = _mk_btn(108, 100, DASH_ACTIVO, TURQUESA, "dash", 20)
BTN_DSH_CD = _mk_btn(108, 100, GRIS, BLANCO, "dash", 20)

arboles_n1 = [(85, 86), (695, 96), (1235, 82), (1655, 92), (2645, 94), (3315, 84), (4105, 90), (4690, 96), (5280, 86)]
arbustos_n1 = [(145, 36), (545, 42), (760, 34), (1180, 38), (1515, 40), (2790, 38), (3235, 42), (4200, 36), (4595, 40), (5430, 38)]
arboles_n2 = [(140, 92), (650, 98), (1185, 88), (1760, 96), (2495, 90), (2845, 94), (3505, 92), (3920, 88)]
aves_n1 = [[random.randint(0, ANCHO_N1), random.randint(55, max(120, suelo_y - 210)), random.uniform(1.2, 2.2), random.uniform(0, 6.28)] for _ in range(6)]
murcielagos_n2 = [[random.randint(0, ANCHO_N2), random.randint(60, max(120, suelo_y - 190)), random.uniform(1.8, 3.0), random.uniform(0, 6.28)] for _ in range(7)]
fugaces = []

def _mk_plat_surf(w, h, tipo, boss=False):
    s = _mk_surf(w, h, False)
    if tipo == "piedra":
        s.fill(PIEDRA)
        pygame.draw.rect(s, PIEDRA_OSC, (0, 0, w, h), 3)
        pygame.draw.line(s, PIEDRA_OSC, (0, 12), (w, 12), 2)
        for bx in range(36, w, 36):
            pygame.draw.line(s, PIEDRA_OSC, (bx, 0), (bx, 12), 2)
            pygame.draw.line(s, PIEDRA_OSC, (bx - 18, 12), (bx - 18, h), 2)
    elif tipo == "cristal":
        s.fill(SUB_ROCA)
        pygame.draw.rect(s, ORO if boss else TURQUESA, (0, 0, w, h), 3)
        pygame.draw.line(s, MORADO, (10, 13), (w - 10, 13), 4)
    elif tipo == "madera":
        s.fill(MADERA)
        pygame.draw.rect(s, MADERA_OSC, (0, 0, w, h), 3)
        for bx in range(28, w, 28):
            pygame.draw.line(s, MADERA_OSC, (bx, 0), (bx, h), 2)
        pygame.draw.circle(s, ACERO, (10, 12), 4)
        pygame.draw.circle(s, ACERO, (w - 10, 12), 4)
    elif tipo == "movil":
        s.fill(ACERO)
        pygame.draw.rect(s, TURQUESA, (0, 0, w, h), 3)
        pygame.draw.rect(s, ORO, (16, 9, w - 32, 8))
    elif tipo == "fragil":
        s.fill(FRAGIL)
        pygame.draw.rect(s, MADERA_OSC, (0, 0, w, h), 3)
        pygame.draw.line(s, NEGRO, (30, 0), (45, 14), 2)
        pygame.draw.line(s, NEGRO, (45, 14), (38, h), 2)
        pygame.draw.line(s, NEGRO, (85, 0), (96, 16), 2)
    return s

def nueva_plat(x, y, w, h, tipo, vel=0, min_x=0, max_x=0, boss=False):
    sf = _mk_plat_surf(w, h, tipo, boss) if tipo != "resorte" else None
    return {"rect": pygame.Rect(x, y, w, h), "tipo": tipo, "vel": vel, "min_x": min_x, "max_x": max_x, "dx": 0, "orig_y": y, "tocada": False, "timer": 0, "caida": False, "respawn": 0, "surf": sf}

def crear_mundo_n1():
    plataformas = [
        nueva_plat(355, suelo_y - 118, 185, 28, "piedra"),
        nueva_plat(620, suelo_y - 210, 175, 24, "madera"),
        nueva_plat(925, suelo_y - 62, 130, 24, "fragil"),
        nueva_plat(1330, suelo_y - 125, 195, 28, "piedra"),
        nueva_plat(1785, suelo_y - 136, 190, 28, "piedra"),
        nueva_plat(2040, suelo_y - 80, 175, 26, "movil", 2.8, 2020, 2360),
        nueva_plat(3075, suelo_y - 125, 195, 28, "piedra"),
        nueva_plat(3385, suelo_y - 26, 74, 26, "resorte"),
        nueva_plat(3580, suelo_y - 185, 175, 24, "madera"),
        nueva_plat(3810, suelo_y - 105, 135, 24, "fragil"),
        nueva_plat(4230, suelo_y - 140, 190, 24, "madera"),
        nueva_plat(4550, suelo_y - 220, 180, 28, "piedra"),
        nueva_plat(4860, suelo_y - 85, 160, 26, "movil", 2.9, 4845, 5025),
        nueva_plat(5310, suelo_y - 135, 190, 28, "piedra")
    ]
    enemigos = [
        {"tipo": "caballero", "rect": pygame.Rect(475, suelo_y - 78, 60, 78), "vel": 2.6, "min_x": 300, "max_x": 790, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 60, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(1210, suelo_y - 78, 60, 78), "vel": 2.6, "min_x": 1155, "max_x": 1355, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 60, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(1570, suelo_y - 62, 50, 62), "vel": 3.5, "min_x": 1500, "max_x": 1750, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 65, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "espectro", "rect": pygame.Rect(2230, suelo_y - 255, 56, 48), "vel": -3.2, "min_x": 2010, "max_x": 2510, "hp": 2, "max_hp": 2, "hit": 0, "base_y": suelo_y - 255, "fase": 1.4, "cd": 110, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(2720, suelo_y - 78, 60, 78), "vel": 2.8, "min_x": 2610, "max_x": 2920, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 60, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(3280, suelo_y - 62, 50, 62), "vel": 3.6, "min_x": 3235, "max_x": 3370, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 65, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "espectro", "rect": pygame.Rect(3720, suelo_y - 295, 56, 48), "vel": 3.2, "min_x": 3530, "max_x": 3980, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 295, "fase": 2.9, "cd": 120, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(4160, suelo_y - 78, 60, 78), "vel": 2.8, "min_x": 4050, "max_x": 4340, "hp": 4, "max_hp": 4, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 60, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(4540, suelo_y - 62, 50, 62), "vel": -3.8, "min_x": 4480, "max_x": 4775, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 60, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "espectro", "rect": pygame.Rect(4980, suelo_y - 260, 56, 48), "vel": 3.4, "min_x": 4820, "max_x": 5210, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 260, "fase": 4.1, "cd": 115, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(5310, suelo_y - 62, 50, 62), "vel": 3.8, "min_x": 5230, "max_x": 5490, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(5530, suelo_y - 78, 60, 78), "vel": -3.0, "min_x": 5410, "max_x": 5625, "hp": 4, "max_hp": 4, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 60, "alerta": False, "vy": 0, "pausa": 0}
    ]
    items = [
        {"rect": pygame.Rect(428, suelo_y - 168, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(688, suelo_y - 260, 40, 40), "tipo": "dash"},
        {"rect": pygame.Rect(1408, suelo_y - 175, 40, 40), "tipo": "pokebola"},
        {"rect": pygame.Rect(1855, suelo_y - 186, 40, 40), "tipo": "dash"},
        {"rect": pygame.Rect(3152, suelo_y - 175, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(3648, suelo_y - 235, 40, 40), "tipo": "pokebola"},
        {"rect": pygame.Rect(4305, suelo_y - 190, 40, 40), "tipo": "dash"},
        {"rect": pygame.Rect(4620, suelo_y - 270, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(5385, suelo_y - 185, 40, 40), "tipo": "pokebola"}
    ]
    monedas = [
        pygame.Rect(635, suelo_y - 260, 24, 24),
        pygame.Rect(745, suelo_y - 260, 24, 24),
        pygame.Rect(955, suelo_y - 125, 24, 24),
        pygame.Rect(1005, suelo_y - 135, 24, 24),
        pygame.Rect(2120, suelo_y - 150, 24, 24),
        pygame.Rect(2180, suelo_y - 165, 24, 24),
        pygame.Rect(3840, suelo_y - 168, 24, 24),
        pygame.Rect(3890, suelo_y - 178, 24, 24),
        pygame.Rect(4255, suelo_y - 200, 24, 24),
        pygame.Rect(4370, suelo_y - 200, 24, 24),
        pygame.Rect(4900, suelo_y - 155, 24, 24),
        pygame.Rect(4960, suelo_y - 168, 24, 24),
        pygame.Rect(5330, suelo_y - 190, 24, 24),
        pygame.Rect(5460, suelo_y - 190, 24, 24)
    ]
    return enemigos, items, plataformas, monedas

def crear_submundo():
    plataformas = [
        nueva_plat(505, suelo_y - 58, 128, 24, "fragil"),
        nueva_plat(690, suelo_y - 115, 148, 26, "movil", 2.8, 670, 865),
        nueva_plat(1085, suelo_y - 140, 165, 26, "cristal"),
        nueva_plat(1530, suelo_y - 140, 165, 26, "cristal")
    ]
    enemigos = [
        {
            "tipo": "guardian", "rect": pygame.Rect(1420, suelo_y - 104, 80, 104),
            "vel": -3.0, "min_x": 1020, "max_x": 1755, "hp": 14, "max_hp": 14,
            "hit": 0, "base_y": suelo_y - 104, "fase": 0, "cd": 50, "alerta": False,
            "estado_ai": "patrulla", "timer_ai": 55, "dir_ai": -1,
            "vy": 0.0, "vx_salto": 0.0, "fase2": False, "turno_atk": 0
        }
    ]
    items = [
        {"rect": pygame.Rect(1145, suelo_y - 190, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(1310, suelo_y - 52, 40, 40), "tipo": "dash"},
        {"rect": pygame.Rect(1590, suelo_y - 190, 40, 40), "tipo": "pokebola"}
    ]
    monedas = [
        pygame.Rect(545, suelo_y - 125, 24, 24),
        pygame.Rect(600, suelo_y - 140, 24, 24),
        pygame.Rect(740, suelo_y - 185, 24, 24),
        pygame.Rect(800, suelo_y - 195, 24, 24),
        pygame.Rect(860, suelo_y - 185, 24, 24),
        pygame.Rect(1780, suelo_y - 92, 24, 24),
        pygame.Rect(1895, suelo_y - 92, 24, 24)
    ]
    return enemigos, items, plataformas, monedas

def crear_mundo_n2():
    plataformas = [
        nueva_plat(310, suelo_y - 125, 185, 26, "cristal"),
        nueva_plat(580, suelo_y - 220, 160, 26, "cristal"),
        nueva_plat(845, suelo_y - 72, 130, 24, "fragil"),
        nueva_plat(1290, suelo_y - 130, 195, 26, "cristal"),
        nueva_plat(1610, suelo_y - 220, 175, 26, "cristal"),
        nueva_plat(1955, suelo_y - 88, 165, 26, "movil", 3.1, 1935, 2115),
        nueva_plat(2560, suelo_y - 135, 195, 26, "cristal"),
        nueva_plat(2935, suelo_y - 26, 74, 26, "resorte"),
        nueva_plat(3120, suelo_y - 190, 155, 24, "fragil"),
        nueva_plat(3580, suelo_y - 140, 195, 26, "cristal")
    ]
    enemigos = [
        {"tipo": "caballero", "rect": pygame.Rect(440, suelo_y - 78, 60, 78), "vel": 3.0, "min_x": 280, "max_x": 720, "hp": 4, "max_hp": 4, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "espectro", "rect": pygame.Rect(880, suelo_y - 270, 56, 48), "vel": -3.4, "min_x": 720, "max_x": 1150, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 270, "fase": 0.9, "cd": 100, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(1180, suelo_y - 62, 50, 62), "vel": 4.0, "min_x": 1100, "max_x": 1330, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(1600, suelo_y - 78, 60, 78), "vel": -3.1, "min_x": 1465, "max_x": 1860, "hp": 4, "max_hp": 4, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "espectro", "rect": pygame.Rect(2040, suelo_y - 260, 56, 48), "vel": 3.5, "min_x": 1880, "max_x": 2320, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 260, "fase": 2.3, "cd": 95, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(2450, suelo_y - 62, 50, 62), "vel": 4.0, "min_x": 2390, "max_x": 2605, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(2780, suelo_y - 78, 60, 78), "vel": -3.2, "min_x": 2735, "max_x": 2925, "hp": 4, "max_hp": 4, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "espectro", "rect": pygame.Rect(3180, suelo_y - 285, 56, 48), "vel": -3.5, "min_x": 3000, "max_x": 3440, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 285, "fase": 3.7, "cd": 100, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "sombra", "rect": pygame.Rect(3540, suelo_y - 62, 50, 62), "vel": 4.2, "min_x": 3430, "max_x": 3740, "hp": 3, "max_hp": 3, "hit": 0, "base_y": suelo_y - 62, "fase": 0, "cd": 50, "alerta": False, "vy": 0, "pausa": 0},
        {"tipo": "caballero", "rect": pygame.Rect(3820, suelo_y - 78, 60, 78), "vel": -3.2, "min_x": 3690, "max_x": 3995, "hp": 5, "max_hp": 5, "hit": 0, "base_y": suelo_y - 78, "fase": 0, "cd": 55, "alerta": False, "vy": 0, "pausa": 0}
    ]
    items = [
        {"rect": pygame.Rect(382, suelo_y - 175, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(640, suelo_y - 270, 40, 40), "tipo": "dash"},
        {"rect": pygame.Rect(1368, suelo_y - 180, 40, 40), "tipo": "pokebola"},
        {"rect": pygame.Rect(1678, suelo_y - 270, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(2638, suelo_y - 185, 40, 40), "tipo": "dash"},
        {"rect": pygame.Rect(3658, suelo_y - 190, 40, 40), "tipo": "pokebola"}
    ]
    monedas = [
        pygame.Rect(340, suelo_y - 180, 24, 24),
        pygame.Rect(450, suelo_y - 180, 24, 24),
        pygame.Rect(880, suelo_y - 140, 24, 24),
        pygame.Rect(930, suelo_y - 150, 24, 24),
        pygame.Rect(1640, suelo_y - 275, 24, 24),
        pygame.Rect(1745, suelo_y - 275, 24, 24),
        pygame.Rect(2015, suelo_y - 158, 24, 24),
        pygame.Rect(2075, suelo_y - 170, 24, 24),
        pygame.Rect(3165, suelo_y - 255, 24, 24),
        pygame.Rect(3225, suelo_y - 255, 24, 24),
        pygame.Rect(3610, suelo_y - 195, 24, 24),
        pygame.Rect(3730, suelo_y - 195, 24, 24)
    ]
    return enemigos, items, plataformas, monedas

def crear_arena_boss():
    plataformas = [
        nueva_plat(165, suelo_y - 138, 195, 26, "cristal", boss=True),
        nueva_plat(ANCHO_BOSS - 360, suelo_y - 138, 195, 26, "cristal", boss=True),
        nueva_plat(ANCHO_BOSS // 2 - 95, suelo_y - 235, 190, 26, "cristal", boss=True)
    ]
    enemigos = [
        {
            "tipo": "jenz", "rect": pygame.Rect(ANCHO_BOSS - 260, suelo_y - 122, 92, 122),
            "vel": -3.4, "min_x": 70, "max_x": ANCHO_BOSS - 70, "hp": 38, "max_hp": 38,
            "hit": 0, "base_y": suelo_y - 122, "fase": 0, "cd": 60, "alerta": False,
            "estado_ai": "patrulla", "timer_ai": 55, "dir_ai": -1,
            "vy": 0.0, "vx_salto": 0.0, "fase2": False, "turno_atk": 0
        }
    ]
    items = [
        {"rect": pygame.Rect(242, suelo_y - 188, 40, 40), "tipo": "sao"},
        {"rect": pygame.Rect(ANCHO_BOSS - 282, suelo_y - 188, 40, 40), "tipo": "dash"}
    ]
    monedas = []
    return enemigos, items, plataformas, monedas

def crear_chispas(x, y, col, cant=8):
    if len(particulas) > 52:
        return
    for _ in range(min(cant, 55 - len(particulas))):
        particulas.append([x, y, random.uniform(-6, 6), random.uniform(-6, 3), random.randint(11, 19), col, random.randint(4, 6)])

def agregar_texto(x, y, txt, col):
    textos_flotantes.append([x, y, txt, col, 52])

def crear_onda(x, y, col, rad_max=64, vel=5):
    ondas_fx.append([float(x), float(y), 8.0, float(rad_max), col, float(vel)])

def crear_polvo(x, y, col=(215, 205, 190), cant=4):
    if len(particulas) > 48:
        return
    for _ in range(cant):
        particulas.append([x + random.uniform(-12, 12), y, random.uniform(-2.0, 2.0), random.uniform(-2.0, -0.4), random.randint(9, 15), col, random.randint(3, 4)])

def dibujar_pastel(cx, cy):
    pygame.draw.rect(pantalla, (235, 235, 245), (cx - 64, cy + 36, 128, 10), border_radius=5)
    pygame.draw.rect(pantalla, (125, 68, 46), (cx - 52, cy + 6, 104, 32), border_radius=6)
    pygame.draw.rect(pantalla, ROSA, (cx - 52, cy + 6, 104, 11), border_radius=5)
    pygame.draw.rect(pantalla, (250, 235, 210), (cx - 38, cy - 20, 76, 28), border_radius=6)
    pygame.draw.rect(pantalla, TURQUESA, (cx - 38, cy - 20, 76, 9), border_radius=4)
    for bx in (-36, -12, 12, 36):
        pygame.draw.circle(pantalla, ORO, (cx + bx, cy + 24), 4)
    for vx in (-14, 14):
        pygame.draw.rect(pantalla, BLANCO, (cx + vx - 4, cy - 40, 8, 20), border_radius=2)
        pygame.draw.rect(pantalla, CARMESI, (cx + vx - 4, cy - 34, 8, 4))
        parp = int(math.sin(t_global * 0.35 + vx) * 2)
        pygame.draw.circle(pantalla, LAVA, (cx + vx, cy - 45), 6)
        pygame.draw.polygon(pantalla, FUEGO, [(cx + vx - 4, cy - 44), (cx + vx + parp, cy - 58 - abs(parp)), (cx + vx + 4, cy - 44)])
        pygame.draw.circle(pantalla, SOL_INT, (cx + vx, cy - 46), 2)
    t30 = render_txt(fuente_p, "30", ORO)
    pantalla.blit(t30, (cx - t30.get_width() // 2, cy - 11))

def estado_pinchos_cueva():
    c = t_global % 175
    if c < 92:
        return "ocultos"
    if c < 118:
        return "aviso"
    return "activos"

def dibujar_corazon(cx, cy, lleno, col_lleno=ROJO):
    if not lleno:
        sf = SURF_COR_VACIO
    elif col_lleno == TURQUESA:
        sf = SURF_COR_ESC
    elif col_lleno == ROSA:
        sf = SURF_COR_DROP
    else:
        sf = SURF_COR_LLENO
    pantalla.blit(sf, (cx - 17, cy - 14))

def dibujar_estrella(cx, cy, rad_ext, rad_int, col):
    pts = []
    for k in range(10):
        ang = math.radians(-90 + k * 36)
        r = rad_ext if k % 2 == 0 else rad_int
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    pygame.draw.polygon(pantalla, col, pts)

def dibujar_arbol(ax, ay, alto, nocturno=False):
    sf = SURF_ARBOL_N2 if nocturno else SURF_ARBOL_N1
    pantalla.blit(sf, (ax - 52, ay - 152))

def dibujar_arbusto(ax, ay, w):
    pantalla.blit(SURF_ARBUSTO, (ax - 34, ay - 38))

def dibujar_sombra_suelo(cx, bot_y, ancho_s):
    dist = suelo_y - bot_y
    if -8 <= dist <= 185:
        esc = max(0.35, 1.0 - max(0, dist) / 210.0)
        sw = int(ancho_s * esc)
        sh = max(4, int(9 * esc))
        col_s = (22, 18, 36) if mundo != "nivel1" else (34, 96, 42)
        pygame.draw.ellipse(pantalla, col_s, (int(cx - sw // 2), int(suelo_y - sh // 2 + 2 - int(camara_y)), sw, sh))

def dibujar_antorcha(ax, ay, alto=46, col_llama=FUEGO, col_ext=LAVA):
    pygame.draw.rect(pantalla, MADERA_OSC, (ax - 4, ay - alto, 8, alto), border_radius=2)
    pygame.draw.rect(pantalla, ACERO, (ax - 7, ay - alto, 14, 7), border_radius=2)
    parp = int(math.sin(t_global * 0.25 + ax) * 3)
    pygame.draw.circle(pantalla, col_ext, (ax, ay - alto - 6), 11 + parp // 2)
    pygame.draw.polygon(pantalla, col_llama, [(ax - 7, ay - alto - 4), (ax + parp // 2, ay - alto - 22 - parp), (ax + 7, ay - alto - 4)])
    pygame.draw.circle(pantalla, SOL_INT, (ax, ay - alto - 8), 4)
    pygame.draw.circle(pantalla, col_llama, (ax, ay - alto - 8), 20 + parp // 2, 2)

def dibujar_corte(px, py, ang_deg, largo, dir_x, col_hoja, col_estela, sentido=1):
    ext = []
    inn = []
    for k in range(6):
        ak = math.radians(ang_deg - sentido * (70 - k * 14))
        ext.append((px + math.cos(ak) * largo * dir_x, py + math.sin(ak) * largo))
        inn.append((px + math.cos(ak) * (largo * 0.58) * dir_x, py + math.sin(ak) * (largo * 0.58)))
    pygame.draw.polygon(pantalla, col_estela, ext + inn[::-1])
    a = math.radians(ang_deg)
    dx, dy = math.cos(a) * dir_x, math.sin(a)
    nx, ny = -dy, dx
    bx, by = px + dx * 12, py + dy * 12
    mx, my = px + dx * (largo - 16), py + dy * (largo - 16)
    tx, ty = px + dx * largo, py + dy * largo
    hoja = [(bx + nx * 6, by + ny * 6), (mx + nx * 5, my + ny * 5), (tx, ty), (mx - nx * 5, my - ny * 5), (bx - nx * 6, by - ny * 6)]
    pygame.draw.polygon(pantalla, col_hoja, hoja)
    pygame.draw.line(pantalla, BLANCO, (bx, by), (tx, ty), 2)
    pygame.draw.line(pantalla, ORO, (bx + nx * 13, by + ny * 13), (bx - nx * 13, by - ny * 13), 6)
    pygame.draw.line(pantalla, TIERRA, (px - dx * 10, py - dy * 10), (bx, by), 6)

def dibujar_heroe(jx, jy, es_titulo=False):
    aire = (not en_suelo) and (not es_titulo)
    mov = moviendo and (not es_titulo)
    ciclo = math.sin(t_global * 0.36) if (mov and not aire) else 0
    bob = int(math.sin(t_global * 0.12) * 2) if (not aire and not mov) else (-abs(int(ciclo * 3)) if mov else 0)
    sq = (4 if squash_j > 0 else 0) if not es_titulo else 0
    onda_v = int(math.sin(t_global * 0.24) * 6)
    by = jy + bob + sq
    d = 1 if es_titulo else mirando
    if (cargas_sao > 0 and not atk_sao) or es_titulo:
        bx1, bx2 = (jx + 14, jx - 14) if d == 1 else (jx + 52, jx + 80)
        pygame.draw.line(pantalla, TURQUESA, (bx1, by + 62), (bx2, by + 10), 7)
        pygame.draw.line(pantalla, BLANCO, (bx1, by + 62), (bx2, by + 10), 2)
        pygame.draw.line(pantalla, ORO, (bx2 - 4, by + 14), (bx2 + 10, by + 18), 4)
    c_ext = (30 if mov else 22) + (16 if aire else 0) + (20 if (not es_titulo and tiempo_dash > 0) else 0)
    c_sub = -14 if (aire and vel_y > 2) else (-4 if aire else 0)
    if d == 1:
        capa1 = [(jx + 18, by + 35), (jx - c_ext, by + 68 + c_sub + onda_v), (jx - c_ext + 14, by + 80 + c_sub), (jx + 26, by + 74)]
        capa2 = [(jx + 18, by + 38), (jx - c_ext + 8, by + 70 + c_sub - onda_v // 2), (jx + 24, by + 74)]
    else:
        capa1 = [(jx + 48, by + 35), (jx + 66 + c_ext, by + 68 + c_sub + onda_v), (jx + 52 + c_ext, by + 80 + c_sub), (jx + 40, by + 74)]
        capa2 = [(jx + 48, by + 38), (jx + 58 + c_ext, by + 70 + c_sub - onda_v // 2), (jx + 42, by + 74)]
    pygame.draw.polygon(pantalla, MORADO_OSC, capa1)
    pygame.draw.polygon(pantalla, MORADO, capa2)
    pi_x = int(ciclo * 9) if not aire else (-6 if vel_y < 0 else 4)
    pd_x = int(-ciclo * 9) if not aire else (6 if vel_y < 0 else -4)
    pi_y = -6 if (aire and vel_y < 0) else (max(0, int(-ciclo * 5)) if mov else 0)
    pd_y = -3 if (aire and vel_y < 0) else (max(0, int(ciclo * 5)) if mov else 0)
    pygame.draw.rect(pantalla, AZUL_OSC, (jx + 16 + pi_x, jy + 66 - pi_y, 13, 14))
    pygame.draw.rect(pantalla, NEGRO, (jx + 14 + pi_x, jy + 74 - pi_y, 17, 14))
    pygame.draw.rect(pantalla, ORO, (jx + 16 + pi_x, jy + 74 - pi_y, 13, 3))
    pygame.draw.rect(pantalla, AZUL_OSC, (jx + 37 + pd_x, jy + 66 - pd_y, 13, 14))
    pygame.draw.rect(pantalla, NEGRO, (jx + 35 + pd_x, jy + 74 - pd_y, 17, 14))
    pygame.draw.rect(pantalla, ORO, (jx + 37 + pd_x, jy + 74 - pd_y, 13, 3))
    pygame.draw.rect(pantalla, AZUL, (jx + 12, by + 33, 42, 39))
    pygame.draw.polygon(pantalla, AZUL_CLARO, [(jx + 22, by + 35), (jx + 44, by + 35), (jx + 33, by + 54)])
    pygame.draw.rect(pantalla, ORO, (jx + 12, by + 56, 42, 7))
    pygame.draw.rect(pantalla, BLANCO, (jx + 29, by + 55, 8, 9))
    pygame.draw.circle(pantalla, ACERO, (jx + (16 if d == 1 else 50), by + 39), 8)
    pygame.draw.circle(pantalla, BLANCO, (jx + (16 if d == 1 else 50), by + 38), 3)
    if d == 1:
        pygame.draw.polygon(pantalla, MORADO, [(jx + 14, by + 13), (jx - 12, by + 10 + onda_v // 2), (jx - 8, by + 19 + onda_v // 2)])
        pygame.draw.polygon(pantalla, MORADO_OSC, [(jx + 14, by + 16), (jx - 8, by + 22 + onda_v), (jx - 2, by + 27 + onda_v)])
    else:
        pygame.draw.polygon(pantalla, MORADO, [(jx + 52, by + 13), (jx + 78, by + 10 + onda_v // 2), (jx + 74, by + 19 + onda_v // 2)])
        pygame.draw.polygon(pantalla, MORADO_OSC, [(jx + 52, by + 16), (jx + 74, by + 22 + onda_v), (jx + 68, by + 27 + onda_v)])
    pygame.draw.rect(pantalla, PIEL, (jx + 13, by + 4, 40, 31))
    pygame.draw.rect(pantalla, PIEL_SOMBRA, (jx + 15, by + 29, 36, 5))
    pygame.draw.rect(pantalla, NEGRO, (jx + 11, by - 1, 44, 14))
    pygame.draw.polygon(pantalla, NEGRO, [(jx + 14, by + 3), (jx + 22, by - 9), (jx + 29, by + 3)])
    pygame.draw.polygon(pantalla, NEGRO, [(jx + 27, by + 2), (jx + 37, by - 11), (jx + 44, by + 3)])
    pygame.draw.polygon(pantalla, NEGRO, [(jx + 41, by + 3), (jx + 52, by - 6), (jx + 54, by + 7)])
    pygame.draw.rect(pantalla, MORADO, (jx + 12, by + 10, 42, 6))
    pygame.draw.rect(pantalla, ORO, (jx + (42 if d == 1 else 16), by + 11, 8, 4))
    ex = jx + (30 if d == 1 else 16)
    if t_global % 180 > 174:
        pygame.draw.line(pantalla, NEGRO, (ex, by + 22), (ex + 7, by + 22), 2)
        pygame.draw.line(pantalla, NEGRO, (ex + 12, by + 22), (ex + 19, by + 22), 2)
    else:
        for ox in (ex, ex + 12):
            pygame.draw.rect(pantalla, BLANCO, (ox, by + 18, 8, 10))
            pygame.draw.rect(pantalla, NEGRO, (ox + (2 if d == 1 else 1), by + 19, 5, 8))
            pygame.draw.circle(pantalla, BLANCO, (ox + (5 if d == 1 else 3), by + 21), 1)
    if escudo and not es_titulo:
        ang_e = t_global * 0.1
        ox_e = jx + 33 + int(math.cos(ang_e) * 44)
        oy_e = by + 44 + int(math.sin(ang_e) * 18)
        pygame.draw.circle(pantalla, TURQUESA, (jx + 33, by + 44), 50, 2)
        pygame.draw.polygon(pantalla, TURQUESA, [(ox_e, oy_e - 10), (ox_e + 8, oy_e), (ox_e, oy_e + 10), (ox_e - 8, oy_e)])
        pygame.draw.polygon(pantalla, BLANCO, [(ox_e, oy_e - 5), (ox_e + 4, oy_e), (ox_e, oy_e + 5), (ox_e - 4, oy_e)])
    largo = 152 if atk_sao else 102
    if not es_titulo and tiempo_dash > 0:
        cxj, cyj = jx + 33, by + 46
        punta = cxj + dash_dir * 92
        cola = cxj - dash_dir * 96
        pygame.draw.polygon(pantalla, CARMESI, [(punta, cyj), (cxj + dash_dir * 12, cyj - 28), (cola, cyj), (cxj + dash_dir * 12, cyj + 28)])
        pygame.draw.polygon(pantalla, TURQUESA, [(punta - dash_dir * 8, cyj), (cxj + dash_dir * 8, cyj - 16), (cola + dash_dir * 26, cyj), (cxj + dash_dir * 8, cyj + 16)])
        pygame.draw.line(pantalla, BLANCO, (cola + dash_dir * 10, cyj), (punta, cyj), 6)
        pygame.draw.line(pantalla, ORO, (cola, cyj - 14), (cxj + dash_dir * 38, cyj - 14), 3)
        pygame.draw.line(pantalla, ORO, (cola + dash_dir * 16, cyj + 15), (cxj + dash_dir * 42, cyj + 15), 3)
    elif not es_titulo and tiempo_spin > 0:
        ang_sp = (t_global * 42) % 360
        cxj, cyj = jx + 33, by + 48
        pygame.draw.ellipse(pantalla, VERDE_BETIS, (cxj - 102, cyj - 24, 204, 48), 6)
        pygame.draw.ellipse(pantalla, ORO, (cxj - 84, cyj - 16, 168, 32), 4)
        dx_s, dy_s = math.cos(math.radians(ang_sp)) * 96, math.sin(math.radians(ang_sp)) * 22
        pygame.draw.line(pantalla, ESPADA, (cxj + dx_s, cyj + dy_s), (cxj - dx_s, cyj - dy_s), 7)
    elif not es_titulo and (smash or onda_smash > 0):
        cxj = jx + 33
        pygame.draw.ellipse(pantalla, ORO, (cxj - 110, jy + 64, 220, 40), 6)
        pygame.draw.ellipse(pantalla, BRILLO, (cxj - 78, jy + 72, 156, 26), 4)
        pygame.draw.polygon(pantalla, ESPADA, [(cxj - 6, by + 42), (cxj + 6, by + 42), (cxj, jy + 98)])
    elif not es_titulo and tiempo_espada > 0:
        prog = (14 - tiempo_espada) / 13.0
        px, py = jx + (44 if d == 1 else 22), by + 46
        if atk_sao:
            dibujar_corte(px, py, -75 + prog * 130, largo, d, (45, 45, 65), MORADO, 1)
            dibujar_corte(px, py, 60 - prog * 125, largo, d, TURQUESA, BRILLO, -1)
        else:
            dibujar_corte(px, py, -72 + prog * 126, largo, d, ESPADA, (180, 225, 255), 1)
    else:
        hx, hy = (jx + 52, by + 52) if d == 1 else (jx + 14, by + 52)
        dx = 30 if d == 1 else -30
        pygame.draw.circle(pantalla, PIEL, (hx, hy), 6)
        pygame.draw.polygon(pantalla, ESPADA, [(hx, hy - 4), (hx + dx, hy - 42), (hx + dx + (6 if d == 1 else -6), hy - 50), (hx + dx, hy - 32), (hx, hy + 4)])
        pygame.draw.line(pantalla, BLANCO, (hx, hy - 2), (hx + dx, hy - 40), 2)
        pygame.draw.line(pantalla, ORO, (hx - 7, hy - 5), (hx + 7, hy + 5), 6)

def dibujar_botones_top(mostrar_pausa=True):
    pygame.draw.rect(pantalla, BTN_ACTIVO if sonido_activo else GRIS, btn_audio, border_radius=12)
    pygame.draw.rect(pantalla, ORO if sonido_activo else BLANCO, btn_audio, 3, border_radius=12)
    ax, ay = btn_audio.center
    pygame.draw.polygon(pantalla, BLANCO, [(ax - 15, ay - 5), (ax - 7, ay - 5), (ax + 1, ay - 13), (ax + 1, ay + 13), (ax - 7, ay + 5), (ax - 15, ay + 5)])
    if sonido_activo:
        pygame.draw.arc(pantalla, TURQUESA, (ax + 2, ay - 9, 12, 18), -0.9, 0.9, 3)
        pygame.draw.arc(pantalla, ORO, (ax + 6, ay - 14, 16, 28), -0.9, 0.9, 3)
    else:
        pygame.draw.line(pantalla, ROJO, (ax + 5, ay - 8), (ax + 17, ay + 8), 4)
        pygame.draw.line(pantalla, ROJO, (ax + 17, ay - 8), (ax + 5, ay + 8), 4)
    if mostrar_pausa:
        pygame.draw.rect(pantalla, MORADO if estado == "pausa" else BTN_FONDO, btn_pausa, border_radius=12)
        pygame.draw.rect(pantalla, ORO if estado == "pausa" else BLANCO, btn_pausa, 3, border_radius=12)
        px, py = btn_pausa.center
        if estado == "pausa":
            pygame.draw.polygon(pantalla, BLANCO, [(px - 8, py - 12), (px + 12, py), (px - 8, py + 12)])
        else:
            pygame.draw.rect(pantalla, BLANCO, (px - 10, py - 12, 7, 24), border_radius=2)
            pygame.draw.rect(pantalla, BLANCO, (px + 3, py - 12, 7, 24), border_radius=2)

def dibujar_titulo():
    pantalla.fill((18, 16, 46))
    pygame.draw.rect(pantalla, (46, 30, 88), (0, ALTO // 3, ANCHO, ALTO // 3))
    pygame.draw.rect(pantalla, (98, 46, 114), (0, ALTO * 2 // 3 - 40, ANCHO, ALTO // 3 + 40))
    for ex, ey, er, ef in estrellas:
        if math.sin(t_global * 0.08 + ef) > -0.3:
            pygame.draw.circle(pantalla, SOL_INT, (ex, ey), er)
    for fg in fugaces:
        pygame.draw.line(pantalla, SOL_INT, (int(fg[0]), int(fg[1])), (int(fg[0] - fg[2] * 5), int(fg[1] - fg[3] * 5)), 3)
        pygame.draw.circle(pantalla, BLANCO, (int(fg[0]), int(fg[1])), 3)
    pygame.draw.circle(pantalla, (48, 44, 96), (ANCHO - 140, 105), 54)
    pygame.draw.circle(pantalla, (226, 222, 255), (ANCHO - 140, 105), 42)
    pygame.draw.circle(pantalla, (18, 16, 46), (ANCHO - 122, 95), 34)
    sy_t = ALTO - 140
    for i in range(6):
        mx = i * 340 - (t_global // 3) % 340
        pygame.draw.polygon(pantalla, (34, 24, 66), [(mx - 100, sy_t), (mx + 120, sy_t - 185), (mx + 340, sy_t)])
    pygame.draw.rect(pantalla, TIERRA, (0, sy_t, ANCHO, 140))
    pygame.draw.rect(pantalla, PASTO, (0, sy_t, ANCHO, 22))
    pygame.draw.rect(pantalla, PASTO_CLARO, (0, sy_t, ANCHO, 7))
    dibujar_antorcha(ANCHO // 2 - 125, sy_t, 52, FUEGO, LAVA)
    dibujar_antorcha(ANCHO // 2 + 125, sy_t, 52, TURQUESA, MORADO)
    dibujar_heroe(ANCHO // 2 - 33, sy_t - 88, True)
    fl_t = int(math.sin(t_global * 0.06) * 4)
    t1 = render_txt(fuente_g, "LA ESPADA DEL CREPÚSCULO", ORO)
    t1s = render_txt(fuente_g, "LA ESPADA DEL CREPÚSCULO", NEGRO)
    t2 = render_txt(fuente, "Aventura de Acción 2D  |  Edición Definitiva", TURQUESA)
    pantalla.blit(t1s, (ANCHO // 2 - t1.get_width() // 2 + 4, 68 + fl_t))
    pantalla.blit(t1, (ANCHO // 2 - t1.get_width() // 2, 64 + fl_t))
    pantalla.blit(t2, (ANCHO // 2 - t2.get_width() // 2, 144 + fl_t))
    pulso = int(math.sin(t_global * 0.1) * 5)
    btn_j = pygame.Rect(ANCHO // 2 - 185 - pulso // 2, ALTO // 2 - 22 - pulso // 2, 370 + pulso, 72 + pulso)
    pygame.draw.rect(pantalla, MORADO, btn_j, border_radius=20)
    pygame.draw.rect(pantalla, ORO, btn_j, 4, border_radius=20)
    tj = render_txt(fuente_m, "TOCA PARA JUGAR", BLANCO)
    pantalla.blit(tj, (ANCHO // 2 - tj.get_width() // 2, btn_j.centery - tj.get_height() // 2))
    tip_t = render_txt(fuente_p, "2 Mundos  |  Secretos  |  Jefe Final  |  Música 8-bit", BLANCO)
    pantalla.blit(tip_t, (ANCHO // 2 - tip_t.get_width() // 2, ALTO - 56))
    dibujar_botones_top(False)
    pygame.display.flip()

def dibujar_portal_animado(prx, pry, w, h, col1, col2):
    pulso = int(math.sin(t_global * 0.12) * 8)
    pygame.draw.ellipse(pantalla, col1, (prx - 8 - pulso // 2, pry - 8 - pulso // 2, w + 16 + pulso, h + 16 + pulso), 2)
    pygame.draw.ellipse(pantalla, col1, (prx - pulso // 2, pry - pulso // 2, w + pulso, h + pulso))
    pygame.draw.ellipse(pantalla, col2, (prx + 12, pry + 14, w - 24, h - 28))
    pygame.draw.ellipse(pantalla, BLANCO, (prx + 24, pry + 32, max(10, w - 48), max(14, h - 64)))

def calcular_rango():
    secs = int(moneda_grande_tomada) + int(cofre_abierto) + int(gema_lunar_tomada)
    if secs >= 2 or (puntos >= 2400 and danos_recibidos <= 4):
        return "S", ORO
    if secs >= 1 or puntos >= 1400:
        return "A", TURQUESA
    return "B", AZUL_CLARO

def dibujar_final_cumple():
    pantalla.fill((14, 12, 34))
    pygame.draw.rect(pantalla, (30, 18, 64), (0, ALTO // 3, ANCHO, ALTO // 3))
    pygame.draw.rect(pantalla, (56, 22, 82), (0, ALTO * 2 // 3, ANCHO, ALTO // 3 + 20))
    for ex, ey, er, ef in estrellas:
        if math.sin(t_global * 0.1 + ef) > -0.4:
            pygame.draw.circle(pantalla, SOL_INT, (ex, ey), er)
    for pt in particulas:
        pygame.draw.circle(pantalla, pt[5], (int(pt[0]), int(pt[1])), pt[6])
    for cf in confeti:
        pygame.draw.rect(pantalla, cf[4], (int(cf[0]), int(cf[1]), 11, 7))
    w_c = min(ANCHO - 50, 960)
    h_c = min(ALTO - 44, 540)
    caja = pygame.Rect(ANCHO // 2 - w_c // 2, ALTO // 2 - h_c // 2, w_c, h_c)
    pygame.draw.rect(pantalla, (18, 16, 40), caja, border_radius=24)
    pygame.draw.rect(pantalla, ORO, caja, 4, border_radius=24)
    dibujar_estrella(caja.left + 54, caja.y + 54, 22, 10, ORO)
    dibujar_estrella(caja.right - 54, caja.y + 54, 22, 10, ORO)
    secs_f = int(moneda_grande_tomada) + int(cofre_abierto) + int(gema_lunar_tomada)
    t_top = render_txt(fuente, "¡3/3 SECRETOS — LEYENDA DEL CREPÚSCULO!" if secs_f == 3 else "¡JENZ DERROTADO — SORPRESA DESBLOQUEADA!", ORO if secs_f == 3 else TURQUESA)
    pantalla.blit(t_top, (ANCHO // 2 - t_top.get_width() // 2, caja.y + 18))
    t_fel = render_txt(fuente_g, "¡FELICES 30 AÑOS, LORENZ!", ORO)
    t_fel_s = render_txt(fuente_g, "¡FELICES 30 AÑOS, LORENZ!", MORADO)
    pantalla.blit(t_fel_s, (ANCHO // 2 - t_fel.get_width() // 2 + 3, caja.y + 60))
    pantalla.blit(t_fel, (ANCHO // 2 - t_fel.get_width() // 2, caja.y + 56))
    lineas = [
        "Hermano, este juego lo programé desde cero pensando en ti.",
        "Gracias por siempre apoyarme, por tus consejos y por enseñarme",
        "el camino de la programación. Tú fuiste mi inspiración para",
        "crear mi propio videojuego y llegar hasta aquí.",
        "Que estos 30 años te traigan pura felicidad y muchos éxitos.",
        "¡Te quiero mucho, bro!  — Con cariño, Jhoan"
    ]
    y_l = caja.y + 134
    for idx_l, lin in enumerate(lineas):
        col_l = SOL_EXT if idx_l == len(lineas) - 1 else BLANCO
        tl = render_txt(fuente, lin, col_l)
        pantalla.blit(tl, (ANCHO // 2 - tl.get_width() // 2, y_l))
        y_l += 38
    if caja.height >= 490:
        dibujar_pastel(caja.left + 96, caja.bottom - 94)
        dibujar_pastel(caja.right - 96, caja.bottom - 94)
    rango, col_r = calcular_rango()
    secs = int(moneda_grande_tomada) + int(cofre_abierto) + int(gema_lunar_tomada)
    t_st = render_txt(fuente_p, "Puntos: " + str(puntos) + "  |  Monedas: " + str(monedas_rec) + "  |  Secretos: " + str(secs) + "/3  |  Rango: " + rango, col_r)
    pantalla.blit(t_st, (ANCHO // 2 - t_st.get_width() // 2, caja.bottom - 86))
    if pausa_victoria > 0:
        segs = (pausa_victoria + 59) // 60
        t_esp = render_txt(fuente_p, "Disfruta tu sorpresa... (" + str(segs) + "s)", TURQUESA)
        pantalla.blit(t_esp, (ANCHO // 2 - t_esp.get_width() // 2, caja.bottom - 44))
    else:
        t_fin = render_txt(fuente, "Toca la pantalla para volver al inicio", ORO)
        pantalla.blit(t_fin, (ANCHO // 2 - t_fin.get_width() // 2, caja.bottom - 48))
    dibujar_botones_top(False)
    pygame.display.flip()

def dibujar_todo():
    if estado == "titulo":
        dibujar_titulo()
        return
    if estado == "final_cumple":
        dibujar_final_cumple()
        return
    sx_sh = random.randint(-shake, shake) if shake > 0 else 0
    sy_sh = random.randint(-shake, shake) if shake > 0 else 0
    cx_off = int(camara_x) + sx_sh
    cy_off = int(camara_y) + sy_sh
    sy_vis = suelo_y - cy_off

    if mundo == "nivel1":
        prog_tar = max(0.0, min(1.0, (jugador.centerx - 1000) / (ANCHO_N1 - 1400)))
        c1 = mezclar_color(CIELO_DIA1, CIELO_TAR1, prog_tar)
        c2 = mezclar_color(CIELO_DIA2, CIELO_TAR2, prog_tar)
        c3 = mezclar_color(CIELO_DIA3, CIELO_TAR3, prog_tar)
        y_b1 = max(0, sy_vis - 360)
        y_b2 = max(0, sy_vis - 170)
        if y_b1 > 0:
            pygame.draw.rect(pantalla, c1, (0, 0, ANCHO, y_b1))
        if y_b2 > y_b1:
            pygame.draw.rect(pantalla, c2, (0, y_b1, ANCHO, y_b2 - y_b1))
        if sy_vis > y_b2:
            pygame.draw.rect(pantalla, c3, (0, y_b2, ANCHO, sy_vis - y_b2))
        if prog_tar > 0.35:
            for ex, ey, er, ef in estrellas:
                if ey < sy_vis - 60:
                    pygame.draw.rect(pantalla, SOL_INT, (ex, ey, er, er))
        sol_x = ANCHO - 160 - int(cx_off * 0.03)
        sol_y = 85 + int(prog_tar * 120) - int(cy_off * 0.15)
        col_sol = mezclar_color(SOL_EXT, (255, 130, 85), prog_tar)
        pygame.draw.circle(pantalla, col_sol, (sol_x, sol_y), 52)
        pygame.draw.circle(pantalla, SOL_INT, (sol_x, sol_y), 34)
        sf_mont = SURF_MONT_TAR if prog_tar > 0.55 else SURF_MONT_DIA
        sf_nube = SURF_NUBE_TAR if prog_tar > 0.55 else SURF_NUBE_DIA
        off_m = -(int(cx_off * 0.25) % 440)
        for mx in range(off_m, ANCHO + 440, 440):
            pantalla.blit(sf_mont, (mx, sy_vis - 260))
        for i in range(16):
            nx = i * 380 + 80 - int(cx_off * 0.4)
            if -170 < nx < ANCHO + 10:
                ny = 55 + (i % 3) * 42 - int(cy_off * 0.35)
                pantalla.blit(sf_nube, (nx, ny))
        for m in motas:
            mx_p = int(m[0] - cx_off * 0.85)
            if 0 <= mx_p <= ANCHO:
                my_p = int(m[1] + math.sin(t_global * 0.04 + m[3]) * 18 - cy_off)
                if 0 <= my_p <= sy_vis:
                    pygame.draw.rect(pantalla, SOL_INT, (mx_p, my_p, 4, 4))
        for av in aves_n1:
            ax_v = int(((av[0] + t_global * av[2]) % ANCHO_N1) - cx_off * 0.7)
            ay_v = int(av[1] + math.sin(t_global * 0.12 + av[3]) * 8 - cy_off * 0.4)
            if -30 < ax_v < ANCHO + 30 and 10 < ay_v < sy_vis - 40:
                ala_a = int(math.sin(t_global * 0.28 + av[3]) * 6)
                pygame.draw.line(pantalla, (45, 55, 85), (ax_v - 10, ay_v + ala_a), (ax_v, ay_v), 2)
                pygame.draw.line(pantalla, (45, 55, 85), (ax_v, ay_v), (ax_v + 10, ay_v + ala_a), 2)
        if sy_vis < ALTO + 40:
            pygame.draw.rect(pantalla, ABISMO1, (0, sy_vis, ANCHO, 85))
            pygame.draw.rect(pantalla, ABISMO2, (0, sy_vis + 80, ANCHO, 75))
            pygame.draw.rect(pantalla, ABISMO3, (0, sy_vis + 145, ANCHO, max(200, ALTO - sy_vis + 80)))
            for i in range(16):
                rx = i * 310 - int(cx_off * 0.5)
                if -200 < rx < ANCHO + 20:
                    pygame.draw.polygon(pantalla, ROCA_FONDO, [(rx, sy_vis + 280), (rx + 55, sy_vis + 45), (rx + 125, sy_vis + 75), (rx + 180, sy_vis + 280)])
            lava_y = suelo_y + 218 - cy_off
            if lava_y < ALTO + 40:
                pantalla.blit(SURF_LAVA_N1, (-(t_global % 56), lava_y - 12))
                if lava_y + 24 < ALTO:
                    pygame.draw.rect(pantalla, LAVA, (0, lava_y + 24, ANCHO, ALTO - lava_y))
        for s in suelos_n1:
            sx, sy = s.x - cx_off, s.y - cy_off
            if sx + s.width > -40 and sx < ANCHO + 40 and sy < ALTO + 40:
                pygame.draw.rect(pantalla, TIERRA, (sx, sy, s.width, s.height))
                pygame.draw.rect(pantalla, PASTO, (sx, sy, s.width, 24))
                pygame.draw.rect(pantalla, PASTO_CLARO, (sx, sy, s.width, 8))
                pygame.draw.rect(pantalla, MADERA_OSC, (sx, sy + 24, s.width, 6))
                pygame.draw.rect(pantalla, TIERRA_OSC, (sx, sy + 24, 12, s.height - 24))
                pygame.draw.rect(pantalla, TIERRA_OSC, (sx + s.width - 12, sy + 24, 12, s.height - 24))
        for ax_ar, ah_ar in arboles_n1:
            arx = ax_ar - cx_off
            if -80 < arx < ANCHO + 80:
                dibujar_arbol(arx, sy_vis, ah_ar, False)
        for bx_ab, bw_ab in arbustos_n1:
            abx = bx_ab - cx_off
            if -60 < abx < ANCHO + 60:
                dibujar_arbusto(abx, sy_vis, bw_ab)
        for fx_fl, fcol in flores:
            flx = fx_fl - cx_off
            if -20 < flx < ANCHO + 20:
                pygame.draw.line(pantalla, PASTO, (flx, sy_vis), (flx, sy_vis - 8), 2)
                pygame.draw.circle(pantalla, fcol, (flx, sy_vis - 10), 4)
                pygame.draw.circle(pantalla, ORO, (flx, sy_vis - 10), 2)
        for tx_a, ty_a in antorchas_n1:
            tax = tx_a - cx_off
            if -60 < tax < ANCHO + 60:
                dibujar_antorcha(tax, ty_a - cy_off, 50)
        cvx, cvy = cueva_rect.x - cx_off, cueva_rect.y - cy_off
        if -420 < cvx < ANCHO + 100:
            if en_cueva or cueva_descubierta:
                pygame.draw.rect(pantalla, CUEVA_FONDO, (cvx, cvy, cueva_rect.width, cueva_rect.height))
                pygame.draw.rect(pantalla, (52, 34, 28), (cvx + 14, cvy + 12, cueva_rect.width - 28, cueva_rect.height - 16), 2)
                dibujar_antorcha(cvx + 56, cueva_piso.y - cy_off, 42)
                dibujar_antorcha(cvx + 258, cueva_piso.y - cy_off, 42)
                pygame.draw.rect(pantalla, PIEDRA_OSC, (cvx, cueva_piso.y - cy_off, cueva_rect.width, 18))
                pygame.draw.rect(pantalla, PIEDRA, (cvx, cueva_piso.y - cy_off, cueva_rect.width, 5))
                pygame.draw.rect(pantalla, (52, 34, 24), (cvx + cueva_rect.width - 10, cvy, 10, cueva_rect.height))
                pygame.draw.rect(pantalla, (46, 30, 32), (cueva_resorte["rect"].x - cx_off - 4, sy_vis + 22, 78, 10))
                st_p = estado_pinchos_cueva()
                px_p = cueva_pinchos.x - cx_off
                py_p = cueva_pinchos.bottom - cy_off
                pygame.draw.rect(pantalla, ACERO, (px_p - 4, py_p - 4, cueva_pinchos.width + 8, 6), border_radius=2)
                if st_p == "aviso":
                    sh_p = random.randint(-1, 1)
                    for k in range(cueva_pinchos.x, cueva_pinchos.right, 18):
                        kx = k - cx_off + sh_p
                        pygame.draw.polygon(pantalla, FUEGO, [(kx, py_p - 2), (kx + 9, py_p - 10), (kx + 18, py_p - 2)])
                elif st_p == "activos":
                    for k in range(cueva_pinchos.x, cueva_pinchos.right, 18):
                        kx = k - cx_off
                        pygame.draw.polygon(pantalla, ACERO, [(kx, py_p), (kx + 9, py_p - 24), (kx + 18, py_p)])
                        pygame.draw.polygon(pantalla, BLANCO, [(kx + 5, py_p), (kx + 9, py_p - 21), (kx + 11, py_p)])
                rs = cueva_resorte["rect"]
                rsx, rsy = rs.x - cx_off, rs.y - cy_off
                ext_y = 14 if cueva_resorte["timer"] > 0 else 0
                pygame.draw.rect(pantalla, ACERO, (rsx + 6, rsy + 14, rs.width - 12, 10), border_radius=3)
                pygame.draw.line(pantalla, ORO, (rsx + 14, rsy + 14), (rsx + rs.width - 14, rsy + 5 - ext_y), 4)
                pygame.draw.line(pantalla, ORO, (rsx + rs.width - 14, rsy + 14), (rsx + 14, rsy + 5 - ext_y), 4)
                pygame.draw.rect(pantalla, TURQUESA, (rsx, rsy - ext_y, rs.width, 10), border_radius=5)
                if not moneda_grande_tomada:
                    mgx = moneda_grande_rect.centerx - cx_off
                    mgy = moneda_grande_rect.centery + int(math.sin(t_global * 0.1) * 5) - cy_off
                    pul_m = int(abs(math.sin(t_global * 0.08)) * 7)
                    pygame.draw.circle(pantalla, SOL_EXT, (mgx, mgy), 30 + pul_m, 2)
                    ancho_mg = max(10, int(abs(math.cos(t_global * 0.07)) * 25))
                    pygame.draw.ellipse(pantalla, ORO_OSC, (mgx - ancho_mg - 3, mgy - 28, (ancho_mg + 3) * 2, 56))
                    pygame.draw.ellipse(pantalla, ORO, (mgx - ancho_mg, mgy - 25, ancho_mg * 2, 50))
                    if ancho_mg > 14:
                        dibujar_estrella(mgx, mgy, 14, 6, SOL_INT)
            else:
                pygame.draw.line(pantalla, (58, 36, 20), (cvx + 2, cvy + 24), (cvx + 8, cvy + 62), 2)
                pygame.draw.line(pantalla, (58, 36, 20), (cvx + 8, cvy + 62), (cvx + 3, cvy + 106), 2)
        rx_c = muro_secreto.x - cx_off
        ry_c = muro_secreto.y - cy_off
        if -240 < rx_c < ANCHO + 120:
            pygame.draw.rect(pantalla, (22, 18, 34), (rx_c + 10, ry_c, 178, 108))
            pygame.draw.rect(pantalla, PIEDRA_OSC, (pared_fondo_ruina.x - cx_off, ry_c, pared_fondo_ruina.width, pared_fondo_ruina.height))
            pygame.draw.rect(pantalla, PIEDRA, (pared_fondo_ruina.x - cx_off, ry_c, pared_fondo_ruina.width, pared_fondo_ruina.height), 2)
            if muro_hp <= 0:
                dibujar_portal_animado(entrada_sub.x - cx_off, entrada_sub.y - cy_off, entrada_sub.width, entrada_sub.height, MORADO, TURQUESA)
            else:
                sh_m = random.randint(-3, 3) if muro_hit > 8 else 0
                col_m = BLANCO if muro_hit > 10 else PIEDRA
                pygame.draw.rect(pantalla, col_m, (rx_c + sh_m, ry_c, muro_secreto.width, muro_secreto.height), border_radius=2)
                pygame.draw.rect(pantalla, PIEDRA_OSC, (rx_c + sh_m, ry_c, muro_secreto.width, muro_secreto.height), 3, border_radius=2)
                for by_m in range(26, 104, 26):
                    pygame.draw.line(pantalla, PIEDRA_OSC, (rx_c + sh_m, ry_c + by_m), (rx_c + sh_m + muro_secreto.width, ry_c + by_m), 2)
                pygame.draw.line(pantalla, PIEDRA_OSC, (rx_c + sh_m + 14, ry_c + 30), (rx_c + sh_m + 21, ry_c + 52), 2)
                pygame.draw.line(pantalla, PIEDRA_OSC, (rx_c + sh_m + 21, ry_c + 52), (rx_c + sh_m + 15, ry_c + 72), 2)
                if muro_hp <= 2:
                    pygame.draw.line(pantalla, NEGRO, (rx_c + sh_m + 24, ry_c + 24), (rx_c + sh_m + 8, ry_c + 86), 3)
                if muro_hp == 1:
                    pygame.draw.line(pantalla, TURQUESA, (rx_c + sh_m + 8, ry_c + 18), (rx_c + sh_m + 26, ry_c + 92), 2)
        ctx, cty = cartel.x - cx_off, cartel.y - cy_off
        if -120 < ctx < ANCHO + 120:
            pygame.draw.rect(pantalla, MADERA_OSC, (ctx + 20, cty + 26, 12, 38))
            pygame.draw.rect(pantalla, MADERA, (ctx, cty, 52, 32), border_radius=4)
            pygame.draw.rect(pantalla, MADERA_OSC, (ctx, cty, 52, 32), 3, border_radius=4)
            pygame.draw.line(pantalla, ORO, (ctx + 8, cty + 11), (ctx + 44, cty + 11), 3)
            pygame.draw.line(pantalla, BLANCO, (ctx + 8, cty + 21), (ctx + 36, cty + 21), 2)
        for sp in pinchos_n1:
            if -140 < sp.x - cx_off < ANCHO + 140:
                for k in range(sp.x, sp.right, 20):
                    kx = k - cx_off
                    pygame.draw.polygon(pantalla, ACERO, [(kx, sp.bottom - cy_off), (kx + 10, sp.top - cy_off), (kx + 20, sp.bottom - cy_off)])
                    pygame.draw.polygon(pantalla, BLANCO, [(kx + 6, sp.bottom - cy_off), (kx + 10, sp.top + 3 - cy_off), (kx + 12, sp.bottom - cy_off)])
        for f in fuegos_n1:
            fx = f["x"] - cx_off
            if -60 < fx < ANCHO + 60:
                fy = f["base_y"] - max(0.0, math.sin(t_global * f["vel"] + f["fase"])) * f["altura"] - cy_off
                if -40 < fy < ALTO + 25:
                    pygame.draw.circle(pantalla, LAVA, (int(fx), int(fy)), 20)
                    pygame.draw.circle(pantalla, FUEGO, (int(fx), int(fy) - 3), 13)
                    pygame.draw.circle(pantalla, BLANCO, (int(fx), int(fy) - 6), 5)
        cpx, cpy = checkpoint_n1.x - cx_off, checkpoint_n1.y - cy_off
        if -80 < cpx < ANCHO + 80:
            pygame.draw.rect(pantalla, BLANCO, (cpx, cpy, 8, checkpoint_n1.height))
            pygame.draw.circle(pantalla, ORO, (cpx + 4, cpy), 9)
            ond_b = int(math.sin(t_global * 0.18) * 6)
            pygame.draw.polygon(pantalla, ORO if cp_n1_activo else ROJO, [(cpx + 8, cpy + 8), (cpx + 58, cpy + 24 + ond_b), (cpx + 8, cpy + 46)])
        prx, pry = portal_n1.x - cx_off, portal_n1.y - cy_off
        if -180 < prx < ANCHO + 180:
            pygame.draw.rect(pantalla, PIEDRA_OSC, (prx - 20, pry - 18, 18, portal_n1.height + 18), border_radius=4)
            pygame.draw.rect(pantalla, PIEDRA_OSC, (prx + portal_n1.width + 2, pry - 18, 18, portal_n1.height + 18), border_radius=4)
            pygame.draw.rect(pantalla, PIEDRA, (prx - 26, pry - 24, portal_n1.width + 52, 20), border_radius=6)
            pygame.draw.rect(pantalla, TURQUESA if derrotados_n1 >= META_KILLS_N1 else ROJO, (prx - 14, pry - 18, portal_n1.width + 28, 6), border_radius=3)
            if derrotados_n1 >= META_KILLS_N1:
                dibujar_portal_animado(prx, pry, portal_n1.width, portal_n1.height, MORADO, TURQUESA)
            else:
                pygame.draw.ellipse(pantalla, GRIS, (prx, pry, portal_n1.width, portal_n1.height))
                pygame.draw.ellipse(pantalla, ROJO_OSC, (prx + 10, pry + 12, portal_n1.width - 20, portal_n1.height - 24))
                pygame.draw.line(pantalla, ROJO, (prx + 8, pry + 35), (prx + portal_n1.width - 8, pry + 125), 6)
                pygame.draw.line(pantalla, ROJO, (prx + portal_n1.width - 8, pry + 35), (prx + 8, pry + 125), 6)
                pygame.draw.rect(pantalla, ORO, (prx + 27, pry + 74, 32, 26), border_radius=5)
                pygame.draw.circle(pantalla, ORO, (prx + 43, pry + 74), 11, 4)
                falta = render_txt(fuente_p, str(derrotados_n1) + "/" + str(META_KILLS_N1), BLANCO)
                pantalla.blit(falta, (prx + portal_n1.width // 2 - falta.get_width() // 2, pry - 48))

    elif mundo == "submundo":
        y_s1 = ALTO // 4
        y_s2 = max(y_s1, sy_vis - 40)
        pygame.draw.rect(pantalla, SUB_FONDO1, (0, 0, ANCHO, y_s1))
        pygame.draw.rect(pantalla, SUB_FONDO2, (0, y_s1, ANCHO, y_s2 - y_s1))
        pygame.draw.rect(pantalla, SUB_FONDO3, (0, y_s2, ANCHO, ALTO - y_s2 + 20))
        for i in range(10):
            px_p = i * 280 - int(cx_off * 0.35)
            if -70 < px_p < ANCHO + 20:
                pygame.draw.rect(pantalla, (18, 14, 36), (px_p, 0, 62, sy_vis + 240))
                pygame.draw.polygon(pantalla, TURQUESA_OSC if i % 2 == 0 else MORADO_OSC, [(px_p + 12, sy_vis - 80), (px_p + 31, sy_vis - 145), (px_p + 50, sy_vis - 80)])
        pygame.draw.rect(pantalla, SUB_ROCA_OSC, (0, 0, ANCHO, 26))
        for sx_e, sh_e, sw_e in estalactitas:
            ex_st = sx_e - int(cx_off * 0.65)
            if -80 < ex_st < ANCHO + 80:
                pygame.draw.polygon(pantalla, SUB_ROCA_OSC, [(ex_st, 20), (ex_st + sw_e // 2, 20 + sh_e), (ex_st + sw_e, 20)])
        for esp in esporas_sub:
            epx = int(esp[0] - cx_off * 0.85)
            if 0 <= epx <= ANCHO:
                epy = int(esp[1] + math.sin(t_global * 0.05 + esp[2]) * 16 - cy_off * 0.4)
                if 20 <= epy <= ALTO - 20:
                    pygame.draw.rect(pantalla, esp[3], (epx, epy, 5, 5))
        niebla_y = suelo_y + 175 - cy_off
        if niebla_y < ALTO + 40:
            pantalla.blit(SURF_LAVA_N2, (-(t_global % 56), niebla_y - 10))
            if niebla_y + 24 < ALTO:
                pygame.draw.rect(pantalla, (95, 28, 145), (0, niebla_y + 24, ANCHO, ALTO - niebla_y))
        for s in suelos_sub:
            sx, sy = s.x - cx_off, s.y - cy_off
            if sx + s.width > -40 and sx < ANCHO + 40 and sy < ALTO + 40:
                pygame.draw.rect(pantalla, SUB_ROCA, (sx, sy, s.width, s.height))
                pygame.draw.rect(pantalla, SUB_BORDE, (sx, sy, s.width, 20))
                pygame.draw.rect(pantalla, TURQUESA_OSC, (sx, sy, s.width, 6))
                pygame.draw.rect(pantalla, SUB_ROCA_OSC, (sx, sy + 20, 12, s.height - 20))
                pygame.draw.rect(pantalla, SUB_ROCA_OSC, (sx + s.width - 12, sy + 20, 12, s.height - 20))
        psx, psy = portal_sub_inicio.x - cx_off, portal_sub_inicio.y - cy_off
        if -120 < psx < ANCHO + 120:
            dibujar_portal_animado(psx, psy, portal_sub_inicio.width, portal_sub_inicio.height, AZUL, TURQUESA)
            t_ret = render_txt(fuente_p, "SALIR", TURQUESA)
            pantalla.blit(t_ret, (psx + portal_sub_inicio.width // 2 - t_ret.get_width() // 2, psy - 26))
        guardian_vivo = any(e["tipo"] == "guardian" for e in enemigos_sub)
        cfx, cfy = cofre_sub.x - cx_off, cofre_sub.y - cy_off
        if -100 < cfx < ANCHO + 100:
            if not cofre_abierto:
                if guardian_vivo:
                    pygame.draw.circle(pantalla, ROJO, (cfx + 29, cfy + 22), 38, 3)
                else:
                    brillo_c = int(abs(math.sin(t_global * 0.08)) * 8)
                    pygame.draw.circle(pantalla, ORO, (cfx + 29, cfy + 20), 36 + brillo_c, 2)
                pygame.draw.rect(pantalla, MORADO, (cfx, cfy + 12, 58, 32), border_radius=5)
                pygame.draw.rect(pantalla, ORO, (cfx, cfy, 58, 18), border_radius=6)
                pygame.draw.rect(pantalla, NEGRO, (cfx, cfy, 58, 44), 3, border_radius=5)
                pygame.draw.rect(pantalla, ROJO if guardian_vivo else TURQUESA, (cfx + 23, cfy + 14, 12, 14), border_radius=2)
                t_c = render_txt(fuente_p, "SELLADO" if guardian_vivo else "TESORO DEL GOAT", ROJO if guardian_vivo else ORO)
                pantalla.blit(t_c, (cfx + 29 - t_c.get_width() // 2, cfy - 32))
            else:
                pygame.draw.rect(pantalla, MORADO_OSC, (cfx, cfy - 8, 58, 20), border_radius=5)
                pygame.draw.rect(pantalla, MORADO, (cfx, cfy + 14, 58, 30), border_radius=5)
                pygame.draw.rect(pantalla, ORO, (cfx, cfy + 14, 58, 30), 3, border_radius=5)
        pfx, pfy = portal_sub_fin.x - cx_off, portal_sub_fin.y - cy_off
        if -140 < pfx < ANCHO + 140:
            if not guardian_vivo:
                dibujar_portal_animado(pfx, pfy, portal_sub_fin.width, portal_sub_fin.height, ORO, TURQUESA)
                t_vol = render_txt(fuente_p, "VOLVER AL NIVEL", ORO)
                pantalla.blit(t_vol, (pfx + portal_sub_fin.width // 2 - t_vol.get_width() // 2, pfy - 28))
            else:
                pygame.draw.ellipse(pantalla, SUB_ROCA_OSC, (pfx, pfy, portal_sub_fin.width, portal_sub_fin.height))
                pygame.draw.ellipse(pantalla, SUB_BORDE, (pfx, pfy, portal_sub_fin.width, portal_sub_fin.height), 4)

    elif mundo == "nivel2":
        y_b1 = max(0, sy_vis - 360)
        y_b2 = max(0, sy_vis - 170)
        if y_b1 > 0:
            pygame.draw.rect(pantalla, NOCHE1, (0, 0, ANCHO, y_b1))
        if y_b2 > y_b1:
            pygame.draw.rect(pantalla, NOCHE2, (0, y_b1, ANCHO, y_b2 - y_b1))
        if sy_vis > y_b2:
            pygame.draw.rect(pantalla, NOCHE3, (0, y_b2, ANCHO, sy_vis - y_b2))
        for ex, ey, er, ef in estrellas:
            if ey < sy_vis - 40:
                pygame.draw.rect(pantalla, SOL_INT, (ex, ey, er, er))
        luna_x = ANCHO - 165 - int(cx_off * 0.03)
        luna_y = 92 - int(cy_off * 0.12)
        pygame.draw.circle(pantalla, (56, 48, 108), (luna_x, luna_y), 74)
        pygame.draw.circle(pantalla, (125, 110, 195), (luna_x, luna_y), 58)
        pygame.draw.circle(pantalla, (235, 235, 255), (luna_x, luna_y), 46)
        pygame.draw.circle(pantalla, (205, 205, 230), (luna_x - 12, luna_y - 10), 10)
        off_m2 = -(int(cx_off * 0.25) % 440)
        for mx in range(off_m2, ANCHO + 440, 440):
            pantalla.blit(SURF_MONT_N2, (mx, sy_vis - 260))
        if sy_vis < ALTO + 40:
            pygame.draw.rect(pantalla, (18, 12, 34), (0, sy_vis, ANCHO, 110))
            pygame.draw.rect(pantalla, (46, 18, 72), (0, sy_vis + 100, ANCHO, max(180, ALTO - sy_vis + 60)))
            lava_y = suelo_y + 210 - cy_off
            if lava_y < ALTO + 40:
                pantalla.blit(SURF_LAVA_N2, (-(t_global % 56), lava_y - 12))
                if lava_y + 24 < ALTO:
                    pygame.draw.rect(pantalla, MORADO, (0, lava_y + 24, ANCHO, ALTO - lava_y))
        for s in suelos_n2:
            sx, sy = s.x - cx_off, s.y - cy_off
            if sx + s.width > -40 and sx < ANCHO + 40 and sy < ALTO + 40:
                pygame.draw.rect(pantalla, TIERRA_N2, (sx, sy, s.width, s.height))
                pygame.draw.rect(pantalla, PASTO_N2, (sx, sy, s.width, 22))
                pygame.draw.rect(pantalla, PASTO_N2_CL, (sx, sy, s.width, 7))
                pygame.draw.rect(pantalla, TIERRA_N2_OSC, (sx, sy + 22, 12, s.height - 22))
                pygame.draw.rect(pantalla, TIERRA_N2_OSC, (sx + s.width - 12, sy + 22, 12, s.height - 22))
        for ax_ar, ah_ar in arboles_n2:
            arx = ax_ar - cx_off
            if -80 < arx < ANCHO + 80:
                dibujar_arbol(arx, sy_vis, ah_ar, True)
        for mc in murcielagos_n2:
            mx_b = int(((mc[0] - t_global * mc[2]) % ANCHO_N2) - cx_off * 0.75)
            my_b = int(mc[1] + math.sin(t_global * 0.16 + mc[3]) * 10 - cy_off * 0.4)
            if -30 < mx_b < ANCHO + 30 and 15 < my_b < sy_vis - 40:
                ala_m = int(math.sin(t_global * 0.4 + mc[3]) * 7)
                pygame.draw.polygon(pantalla, (30, 18, 52), [(mx_b, my_b), (mx_b - 12, my_b - 4 + ala_m), (mx_b - 5, my_b + 5)])
                pygame.draw.polygon(pantalla, (30, 18, 52), [(mx_b, my_b), (mx_b + 12, my_b - 4 + ala_m), (mx_b + 5, my_b + 5)])
                pygame.draw.circle(pantalla, CARMESI, (mx_b, my_b), 2)
        for tx_a, ty_a in antorchas_n2:
            tax = tx_a - cx_off
            if -60 < tax < ANCHO + 60:
                dibujar_antorcha(tax, ty_a - cy_off, 52, TURQUESA, MORADO)
        mx_n2 = monolito_n2.x - cx_off
        my_n2 = monolito_n2.y - cy_off
        if -80 < mx_n2 < ANCHO + 80:
            if monolito_hp > 0:
                sh_mn = random.randint(-3, 3) if monolito_hit > 8 else 0
                c_mn = BLANCO if monolito_hit > 10 else (38, 30, 62)
                pygame.draw.rect(pantalla, c_mn, (mx_n2 + sh_mn, my_n2, monolito_n2.width, monolito_n2.height))
                pygame.draw.rect(pantalla, SUB_ROCA_OSC, (mx_n2 + sh_mn, my_n2, monolito_n2.width, monolito_n2.height), 3)
                pygame.draw.polygon(pantalla, (50, 38, 80), [(mx_n2 + sh_mn, my_n2), (mx_n2 + sh_mn + 21, my_n2 - 14), (mx_n2 + sh_mn + 42, my_n2)])
                pygame.draw.line(pantalla, SUB_ROCA_OSC, (mx_n2 + sh_mn + 12, my_n2 + 24), (mx_n2 + sh_mn + 26, my_n2 + 52), 2)
                if monolito_hp <= 2:
                    pygame.draw.line(pantalla, MORADO, (mx_n2 + sh_mn + 28, my_n2 + 18), (mx_n2 + sh_mn + 10, my_n2 + 78), 3)
                if monolito_hp == 1:
                    pygame.draw.line(pantalla, TURQUESA, (mx_n2 + sh_mn + 10, my_n2 + 18), (mx_n2 + sh_mn + 32, my_n2 + 82), 2)
            elif not gema_lunar_tomada:
                glx = gema_lunar_rect.centerx - cx_off
                gly = gema_lunar_rect.centery + int(math.sin(t_global * 0.1) * 5) - cy_off
                pygame.draw.circle(pantalla, TURQUESA, (glx, gly), 28, 2)
                pygame.draw.polygon(pantalla, MORADO, [(glx, gly - 22), (glx + 18, gly), (glx, gly + 22), (glx - 18, gly)])
                pygame.draw.polygon(pantalla, TURQUESA, [(glx, gly - 15), (glx + 12, gly), (glx, gly + 15), (glx - 12, gly)])
                pygame.draw.polygon(pantalla, ORO, [(glx, gly - 7), (glx + 6, gly), (glx, gly + 7), (glx - 6, gly)])
        for lc in luciernagas:
            lx = int(lc[0] - cx_off * 0.9)
            if -20 <= lx <= ANCHO + 20:
                ly = int(lc[1] + math.sin(t_global * 0.05 + lc[2]) * 14 - cy_off)
                if 0 <= ly <= sy_vis:
                    pygame.draw.rect(pantalla, TURQUESA, (lx, ly, 5, 5))
        for sp in pinchos_n2:
            if -140 < sp.x - cx_off < ANCHO + 140:
                for k in range(sp.x, sp.right, 20):
                    kx = k - cx_off
                    pygame.draw.polygon(pantalla, SUB_BORDE, [(kx, sp.bottom - cy_off), (kx + 10, sp.top - cy_off), (kx + 20, sp.bottom - cy_off)])
                    pygame.draw.polygon(pantalla, TURQUESA, [(kx + 6, sp.bottom - cy_off), (kx + 10, sp.top + 3 - cy_off), (kx + 12, sp.bottom - cy_off)])
        for f in fuegos_n2:
            fx = f["x"] - cx_off
            if -60 < fx < ANCHO + 60:
                fy = f["base_y"] - max(0.0, math.sin(t_global * f["vel"] + f["fase"])) * f["altura"] - cy_off
                if -40 < fy < ALTO + 25:
                    pygame.draw.circle(pantalla, MORADO, (int(fx), int(fy)), 20)
                    pygame.draw.circle(pantalla, TURQUESA, (int(fx), int(fy) - 3), 13)
                    pygame.draw.circle(pantalla, BLANCO, (int(fx), int(fy) - 6), 5)
        cpx, cpy = checkpoint_n2.x - cx_off, checkpoint_n2.y - cy_off
        if -80 < cpx < ANCHO + 80:
            pygame.draw.rect(pantalla, BLANCO, (cpx, cpy, 8, checkpoint_n2.height))
            pygame.draw.circle(pantalla, ORO, (cpx + 4, cpy), 9)
            ond_b2 = int(math.sin(t_global * 0.18) * 6)
            pygame.draw.polygon(pantalla, ORO if cp_n2_activo else TURQUESA, [(cpx + 8, cpy + 8), (cpx + 58, cpy + 24 + ond_b2), (cpx + 8, cpy + 46)])
        prx, pry = portal_n2.x - cx_off, portal_n2.y - cy_off
        if -180 < prx < ANCHO + 180:
            pygame.draw.rect(pantalla, SUB_ROCA_OSC, (prx - 22, pry - 20, 20, portal_n2.height + 20), border_radius=4)
            pygame.draw.rect(pantalla, SUB_ROCA_OSC, (prx + portal_n2.width + 2, pry - 20, 20, portal_n2.height + 20), border_radius=4)
            pygame.draw.rect(pantalla, SUB_BORDE, (prx - 28, pry - 28, portal_n2.width + 56, 22), border_radius=6)
            if derrotados_n2 >= META_KILLS_N2:
                dibujar_portal_animado(prx, pry, portal_n2.width, portal_n2.height, ROJO, ORO)
                t_j = render_txt(fuente_p, "SALA DE JENZ", ORO)
                pantalla.blit(t_j, (prx + portal_n2.width // 2 - t_j.get_width() // 2, pry - 52))
            else:
                pygame.draw.ellipse(pantalla, GRIS, (prx, pry, portal_n2.width, portal_n2.height))
                pygame.draw.ellipse(pantalla, ROJO_OSC, (prx + 10, pry + 12, portal_n2.width - 20, portal_n2.height - 24))
                pygame.draw.line(pantalla, ROJO, (prx + 8, pry + 35), (prx + portal_n2.width - 8, pry + 135), 6)
                pygame.draw.line(pantalla, ROJO, (prx + portal_n2.width - 8, pry + 35), (prx + 8, pry + 135), 6)
                falta = render_txt(fuente_p, str(derrotados_n2) + "/" + str(META_KILLS_N2), BLANCO)
                pantalla.blit(falta, (prx + portal_n2.width // 2 - falta.get_width() // 2, pry - 52))

    elif mundo == "boss":
        boss_f2 = any(e["tipo"] == "jenz" and e["fase2"] for e in enemigos_boss)
        if rayo_boss > 0:
            pantalla.fill((86, 46, 118))
        else:
            pantalla.fill((18, 8, 30) if boss_f2 else (14, 10, 28))
        pygame.draw.rect(pantalla, (44, 14, 52) if boss_f2 else (30, 14, 48), (0, ALTO // 3, ANCHO, ALTO // 3))
        pygame.draw.rect(pantalla, (74, 18, 56) if boss_f2 else (54, 16, 52), (0, ALTO * 2 // 3 - 40, ANCHO, ALTO // 3 + 40))
        if rayo_boss > 0:
            rx_l = (t_global * 97) % max(200, ANCHO - 160) + 80
            pygame.draw.line(pantalla, SOL_INT, (rx_l, 0), (rx_l - 28, sy_vis // 2), 5)
            pygame.draw.line(pantalla, ORO, (rx_l - 28, sy_vis // 2), (rx_l + 20, sy_vis), 4)
        for i in range(6):
            px_c = i * 270 - int(cx_off * 0.4)
            pygame.draw.rect(pantalla, (22, 14, 38), (px_c, 0, 56, sy_vis))
            pygame.draw.rect(pantalla, (64, 24, 72) if boss_f2 else (44, 24, 68), (px_c + 8, 0, 10, sy_vis))
        for br in brasas_boss:
            bx_r = int(br[0] - cx_off + math.sin(t_global * 0.06 + br[3]) * 12)
            by_r = int(((br[1] - t_global * br[2]) % max(100, sy_vis)))
            if 0 <= bx_r <= ANCHO:
                pygame.draw.circle(pantalla, ORO if br[2] > 1.5 else CARMESI, (bx_r, by_r), 3)
        for bx_a in (120, ANCHO_BOSS // 2 - 220, ANCHO_BOSS // 2 + 220, ANCHO_BOSS - 120):
            ax_b = bx_a - cx_off
            if -60 < ax_b < ANCHO + 60:
                dibujar_antorcha(ax_b, sy_vis, 62, ORO, CARMESI)
        for av_r in avisos_rayo:
            ax_r = int(av_r[0] - cx_off)
            if -30 < ax_r < ANCHO + 30:
                pygame.draw.line(pantalla, CARMESI, (ax_r, 0), (ax_r, sy_vis), 3)
                pygame.draw.circle(pantalla, ORO, (ax_r, sy_vis - 8), 16, 3)
        for s in suelos_boss:
            sx, sy = s.x - cx_off, s.y - cy_off
            pygame.draw.rect(pantalla, (34, 24, 48), (sx, sy, s.width, s.height))
            pygame.draw.rect(pantalla, (88, 42, 98) if boss_f2 else (76, 46, 98), (sx, sy, s.width, 22))
            pygame.draw.rect(pantalla, ORO, (sx, sy, s.width, 5))

    plats_act = obtener_plats()
    enems_act = obtener_enems()
    items_act = obtener_items()
    mons_act = obtener_mons()

    for p in plats_act:
        if p["caida"] and p["rect"].y > suelo_y + 260:
            continue
        r = p["rect"]
        px, py = r.x - cx_off, r.y - cy_off
        if -260 < px < ANCHO + 120 and -80 < py < ALTO + 60:
            if p["surf"] is not None:
                sh = random.randint(-3, 3) if (p["tipo"] == "fragil" and p["tocada"] and not p["caida"]) else 0
                pantalla.blit(p["surf"], (px + sh, py))
            elif p["tipo"] == "resorte":
                ext_y = 14 if p["timer"] > 0 else 0
                pygame.draw.rect(pantalla, ACERO, (px + 6, py + 15, r.width - 12, 9))
                pygame.draw.line(pantalla, ORO, (px + 14, py + 15), (px + r.width - 14, py + 5 - ext_y), 4)
                pygame.draw.line(pantalla, ORO, (px + r.width - 14, py + 15), (px + 14, py + 5 - ext_y), 4)
                pygame.draw.rect(pantalla, ROJO, (px, py - ext_y, r.width, 10))
                pygame.draw.rect(pantalla, ORO, (px + 8, py + 2 - ext_y, r.width - 16, 4))

    for m in mons_act:
        mcx, mcy = m.centerx - cx_off, m.centery + int(math.sin(t_global * 0.12 + m.x) * 4) - cy_off
        if -40 < mcx < ANCHO + 40 and -40 < mcy < ALTO + 40:
            ancho_m = max(4, int(abs(math.cos(t_global * 0.1 + m.x * 0.02)) * 11))
            pygame.draw.ellipse(pantalla, ORO_OSC, (mcx - ancho_m - 2, mcy - 13, (ancho_m + 2) * 2, 26))
            pygame.draw.ellipse(pantalla, ORO, (mcx - ancho_m, mcy - 11, ancho_m * 2, 22))
            if ancho_m > 5:
                pygame.draw.line(pantalla, SOL_INT, (mcx, mcy - 6), (mcx, mcy + 6), 2)
    for dr in drops:
        dx_d, dy_d = int(dr["rect"].centerx - cx_off), int(dr["rect"].centery + math.sin(t_global * 0.14) * 4 - cy_off)
        if -40 < dx_d < ANCHO + 40:
            pygame.draw.circle(pantalla, ROSA, (dx_d, dy_d), 14, 2)
            dibujar_corazon(dx_d, dy_d + 1, True, ROSA)
    for it in items_act:
        r = it["rect"]
        cx = r.centerx - cx_off
        cy = r.centery + int(math.sin(t_global * 0.1 + r.x) * 5) - cy_off
        if -60 < cx < ANCHO + 60 and -60 < cy < ALTO + 60:
            col_it_r = TURQUESA if it["tipo"] == "sao" else (CARMESI if it["tipo"] == "dash" else ORO)
            pygame.draw.circle(pantalla, col_it_r, (cx, cy), 27, 2)
            if it["tipo"] == "sao":
                pygame.draw.circle(pantalla, NEGRO, (cx, cy), 22)
                pygame.draw.circle(pantalla, TURQUESA, (cx, cy), 22, 3)
                pygame.draw.line(pantalla, TURQUESA, (cx - 10, cy - 10), (cx + 10, cy + 10), 4)
                pygame.draw.line(pantalla, MORADO, (cx + 10, cy - 10), (cx - 10, cy + 10), 4)
            elif it["tipo"] == "dash":
                pul_d = int(abs(math.sin(t_global * 0.12)) * 4)
                pygame.draw.polygon(pantalla, CARMESI, [(cx, cy - 23 - pul_d), (cx + 23 + pul_d, cy), (cx, cy + 23 + pul_d), (cx - 23 - pul_d, cy)])
                pygame.draw.polygon(pantalla, ORO, [(cx, cy - 23 - pul_d), (cx + 23 + pul_d, cy), (cx, cy + 23 + pul_d), (cx - 23 - pul_d, cy)], 3)
                pygame.draw.polygon(pantalla, BLANCO, [(cx - 11, cy - 6), (cx + 13, cy), (cx - 11, cy + 6), (cx - 4, cy)])
            else:
                pygame.draw.rect(pantalla, ROJO, (cx - 20, cy - 20, 40, 20), border_top_left_radius=20, border_top_right_radius=20)
                pygame.draw.rect(pantalla, BLANCO, (cx - 20, cy, 40, 20), border_bottom_left_radius=20, border_bottom_right_radius=20)
                pygame.draw.line(pantalla, NEGRO, (cx - 20, cy), (cx + 20, cy), 4)
                pygame.draw.circle(pantalla, NEGRO, (cx, cy), 7)
                pygame.draw.circle(pantalla, BLANCO, (cx, cy), 4)

    for e in enems_act:
        r = e["rect"]
        ex, ey = r.x - cx_off, r.y - cy_off
        if -180 < ex < ANCHO + 180 and -180 < ey < ALTO + 180:
            dir_e = e["dir_ai"] if e["tipo"] in ("guardian", "jenz") else (1 if e["vel"] >= 0 else -1)
            flash = e["hit"] > 9
            paso_e = int(math.sin(t_global * (0.36 if e["alerta"] else 0.24) + r.x) * 5)
            if e["tipo"] == "jenz":
                st_g = e["estado_ai"]
                if st_g == "tele_out":
                    pygame.draw.circle(pantalla, MORADO, (ex + r.width // 2, ey + r.height // 2), max(10, e["timer_ai"] * 3), 4)
                    continue
                cargando = st_g in ("carga_dash", "carga_salto", "tele_in", "lluvia")
                en_dash = (st_g == "dash")
                f2 = e["fase2"]
                sh_m = random.randint(-5, 5) if boss_muerte > 0 else 0
                flota = int(math.sin(t_global * 0.16) * (6 if f2 else 2))
                ex += sh_m
                ey += flota
                ond_c = int(math.sin(t_global * 0.25) * 9)
                if f2 or cargando:
                    pul_a = int(math.sin(t_global * 0.2) * 5)
                    pygame.draw.ellipse(pantalla, ORO if f2 else ROJO, (ex - 16 - pul_a, ey - 14 - pul_a, r.width + 32 + pul_a * 2, r.height + 28 + pul_a * 2), 5)
                c_arm = BLANCO if (flash or (boss_muerte > 0 and t_global % 6 < 3)) else ((42, 16, 56) if f2 else (30, 22, 46))
                c_cap = BLANCO if flash else (CARMESI if f2 else ROJO_OSC)
                pygame.draw.polygon(pantalla, c_cap, [(ex + (18 if dir_e == 1 else 74), ey + 34), (ex + (-38 if dir_e == 1 else 130), ey + 112 + ond_c), (ex + (38 if dir_e == 1 else 54), ey + 114)])
                pygame.draw.rect(pantalla, c_arm, (ex + 14, ey + 34, 64, 66))
                pygame.draw.rect(pantalla, ORO, (ex + 22, ey + 50, 48, 12))
                pygame.draw.rect(pantalla, CARMESI if f2 else MORADO, (ex + 36, ey + 52, 20, 8))
                pygame.draw.rect(pantalla, NEGRO, (ex + 18 + paso_e, ey + 98, 20, 24))
                pygame.draw.rect(pantalla, NEGRO, (ex + 54 - paso_e, ey + 98, 20, 24))
                pygame.draw.rect(pantalla, c_arm, (ex + 18, ey + 4, 56, 36))
                pygame.draw.polygon(pantalla, ORO, [(ex + 18, ey + 6), (ex + 24, ey - 16), (ex + 34, ey + 4)])
                pygame.draw.polygon(pantalla, ORO, [(ex + 36, ey + 4), (ex + 46, ey - 22), (ex + 56, ey + 4)])
                pygame.draw.polygon(pantalla, ORO, [(ex + 58, ey + 4), (ex + 68, ey - 16), (ex + 74, ey + 6)])
                pygame.draw.rect(pantalla, NEGRO, (ex + 22, ey + 16, 48, 10))
                pygame.draw.rect(pantalla, FUEGO if (cargando or f2) else CARMESI, (ex + (40 if dir_e == 1 else 26), ey + 18, 22, 6))
                sx = ex + (78 if dir_e == 1 else 14)
                if en_dash:
                    pygame.draw.line(pantalla, CARMESI, (sx, ey + 60), (sx + dir_e * 78, ey + 60), 14)
                    pygame.draw.line(pantalla, ORO, (sx, ey + 60), (sx + dir_e * 78, ey + 60), 5)
                elif cargando:
                    pygame.draw.line(pantalla, FUEGO, (sx, ey + 54), (sx - dir_e * 22, ey - 16), 11)
                    av = render_txt(fuente_m, "!", FUEGO)
                    pantalla.blit(av, (ex + r.width // 2 - av.get_width() // 2, ey - 62))
                else:
                    pygame.draw.line(pantalla, FUEGO if f2 else MORADO, (sx, ey + 68), (sx + dir_e * 50, ey + 10), 12)
                    pygame.draw.line(pantalla, ORO, (sx, ey + 68), (sx + dir_e * 50, ey + 10), 3)
            elif e["tipo"] == "guardian":
                st_g = e["estado_ai"]
                cargando = st_g in ("carga_dash", "carga_salto")
                en_dash = (st_g == "dash")
                f2 = e["fase2"]
                if f2 or cargando:
                    pygame.draw.ellipse(pantalla, ROJO if cargando else MORADO, (ex - 12, ey - 10, r.width + 24, r.height + 20), 4)
                c_arm = BLANCO if flash else ((76, 30, 118) if f2 else (52, 42, 95))
                c_cap = BLANCO if flash else (MORADO if f2 else TURQUESA_OSC)
                pygame.draw.polygon(pantalla, c_cap, [(ex + (16 if dir_e == 1 else 64), ey + 32), (ex + (-26 if dir_e == 1 else 106), ey + 94), (ex + (34 if dir_e == 1 else 46), ey + 94)])
                pygame.draw.rect(pantalla, c_arm, (ex + 12, ey + 30, 56, 56))
                pygame.draw.rect(pantalla, FUEGO if cargando else (MORADO if f2 else TURQUESA), (ex + 22, ey + 44, 36, 11))
                pygame.draw.rect(pantalla, NEGRO, (ex + 16 + paso_e, ey + 84, 17, 20))
                pygame.draw.rect(pantalla, NEGRO, (ex + 47 - paso_e, ey + 84, 17, 20))
                pygame.draw.rect(pantalla, c_arm, (ex + 16, ey + 2, 48, 32))
                pygame.draw.polygon(pantalla, ORO if f2 else TURQUESA, [(ex + 18, ey + 6), (ex + 2, ey - 18), (ex + 29, ey + 4)])
                pygame.draw.polygon(pantalla, ORO if f2 else TURQUESA, [(ex + 62, ey + 6), (ex + 78, ey - 18), (ex + 51, ey + 4)])
                pygame.draw.polygon(pantalla, ORO, [(ex + 33, ey + 4), (ex + 40, ey - 14), (ex + 47, ey + 4)])
                pygame.draw.rect(pantalla, NEGRO, (ex + 20, ey + 14, 40, 9))
                pygame.draw.rect(pantalla, ROJO if (cargando or f2) else TURQUESA, (ex + (36 if dir_e == 1 else 22), ey + 16, 20, 5))
                sx = ex + (68 if dir_e == 1 else 12)
                if en_dash:
                    pygame.draw.line(pantalla, TURQUESA, (sx, ey + 52), (sx + dir_e * 58, ey + 52), 11)
                    pygame.draw.line(pantalla, BLANCO, (sx, ey + 52), (sx + dir_e * 58, ey + 52), 3)
                elif cargando:
                    pygame.draw.line(pantalla, FUEGO, (sx, ey + 48), (sx - dir_e * 18, ey - 6), 9)
                    av = render_txt(fuente_m, "!", FUEGO)
                    pantalla.blit(av, (ex + r.width // 2 - av.get_width() // 2, ey - 54))
                else:
                    pygame.draw.line(pantalla, TURQUESA if not f2 else MORADO, (sx, ey + 58), (sx + dir_e * 38, ey + 14), 9)
                    pygame.draw.line(pantalla, BLANCO, (sx, ey + 58), (sx + dir_e * 38, ey + 14), 2)
            elif e["tipo"] == "caballero":
                c_arm = BLANCO if flash else ACERO
                c_cap = BLANCO if flash else (ROJO if e["alerta"] else MORADO)
                pygame.draw.polygon(pantalla, c_cap, [(ex + (12 if dir_e == 1 else 48), ey + 26), (ex + (-16 if dir_e == 1 else 76), ey + 70), (ex + (24 if dir_e == 1 else 36), ey + 70)])
                pygame.draw.rect(pantalla, c_arm, (ex + 10, ey + 24, 40, 44))
                pygame.draw.rect(pantalla, NEGRO, (ex + 14 + paso_e, ey + 64, 12, 14))
                pygame.draw.rect(pantalla, NEGRO, (ex + 34 - paso_e, ey + 64, 12, 14))
                pygame.draw.rect(pantalla, c_arm, (ex + 12, ey + 2, 36, 26))
                pygame.draw.polygon(pantalla, ORO, [(ex + 14, ey + 6), (ex + 4, ey - 10), (ex + 22, ey + 4)])
                pygame.draw.polygon(pantalla, ORO, [(ex + 46, ey + 6), (ex + 56, ey - 10), (ex + 38, ey + 4)])
                pygame.draw.rect(pantalla, NEGRO, (ex + 16, ey + 12, 28, 7))
                pygame.draw.rect(pantalla, FUEGO if e["alerta"] else ROJO, (ex + (26 if dir_e == 1 else 18), ey + 13, 14, 5))
                sx = ex + (52 if dir_e == 1 else 8)
                pygame.draw.line(pantalla, ESPADA, (sx, ey + 48), (sx + dir_e * 26, ey + (34 if e["alerta"] else 16)), 6)
            elif e["tipo"] == "sombra":
                c_n = BLANCO if flash else (45, 20, 75)
                pygame.draw.polygon(pantalla, ROJO, [(ex + 25, ey + 24), (ex + 25 - dir_e * 34, ey + 16 + int(math.sin(t_global * 0.3) * 5)), (ex + 25 - dir_e * 28, ey + 30)])
                pygame.draw.rect(pantalla, c_n, (ex + 8, ey + 20, 34, 32))
                pygame.draw.rect(pantalla, NEGRO, (ex + 10 + paso_e, ey + 48, 10, 14))
                pygame.draw.rect(pantalla, NEGRO, (ex + 30 - paso_e, ey + 48, 10, 14))
                pygame.draw.circle(pantalla, c_n, (ex + 25, ey + 14), 15)
                oj = ex + (24 if dir_e == 1 else 12)
                pygame.draw.rect(pantalla, TURQUESA, (oj, ey + 11, 6, 5))
                pygame.draw.rect(pantalla, TURQUESA, (oj + 8, ey + 11, 6, 5))
                pygame.draw.line(pantalla, ESPADA, (ex + (40 if dir_e == 1 else 10), ey + 38), (ex + (58 if dir_e == 1 else -8), ey + 28), 4)
            else:
                c_es = BLANCO if flash else (60, 22, 105)
                ala = int(math.sin(t_global * 0.35 + e["fase"]) * 18)
                pygame.draw.polygon(pantalla, (35, 15, 65), [(ex + 14, ey + 22), (ex - 22, ey + 8 + ala), (ex + 6, ey + 36)])
                pygame.draw.polygon(pantalla, (35, 15, 65), [(ex + 42, ey + 22), (ex + 78, ey + 8 + ala), (ex + 50, ey + 36)])
                pygame.draw.ellipse(pantalla, c_es, (ex + 6, ey + 2, 44, 38))
                pygame.draw.polygon(pantalla, c_es, [(ex + 10, ey + 30), (ex + 18, ey + 48), (ex + 28, ey + 36), (ex + 38, ey + 48), (ex + 46, ey + 30)])
                pygame.draw.circle(pantalla, ROJO if e["cd"] < 24 else ORO, (ex + 20, ey + 19), 5)
                pygame.draw.circle(pantalla, ROJO if e["cd"] < 24 else ORO, (ex + 36, ey + 19), 5)
            if e["tipo"] not in ("guardian", "jenz"):
                pygame.draw.rect(pantalla, GRIS, (ex, ey - 16, r.width, 7))
                pygame.draw.rect(pantalla, ROJO, (ex, ey - 16, int(r.width * e["hp"] / e["max_hp"]), 7))

    for b in balas_enemigas:
        bx, by_b = int(b["x"] - cx_off), int(b["y"] - cy_off)
        col_b = b.get("col", "morado")
        if col_b in ("onda", "onda_jenz"):
            c_o = CARMESI if col_b == "onda_jenz" else TURQUESA
            pygame.draw.polygon(pantalla, c_o, [(bx - 16, by_b + 14), (bx, by_b - 24), (bx + 16, by_b + 14)])
            pygame.draw.polygon(pantalla, ORO if col_b == "onda_jenz" else BLANCO, [(bx - 8, by_b + 10), (bx, by_b - 13), (bx + 8, by_b + 10)])
        else:
            c_ext = ORO if col_b == "jenz" else (TURQUESA if col_b == "cristal" else MORADO)
            c_int = CARMESI if col_b == "jenz" else (BLANCO if col_b == "cristal" else ROJO)
            pygame.draw.circle(pantalla, c_ext, (bx, by_b), 13)
            pygame.draw.circle(pantalla, c_int, (bx, by_b), 7)
            pygame.draw.circle(pantalla, BLANCO, (bx - 2, by_b - 2), 3)
    for est in estelas:
        ex_s, ey_s = int(est[0] - cx_off), int(est[1] - cy_off)
        rad = max(6, est[2] * 2)
        pygame.draw.ellipse(pantalla, est[3], (ex_s - rad // 2, ey_s - rad, rad, rad * 2), 3)
    for ct in cortes_dash:
        csx, csy = int(ct[0] - cx_off), int(ct[1] - cy_off)
        gros = max(2, ct[2] // 2)
        pygame.draw.line(pantalla, CARMESI, (csx - 42, csy - 32), (csx + 42, csy + 32), gros + 4)
        pygame.draw.line(pantalla, BLANCO, (csx - 42, csy - 32), (csx + 42, csy + 32), gros)
        pygame.draw.line(pantalla, TURQUESA, (csx + 36, csy - 30), (csx - 36, csy + 30), gros + 2)
    for od in ondas_fx:
        ox_o, oy_o = int(od[0] - cx_off), int(od[1] - cy_off)
        pygame.draw.circle(pantalla, od[4], (ox_o, oy_o), int(od[2]), 3)
    for pt in particulas:
        pr = pt[6]
        pygame.draw.rect(pantalla, pt[5], (int(pt[0] - cx_off) - pr, int(pt[1] - cy_off) - pr, pr * 2, pr * 2))
    for e_s in enems_act:
        if e_s.get("estado_ai") != "tele_out":
            ex_s = e_s["rect"].centerx - cx_off
            if -80 < ex_s < ANCHO + 80:
                dibujar_sombra_suelo(ex_s, e_s["rect"].bottom, e_s["rect"].width)
    if not en_cueva and jugador.bottom <= suelo_y + 12:
        dibujar_sombra_suelo(jugador.centerx - cx_off, jugador.bottom, 54)
    if invuln % 6 < 4 and jugador.top < suelo_y + 255:
        dibujar_heroe(jugador.x - cx_off, jugador.y - cy_off)
    if mundo == "nivel1" and abs(jugador.centerx - cartel.centerx) < 135 and abs(jugador.bottom - cartel.bottom) < 95:
        ctx, cty = cartel.x - cx_off, cartel.y - cy_off
        tip = render_txt(fuente_p, "Tip: si te trabas, haz la vuelta de Antony!", ORO)
        bw = tip.get_width() + 26
        bx_tip = max(16, min(ANCHO - bw - 16, ctx + 26 - bw // 2))
        by_tip = cty - 88
        pygame.draw.rect(pantalla, NEGRO, (bx_tip, by_tip, bw, 38), border_radius=10)
        pygame.draw.rect(pantalla, VERDE_BETIS, (bx_tip, by_tip, bw, 38), 2, border_radius=10)
        pygame.draw.polygon(pantalla, VERDE_BETIS, [(ctx + 26, by_tip + 46), (ctx + 18, by_tip + 38), (ctx + 34, by_tip + 38)])
        pantalla.blit(tip, (bx_tip + 13, by_tip + 9))
    for tf in textos_flotantes:
        ts = render_txt(fuente_p, tf[2], tf[3])
        pantalla.blit(ts, (int(tf[0] - cx_off - ts.get_width() // 2), int(tf[1] - cy_off)))
    for i in range(MAX_VIDAS):
        dibujar_corazon(38 + i * 36, 34, i < vidas)
    if escudo:
        dibujar_corazon(38 + MAX_VIDAS * 36, 34, True, TURQUESA)

    if mundo in ("nivel1", "nivel2"):
        lim_m = ANCHO_N1 if mundo == "nivel1" else ANCHO_N2
        cp_r = checkpoint_n1 if mundo == "nivel1" else checkpoint_n2
        cp_ok = cp_n1_activo if mundo == "nivel1" else cp_n2_activo
        k_act = derrotados_n1 if mundo == "nivel1" else derrotados_n2
        m_act = META_KILLS_N1 if mundo == "nivel1" else META_KILLS_N2
        bar_w = 220
        bar_x = ANCHO // 2 - bar_w // 2
        pygame.draw.rect(pantalla, NEGRO, (bar_x - 6, 18, bar_w + 12, 22), border_radius=10)
        pygame.draw.rect(pantalla, GRIS, (bar_x, 26, bar_w, 6), border_radius=3)
        prog_j = int((jugador.centerx / lim_m) * bar_w)
        prog_cp = int((cp_r.centerx / lim_m) * bar_w)
        pygame.draw.circle(pantalla, ORO if cp_ok else ROJO, (bar_x + prog_cp, 29), 5)
        pygame.draw.circle(pantalla, TURQUESA if k_act >= m_act else ROJO, (bar_x + bar_w, 29), 6)
        pygame.draw.circle(pantalla, AZUL_CLARO, (bar_x + prog_j, 29), 7)
        pref = "N1 " if mundo == "nivel1" else "N2 NOCHE "
        sello_txt = pref + ("PORTAL ABIERTO!" if k_act >= m_act else "SELLO: " + str(k_act) + "/" + str(m_act))
        ts_sello = render_txt(fuente_p, sello_txt, TURQUESA if k_act >= m_act else ORO)
        pantalla.blit(ts_sello, (ANCHO // 2 - ts_sello.get_width() // 2, 46))
    elif mundo == "submundo":
        boss_g = next((e for e in enemigos_sub if e["tipo"] == "guardian"), None)
        if boss_g and jugador.centerx > 860:
            bw_b = 340
            bx_b = ANCHO // 2 - bw_b // 2
            lbl = "GUARDIÁN DE CRISTAL — FASE 2" if boss_g["fase2"] else "GUARDIÁN DE CRISTAL"
            t_b = render_txt(fuente_p, lbl, MORADO if boss_g["fase2"] else TURQUESA)
            pantalla.blit(t_b, (ANCHO // 2 - t_b.get_width() // 2, 14))
            pygame.draw.rect(pantalla, NEGRO, (bx_b - 4, 40, bw_b + 8, 22), border_radius=9)
            pygame.draw.rect(pantalla, GRIS, (bx_b, 44, bw_b, 14), border_radius=6)
            pygame.draw.rect(pantalla, MORADO if boss_g["fase2"] else TURQUESA, (bx_b, 44, int(bw_b * boss_g["hp"] / boss_g["max_hp"]), 14), border_radius=6)
            pygame.draw.rect(pantalla, BLANCO, (bx_b - 4, 40, bw_b + 8, 22), 2, border_radius=9)
        else:
            t_sub = render_txt(fuente, "CRIPTA SUBTERRÁNEA SECRETA", TURQUESA)
            bw_s = t_sub.get_width() + 30
            pygame.draw.rect(pantalla, NEGRO, (ANCHO // 2 - bw_s // 2, 16, bw_s, 38))
            pygame.draw.rect(pantalla, MORADO, (ANCHO // 2 - bw_s // 2, 16, bw_s, 38), 2)
            pantalla.blit(t_sub, (ANCHO // 2 - t_sub.get_width() // 2, 23))
    elif mundo == "boss":
        boss_j = next((e for e in enemigos_boss if e["tipo"] == "jenz"), None)
        if boss_j:
            bw_b = 380
            bx_b = ANCHO // 2 - bw_b // 2
            lbl = "JEFE FINAL: JENZ — FURIA SOMBRÍA" if boss_j["fase2"] else "JEFE FINAL: JENZ"
            t_b = render_txt(fuente_p, lbl, ORO if boss_j["fase2"] else CARMESI)
            pantalla.blit(t_b, (ANCHO // 2 - t_b.get_width() // 2, 14))
            pygame.draw.rect(pantalla, NEGRO, (bx_b - 4, 40, bw_b + 8, 24), border_radius=9)
            pygame.draw.rect(pantalla, GRIS, (bx_b, 44, bw_b, 16), border_radius=6)
            pygame.draw.rect(pantalla, BLANCO, (bx_b, 44, int(bw_b * max(boss_j["hp"], hp_boss_vis) / boss_j["max_hp"]), 16), border_radius=6)
            pygame.draw.rect(pantalla, ORO if boss_j["fase2"] else CARMESI, (bx_b, 44, int(bw_b * boss_j["hp"] / boss_j["max_hp"]), 16), border_radius=6)
            pygame.draw.rect(pantalla, ORO, (bx_b - 4, 40, bw_b + 8, 24), 2, border_radius=9)
        if boss_intro > 0:
            bi_caja = pygame.Rect(ANCHO // 2 - 330, ALTO // 2 - 70, 660, 120)
            pygame.draw.rect(pantalla, (18, 12, 34), bi_caja, border_radius=18)
            pygame.draw.rect(pantalla, CARMESI, bi_caja, 4, border_radius=18)
            ti1 = render_txt(fuente_m, "JENZ, SEÑOR DEL CREPÚSCULO", ORO)
            ti2 = render_txt(fuente_p, "¡Prepárate para la batalla final!", TURQUESA)
            pantalla.blit(ti1, (ANCHO // 2 - ti1.get_width() // 2, bi_caja.y + 22))
            pantalla.blit(ti2, (ANCHO // 2 - ti2.get_width() // 2, bi_caja.y + 76))

    t_pts = render_txt(fuente_p, "PUNTOS: " + str(puntos) + "   MONEDAS: " + str(monedas_rec), ORO)
    pantalla.blit(t_pts, (24, 58))
    if moneda_grande_tomada:
        dibujar_estrella(38, 95, 11, 5, ORO)
        t_mg = render_txt(fuente_p, "MONEDA GRANDE!", SOL_EXT)
        pantalla.blit(t_mg, (56, 86))
    if combo >= 2:
        t_cmb = render_txt(fuente, "COMBO x" + str(combo) + "!", TURQUESA if combo >= 4 else ORO)
        pantalla.blit(t_cmb, (24, 114 if moneda_grande_tomada else 86))
    hud_y = 26
    if cargas_sao > 0:
        t_s = render_txt(fuente, "SAO x" + str(cargas_sao), TURQUESA)
        pantalla.blit(t_s, (ANCHO - 162 - t_s.get_width(), hud_y))
        hud_y += 30
    if cargas_dash > 0:
        t_d = render_txt(fuente, "DASH x" + str(cargas_dash), CARMESI)
        pantalla.blit(t_d, (ANCHO - 162 - t_d.get_width(), hud_y))
    dibujar_botones_top(True)

    pantalla.blit(BTN_IZQ_1 if izq_act else BTN_IZQ_0, btn_izq.topleft)
    pantalla.blit(BTN_DER_1 if der_act else BTN_DER_0, btn_der.topleft)
    pantalla.blit(BTN_SAL_1 if salto_act else BTN_SAL_0, btn_salto.topleft)
    if cargas_sao > 0:
        pantalla.blit(BTN_SAO_1 if atk_act else BTN_SAO_0, btn_espada.topleft)
    else:
        pantalla.blit(BTN_ESP_1 if atk_act else BTN_ESP_0, btn_espada.topleft)
    if cd_spin > 0:
        pantalla.blit(BTN_SPN_CD, btn_spin.topleft)
        pct = 1.0 - cd_spin / 105.0
        h_fill = int((btn_spin.height - 8) * pct)
        if h_fill > 2:
            pygame.draw.rect(pantalla, VERDE_BETIS, (btn_spin.x + 6, btn_spin.bottom - 4 - h_fill, 8, h_fill))
    else:
        pantalla.blit(BTN_SPN_1 if spin_act else BTN_SPN_0, btn_spin.topleft)
    if cargas_dash > 0:
        if cd_dash > 0:
            pantalla.blit(BTN_DSH_CD, btn_dash.topleft)
            pct_d = 1.0 - min(1.0, cd_dash / float(max(28, cd_dash_max)))
            h_df = int((btn_dash.height - 8) * pct_d)
            if h_df > 2:
                pygame.draw.rect(pantalla, CARMESI, (btn_dash.x + 6, btn_dash.bottom - 4 - h_df, 8, h_df))
        else:
            pantalla.blit(BTN_DSH_1 if dash_act else BTN_DSH_0, btn_dash.topleft)
        badge = render_txt(fuente_p, "x" + str(cargas_dash), ORO)
        pygame.draw.circle(pantalla, NEGRO, (btn_dash.right - 14, btn_dash.top + 14), 15)
        pygame.draw.circle(pantalla, ORO, (btn_dash.right - 14, btn_dash.top + 14), 15, 2)
        pantalla.blit(badge, (btn_dash.right - 14 - badge.get_width() // 2, btn_dash.top + 5))

    if vidas <= 2 and estado == "jugando":
        if (t_global // 16) % 2 == 0:
            pygame.draw.rect(pantalla, ROJO, (0, 0, ANCHO, ALTO), 10)
    if zona_timer > 0 and estado == "jugando" and zona_surf is not None:
        pantalla.blit(zona_surf, (ANCHO // 2 - zona_surf.get_width() // 2, 84))
    if flash_trans > 10:
        pygame.draw.rect(pantalla, TURQUESA if mundo in ("submundo", "nivel2") else BLANCO, (0, 0, ANCHO, ALTO), 24)

    if estado == "pausa":
        pygame.draw.rect(pantalla, NEGRO, (ANCHO // 2 - 368, ALTO // 2 - 163, 736, 316))
        caja = pygame.Rect(ANCHO // 2 - 360, ALTO // 2 - 155, 720, 300)
        pygame.draw.rect(pantalla, (24, 22, 46), caja, border_radius=22)
        pygame.draw.rect(pantalla, TURQUESA, caja, 3, border_radius=22)
        tp = render_txt(fuente_g, "PAUSA", ORO)
        pantalla.blit(tp, (ANCHO // 2 - tp.get_width() // 2, caja.y + 18))
        secs = int(moneda_grande_tomada) + int(cofre_abierto) + int(gema_lunar_tomada)
        st1 = render_txt(fuente, "Puntos: " + str(puntos) + "   |   Monedas: " + str(monedas_rec) + "   |   Secretos: " + str(secs) + "/3", BLANCO)
        st2 = render_txt(fuente_p, "Aire + Espada: Smash  |  Verde: Vuelta Antony  |  Rombo: Dash Espada", TURQUESA)
        pantalla.blit(st1, (ANCHO // 2 - st1.get_width() // 2, caja.y + 98))
        pantalla.blit(st2, (ANCHO // 2 - st2.get_width() // 2, caja.y + 142))
        pygame.draw.rect(pantalla, VERDE_BETIS, btn_cont, border_radius=14)
        pygame.draw.rect(pantalla, BLANCO, btn_cont, 3, border_radius=14)
        tc = render_txt(fuente, "CONTINUAR", BLANCO)
        pantalla.blit(tc, (btn_cont.centerx - tc.get_width() // 2, btn_cont.centery - tc.get_height() // 2))
        pygame.draw.rect(pantalla, ROJO_OSC, btn_reini, border_radius=14)
        pygame.draw.rect(pantalla, ORO, btn_reini, 3, border_radius=14)
        tr = render_txt(fuente, "REINICIAR", BLANCO)
        pantalla.blit(tr, (btn_reini.centerx - tr.get_width() // 2, btn_reini.centery - tr.get_height() // 2))
        dibujar_botones_top(True)

    elif estado in ("gameover", "nivel1_ok"):
        if estado == "nivel1_ok":
            for cf in confeti:
                pygame.draw.rect(pantalla, cf[4], (int(cf[0]), int(cf[1]), 10, 6))
        caja = pygame.Rect(ANCHO // 2 - 410, ALTO // 2 - 145, 820, 278)
        pygame.draw.rect(pantalla, (18, 18, 34), caja, border_radius=22)
        pygame.draw.rect(pantalla, ROJO if estado == "gameover" else ORO, caja, 3, border_radius=22)
        msj = causa_muerte if estado == "gameover" else "NIVEL 1 COMPLETADO!"
        t1 = render_txt(fuente_g, msj, ROJO if estado == "gameover" else ORO)
        pantalla.blit(t1, (ANCHO // 2 - t1.get_width() // 2, caja.y + 22))
        if estado == "nivel1_ok":
            rango, col_r = calcular_rango()
            secs = int(moneda_grande_tomada) + int(cofre_abierto) + int(gema_lunar_tomada)
            t2 = render_txt(fuente, "Puntos: " + str(puntos) + "   |   Secretos: " + str(secs) + "/3   |   Monedas: " + str(monedas_rec), TURQUESA)
            pantalla.blit(t2, (ANCHO // 2 - t2.get_width() // 2, caja.y + 106))
            pygame.draw.circle(pantalla, NEGRO, (caja.right - 72, caja.y + 138), 42)
            pygame.draw.circle(pantalla, col_r, (caja.right - 72, caja.y + 138), 42, 4)
            tr_g = render_txt(fuente_g, rango, col_r)
            pantalla.blit(tr_g, (caja.right - 72 - tr_g.get_width() // 2, caja.y + 138 - tr_g.get_height() // 2))
            tr_l = render_txt(fuente_p, "RANGO", BLANCO)
            pantalla.blit(tr_l, (caja.right - 72 - tr_l.get_width() // 2, caja.y + 186))
            dibujar_estrella(caja.left + 72, caja.y + 138, 30, 14, ORO if secs >= 1 else GRIS)
            if pausa_victoria > 0:
                segs = (pausa_victoria + 59) // 60
                t3 = render_txt(fuente, "Nivel 2 Nocturno en " + str(segs) + "...", ORO)
                pantalla.blit(t3, (ANCHO // 2 - t3.get_width() // 2, caja.y + 168))
                bw_t = 320
                bx_t = ANCHO // 2 - bw_t // 2
                pygame.draw.rect(pantalla, GRIS, (bx_t, caja.y + 216, bw_t, 12), border_radius=6)
                pygame.draw.rect(pantalla, TURQUESA, (bx_t, caja.y + 216, int(bw_t * (1.0 - pausa_victoria / 300.0)), 12), border_radius=6)
            else:
                t3 = render_txt(fuente, "Toca la pantalla para entrar al NIVEL 2!", ORO)
                pantalla.blit(t3, (ANCHO // 2 - t3.get_width() // 2, caja.y + 182))
        else:
            if mundo == "boss":
                sub = "Toca para volver a enfrentar a JENZ!"
                sub2 = "Tip: bloquea sus proyectiles y usa Dash/SAO"
            elif (mundo == "nivel1" and cp_n1_activo) or (mundo == "nivel2" and cp_n2_activo):
                sub = "Toca para volver al checkpoint"
                sub2 = "Puntos acumulados: " + str(puntos)
            else:
                sub = "Puntos: " + str(puntos) + "   |   Monedas: " + str(monedas_rec)
                sub2 = "Toca la pantalla para reintentar"
            t2 = render_txt(fuente, sub, BLANCO)
            t3 = render_txt(fuente_p, sub2, TURQUESA)
            pantalla.blit(t2, (ANCHO // 2 - t2.get_width() // 2, caja.y + 116))
            pantalla.blit(t3, (ANCHO // 2 - t3.get_width() // 2, caja.y + 170))
    pygame.display.flip()

jugador = pygame.Rect(110, suelo_y - 120, 66, 88)
vel_x = 9
vel_y = 0
gravedad = 1
en_suelo = False
moviendo = False
puede_smash = False
tiempo_aire = 0
coyote = 0
buffer_salto = 0
saltos = 2
mirando = 1
tiempo_espada = 0
cooldown = 0
cargas_sao = 0
atk_sao = False
cargas_dash = 0
tiempo_dash = 0
cd_dash = 0
cd_dash_max = 28
dash_seguidos = 0
dash_reset = 0
dash_dir = 1
dash_golpeados = set()
smash = False
onda_smash = 0
tiempo_spin = 0
cd_spin = 0
vidas = MAX_VIDAS
escudo = False
invuln = 0
derrotados_n1 = 0
derrotados_n2 = 0
cp_n1_kills = 0
cp_n2_kills = 0
monedas_rec = 0
puntos = 0
danos_recibidos = 0
moneda_grande_tomada = False
gema_lunar_tomada = False
en_cueva = False
cueva_descubierta = False
saliendo_cueva = 0
combo = 0
timer_combo = 0
shake = 0
hitstop = 0
aviso_portal = 0
pausa_victoria = 0
boss_supply_cd = 420
squash_j = 0
boss_intro = 0
boss_muerte = 0
rayo_boss = 0
hp_boss_vis = 38.0
zona_surf = None
zona_timer = 0
monolito_hp = 3
monolito_hit = 0

def mostrar_zona(tit, sub, dur=125):
    global zona_surf, zona_timer
    tz1 = render_txt(fuente_m, tit, ORO)
    tz2 = render_txt(fuente_p, sub, TURQUESA)
    bw_z = max(tz1.get_width(), tz2.get_width()) + 48
    s = _mk_surf(bw_z, 82, False)
    s.fill((18, 16, 38))
    pygame.draw.rect(s, ORO, (0, 0, bw_z, 82), 3)
    s.blit(tz1, (bw_z // 2 - tz1.get_width() // 2, 10))
    s.blit(tz2, (bw_z // 2 - tz2.get_width() // 2, 52))
    zona_surf = s
    zona_timer = dur
muro_hp = 3
muro_hit = 0
cofre_abierto = False
mundo = "nivel1"
cd_warp = 0
flash_trans = 0
camara_x = 0
camara_y = 0.0
t_global = 0
cp_n1_activo = False
cp_n2_activo = False
causa_muerte = "DERROTADO"
estado = "titulo"
enemigos_n1, items_n1, plataformas_n1, monedas_n1 = crear_mundo_n1()
enemigos_sub, items_sub, plataformas_sub, monedas_sub = crear_submundo()
enemigos_n2, items_n2, plataformas_n2, monedas_n2 = crear_mundo_n2()
enemigos_boss, items_boss, plataformas_boss, monedas_boss = crear_arena_boss()
balas_enemigas = []
drops = []
particulas = []
textos_flotantes = []
estelas = []
cortes_dash = []
ondas_fx = []
avisos_rayo = []
confeti = []
dedos = {}
jugando = True

def obtener_suelos():
    if mundo == "submundo":
        return suelos_sub
    if mundo == "nivel2":
        return suelos_n2
    if mundo == "boss":
        return suelos_boss
    return suelos_n1

def obtener_plats():
    if mundo == "submundo":
        return plataformas_sub
    if mundo == "nivel2":
        return plataformas_n2
    if mundo == "boss":
        return plataformas_boss
    return plataformas_n1

def obtener_enems():
    if mundo == "submundo":
        return enemigos_sub
    if mundo == "nivel2":
        return enemigos_n2
    if mundo == "boss":
        return enemigos_boss
    return enemigos_n1

def obtener_items():
    if mundo == "submundo":
        return items_sub
    if mundo == "nivel2":
        return items_n2
    if mundo == "boss":
        return items_boss
    return items_n1

def obtener_mons():
    if mundo == "submundo":
        return monedas_sub
    if mundo == "nivel2":
        return monedas_n2
    if mundo == "boss":
        return monedas_boss
    return monedas_n1

def obtener_limite():
    if mundo == "submundo":
        return ANCHO_SUB
    if mundo == "nivel2":
        return ANCHO_N2
    if mundo == "boss":
        return ANCHO_BOSS
    return ANCHO_N1

def ejecutar_salto():
    global vel_y, en_suelo, puede_smash, saltos, coyote, buffer_salto
    if coyote > 0:
        vel_y = -21
        en_suelo = False
        puede_smash = True
        coyote = 0
        saltos = 1
        buffer_salto = 0
        tocar("salto")
        crear_chispas(jugador.centerx, jugador.bottom, BLANCO, 7)
        return True
    if saltos > 0:
        vel_y = -21
        en_suelo = False
        puede_smash = True
        saltos -= 1
        buffer_salto = 0
        tocar("doble")
        crear_chispas(jugador.centerx, jugador.bottom, TURQUESA, 7)
        estelas.append([jugador.centerx, jugador.centery, 12, TURQUESA])
        return True
    return False

def activar_dash_espada():
    global cargas_dash, tiempo_dash, cd_dash, cd_dash_max, dash_seguidos, dash_reset, dash_dir, vel_y, smash, tiempo_spin, tiempo_espada, atk_sao, shake
    cargas_dash -= 1
    tiempo_dash = 12
    dash_seguidos += 1
    if dash_seguidos >= 2:
        cd_dash = 150
        cd_dash_max = 150
        dash_seguidos = 0
        dash_reset = 0
    else:
        cd_dash = 28
        cd_dash_max = 28
        dash_reset = 115
    dash_dir = mirando
    vel_y = 0
    smash = False
    tiempo_spin = 0
    tiempo_espada = 0
    atk_sao = False
    dash_golpeados.clear()
    shake = 5
    tocar("dash_atk")
    crear_chispas(jugador.centerx, jugador.centery, CARMESI, 14)
    crear_chispas(jugador.centerx, jugador.centery, TURQUESA, 8)
    agregar_texto(jugador.centerx, jugador.top - 14, "DASH ESPADA!", CARMESI)

def cambiar_mundo(destino, x_dest, y_dest):
    global mundo, camara_x, camara_y, vel_y, cd_warp, flash_trans, smash, tiempo_dash, estado, boss_supply_cd, boss_intro, boss_muerte, rayo_boss, hp_boss_vis, zona_timer
    mundo = destino
    jugador.topleft = (x_dest, y_dest)
    vel_y = 0
    smash = False
    tiempo_dash = 0
    cd_warp = 55
    flash_trans = 18
    lim = obtener_limite()
    camara_x = max(0, min(lim - ANCHO, jugador.centerx - ANCHO // 3))
    camara_y = 0.0
    balas_enemigas.clear()
    drops.clear()
    particulas.clear()
    estelas.clear()
    cortes_dash.clear()
    ondas_fx.clear()
    avisos_rayo.clear()
    dedos.clear()
    estado = "jugando"
    tocar("portal")
    if destino == "submundo":
        poner_musica("bgm_sub")
        mostrar_zona("CRIPTA SUBTERRÁNEA", "Derrota al Guardián de Cristal", 120)
    elif destino == "nivel2":
        poner_musica("bgm_sub")
        mostrar_zona("NIVEL 2: BOSQUE NOCTURNO", "Rompe el sello para enfrentar a Jenz", 130)
    elif destino == "boss":
        boss_supply_cd = 420
        boss_intro = 115
        boss_muerte = 0
        rayo_boss = 0
        hp_boss_vis = 38.0
        zona_timer = 0
        for ej in enemigos_boss:
            ej["rect"].y = -140
        poner_musica("bgm_boss")
    else:
        poner_musica("bgm")
        mostrar_zona("VALLE DEL CREPÚSCULO", "De vuelta a la superficie", 100)

def recibir_dano(cant, empuje_x=0, empuje_y=-6, col_fx=ROJO):
    global vidas, escudo, invuln, vel_y, puede_smash, smash, combo, shake, danos_recibidos
    if invuln > 0 or tiempo_dash > 0:
        return
    if escudo:
        escudo = False
        invuln = 85
        vel_y = empuje_y
        puede_smash = False
        smash = False
        shake = 6
        tocar("hit")
        crear_chispas(jugador.centerx, jugador.centery, TURQUESA, 16)
        agregar_texto(jugador.centerx, jugador.top - 10, "¡ESCUDO SALVÓ!", TURQUESA)
        return
    vidas -= cant
    danos_recibidos += 1
    invuln = 85
    vel_y = empuje_y
    puede_smash = False
    smash = False
    combo = 0
    shake = 7
    tocar("dano")
    lim = obtener_limite()
    jugador.x += empuje_x
    jugador.left = max(0, jugador.left)
    jugador.right = min(lim, jugador.right)
    crear_chispas(jugador.centerx, jugador.centery, col_fx, 12)
    agregar_texto(jugador.centerx, jugador.top - 10, "-" + str(cant), ROJO)

def reiniciar_partida(completo=False):
    global vel_y, saltos, puede_smash, tiempo_aire, coyote, buffer_salto, vidas, escudo, invuln
    global cargas_sao, atk_sao, cargas_dash, tiempo_dash, cd_dash, cd_dash_max, dash_seguidos, dash_reset, smash, onda_smash
    global tiempo_spin, cd_spin, tiempo_espada, cooldown, combo, timer_combo, shake, hitstop
    global aviso_portal, derrotados_n1, derrotados_n2, camara_x, camara_y, estado, mundo, danos_recibidos
    global enemigos_n1, items_n1, plataformas_n1, monedas_n1
    global enemigos_sub, items_sub, plataformas_sub, monedas_sub
    global enemigos_n2, items_n2, plataformas_n2, monedas_n2
    global enemigos_boss, items_boss, plataformas_boss, monedas_boss
    global muro_hp, muro_hit, monolito_hp, monolito_hit, cp_n1_activo, cp_n2_activo, cp_n1_kills, cp_n2_kills
    global cofre_abierto, monedas_rec, puntos, moneda_grande_tomada, gema_lunar_tomada, en_cueva, cueva_descubierta
    global saliendo_cueva, cd_warp, flash_trans, pausa_victoria, boss_supply_cd, boss_intro, boss_muerte, rayo_boss, squash_j, hp_boss_vis, zona_timer
    vel_y = 0
    saltos = 2
    coyote = 0
    buffer_salto = 0
    puede_smash = False
    tiempo_aire = 0
    vidas = MAX_VIDAS
    invuln = 0
    atk_sao = False
    tiempo_dash = 0
    cd_dash = 0
    cd_dash_max = 28
    dash_seguidos = 0
    dash_reset = 0
    dash_golpeados.clear()
    smash = False
    onda_smash = 0
    tiempo_spin = 0
    cd_spin = 0
    tiempo_espada = 0
    cooldown = 0
    combo = 0
    timer_combo = 0
    shake = 0
    hitstop = 0
    aviso_portal = 0
    muro_hit = 0
    monolito_hit = 0
    cd_warp = 0
    flash_trans = 0
    pausa_victoria = 0
    saliendo_cueva = 0
    en_cueva = False
    balas_enemigas.clear()
    drops.clear()
    particulas.clear()
    textos_flotantes.clear()
    estelas.clear()
    cortes_dash.clear()
    ondas_fx.clear()
    avisos_rayo.clear()
    confeti.clear()
    dedos.clear()
    boss_intro = 0
    boss_muerte = 0
    rayo_boss = 0
    squash_j = 0
    hp_boss_vis = 38.0
    zona_timer = 0
    if completo or estado == "final_cumple":
        mundo = "nivel1"
        cp_n1_activo = False
        cp_n2_activo = False
        cp_n1_kills = 0
        cp_n2_kills = 0
        derrotados_n1 = 0
        derrotados_n2 = 0
        cofre_abierto = False
        muro_hp = 3
        monolito_hp = 3
        monedas_rec = 0
        puntos = 0
        danos_recibidos = 0
        moneda_grande_tomada = False
        gema_lunar_tomada = False
        cueva_descubierta = False
        escudo = False
        cargas_sao = 0
        cargas_dash = 0
        enemigos_n1, items_n1, plataformas_n1, monedas_n1 = crear_mundo_n1()
        enemigos_sub, items_sub, plataformas_sub, monedas_sub = crear_submundo()
        enemigos_n2, items_n2, plataformas_n2, monedas_n2 = crear_mundo_n2()
        enemigos_boss, items_boss, plataformas_boss, monedas_boss = crear_arena_boss()
        jugador.topleft = (110, suelo_y - 120)
        camara_x = 0
        camara_y = 0.0
        estado = "titulo" if estado == "final_cumple" else "jugando"
        if estado == "jugando":
            poner_musica("bgm")
        return
    if mundo == "boss":
        enemigos_boss, items_boss, plataformas_boss, monedas_boss = crear_arena_boss()
        boss_supply_cd = 420
        boss_intro = 60
        jugador.topleft = (120, suelo_y - 110)
        cargas_sao = max(cargas_sao, 2)
        cargas_dash = max(cargas_dash, 1)
        camara_x = 0
        camara_y = 0.0
        estado = "jugando"
        poner_musica("bgm_boss")
        return
    if mundo == "nivel2":
        enemigos_n2, items_n2, plataformas_n2, monedas_n2 = crear_mundo_n2()
        jugador.topleft = (2335, suelo_y - 110) if cp_n2_activo else (110, suelo_y - 120)
        derrotados_n2 = cp_n2_kills if cp_n2_activo else 0
        camara_x = max(0, min(ANCHO_N2 - ANCHO, jugador.centerx - ANCHO // 3))
        camara_y = 0.0
        estado = "jugando"
        poner_musica("bgm_sub")
        return
    mundo = "nivel1"
    if not cp_n1_activo:
        puntos = 0
        monedas_rec = 0
        danos_recibidos = 0
        moneda_grande_tomada = False
        cueva_descubierta = False
        escudo = False
        cargas_sao = 0
        cargas_dash = 0
    jugador.topleft = (2940, suelo_y - 110) if cp_n1_activo else (110, suelo_y - 120)
    derrotados_n1 = cp_n1_kills if cp_n1_activo else 0
    enemigos_n1, items_n1, plataformas_n1, monedas_n1 = crear_mundo_n1()
    camara_x = max(0, min(ANCHO_N1 - ANCHO, jugador.centerx - ANCHO // 3))
    camara_y = 0.0
    estado = "jugando"
    poner_musica("bgm")

def actualizar_jefe(e, dist_x, es_jenz):
    global shake
    if not e["fase2"] and e["hp"] <= e["max_hp"] // 2:
        e["fase2"] = True
        shake = 12
        tocar("power")
        crear_chispas(e["rect"].centerx, e["rect"].centery, ORO if es_jenz else MORADO, 26)
        txt_f2 = "¡JENZ FASE 2: FURIA SOMBRÍA!" if es_jenz else "FASE 2: FURIA CRISTALINA!"
        agregar_texto(e["rect"].centerx, e["rect"].top - 24, txt_f2, ORO if es_jenz else MORADO)
        cx_drop = ANCHO_BOSS // 2 if es_jenz else 1380
        drops.append({"rect": pygame.Rect(cx_drop, suelo_y - 34, 28, 28), "vida": 700})
    en_arena = True if es_jenz else (jugador.centerx > 920)
    f2 = e["fase2"]
    st_g = e["estado_ai"]
    if not en_arena:
        e["rect"].x += e["vel"]
        e["dir_ai"] = 1 if e["vel"] >= 0 else -1
    elif st_g == "patrulla":
        e["dir_ai"] = 1 if dist_x >= 0 else -1
        vel_g = (4.5 if f2 else 3.5) if es_jenz else (4.0 if f2 else 3.2)
        if abs(dist_x) > 80:
            e["rect"].x += vel_g * e["dir_ai"]
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            ciclo_n = 5 if (es_jenz and f2) else (4 if es_jenz else 3)
            elec = e["turno_atk"] % ciclo_n
            e["turno_atk"] += 1
            if elec == 0:
                e["estado_ai"] = "carga_dash"
                e["timer_ai"] = 20 if f2 else 26
                tocar("power")
            elif elec == 1:
                e["estado_ai"] = "carga_salto"
                e["timer_ai"] = 15 if f2 else 20
            elif elec == 2:
                e["estado_ai"] = "rafaga"
                e["timer_ai"] = 18
            elif elec == 3:
                e["estado_ai"] = "tele_out"
                e["timer_ai"] = 18
                tocar("tele")
                crear_chispas(e["rect"].centerx, e["rect"].centery, MORADO, 18)
                crear_onda(e["rect"].centerx, e["rect"].centery, CARMESI, 72, 6)
            else:
                e["estado_ai"] = "lluvia"
                e["timer_ai"] = 48
                tocar("trueno")
                crear_onda(e["rect"].centerx, e["rect"].centery, ORO, 90, 6)
                for k_r in range(5):
                    rx_av = max(90, min(ANCHO_BOSS - 90, jugador.centerx + (k_r - 2) * 175 + random.randint(-35, 35)))
                    avisos_rayo.append([rx_av, 34])
    elif st_g == "carga_dash":
        e["dir_ai"] = 1 if dist_x >= 0 else -1
        e["alerta"] = True
        if t_global % 4 == 0:
            crear_chispas(e["rect"].centerx, e["rect"].centery, FUEGO, 2)
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            e["estado_ai"] = "dash"
            e["timer_ai"] = 24 if es_jenz else 22
            tocar("dash")
    elif st_g == "dash":
        e["alerta"] = True
        vel_d = (14.0 if f2 else 11.5) if es_jenz else (12.5 if f2 else 10.5)
        e["rect"].x += vel_d * e["dir_ai"]
        if t_global % 2 == 0:
            c_es_b = CARMESI if es_jenz else (MORADO if f2 else TURQUESA)
            estelas.append([e["rect"].centerx, e["rect"].centery, 12, c_es_b])
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0 or e["rect"].left <= e["min_x"] + 8 or e["rect"].right >= e["max_x"] - 8:
            e["estado_ai"] = "pausa"
            e["timer_ai"] = 20 if f2 else 28
    elif st_g == "carga_salto":
        e["dir_ai"] = 1 if dist_x >= 0 else -1
        e["alerta"] = True
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            e["estado_ai"] = "salto"
            e["vy"] = -21.5 if f2 else -19.0
            e["vx_salto"] = max(-7.5, min(7.5, dist_x / 34.0))
            tocar("salto")
    elif st_g == "salto":
        e["alerta"] = True
        e["vy"] += 1.0
        e["rect"].x += e["vx_salto"]
        e["rect"].y += int(e["vy"])
        if e["rect"].y >= e["base_y"]:
            e["rect"].y = e["base_y"]
            e["vy"] = 0
            shake = 10
            tocar("slam")
            crear_chispas(e["rect"].centerx, e["rect"].bottom, CARMESI if es_jenz else TURQUESA, 18)
            crear_onda(e["rect"].centerx, e["rect"].bottom - 6, CARMESI if es_jenz else TURQUESA, 95, 7)
            vel_w = (9.0 if f2 else 7.2) if es_jenz else (8.4 if f2 else 6.8)
            c_onda = "onda_jenz" if es_jenz else "onda"
            balas_enemigas.append({"x": float(e["rect"].centerx - 24), "y": float(suelo_y - 16), "vx": -vel_w, "vy": 0.0, "vida": 100, "col": c_onda})
            balas_enemigas.append({"x": float(e["rect"].centerx + 24), "y": float(suelo_y - 16), "vx": vel_w, "vy": 0.0, "vida": 100, "col": c_onda})
            e["estado_ai"] = "pausa"
            e["timer_ai"] = 22 if f2 else 30
    elif st_g == "rafaga":
        e["dir_ai"] = 1 if dist_x >= 0 else -1
        e["timer_ai"] -= 1
        if e["timer_ai"] == 8:
            ang_b = math.atan2(jugador.centery - e["rect"].centery, jugador.centerx - e["rect"].centerx)
            if es_jenz:
                angs = [ang_b - 0.34, ang_b - 0.17, ang_b, ang_b + 0.17, ang_b + 0.34] if f2 else [ang_b - 0.22, ang_b, ang_b + 0.22]
            else:
                angs = [ang_b - 0.24, ang_b, ang_b + 0.24] if f2 else [ang_b - 0.14, ang_b + 0.14]
            vel_o = 6.8 if f2 else 6.0
            c_bal = "jenz" if es_jenz else "cristal"
            for ag in angs:
                balas_enemigas.append({"x": float(e["rect"].centerx), "y": float(e["rect"].centery - 10), "vx": math.cos(ag) * vel_o, "vy": math.sin(ag) * vel_o, "vida": 130, "col": c_bal})
            tocar("espada")
        if e["timer_ai"] <= 0:
            e["estado_ai"] = "pausa"
            e["timer_ai"] = 20 if f2 else 28
    elif st_g == "tele_out":
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            dest_x = jugador.centerx + (-210 if jugador.centerx > ANCHO_BOSS // 2 else 210)
            dest_x = max(e["min_x"] + 20, min(e["max_x"] - e["rect"].width - 20, dest_x))
            e["rect"].x = int(dest_x)
            e["dir_ai"] = 1 if jugador.centerx >= e["rect"].centerx else -1
            e["estado_ai"] = "tele_in"
            e["timer_ai"] = 16 if f2 else 22
            tocar("tele")
            crear_chispas(e["rect"].centerx, e["rect"].centery, CARMESI, 18)
            crear_onda(e["rect"].centerx, e["rect"].centery, ORO, 68, 6)
    elif st_g == "tele_in":
        e["dir_ai"] = 1 if dist_x >= 0 else -1
        e["alerta"] = True
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            e["estado_ai"] = "dash"
            e["timer_ai"] = 22
            tocar("dash")
    elif st_g == "lluvia":
        e["alerta"] = True
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            e["estado_ai"] = "pausa"
            e["timer_ai"] = 24
    elif st_g == "pausa":
        e["timer_ai"] -= 1
        if e["timer_ai"] <= 0:
            e["estado_ai"] = "patrulla"
            e["timer_ai"] = (30 if f2 else 46) if es_jenz else (36 if f2 else 52)

while jugando:
    t_global += 1
    izq_act = False
    der_act = False
    salto_act = False
    atk_act = False
    spin_act = False
    dash_act = False
    moviendo = False
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            jugando = False
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_ESCAPE, getattr(pygame, "K_AC_BACK", -1)):
                if estado == "jugando":
                    estado = "pausa"
                    dedos.clear()
                    tocar("moneda")
                elif estado == "pausa":
                    estado = "jugando"
                    tocar("moneda")
                elif estado == "titulo":
                    jugando = False
        if evento.type == pygame.FINGERDOWN:
            pos = (evento.x * ANCHO, evento.y * ALTO)
            if z_audio.collidepoint(pos):
                alternar_sonido()
                continue
            if estado == "titulo":
                estado = "jugando"
                mostrar_zona("NIVEL 1: VALLE DEL CREPÚSCULO", "Vence enemigos y descubre los secretos", 135)
                poner_musica("bgm")
                tocar("power")
                continue
            if estado == "jugando" and z_pausa.collidepoint(pos):
                estado = "pausa"
                dedos.clear()
                tocar("moneda")
                continue
            if estado == "pausa":
                if z_pausa.collidepoint(pos) or btn_cont.collidepoint(pos):
                    estado = "jugando"
                    tocar("moneda")
                elif btn_reini.collidepoint(pos):
                    reiniciar_partida(True)
                continue
            if estado == "nivel1_ok":
                if pausa_victoria == 0:
                    vidas = MAX_VIDAS
                    cambiar_mundo("nivel2", 110, suelo_y - 120)
                continue
            if estado == "final_cumple":
                if pausa_victoria == 0:
                    reiniciar_partida(True)
                continue
            if estado == "gameover":
                reiniciar_partida(False)
                continue
            dedos[evento.finger_id] = pos
            if cargas_dash > 0 and z_dash.collidepoint(pos) and tiempo_dash == 0:
                if cd_dash == 0:
                    activar_dash_espada()
                elif cd_dash > 28:
                    tocar("dano")
                    agregar_texto(jugador.centerx, jugador.top - 14, "RECARGANDO DASH!", ORO)
                continue
            if z_salto.collidepoint(pos) and tiempo_dash == 0:
                if not ejecutar_salto():
                    buffer_salto = 7
            if z_spin.collidepoint(pos) and cd_spin == 0 and tiempo_dash == 0:
                tiempo_spin = 20
                cd_spin = 105
                shake = 4
                tocar("spin")
                crear_chispas(jugador.centerx, jugador.centery, VERDE_BETIS, 12)
                agregar_texto(jugador.centerx, jugador.top - 12, "VUELTA GOAT!", VERDE_BETIS)
            if z_espada.collidepoint(pos) and cooldown == 0 and tiempo_spin == 0 and tiempo_dash == 0:
                if not en_suelo and invuln < 55 and (puede_smash or tiempo_aire > 12):
                    smash = True
                    vel_y = 24
                    tiempo_espada = 14
                    cooldown = 24
                    atk_sao = False
                    tocar("espada")
                else:
                    tiempo_espada = 14
                    cooldown = 19
                    if cargas_sao > 0:
                        cargas_sao -= 1
                        atk_sao = True
                        shake = 4
                        tocar("sao")
                        crear_chispas(jugador.centerx + mirando * 45, jugador.centery, TURQUESA, 10)
                    else:
                        atk_sao = False
                        tocar("espada")
        if evento.type == pygame.FINGERMOTION:
            if estado == "jugando":
                dedos[evento.finger_id] = (evento.x * ANCHO, evento.y * ALTO)
        if evento.type == pygame.FINGERUP:
            dedos.pop(evento.finger_id, None)

    if estado == "titulo":
        if random.random() < 0.025 and len(fugaces) < 3:
            fugaces.append([float(random.randint(120, ANCHO)), float(random.randint(15, 130)), -9.0, 3.2, 26])
        for fg in fugaces[:]:
            fg[0] += fg[2]
            fg[1] += fg[3]
            fg[4] -= 1
            if fg[4] <= 0:
                fugaces.remove(fg)
    if estado in ("nivel1_ok", "final_cumple"):
        if pausa_victoria > 0:
            pausa_victoria -= 1
        if len(confeti) < 65:
            confeti.append([random.randint(0, ANCHO), random.randint(-40, 0), random.uniform(-1.6, 1.6), random.uniform(2.5, 5.5), random.choice([ORO, TURQUESA, MORADO, ROSA, VERDE_BETIS])])
        for cf in confeti:
            cf[0] += cf[2]
            cf[1] += cf[3]
            if cf[1] > ALTO + 20:
                cf[0] = random.randint(0, ANCHO)
                cf[1] = random.randint(-30, -5)
        if estado == "final_cumple":
            if t_global % 28 == 0:
                fx_fw = random.randint(90, ANCHO - 90)
                fy_fw = random.randint(60, ALTO // 2)
                c_fw = random.choice([ORO, TURQUESA, CARMESI, MORADO, VERDE_BETIS])
                for _ in range(18):
                    ang_fw = random.uniform(0, 6.28)
                    vel_fw = random.uniform(2.0, 6.5)
                    particulas.append([fx_fw, fy_fw, math.cos(ang_fw) * vel_fw, math.sin(ang_fw) * vel_fw, random.randint(24, 38), c_fw, random.randint(3, 6)])
            for pt in particulas[:]:
                pt[0] += pt[2]
                pt[1] += pt[3]
                pt[3] += 0.08
                pt[4] -= 1
                if pt[4] <= 0:
                    particulas.remove(pt)

    if estado == "jugando":
        if shake > 0:
            shake -= 1
        if aviso_portal > 0:
            aviso_portal -= 1
        if muro_hit > 0:
            muro_hit -= 1
        if monolito_hit > 0:
            monolito_hit -= 1
        if cd_warp > 0:
            cd_warp -= 1
        if flash_trans > 0:
            flash_trans -= 1
        if saliendo_cueva > 0:
            saliendo_cueva -= 1
        if buffer_salto > 0:
            buffer_salto -= 1
        if cueva_resorte["timer"] > 0:
            cueva_resorte["timer"] -= 1
        if squash_j > 0:
            squash_j -= 1
        if zona_timer > 0:
            zona_timer -= 1
        if mundo == "boss" and enemigos_boss:
            hp_real = enemigos_boss[0]["hp"]
            if hp_boss_vis > hp_real:
                hp_boss_vis = max(float(hp_real), hp_boss_vis - 0.14)
        if rayo_boss > 0:
            rayo_boss -= 1
        elif mundo == "boss" and any(e["tipo"] == "jenz" and e["fase2"] for e in enemigos_boss) and random.random() < 0.008:
            rayo_boss = 7
        for od in ondas_fx[:]:
            od[2] += od[5]
            if od[2] >= od[3]:
                ondas_fx.remove(od)
        for av_r in avisos_rayo[:]:
            av_r[1] -= 1
            if av_r[1] <= 0:
                balas_enemigas.append({"x": float(av_r[0]), "y": 10.0, "vx": 0.0, "vy": 12.5, "vida": 70, "col": "jenz"})
                crear_chispas(av_r[0], 24, CARMESI, 8)
                avisos_rayo.remove(av_r)
        if boss_muerte > 0:
            boss_muerte -= 1
            if boss_muerte % 10 == 0 and enemigos_boss:
                ej = enemigos_boss[0]
                shake = 8
                tocar("hit")
                rx_ex = ej["rect"].centerx + random.randint(-45, 45)
                ry_ex = ej["rect"].centery + random.randint(-55, 55)
                crear_chispas(rx_ex, ry_ex, random.choice([ORO, CARMESI, TURQUESA]), 16)
                crear_onda(rx_ex, ry_ex, ORO, 85, 7)
            for pt in particulas[:]:
                pt[0] += pt[2]
                pt[1] += pt[3]
                pt[4] -= 1
                if pt[4] <= 0:
                    particulas.remove(pt)
            if boss_muerte == 0:
                enemigos_boss.clear()
                particulas.clear()
                confeti.clear()
                ondas_fx.clear()
                tocar("victoria")
                pausa_victoria = 300
                estado = "final_cumple"
                poner_musica("bgm_cumple")
            dibujar_todo()
            reloj.tick(60)
            continue
        if boss_intro > 0:
            boss_intro -= 1
            if enemigos_boss:
                ej = enemigos_boss[0]
                if ej["rect"].y < ej["base_y"]:
                    ej["rect"].y = min(ej["base_y"], ej["rect"].y + 18)
                    if ej["rect"].y == ej["base_y"]:
                        shake = 14
                        tocar("slam")
                        crear_chispas(ej["rect"].centerx, ej["rect"].bottom, CARMESI, 24)
                        crear_onda(ej["rect"].centerx, ej["rect"].bottom - 6, ORO, 130, 8)
            for pt in particulas[:]:
                pt[0] += pt[2]
                pt[1] += pt[3]
                pt[4] -= 1
                if pt[4] <= 0:
                    particulas.remove(pt)
            dibujar_todo()
            reloj.tick(60)
            continue
        if hitstop > 0:
            hitstop -= 1
            dibujar_todo()
            reloj.tick(60)
            continue

        suelos_act = obtener_suelos()
        plats_act = obtener_plats()
        enems_act = obtener_enems()
        items_act = obtener_items()
        mons_act = obtener_mons()
        lim_mundo = obtener_limite()

        if mundo == "boss":
            boss_supply_cd -= 1
            if boss_supply_cd <= 0 and len(items_boss) < 1:
                tipo_sup = "pokebola" if vidas <= 3 else random.choice(["sao", "dash"])
                pos_sup = random.choice([(242, suelo_y - 188), (ANCHO_BOSS - 282, suelo_y - 188), (ANCHO_BOSS // 2 - 20, suelo_y - 285)])
                items_boss.append({"rect": pygame.Rect(pos_sup[0], pos_sup[1], 40, 40), "tipo": tipo_sup})
                crear_chispas(pos_sup[0] + 20, pos_sup[1] + 20, TURQUESA, 10)
                boss_supply_cd = 600

        for pos in dedos.values():
            if z_izq.collidepoint(pos):
                izq_act = True
            if z_der.collidepoint(pos):
                der_act = True
            if z_salto.collidepoint(pos):
                salto_act = True
            if z_spin.collidepoint(pos):
                spin_act = True
            if cargas_dash > 0 and z_dash.collidepoint(pos):
                dash_act = True
            if z_espada.collidepoint(pos):
                atk_act = True
                if cooldown == 0 and tiempo_spin == 0 and tiempo_dash == 0:
                    if not en_suelo and invuln < 55 and (puede_smash or tiempo_aire > 12):
                        smash = True
                        vel_y = 24
                        tiempo_espada = 14
                        cooldown = 24
                        atk_sao = False
                        tocar("espada")
                    else:
                        tiempo_espada = 14
                        cooldown = 19
                        if cargas_sao > 0:
                            cargas_sao -= 1
                            atk_sao = True
                            shake = 4
                            tocar("sao")
                            crear_chispas(jugador.centerx + mirando * 45, jugador.centery, TURQUESA, 10)
                        else:
                            atk_sao = False
                            tocar("espada")
        for p in plats_act:
            p["dx"] = 0
            if p["tipo"] == "movil":
                ant_x = p["rect"].x
                p["rect"].x += p["vel"]
                if p["rect"].left <= p["min_x"]:
                    p["vel"] = abs(p["vel"])
                if p["rect"].right >= p["max_x"]:
                    p["vel"] = -abs(p["vel"])
                p["dx"] = p["rect"].x - ant_x
            elif p["tipo"] == "fragil":
                if p["tocada"] and not p["caida"]:
                    p["timer"] += 1
                    if p["timer"] >= 28:
                        p["caida"] = True
                elif p["caida"]:
                    p["rect"].y += 14
                    p["respawn"] += 1
                    if p["respawn"] >= 145:
                        p["rect"].y = p["orig_y"]
                        p["tocada"] = False
                        p["caida"] = False
                        p["timer"] = 0
                        p["respawn"] = 0
            elif p["tipo"] == "resorte" and p["timer"] > 0:
                p["timer"] -= 1
        dx_jug = 0
        if tiempo_dash > 0:
            tiempo_dash -= 1
            dx_jug = dash_dir * 23
            moviendo = True
            estelas.append([jugador.centerx, jugador.centery, 12, CARMESI if tiempo_dash % 2 == 0 else TURQUESA])
            if t_global % 2 == 0:
                crear_chispas(jugador.centerx - dash_dir * 20, jugador.centery, ORO, 2)
        else:
            if izq_act and not der_act:
                dx_jug = -vel_x
                mirando = -1
                moviendo = True
            elif der_act and not izq_act:
                dx_jug = vel_x
                mirando = 1
                moviendo = True
            if tiempo_spin > 0:
                tiempo_spin -= 1
                dx_jug += mirando * 7
                moviendo = True
                if t_global % 3 == 0:
                    crear_chispas(jugador.centerx, jugador.centery, ORO, 2)
                    estelas.append([jugador.centerx, jugador.centery, 11, VERDE_BETIS])
        pasos_x = 3 if abs(dx_jug) > 12 else 1
        step_x = dx_jug / pasos_x
        for _ in range(pasos_x):
            jugador.x += round(step_x)
            for idx_s, s in enumerate(suelos_act):
                if mundo == "nivel1" and idx_s == 2:
                    en_zona_cueva = (jugador.bottom >= suelo_y + 104 and jugador.bottom <= suelo_y + 216 and jugador.left < 2948)
                    en_chimenea = (saliendo_cueva > 0 and jugador.left >= 2835 and jugador.right <= 2955)
                    if en_zona_cueva or en_chimenea:
                        continue
                if jugador.colliderect(s) and jugador.bottom > s.top + 24:
                    if dx_jug > 0:
                        jugador.right = s.left
                    elif dx_jug < 0:
                        jugador.left = s.right
            if mundo == "nivel1":
                if jugador.colliderect(cueva_pared_der) and jugador.top > suelo_y + 12:
                    if dx_jug > 0:
                        jugador.right = cueva_pared_der.left
                if muro_hp > 0 and jugador.colliderect(muro_secreto):
                    if dx_jug > 0:
                        jugador.right = muro_secreto.left
                    elif dx_jug < 0:
                        jugador.left = muro_secreto.right
                if jugador.colliderect(pared_fondo_ruina):
                    if dx_jug > 0:
                        jugador.right = pared_fondo_ruina.left
                    elif dx_jug < 0:
                        jugador.left = pared_fondo_ruina.right
            elif mundo == "nivel2":
                if monolito_hp > 0 and jugador.colliderect(monolito_n2):
                    if dx_jug > 0:
                        jugador.right = monolito_n2.left
                    elif dx_jug < 0:
                        jugador.left = monolito_n2.right
        if cd_spin > 0:
            cd_spin -= 1
        if cd_dash > 0:
            cd_dash -= 1
        if dash_reset > 0:
            dash_reset -= 1
            if dash_reset == 0:
                dash_seguidos = 0
        if tiempo_espada > 0:
            tiempo_espada -= 1
            if tiempo_espada == 0:
                atk_sao = False
        if cooldown > 0:
            cooldown -= 1
        if onda_smash > 0:
            onda_smash -= 1
        if invuln > 0:
            invuln -= 1
        if timer_combo > 0:
            timer_combo -= 1
            if timer_combo == 0:
                combo = 0
        if tiempo_dash == 0:
            vel_y += gravedad
            jugador.y += vel_y
        if smash and t_global % 2 == 0:
            estelas.append([jugador.centerx, jugador.centery, 10, ORO])
        estaba_suelo = en_suelo
        if en_suelo and moviendo and t_global % 9 == 0:
            crear_polvo(jugador.centerx - mirando * 16, jugador.bottom - 2, PASTO_N2_CL if mundo == "nivel2" else (215, 205, 190), 2)
        en_suelo = False
        for s in suelos_act:
            if jugador.colliderect(s) and vel_y >= 0 and jugador.bottom <= s.top + 36:
                jugador.bottom = s.top
                vel_y = 0
                en_suelo = True
                puede_smash = False
                tiempo_aire = 0
                saltos = 2
                if smash:
                    smash = False
                    onda_smash = 14
                    shake = 7
                    tocar("hit")
                    crear_chispas(jugador.centerx, jugador.bottom, ORO, 14)
        if mundo == "nivel1":
            if jugador.colliderect(cueva_piso) and vel_y >= 0 and jugador.bottom <= cueva_piso.top + 32:
                jugador.bottom = cueva_piso.top
                vel_y = 0
                en_suelo = True
                puede_smash = False
                tiempo_aire = 0
                saltos = 2
                if smash:
                    smash = False
                    onda_smash = 14
                    shake = 7
                    tocar("hit")
            if jugador.colliderect(cueva_techo) and vel_y < 0 and jugador.top >= cueva_techo.top - 10:
                jugador.top = cueva_techo.bottom
                vel_y = 0
            rs_c = cueva_resorte["rect"]
            if jugador.colliderect(rs_c) and vel_y >= 0 and jugador.bottom <= rs_c.top + 34:
                jugador.bottom = rs_c.top
                vel_y = -27
                en_suelo = False
                puede_smash = True
                tiempo_aire = 0
                saltos = 1
                smash = False
                saliendo_cueva = 34
                cueva_resorte["timer"] = 14
                tocar("resorte")
                crear_chispas(rs_c.centerx, rs_c.top, TURQUESA, 14)
        for p in plats_act:
            if p["caida"]:
                continue
            r = p["rect"]
            if jugador.colliderect(r) and vel_y >= 0 and jugador.bottom <= r.top + 34:
                jugador.bottom = r.top
                if p["tipo"] == "resorte":
                    vel_y = -29
                    en_suelo = False
                    puede_smash = True
                    tiempo_aire = 0
                    saltos = 1
                    smash = False
                    p["timer"] = 14
                    tocar("resorte")
                    crear_chispas(r.centerx, r.top, ORO, 12)
                else:
                    vel_y = 0
                    en_suelo = True
                    puede_smash = False
                    tiempo_aire = 0
                    saltos = 2
                    if p["tipo"] == "movil":
                        jugador.x += p["dx"]
                    elif p["tipo"] == "fragil":
                        p["tocada"] = True
                    if smash:
                        smash = False
                        onda_smash = 14
                        shake = 7
                        tocar("hit")
                        crear_chispas(jugador.centerx, jugador.bottom, ORO, 14)
        if en_suelo:
            if not estaba_suelo:
                squash_j = 5
                crear_polvo(jugador.centerx, jugador.bottom - 2, (220, 210, 195), 5)
            coyote = 6
            if buffer_salto > 0 and tiempo_dash == 0:
                ejecutar_salto()
        else:
            if coyote > 0:
                coyote -= 1
            if tiempo_dash == 0:
                tiempo_aire += 1
        if jugador.left < 0:
            jugador.left = 0
        if jugador.right > lim_mundo:
            jugador.right = lim_mundo
        if mundo == "nivel1":
            en_cueva = jugador.colliderect(cueva_rect)
            if en_cueva and not cueva_descubierta:
                cueva_descubierta = True
                tocar("secreto")
                shake = 6
                crear_chispas(jugador.centerx, jugador.centery, ORO, 16)
                agregar_texto(jugador.centerx, jugador.top - 16, "CUEVA SECRETA!", ORO)
        else:
            en_cueva = False
        camara_x = max(0, min(lim_mundo - ANCHO, jugador.centerx - ANCHO // 3))
        if en_cueva:
            obj_cy = 102.0
        else:
            obj_cy = min(0.0, max(-240.0, jugador.centery - ALTO * 0.46))
        camara_y += (obj_cy - camara_y) * 0.14
        hitbox_atk = None
        dano = 1
        largo = 152 if atk_sao else 102
        if tiempo_dash > 0:
            hitbox_atk = jugador.inflate(56, 20)
            dano = 3
        elif tiempo_spin > 0:
            hitbox_atk = pygame.Rect(jugador.centerx - 105, jugador.y - 5, 210, 96)
            dano = 2
        elif smash or onda_smash > 0:
            hitbox_atk = pygame.Rect(jugador.centerx - 115, jugador.bottom - 42, 230, 62)
            dano = 2
        elif tiempo_espada > 0:
            hx = jugador.centerx if mirando == 1 else jugador.centerx - largo - 20
            hitbox_atk = pygame.Rect(hx, jugador.y - 10, largo + 20, 100)
            dano = 3 if atk_sao else 1

        if mundo == "nivel1":
            if not cp_n1_activo and jugador.colliderect(checkpoint_n1):
                cp_n1_activo = True
                cp_n1_kills = derrotados_n1
                tocar("power")
                crear_chispas(checkpoint_n1.centerx, checkpoint_n1.y + 25, ORO, 18)
                agregar_texto(checkpoint_n1.centerx, checkpoint_n1.top - 15, "CHECKPOINT!", ORO)
            if (en_cueva or cueva_descubierta) and (not moneda_grande_tomada) and jugador.colliderect(moneda_grande_rect):
                moneda_grande_tomada = True
                puntos += 500
                monedas_rec += 15
                shake = 7
                tocar("moneda_g")
                crear_chispas(moneda_grande_rect.centerx, moneda_grande_rect.centery, ORO, 24)
                crear_chispas(moneda_grande_rect.centerx, moneda_grande_rect.centery, SOL_INT, 14)
                agregar_texto(moneda_grande_rect.centerx, moneda_grande_rect.top - 16, "MONEDA GRANDE! +500 PTS", ORO)
            if en_cueva and estado_pinchos_cueva() == "activos" and invuln == 0 and tiempo_dash == 0 and jugador.colliderect(cueva_pinchos):
                recibir_dano(1, -18, -9, ROJO)
            if muro_hp > 0 and muro_hit == 0 and hitbox_atk and hitbox_atk.colliderect(muro_secreto):
                muro_hp -= 3 if tiempo_dash > 0 else 1
                muro_hit = 18
                shake = 6
                crear_chispas(muro_secreto.centerx, muro_secreto.centery, PIEDRA, 12)
                if muro_hp <= 0:
                    tocar("secreto")
                    shake = 10
                    crear_chispas(muro_secreto.centerx, muro_secreto.centery, TURQUESA, 22)
                    agregar_texto(muro_secreto.centerx, muro_secreto.top - 16, "PASADIZO SECRETO!", TURQUESA)
                else:
                    tocar("hit")
                    agregar_texto(muro_secreto.centerx, muro_secreto.top - 12, "CRACK!", ORO)
            if muro_hp <= 0 and cd_warp == 0 and jugador.colliderect(entrada_sub):
                cambiar_mundo("submundo", 150, suelo_y - 100)
                continue
            for sp in pinchos_n1:
                if invuln == 0 and tiempo_dash == 0 and jugador.colliderect(sp):
                    recibir_dano(1, 0, -11, ROJO)
            for f in fuegos_n1:
                fy = f["base_y"] - max(0.0, math.sin(t_global * f["vel"] + f["fase"])) * f["altura"]
                fr = pygame.Rect(f["x"] - 16, int(fy) - 16, 32, 32)
                if invuln == 0 and tiempo_dash == 0 and jugador.colliderect(fr):
                    recibir_dano(1, 0, -8, FUEGO)
        elif mundo == "submundo":
            guardian_vivo = any(e["tipo"] == "guardian" for e in enemigos_sub)
            if cd_warp == 0 and jugador.colliderect(portal_sub_inicio):
                cambiar_mundo("nivel1", 1695, suelo_y - 95)
                continue
            if not guardian_vivo and cd_warp == 0 and jugador.colliderect(portal_sub_fin):
                cambiar_mundo("nivel1", 1695, suelo_y - 95)
                continue
            if not cofre_abierto and not guardian_vivo and jugador.colliderect(cofre_sub):
                cofre_abierto = True
                vidas = MAX_VIDAS
                escudo = True
                cargas_sao += 6
                cargas_dash += 3
                monedas_rec += 20
                puntos += 300
                shake = 8
                tocar("secreto")
                crear_chispas(cofre_sub.centerx, cofre_sub.centery, ORO, 24)
                crear_chispas(cofre_sub.centerx, cofre_sub.centery, TURQUESA, 16)
                agregar_texto(cofre_sub.centerx, cofre_sub.top - 18, "TESORO LEGENDARIO! ESCUDO + SAO + DASH", TURQUESA)
        elif mundo == "nivel2":
            if monolito_hp > 0 and monolito_hit == 0 and hitbox_atk and hitbox_atk.colliderect(monolito_n2):
                monolito_hp -= 3 if tiempo_dash > 0 else 1
                monolito_hit = 18
                shake = 6
                crear_chispas(monolito_n2.centerx, monolito_n2.centery, MORADO, 12)
                if monolito_hp <= 0:
                    tocar("secreto")
                    shake = 10
                    crear_chispas(monolito_n2.centerx, monolito_n2.centery, TURQUESA, 22)
                    crear_onda(monolito_n2.centerx, monolito_n2.centery, TURQUESA, 85, 6)
                    agregar_texto(monolito_n2.centerx, monolito_n2.top - 16, "¡SECRETO REVELADO!", TURQUESA)
                else:
                    tocar("hit")
                    agregar_texto(monolito_n2.centerx, monolito_n2.top - 12, "CRACK!", MORADO)
            if monolito_hp <= 0 and (not gema_lunar_tomada) and jugador.colliderect(gema_lunar_rect):
                gema_lunar_tomada = True
                puntos += 500
                monedas_rec += 15
                vidas = min(MAX_VIDAS, vidas + 2)
                escudo = True
                cargas_sao += 2
                cargas_dash += 2
                shake = 8
                tocar("secreto")
                crear_chispas(gema_lunar_rect.centerx, gema_lunar_rect.centery, TURQUESA, 22)
                crear_chispas(gema_lunar_rect.centerx, gema_lunar_rect.centery, ORO, 14)
                crear_onda(gema_lunar_rect.centerx, gema_lunar_rect.centery, TURQUESA, 95, 7)
                agregar_texto(gema_lunar_rect.centerx, gema_lunar_rect.top - 16, "¡RELIQUIA LUNAR! +500 PTS", TURQUESA)
            if not cp_n2_activo and jugador.colliderect(checkpoint_n2):
                cp_n2_activo = True
                cp_n2_kills = derrotados_n2
                tocar("power")
                crear_chispas(checkpoint_n2.centerx, checkpoint_n2.y + 25, ORO, 18)
                agregar_texto(checkpoint_n2.centerx, checkpoint_n2.top - 15, "CHECKPOINT NOCTURNO!", ORO)
            for sp in pinchos_n2:
                if invuln == 0 and tiempo_dash == 0 and jugador.colliderect(sp):
                    recibir_dano(1, 0, -11, ROJO)
            for f in fuegos_n2:
                fy = f["base_y"] - max(0.0, math.sin(t_global * f["vel"] + f["fase"])) * f["altura"]
                fr = pygame.Rect(f["x"] - 16, int(fy) - 16, 32, 32)
                if invuln == 0 and tiempo_dash == 0 and jugador.colliderect(fr):
                    recibir_dano(1, 0, -8, MORADO)

        for b in balas_enemigas[:]:
            b["x"] += b["vx"]
            b["y"] += b["vy"]
            b["vida"] -= 1
            br = pygame.Rect(int(b["x"]) - 12, int(b["y"]) - 12, 24, 24)
            if hitbox_atk and hitbox_atk.colliderect(br):
                tocar("moneda")
                crear_chispas(b["x"], b["y"], TURQUESA, 8)
                crear_onda(b["x"], b["y"], TURQUESA, 48, 5)
                agregar_texto(b["x"], b["y"] - 14, "¡BLOQUEO!", TURQUESA)
                balas_enemigas.remove(b)
                continue
            if invuln == 0 and tiempo_spin == 0 and tiempo_dash == 0 and jugador.colliderect(br):
                recibir_dano(1, -20 if jugador.centerx < b["x"] else 20, -6, MORADO)
                balas_enemigas.remove(b)
                continue
            if b["vida"] <= 0:
                balas_enemigas.remove(b)

        for e in enems_act:
            dist_x = jugador.centerx - e["rect"].centerx
            dist_y = abs(jugador.centery - e["rect"].centery)
            e["alerta"] = False
            if e["tipo"] in ("guardian", "jenz"):
                actualizar_jefe(e, dist_x, e["tipo"] == "jenz")
            elif e["tipo"] == "caballero":
                if e["pausa"] > 0:
                    e["pausa"] -= 1
                elif abs(dist_x) < 235 and dist_y < 90:
                    e["alerta"] = True
                    paso_c = 4.5 if dist_x > 0 else -4.5
                    e["vel"] = 2.9 if dist_x > 0 else -2.9
                    e["rect"].x += paso_c
                else:
                    e["rect"].x += e["vel"]
            elif e["tipo"] == "sombra":
                e["rect"].x += e["vel"]
                if e["cd"] > 0:
                    e["cd"] -= 1
                if e["rect"].y == e["base_y"] and e["cd"] == 0 and abs(dist_x) < 250 and dist_y < 110:
                    e["vy"] = -12
                    e["vel"] = 4.5 if dist_x > 0 else -4.5
                    e["cd"] = 90
                if e["vy"] != 0 or e["rect"].y < e["base_y"]:
                    e["vy"] += 1
                    e["rect"].y += int(e["vy"])
                    if e["rect"].y >= e["base_y"]:
                        e["rect"].y = e["base_y"]
                        e["vy"] = 0
            else:
                e["rect"].x += e["vel"]
                e["rect"].y = e["base_y"] + int(math.sin(t_global * 0.08 + e["fase"]) * 34)
                if e["cd"] > 0:
                    e["cd"] -= 1
                if e["cd"] == 0 and abs(dist_x) < 420 and dist_y < 250:
                    ang_b = math.atan2(jugador.centery - e["rect"].centery, jugador.centerx - e["rect"].centerx)
                    balas_enemigas.append({"x": float(e["rect"].centerx), "y": float(e["rect"].centery), "vx": math.cos(ang_b) * 5.4, "vy": math.sin(ang_b) * 5.4, "vida": 115, "col": "morado"})
                    e["cd"] = 145
            if e["rect"].left <= e["min_x"]:
                e["rect"].left = e["min_x"]
                e["vel"] = abs(e["vel"])
            if e["rect"].right >= e["max_x"]:
                e["rect"].right = e["max_x"]
                e["vel"] = -abs(e["vel"])
            if e["hit"] > 0:
                e["hit"] -= 1
            en_tele = (e.get("estado_ai") == "tele_out")
            puede_golpear = (not en_tele) and ((id(e) not in dash_golpeados) if tiempo_dash > 0 else (e["hit"] == 0))
            if hitbox_atk and puede_golpear and hitbox_atk.colliderect(e["rect"]):
                e["hp"] -= dano
                e["hit"] = 22 if e["tipo"] == "jenz" else (15 if e["tipo"] == "guardian" else 16)
                combo += 1
                timer_combo = 160
                if e["tipo"] == "caballero":
                    e["pausa"] = 14
                if tiempo_dash > 0:
                    dash_golpeados.add(id(e))
                    cortes_dash.append([e["rect"].centerx, e["rect"].centery, 14])
                    tocar("sao")
                    crear_chispas(e["rect"].centerx, e["rect"].centery, CARMESI, 16)
                    agregar_texto(e["rect"].centerx, e["rect"].top - 12, "-" + str(dano) + " CORTE!", CARMESI)
                    hitstop = 2
                    shake = 7
                else:
                    emp_e = 10 if e["tipo"] in ("guardian", "jenz") else 34
                    e["rect"].x += emp_e if jugador.centerx < e["rect"].centerx else -emp_e
                    e["rect"].left = max(e["min_x"], e["rect"].left)
                    e["rect"].right = min(e["max_x"], e["rect"].right)
                    col_hit = TURQUESA if atk_sao else ORO
                    tocar("hit")
                    crear_chispas(e["rect"].centerx, e["rect"].centery, col_hit, 12)
                    crear_onda(e["rect"].centerx, e["rect"].centery, col_hit, 54 if atk_sao else 38, 5)
                    agregar_texto(e["rect"].centerx, e["rect"].top - 10, "-" + str(dano) + (" SAO!" if atk_sao else "!"), col_hit)
                    if atk_sao or e["hp"] <= 0:
                        hitstop = 3
                        shake = 6
                    else:
                        shake = 3
                if e["hp"] <= 0:
                    if e["tipo"] == "jenz":
                        e["hp"] = 1
                        puntos += 1000
                        shake = 16
                        boss_muerte = 105
                        balas_enemigas.clear()
                        avisos_rayo.clear()
                        tocar("slam")
                        crear_chispas(e["rect"].centerx, e["rect"].centery, ORO, 30)
                        crear_onda(e["rect"].centerx, e["rect"].centery, CARMESI, 120, 8)
                        agregar_texto(e["rect"].centerx, e["rect"].top - 24, "¡JENZ DERROTADO!", ORO)
                    elif e["tipo"] == "guardian":
                        puntos += 400
                        tocar("secreto")
                        shake = 12
                        crear_chispas(e["rect"].centerx, e["rect"].centery, TURQUESA, 28)
                        crear_chispas(e["rect"].centerx, e["rect"].centery, ORO, 18)
                        agregar_texto(e["rect"].centerx, e["rect"].top - 22, "¡GUARDIÁN VENCIDO! +400 PTS", ORO)
                        drops.append({"rect": pygame.Rect(e["rect"].centerx - 14, suelo_y - 34, 28, 28), "vida": 600})
                    else:
                        puntos += 100
                        if vidas <= 4 or random.random() < 0.45:
                            drops.append({"rect": pygame.Rect(e["rect"].centerx - 14, min(suelo_y - 34, e["rect"].bottom - 34), 28, 28), "vida": 480})
            if (not en_tele) and e["hp"] > 0 and invuln == 0 and not smash and tiempo_spin == 0 and tiempo_dash == 0 and jugador.colliderect(e["rect"]):
                recibir_dano(1, -28 if jugador.centerx < e["rect"].centerx else 28, -6, ROJO)

        if estado != "jugando":
            dibujar_todo()
            reloj.tick(60)
            continue

        antes = len(enems_act)
        if mundo == "submundo":
            antes_k = derrotados_n1
            enemigos_sub = [e for e in enemigos_sub if e["hp"] > 0]
            derrotados_n1 += (antes - len(enemigos_sub)) * 2
            if antes_k < META_KILLS_N1 and derrotados_n1 >= META_KILLS_N1:
                shake = 8
                tocar("power")
                agregar_texto(jugador.centerx, jugador.top - 26, "PORTAL DESBLOQUEADO!", TURQUESA)
        elif mundo == "nivel1":
            antes_k = derrotados_n1
            enemigos_n1 = [e for e in enemigos_n1 if e["hp"] > 0]
            derrotados_n1 += antes - len(enemigos_n1)
            if antes_k < META_KILLS_N1 and derrotados_n1 >= META_KILLS_N1:
                shake = 8
                tocar("power")
                crear_chispas(jugador.centerx, jugador.top, TURQUESA, 18)
                agregar_texto(jugador.centerx, jugador.top - 26, "PORTAL DESBLOQUEADO!", TURQUESA)
        elif mundo == "nivel2":
            antes_k = derrotados_n2
            enemigos_n2 = [e for e in enemigos_n2 if e["hp"] > 0]
            derrotados_n2 += antes - len(enemigos_n2)
            if antes_k < META_KILLS_N2 and derrotados_n2 >= META_KILLS_N2:
                shake = 8
                tocar("power")
                crear_chispas(jugador.centerx, jugador.top, ORO, 18)
                agregar_texto(jugador.centerx, jugador.top - 26, "¡PORTÓN DE JENZ ABIERTO!", ORO)
        elif mundo == "boss":
            enemigos_boss = [e for e in enemigos_boss if e["hp"] > 0]

        for m in mons_act[:]:
            if jugador.colliderect(m):
                monedas_rec += 1
                puntos += 25
                tocar("moneda")
                crear_chispas(m.centerx, m.centery, ORO, 6)
                mons_act.remove(m)
        for dr in drops[:]:
            dr["vida"] -= 1
            if jugador.colliderect(dr["rect"]):
                if vidas < MAX_VIDAS:
                    vidas += 1
                    tocar("cura")
                    crear_chispas(dr["rect"].centerx, dr["rect"].centery, ROSA, 10)
                    agregar_texto(dr["rect"].centerx, dr["rect"].top - 10, "+1 CORAZÓN!", ROSA)
                    drops.remove(dr)
                else:
                    monedas_rec += 2
                    puntos += 50
                    tocar("moneda")
                    agregar_texto(dr["rect"].centerx, dr["rect"].top - 10, "+50 PTS", ORO)
                    drops.remove(dr)
            elif dr["vida"] <= 0:
                drops.remove(dr)
        for it in items_act[:]:
            if jugador.colliderect(it["rect"]):
                if it["tipo"] == "sao":
                    cargas_sao += 4
                    tocar("power")
                    crear_chispas(it["rect"].centerx, it["rect"].centery, TURQUESA, 12)
                    agregar_texto(it["rect"].centerx, it["rect"].top - 10, "MODO SAO x4!", TURQUESA)
                    items_act.remove(it)
                elif it["tipo"] == "dash":
                    cargas_dash += 3
                    tocar("power")
                    crear_chispas(it["rect"].centerx, it["rect"].centery, CARMESI, 14)
                    agregar_texto(it["rect"].centerx, it["rect"].top - 10, "DASH ESPADA x3!", CARMESI)
                    items_act.remove(it)
                elif it["tipo"] == "pokebola" and vidas < MAX_VIDAS:
                    vidas = min(MAX_VIDAS, vidas + 2)
                    tocar("cura")
                    crear_chispas(it["rect"].centerx, it["rect"].centery, ROJO, 12)
                    agregar_texto(it["rect"].centerx, it["rect"].top - 10, "¡POKÉBOLA +2 VIDA!", ROJO)
                    items_act.remove(it)
        for pt in particulas[:]:
            pt[0] += pt[2]
            pt[1] += pt[3]
            pt[4] -= 1
            if pt[4] <= 0:
                particulas.remove(pt)
        for tf in textos_flotantes[:]:
            tf[1] -= 1.4
            tf[4] -= 1
            if tf[4] <= 0:
                textos_flotantes.remove(tf)
        for est in estelas[:]:
            est[2] -= 1
            if est[2] <= 0:
                estelas.remove(est)
        for ct in cortes_dash[:]:
            ct[2] -= 1
            if ct[2] <= 0:
                cortes_dash.remove(ct)
        if jugador.top > suelo_y + 255:
            if mundo == "submundo":
                invuln = 0
                recibir_dano(1, 0, 0, MORADO)
                if vidas <= 0:
                    causa_muerte = "¡CAÍSTE EN LA CRIPTA!"
                    estado = "gameover"
                else:
                    jugador.topleft = (150, suelo_y - 105)
                    vel_y = 0
                    camara_x = 0
            else:
                vidas = 0
                causa_muerte = "¡CAÍSTE AL VACÍO!"
                tocar("dano")
                estado = "gameover"
        elif vidas <= 0:
            causa_muerte = "DERROTADO"
            estado = "gameover"
        elif mundo == "nivel1" and jugador.colliderect(portal_n1):
            if derrotados_n1 >= META_KILLS_N1:
                tocar("victoria")
                confeti.clear()
                dedos.clear()
                pausa_victoria = 300
                estado = "nivel1_ok"
            elif aviso_portal == 0:
                aviso_portal = 65
                shake = 4
                tocar("dano")
                agregar_texto(portal_n1.centerx, portal_n1.top - 22, "¡VENCE " + str(META_KILLS_N1 - derrotados_n1) + " ENEMIGOS MÁS!", ROJO)
        elif mundo == "nivel2" and jugador.colliderect(portal_n2):
            if derrotados_n2 >= META_KILLS_N2:
                enemigos_boss, items_boss, plataformas_boss, monedas_boss = crear_arena_boss()
                vidas = MAX_VIDAS
                cambiar_mundo("boss", 120, suelo_y - 110)
            elif aviso_portal == 0:
                aviso_portal = 65
                shake = 4
                tocar("dano")
                agregar_texto(portal_n2.centerx, portal_n2.top - 22, "¡VENCE " + str(META_KILLS_N2 - derrotados_n2) + " ENEMIGOS MÁS!", ROJO)
    dibujar_todo()
    reloj.tick(60)

pygame.quit()
