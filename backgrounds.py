"""
backgrounds.py - Nạp ảnh nền cho menu và các màn chơi, vẽ sàn lát gạch, vật trang trí, hiệu ứng khí quyển.

Các file ảnh nằm trong  assets/backgrounds/  (tạo bằng  python make_backgrounds.py):
    menu.png         nền menu chính / màn khởi động (960x540)
    vista0..3.png    tranh phong cảnh từng màn (960x540): dùng cho màn giới thiệu và thẻ chọn màn
    floor0..3.png    ảnh sàn LÁT LIỀN (384x384): game lặp lại ảnh này phủ kín bản đồ
    props0..3.png    vật trang trí của màn: 4 kiểu xếp ngang, mỗi ô 160x160, gốc ở (80, 146)

Muốn dùng ảnh của bạn: chép đè lên file cùng tên, giữ nguyên kích thước. Riêng floor*.png phải liền mạch
(mép trái khớp mép phải, mép trên khớp mép dưới). Thiếu file nào thì game dùng hình vẽ cũ cho phần đó.
"""
import math
import os
import random

import pygame

W, H = 960, 540
TILE = 384
PROP_SIZE, PROP_FOOT, PROP_COUNT = 160, 146, 4
STAGE_COUNT = 4
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "backgrounds")

# màu viền tối quanh màn hình của từng màn
VIGNETTE = [(12, 6, 4), (4, 14, 10), (4, 10, 22), (12, 3, 24)]
SCALES = (0.78, 0.95, 1.12, 1.3)           # các cỡ vật trang trí được tạo sẵn


def _load(path, alpha=True):
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path)
        return img.convert_alpha() if alpha else img.convert()
    except pygame.error:
        return None


