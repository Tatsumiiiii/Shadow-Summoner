"""
sprites.py - Nạp ảnh (sprite sheet PNG) và phát animation cho nhân vật, quái, linh thú, boss.

Mỗi nhân vật là MỘT file PNG trong  assets/sprites/<tên>.png
  * Mỗi HÀNG là một animation, theo đúng thứ tự khai báo trong SPEC bên dưới.
  * Mỗi Ô là một khung hình vuông cạnh `size` px, các khung xếp từ trái sang phải.
  * Nhân vật vẽ QUAY SANG PHẢI; game tự lật ảnh khi nhân vật quay trái.
  * `foot` là toạ độ y (trong ô) của bàn chân - chỗ này sẽ chạm "mặt đất" của nhân vật.

Muốn dùng ảnh của riêng bạn: giữ nguyên tên file, kích thước ô và số hàng/cột như SPEC,
chép đè lên assets/sprites/. Thiếu file nào thì game tự dùng hình vẽ khối cũ cho nhân vật đó.

SPEC: tên -> size, foot, anims { tên_animation: (số_khung, khung_hình_mỗi_giây, lặp_lại) }
"""
import os

import pygame

# thứ tự các animation = thứ tự các hàng trong file PNG
SPEC = {
    "kael":   dict(size=96, foot=90, anims={
        "idle": (4, 6, True), "run": (6, 12, True), "cast": (4, 10, False),
        "slash": (4, 16, False), "hurt": (2, 8, False)}),

    "grunt":  dict(size=80, foot=72, anims={"move": (6, 9, True), "attack": (4, 10, False), "die": (5, 12, False)}),
    "runner": dict(size=80, foot=72, anims={"move": (6, 14, True), "attack": (4, 14, False), "die": (5, 12, False)}),
    "brute":  dict(size=112, foot=100, anims={"move": (6, 6, True), "attack": (4, 8, False), "die": (5, 10, False)}),

    "wolf":   dict(size=96, foot=80, anims={"move": (6, 12, True), "attack": (4, 14, False)}),
    "spider": dict(size=96, foot=78, anims={"move": (6, 12, True), "attack": (4, 12, False)}),
    "knight": dict(size=96, foot=88, anims={"move": (6, 8, True), "attack": (4, 10, False)}),
    "dragon": dict(size=112, foot=96, anims={"move": (6, 10, True), "attack": (4, 10, False)}),

    "boss0":  dict(size=200, foot=176, anims={"move": (6, 7, True), "attack": (4, 8, False)}),
    "boss1":  dict(size=200, foot=176, anims={"move": (6, 9, True), "attack": (4, 8, False)}),
    "boss2":  dict(size=200, foot=176, anims={"move": (6, 6, True), "attack": (4, 8, False)}),
    "boss3":  dict(size=200, foot=176, anims={"move": (6, 6, True), "attack": (4, 8, False)}),
}

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sprites")


class SpriteBank:
    def __init__(self, folder=DIR):
        self.folder = folder
        self.frames = {}      # tên -> {animation: [Surface, ...]}
        self._cache = {}      # (tên, anim, khung, lật, cộng, nhân) -> Surface đã xử lý

    def load(self):
        """Gọi SAU khi đã tạo cửa sổ (pygame.display.set_mode)."""
        for key, spec in SPEC.items():
            path = os.path.join(self.folder, key + ".png")
            if not os.path.exists(path):
                continue
            try:
                sheet = pygame.image.load(path).convert_alpha()
            except pygame.error:
                continue
            s = spec["size"]
            sheet_w, sheet_h = sheet.get_size()
            anims = {}
            for row, (name, (n, _fps, _loop)) in enumerate(spec["anims"].items()):
                if (row + 1) * s > sheet_h or n * s > sheet_w:
                    anims = None          # file sai kích thước -> bỏ qua, dùng hình vẽ khối
                    break
                anims[name] = [sheet.subsurface((i * s, row * s, s, s)).copy() for i in range(n)]
            if anims:
                self.frames[key] = anims

    def has(self, key):
        return key in self.frames

    def frame_index(self, key, anim, t=0.0, prog=None):
        n, fps, loop = SPEC[key]["anims"][anim]
        if prog is not None:                       # animation chạy theo tiến độ 0..1
            return max(0, min(n - 1, int(prog * n)))
        i = int(t * fps)
        return i % n if loop else min(i, n - 1)

    def _variant(self, key, anim, idx, flip, add, mult):
        ck = (key, anim, idx, flip, add, mult)
        surf = self._cache.get(ck)
        if surf is None:
            surf = self.frames[key][anim][idx]
            if flip:
                surf = pygame.transform.flip(surf, True, False)
            if add or mult:
                surf = surf.copy()
                if mult:
                    surf.fill(mult + (255,), special_flags=pygame.BLEND_RGBA_MULT)
                if add:
                    surf.fill(add + (0,), special_flags=pygame.BLEND_RGB_ADD)
            self._cache[ck] = surf
        return surf

    def draw(self, screen, key, anim, x, y, t=0.0, prog=None, flip=False,
             add=None, mult=None, alpha=255):
        """Vẽ một khung hình sao cho BÀN CHÂN nằm tại (x, y).
        t: thời gian (giây) cho animation lặp · prog: tiến độ 0..1 cho animation đánh/chết
        add: cộng màu (nháy trắng khi trúng đòn) · mult: nhân màu (nhuộm tối) · alpha: độ mờ"""
        spec = SPEC[key]
        idx = self.frame_index(key, anim, t, prog)
        surf = self._variant(key, anim, idx, flip, add, mult)
        s = spec["size"]
        pos = (int(x - s / 2), int(y - spec["foot"]))
        if alpha < 255:
            surf.set_alpha(alpha)
            screen.blit(surf, pos)
            surf.set_alpha(255)
        else:
            screen.blit(surf, pos)

    def duration(self, key, anim):
        n, fps, _ = SPEC[key]["anims"][anim]
        return n / fps