class BackgroundBank:
    def __init__(self, folder=DIR):
        self.folder = folder
        self.menu = None
        self.vista = {}
        self.floor = {}
        self.props = {}            # màn -> [[Surface theo từng cỡ] cho từng kiểu]
        self._vig = {}
        self._blob = {}
        self._amb = {}
        self._vcache = {}

    # ------------------------------------------------------------------
    def load(self):
        """Gọi SAU khi đã tạo cửa sổ (pygame.display.set_mode)."""
        p = lambda n: os.path.join(self.folder, n)
        self.menu = _load(p("menu.png"), alpha=False)
        for k in range(STAGE_COUNT):
            v = _load(p(f"vista{k}.png"), alpha=False)
            if v is not None and v.get_size() == (W, H):
                self.vista[k] = v
            f = _load(p(f"floor{k}.png"), alpha=False)
            if f is not None and f.get_size() == (TILE, TILE):
                self.floor[k] = f
            sheet = _load(p(f"props{k}.png"))
            if sheet is not None and sheet.get_width() >= PROP_SIZE * PROP_COUNT and sheet.get_height() >= PROP_SIZE:
                variants = []
                for i in range(PROP_COUNT):
                    base = sheet.subsurface((i * PROP_SIZE, 0, PROP_SIZE, PROP_SIZE)).copy()
                    variants.append([pygame.transform.smoothscale(base, (int(PROP_SIZE * s), int(PROP_SIZE * s)))
                                     for s in SCALES])
                self.props[k] = variants

    # ------------------------------------------------------------------
    def has_floor(self, k):
        return k in self.floor

    def has_props(self, k):
        return k in self.props

    def has_vista(self, k):
        return k in self.vista

    def draw_floor(self, screen, k, cam_x, cam_y):
        tile = self.floor[k]
        ox = -(int(cam_x) % TILE)
        oy = -(int(cam_y) % TILE)
        for y in range(oy, H, TILE):
            for x in range(ox, W, TILE):
                screen.blit(tile, (x, y))

    def draw_prop(self, screen, k, kind, sx, sy, scale):
        variants = self.props[k]
        v = variants[int(kind * PROP_COUNT) % PROP_COUNT]
        i = min(len(SCALES) - 1, max(0, int((scale - 0.7) / 0.7 * len(SCALES))))
        img = v[i]
        screen.blit(img, (int(sx - img.get_width() / 2), int(sy + 10 - img.get_height() * PROP_FOOT / PROP_SIZE)))

    def vista_thumb(self, k, w, h):
        """Ảnh phong cảnh thu nhỏ cắt vừa khung w x h (cho thẻ chọn màn)."""
        key = (k, w, h)
        if key not in self._vcache:
            src = self.vista[k]
            sc = max(w / W, h / H)
            big = pygame.transform.smoothscale(src, (int(W * sc) + 1, int(H * sc) + 1))
            self._vcache[key] = big.subsurface(((big.get_width() - w) // 2, (big.get_height() - h) // 2, w, h)).copy()
        return self._vcache[key]

    # ------------------------------------------------------------------
    def vignette(self, k):
        """Viền tối mềm quanh màn hình (tạo từ ảnh nhỏ rồi phóng to cho mượt)."""
        if k not in self._vig:
            sw, sh = 96, 54
            small = pygame.Surface((sw, sh), pygame.SRCALPHA)
            col = VIGNETTE[min(k, len(VIGNETTE) - 1)]
            for y in range(sh):
                for x in range(sw):
                    dx, dy = (x + 0.5) / sw * 2 - 1, (y + 0.5) / sh * 2 - 1
                    d = math.hypot(dx * 0.9, dy * 1.0)
                    a = max(0.0, (d - 0.55) / 0.85) ** 1.7
                    small.set_at((x, y), col + (int(min(1.0, a) * 175),))
            self._vig[k] = pygame.transform.smoothscale(small, (W, H))
        return self._vig[k]

    def blob(self, color, r, a=255):
        """Quầng sáng tròn mềm."""
        key = (color, r, a)
        if key not in self._blob:
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            steps = max(6, min(18, r))
            for j in range(steps):
                f = j / steps
                rr = max(1, int(r * (1 - f)))
                pygame.draw.circle(s, color + (int(a * (f ** 1.7)) + 2,), (r, r), rr)
            self._blob[key] = s
        return self._blob[key]

    # ------------------------------------------------------------------
    def _ambient_seed(self, k):
        if k not in self._amb:
            rnd = random.Random(900 + k)
            n = {0: 46, 1: 30, 2: 80, 3: 56}.get(k, 40)
            self._amb[k] = [(rnd.random(), rnd.random(), rnd.random(), rnd.random(), rnd.random()) for _ in range(n)]
        return self._amb[k]

    def draw_ambient(self, screen, k, t, cam_x, cam_y):
        """Hạt bay theo màn: tàn lửa / sương + đom đóm / tuyết / bụi hư không. Không cần trạng thái, chỉ phụ thuộc thời gian."""
        seeds = self._ambient_seed(k)
        mw, mh = W + 80, H + 80
        if k == 1:      # sương mù trôi chậm
            for i, (a, b, c, d, e) in enumerate(seeds[:9]):
                x = (a * mw + t * (8 + 10 * c) - cam_x * 0.5) % mw - 40
                y = (b * mh + math.sin(t * 0.2 + i) * 12 - cam_y * 0.5) % mh - 40
                bl = self.blob((150, 195, 175), 170, 34)
                screen.blit(bl, (int(x - 170), int(y - 170)))
        for i, (a, b, c, d, e) in enumerate(seeds):
            par = 0.35 + 0.9 * d
            if k == 0:                      # tàn lửa bay lên
                x = (a * mw + math.sin(t * 0.8 + e * 9) * 14 - cam_x * par) % mw - 40
                y = (b * mh - t * (16 + 30 * c) - cam_y * par) % mh - 40
                r = 2 + int(2 * d)
                tw = 0.6 + 0.4 * math.sin(t * 5 + e * 20)
                screen.blit(self.blob((255, 150, 60), r * 3, int(190 * tw)), (int(x - r * 3), int(y - r * 3)))
            elif k == 1 and i >= 9:         # đom đóm
                x = (a * mw + math.sin(t * 0.5 + e * 9) * 30 - cam_x * par) % mw - 40
                y = (b * mh + math.cos(t * 0.4 + e * 7) * 20 - cam_y * par) % mh - 40
                tw = max(0.0, math.sin(t * 1.6 + e * 30))
                if tw > 0.05:
                    screen.blit(self.blob((210, 255, 120), 9, int(230 * tw)), (int(x - 9), int(y - 9)))
            elif k == 2:                    # tuyết rơi
                x = (a * mw + math.sin(t * 0.9 + e * 12) * 18 + t * 12 - cam_x * par) % mw - 40
                y = (b * mh + t * (30 + 50 * c) - cam_y * par) % mh - 40
                r = 1 + int(d * 2)
                pygame.draw.circle(screen, (225, 240, 255), (int(x), int(y)), r)
            elif k == 3:                    # bụi hư không lơ lửng
                x = (a * mw + math.sin(t * 0.6 + e * 9) * 20 - cam_x * par) % mw - 40
                y = (b * mh - t * (8 + 16 * c) - cam_y * par) % mh - 40
                tw = 0.5 + 0.5 * math.sin(t * 2.2 + e * 25)
                r = 3 + int(3 * d)
                screen.blit(self.blob((176, 110, 255), r * 2, int(120 * tw)), (int(x - r * 2), int(y - r * 2)))
        if k == 3:
            for i, (a, b, c, d, e) in enumerate(seeds[:4]):
                x = (a * mw + t * 6 - cam_x * 0.3) % mw - 40
                y = (b * mh - cam_y * 0.3) % mh - 40
                screen.blit(self.blob((120, 50, 200), 150, 10), (int(x - 150), int(y - 150)))
