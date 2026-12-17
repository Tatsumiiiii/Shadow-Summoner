"""
ui.py - Các màn hình menu (điều khiển bằng CHUỘT, có thể dùng thêm bàn phím):

    main     Menu chính: Bắt đầu / Hướng dẫn / Cài đặt / Thoát
    levels   Chọn màn chơi
    guide    Hướng dẫn: cách triệu hồi từng linh thú, điều khiển, mẹo
    settings Cài đặt: âm lượng, cửa sổ / toàn màn hình, khung camera
    pause    Tạm dừng (Esc trong game)

UI.handle(event) trả về một "hành động" cho main.py xử lý:
    ("start", chỉ_số_màn) | "resume" | "menu" | "quit" | ("display",) | None
"""
import math
import random

import pygame

import cards as C
import game as G
import backgrounds as BG
import story as ST
from game import W, H, clamp

STAGE_EMBLEM = [(70, 140, 70), (60, 40, 90), (120, 180, 225), (80, 30, 120)]
PATTERNS = {
    "G1": (0, 0, 0, 0), "G2": (1, 1, 1, 1), "G3": (1, 0, 0, 0),
    "G4": (1, 1, 0, 0), "G5": (1, 1, 1, 0), "G6": (1, 0, 0, 1),
}
SPELL_ROLE = {
    "wolf": "Cận chiến nhanh nhẹn, lao vào quái gần nhất.",
    "spider": "Bắn tơ từ xa, làm quái chậm lại.",
    "knight": "Nhiều máu, đứng chắn cho bạn.",
    "dragon": "Phun lửa từ xa, sát thương lan sang quái xung quanh.",
    "doom": "Giáng sét khắp bản đồ, mạnh hơn nếu tiêu nhiều Mana.",
}


# ----------------------------------------------------------------------
# Tiện ích vẽ
# ----------------------------------------------------------------------
def text(surf, font, s, color, pos, anchor="topleft", shadow=True):
    return G.draw_text(surf, font, s, color, pos, anchor, shadow)


def wrap(font, s, width):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if font.size(t)[0] <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_gesture(surf, g, cx, cy, sc=1.0, color=(235, 215, 255)):
    """Vẽ bàn tay đơn giản minh hoạ cử chỉ G1..G5 (ngón duỗi / gập)."""
    pat = PATTERNS[g]
    pw, ph = int(44 * sc), int(30 * sc)
    palm = pygame.Rect(0, 0, pw, ph)
    palm.center = (cx, cy + int(14 * sc))
    fw = max(3, int(8 * sc))
    gap = (pw - 4 * fw) // 5
    for i, up in enumerate(pat):
        x = palm.left + gap + i * (fw + gap)
        if up:
            h = int((28 + (4 if i in (1, 2) else 0)) * sc)
            pygame.draw.rect(surf, color, (x, palm.top - h + int(4 * sc), fw, h + int(4 * sc)), border_radius=fw // 2)
        else:
            h = int(8 * sc)
            pygame.draw.rect(surf, tuple(int(c * 0.8) for c in color), (x, palm.top - h + int(5 * sc), fw, h), border_radius=fw // 2)
    pygame.draw.rect(surf, color, palm, border_radius=int(8 * sc))
    pygame.draw.ellipse(surf, color, (palm.left - int(10 * sc), palm.top + int(7 * sc), int(15 * sc), int(9 * sc)))


def arrow(surf, x, y, color=(170, 150, 220)):
    pygame.draw.line(surf, color, (x - 10, y), (x + 8, y), 3)
    pygame.draw.polygon(surf, color, [(x + 12, y), (x + 4, y - 6), (x + 4, y + 6)])


class Button:
    def __init__(self, rect, label, action, selected=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.selected = selected

    def draw(self, surf, font, hover, focus=False):
        base = (96, 64, 170) if self.selected else (38, 30, 66)
        if hover or focus:
            base = tuple(min(255, c + 32) for c in base)
        edge = (190, 160, 255) if (hover or focus or self.selected) else (100, 88, 146)
        pygame.draw.rect(surf, base, self.rect, border_radius=10)
        pygame.draw.rect(surf, edge, self.rect, 2, border_radius=10)
        text(surf, font, self.label, (245, 238, 255), self.rect.center, "center")


# ----------------------------------------------------------------------
class UI:
    def __init__(self, fonts, settings, audio):
        self.f = fonts
        self.s = settings
        self.a = audio
        self.mode = "main"
        self.origin = "main"        # nơi quay lại từ guide/settings
        self.tab = 0
        self.snapshot = None
        self.mouse = (0, 0)
        self.drag = None
        self.focus = 0
        self.t = 0.0
        self.notice, self.notice_t = "", 0.0
        rnd = random.Random(5)
        self.particles = [[rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(8, 26),
                           rnd.uniform(1, 3), rnd.uniform(0, 6)] for _ in range(70)]
        self.bg = BG.BackgroundBank()         # tranh nền menu + tranh phong cảnh các màn
        self.bg.load()
        self._dim = pygame.Surface((W, H), pygame.SRCALPHA)
        self._dim.fill((6, 3, 16, 125))       # phủ tối nhẹ khi vào Hướng dẫn / Cài đặt / Chọn màn cho dễ đọc chữ
        self.grad = pygame.Surface((W, H))
        for y in range(H):
            k = y / H
            c = (int(30 - 18 * k), int(14 - 8 * k), int(54 - 28 * k))
            pygame.draw.line(self.grad, c, (0, y), (W, y))
        self._layout()

    # ---------------- chuyển màn ----------------------------------------
    def open_main(self):
        self.mode, self.origin, self.focus = "main", "main", 0

    def open_codex(self):
        self.mode, self.origin, self.focus = "codex", "main", 0

    def open_pause(self, snapshot):
        self.snapshot = snapshot
        self.mode, self.origin, self.focus = "pause", "pause", 0

    def set_notice(self, text, dur=2.5):
        self.notice, self.notice_t = text, dur

    def update(self, dt):
        self.t += dt
        self.notice_t = max(0.0, self.notice_t - dt)
        for p in self.particles:
            p[1] -= p[2] * dt
            if p[1] < -4:
                p[0], p[1] = random.uniform(0, W), H + 4

    # ---------------- bố cục ---------------------------------------------
    def _column(self, labels_actions, y0, w=320, h=52, gap=14):
        out = []
        for i, (label, action) in enumerate(labels_actions):
            out.append(Button((W // 2 - w // 2, y0 + i * (h + gap), w, h), label, action))
        return out

    def _layout(self):
        self.buttons, self.sliders, self.cards = [], [], []
        self.chapter_rows = []
        m = self.mode
        if m == "main":
            self.buttons = self._column([("Bắt đầu", "levels"), ("Vô tận", "endless"), ("Cốt truyện", "codex"),
                                         ("Hướng dẫn", "guide"), ("Kiểm tra cử chỉ", "gtest"),
                                         ("Cài đặt", "settings"), ("Thoát", "quit")], 172, h=36, gap=6)
        elif m == "pause":
            self.buttons = self._column([("Tiếp tục", "resume"), ("Hướng dẫn", "guide"),
                                         ("Cài đặt", "settings"), ("Về menu chính", "menu")], 190)
        elif m == "levels":
            for i in range(len(G.STAGES)):
                self.cards.append((i, pygame.Rect(50 + i * 220, 112, 200, 330)))
            self.buttons = [Button((W // 2 - 100, 468, 200, 44), "Quay lại", "back")]
        elif m == "codex":
            for i, ch in enumerate(ST.CHAPTERS):
                self.chapter_rows.append((ch["id"], pygame.Rect(110, 104 + i * 68, 740, 60)))
            self.buttons = [Button((W // 2 - 100, 474, 200, 40), "Quay lại", "back")]
        elif m == "guide":
            names = ["Triệu hồi", "Điều khiển", "Chiêu chém", "Thẻ", "Mẹo chơi"]
            for i, n in enumerate(names):
                self.buttons.append(Button((W // 2 - 307 + i * 124, 72, 118, 38), n, ("tab", i), selected=(i == self.tab)))
            self.buttons.append(Button((W // 2 - 100, H - 58, 200, 42), "Quay lại", "back"))
        elif m == "settings":
            x0, w = 450, 280
            for i, (key, label) in enumerate((("master", "Âm lượng tổng"), ("music", "Nhạc nền"),
                                              ("sfx", "Hiệu ứng âm thanh"))):
                self.sliders.append((key, label, pygame.Rect(x0, 142 + i * 44, w, 10)))
            bx = 430
            self.buttons = [
                Button((bx, 292, 150, 36), "Cửa sổ", ("disp", False), selected=not self.s.fullscreen),
                Button((bx + 160, 292, 150, 36), "Toàn màn hình", ("disp", True), selected=self.s.fullscreen),
                Button((bx, 336, 150, 36), "Bật", ("cam", True), selected=self.s.show_cam),
                Button((bx + 160, 336, 150, 36), "Tắt", ("cam", False), selected=not self.s.show_cam),
                Button((bx, 380, 150, 36), "Joystick", ("mode", "joystick"), selected=self.s.move_mode == "joystick"),
                Button((bx + 160, 380, 150, 36), "Chỉ ngón trỏ", ("mode", "point"), selected=self.s.move_mode == "point"),
                Button((W // 2 - 190, 422, 380, 32), "Đặt tâm joystick tại tay trái hiện tại (F2)", ("calib",)),
                Button((W // 2 - 100, 482, 200, 36), "Quay lại", "back"),
            ]

    # ---------------- sự kiện --------------------------------------------
    def handle(self, ev):
        self._layout()
        if ev.type == pygame.MOUSEMOTION:
            self.mouse = ev.pos
            if self.drag:
                self._set_slider(self.drag, ev.pos[0])
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            if self.drag:
                self.drag = None
                self.a.play("click")
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            return self._click(ev.pos)
        elif ev.type == pygame.KEYDOWN:
            return self._key(ev)
        return None

    def _set_slider(self, key, x):
        for k, _, rect in self.sliders:
            if k == key:
                setattr(self.s, key, clamp((x - rect.x) / rect.w, 0.0, 1.0))
        self.a.apply()

    def _click(self, pos):
        self.mouse = pos
        for key, _, rect in self.sliders:
            if rect.inflate(24, 30).collidepoint(pos):
                self.drag = key
                self._set_slider(key, pos[0])
                return None
        for b in self.buttons:
            if b.rect.collidepoint(pos):
                return self._activate(b.action)
        for idx, rect in self.cards:
            if rect.collidepoint(pos):
                return self._activate(("start", idx))
        for cid, rect in self.chapter_rows:
            if rect.collidepoint(pos) and ST.chapter_unlocked(cid, self.s.cleared):
                return self._activate(("chapter", cid))
        return None

    def _key(self, ev):
        k = ev.key
        if k == pygame.K_ESCAPE:
            if self.mode == "pause":
                return self._activate("resume")
            if self.mode in ("levels", "guide", "settings", "codex"):
                return self._activate("back")
            return None
        if self.mode in ("main", "pause"):
            n = len(self.buttons)
            if k in (pygame.K_DOWN, pygame.K_s):
                self.focus = (self.focus + 1) % n
            elif k in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % n
            elif k in (pygame.K_RETURN, pygame.K_SPACE):
                return self._activate(self.buttons[self.focus].action)
        elif self.mode == "levels" and pygame.K_1 <= k <= pygame.K_4:
            return self._activate(("start", k - pygame.K_1))
        elif self.mode == "guide":
            if k in (pygame.K_LEFT, pygame.K_a):
                self.tab = (self.tab - 1) % 5
            elif k in (pygame.K_RIGHT, pygame.K_d):
                self.tab = (self.tab + 1) % 5
        return None

    def _activate(self, a):
        self.a.play("click")
        if a == "guide" or a == "settings":
            self.origin = self.mode if self.mode in ("main", "pause") else self.origin
            self.mode = a
            self.tab = 0
            return None
        if a == "levels":
            self.mode = "levels"
            return None
        if a == "codex":
            self.mode = "codex"
            return None
        if a == "back":
            self.mode = self.origin if self.mode in ("guide", "settings") else "main"
            self.focus = 0
            return None
        if isinstance(a, tuple):
            if a[0] == "tab":
                self.tab = a[1]
                return None
            if a[0] == "disp":
                if self.s.fullscreen != a[1]:
                    self.s.fullscreen = a[1]
                    return ("display",)
                return None
            if a[0] == "cam":
                self.s.show_cam = a[1]
                return None
            if a[0] == "mode":
                self.s.move_mode = a[1]
                return None
        return a      # ("start", i), "resume", "menu", "quit"

    # ---------------- vẽ ---------------------------------------------------
    def draw(self, screen):
        self._layout()
        self._background(screen)
        getattr(self, "_draw_" + self.mode)(screen)
        mouse = self.mouse
        for i, b in enumerate(self.buttons):
            hover = b.rect.collidepoint(mouse)
            focus = (i == self.focus and self.mode in ("main", "pause") and not hover)
            b.draw(screen, self.f["m"], hover, focus)
        if self.notice_t > 0:
            text(screen, self.f["s"], self.notice, (255, 235, 170), (W // 2, H - 14), "center")

    def _background(self, screen):
        paused = self.mode == "pause" or (self.mode in ("guide", "settings") and self.origin == "pause")
        if paused and self.snapshot is not None:
            screen.blit(self.snapshot, (0, 0))
            dim = pygame.Surface((W, H), pygame.SRCALPHA)
            dim.fill((8, 5, 18, 185))
            screen.blit(dim, (0, 0))
            return
        if self.bg.menu is not None:
            screen.blit(self.bg.menu, (0, 0))
            if self.mode != "main":
                screen.blit(self._dim, (0, 0))
        else:
            screen.blit(self.grad, (0, 0))
            cx, cy = W // 2, H + 60
            for i, r in enumerate((260, 340, 430)):
                a = self.t * (0.15 if i % 2 else -0.12)
                pygame.draw.circle(screen, (46, 30, 86), (cx, cy), r, 2)
                for k in range(8):
                    ang = a + k * math.tau / 8
                    pygame.draw.circle(screen, (70, 48, 120), (int(cx + math.cos(ang) * r), int(cy + math.sin(ang) * r)), 4)
        for x, y, sp, sz, ph in self.particles:
            b = int(90 + 70 * math.sin(self.t * 1.5 + ph))
            pygame.draw.circle(screen, (b, int(b * 0.6), 255), (int(x), int(y)), int(sz))

    def _draw_main(self, screen):
        k = 0.5 + 0.5 * math.sin(self.t * 1.6)
        col = (int(190 + 30 * k), int(150 + 30 * k), 255)
        text(screen, self.f["xl"], "SHADOW SUMMONER", col, (W // 2, 92), "center")
        text(screen, self.f["l"], "Arena of Echoes", (230, 220, 255), (W // 2, 146), "center")
        best = max((h.get("score", 0) for h in getattr(self.s, "highscores", [])), default=0)
        if best > 0:
            text(screen, self.f["s"], f"Kỷ lục Vô tận: {best:,}".replace(",", "."), (255, 225, 130),
                 (W // 2, H - 66), "center")
        text(screen, self.f["s"], "Đồ án môn Thị giác máy tính · Sequential Gesture Recognition",
             (150, 140, 185), (W // 2, H - 44), "center", shadow=False)
        text(screen, self.f["s"], "Chuột: bấm nút · F11: toàn màn hình · Esc trong game: tạm dừng",
             (120, 112, 155), (W // 2, H - 22), "center", shadow=False)

    def _draw_pause(self, screen):
        text(screen, self.f["xl"], "TẠM DỪNG", (230, 215, 255), (W // 2, 120), "center")

    def _thumb(self, bg, w, h):
        key = (bg, w, h)
        cache = self.__dict__.setdefault("_thumbs", {})
        if key not in cache:
            if bg == "menu" and self.bg.menu is not None:
                src = self.bg.menu
                sc = max(w / src.get_width(), h / src.get_height())
                big = pygame.transform.smoothscale(src, (int(src.get_width() * sc) + 1, int(src.get_height() * sc) + 1))
                cache[key] = big.subsurface(((big.get_width() - w) // 2, (big.get_height() - h) // 2, w, h)).copy()
            elif isinstance(bg, int) and self.bg.has_vista(bg):
                cache[key] = self.bg.vista_thumb(bg, w, h)
            else:
                s = pygame.Surface((w, h))
                s.fill((30, 24, 50))
                cache[key] = s
        return cache[key]

    def _draw_codex(self, screen):
        f = self.f
        text(screen, f["l"], "CỐT TRUYỆN", (235, 225, 255), (W // 2, 50), "center")
        text(screen, f["s"], "Hạ boss mỗi màn để mở khóa chương tiếp theo. Bấm vào một chương để xem lại.",
             (170, 160, 205), (W // 2, 80), "center", shadow=False)
        seen = getattr(self.s, "story_seen", [])
        for cid, rect in self.chapter_rows:
            ch = ST.BY_ID[cid]
            open_ = ST.chapter_unlocked(cid, self.s.cleared)
            hover = open_ and rect.collidepoint(self.mouse)
            r = rect.move(4 if hover else 0, 0)
            pygame.draw.rect(screen, (34, 26, 60) if open_ else (22, 18, 36), r, border_radius=10)
            pygame.draw.rect(screen, (200, 170, 255) if hover else ((110, 96, 160) if open_ else (58, 50, 84)), r,
                             3 if hover else 2, border_radius=10)
            th = pygame.Rect(r.x + 6, r.y + 5, 96, 50)
            screen.blit(self._thumb(ch["bg"], th.w, th.h), th)
            if not open_:
                dark = pygame.Surface(th.size, pygame.SRCALPHA)
                dark.fill((8, 6, 16, 190))
                screen.blit(dark, th)
                lx, ly = th.centerx, th.centery
                pygame.draw.arc(screen, (170, 160, 200), (lx - 7, ly - 15, 14, 16), 0, math.pi, 3)
                pygame.draw.rect(screen, (170, 160, 200), (lx - 10, ly - 5, 20, 15), border_radius=3)
            pygame.draw.rect(screen, (60, 48, 96), th, 1)
            tx = r.x + 116
            if open_:
                text(screen, f["s"], ch["title"].upper(), (170, 140, 230), (tx, r.y + 8), shadow=False)
                text(screen, f["m"], ch["sub"], (240, 232, 255), (tx, r.y + 28))
                if cid in seen:
                    text(screen, f["s"], "Đã xem · bấm để xem lại", (130, 190, 150), (r.right - 14, r.centery), "midright", shadow=False)
                else:
                    pygame.draw.rect(screen, (255, 214, 110), (r.right - 74, r.centery - 12, 60, 24), border_radius=12)
                    text(screen, f["s"], "MỚI", (40, 26, 8), (r.right - 44, r.centery), "center", shadow=False)
            else:
                text(screen, f["s"], ch["title"].upper(), (110, 100, 140), (tx, r.y + 8), shadow=False)
                text(screen, f["m"], "???", (130, 120, 160), (tx, r.y + 28))
                text(screen, f["s"], f"Hạ boss Màn {ch['after_stage'] + 1} để mở khóa", (170, 150, 120),
                     (r.right - 14, r.centery), "midright", shadow=False)

    def _draw_levels(self, screen):
        f = self.f
        text(screen, f["l"], "CHỌN MÀN CHƠI", (235, 225, 255), (W // 2, 54), "center")
        text(screen, f["s"], "Bấm vào một màn để chơi (hoặc phím 1-4)", (170, 160, 205), (W // 2, 88), "center", shadow=False)
        for idx, rect in self.cards:
            cfg = G.STAGES[idx]
            hover = rect.collidepoint(self.mouse)
            r = rect.move(0, -6 if hover else 0)
            pygame.draw.rect(screen, (26, 20, 46), r, border_radius=12)
            # ảnh minh hoạ
            pic = pygame.Rect(r.x + 8, r.y + 8, r.w - 16, 100)
            if self.bg.has_vista(idx):
                screen.blit(self.bg.vista_thumb(idx, pic.w, pic.h), pic)       # tranh phong cảnh của màn
            else:
                pygame.draw.rect(screen, cfg["floor"], pic, border_radius=8)
                for gx in range(pic.x, pic.right, 24):
                    pygame.draw.line(screen, cfg["line"], (gx, pic.y), (gx, pic.bottom))
                for gy in range(pic.y, pic.bottom, 24):
                    pygame.draw.line(screen, cfg["line"], (pic.x, gy), (pic.right, gy))
                c = STAGE_EMBLEM[idx]
                pygame.draw.circle(screen, c, pic.center, 28)
                pygame.draw.circle(screen, (255, 230, 120), (pic.centerx - 9, pic.centery - 3), 4)
                pygame.draw.circle(screen, (255, 230, 120), (pic.centerx + 9, pic.centery - 3), 4)
            pygame.draw.rect(screen, (60, 48, 96), pic, 2)
            pygame.draw.rect(screen, (200, 170, 255) if hover else (110, 96, 160), r, 3 if hover else 2, border_radius=12)
            y = r.y + 118
            text(screen, f["s"], f"MÀN {idx + 1}", (170, 140, 230), (r.x + 14, y))
            text(screen, f["m"], cfg["name"], (240, 232, 255), (r.x + 14, y + 20))
            y += 56
            for ln in wrap(f["s"], f"Boss: {cfg['boss']}", r.w - 28):
                text(screen, f["s"], ln, (255, 180, 180), (r.x + 14, y), shadow=False)
                y += 18
            text(screen, f["s"], f"Diệt {cfg['kills']} quái để gọi boss", (205, 200, 230), (r.x + 14, y), shadow=False)
            y += 20
            new = [sp for sp in G.SPELLS.values() if sp["unlock"] == idx + 1]
            if new:
                text(screen, f["s"], f"Mở khoá: {new[0]['name']}", tuple(min(255, v + 80) for v in new[0]["color"]),
                     (r.x + 14, y), shadow=False)
            y += 20
            text(screen, f["s"], f"Cấp khởi đầu: Lv.{G.START_LEVEL[idx]}", (205, 200, 230), (r.x + 14, y), shadow=False)
            done = idx in self.s.cleared
            text(screen, f["s"], "Đã hoàn thành" if done else "Chưa hoàn thành",
                 (130, 230, 150) if done else (130, 125, 160), (r.x + 14, r.bottom - 30), shadow=False)

    def _draw_guide(self, screen):
        f = self.f
        text(screen, f["l"], "HƯỚNG DẪN", (235, 225, 255), (W // 2, 36), "center")
        if self.tab == 0:
            self._guide_spells(screen)
        elif self.tab == 1:
            self._guide_controls(screen)
        elif self.tab == 2:
            self._guide_skills(screen)
        elif self.tab == 3:
            self._guide_cards(screen)
        else:
            self._guide_tips(screen)

    def _guide_spells(self, screen):
        f = self.f
        text(screen, f["s"], "Làm đúng cử chỉ bằng TAY PHẢI, giữ khoảng 0,4 giây rồi chuyển sang cử chỉ kế tiếp.",
             (190, 180, 225), (W // 2, 128), "center", shadow=False)
        y = 142
        for sid, sp in G.SPELLS.items():
            row = pygame.Rect(34, y, W - 68, 60)
            pygame.draw.rect(screen, (24, 18, 42), row, border_radius=10)
            pygame.draw.rect(screen, (70, 58, 110), row, 1, border_radius=10)
            col = tuple(min(255, v + 60) for v in sp["color"])
            pygame.draw.circle(screen, sp["color"], (row.x + 26, row.centery), 15)
            pygame.draw.circle(screen, (255, 255, 255), (row.x + 21, row.centery - 3), 3)
            pygame.draw.circle(screen, (255, 255, 255), (row.x + 31, row.centery - 3), 3)
            text(screen, f["m"], sp["name"], col, (row.x + 52, row.y + 1))
            if sp.get("special"):
                info = f"Tiêu hết Mana (cần ≥{int(G.DOOM_MIN_MANA * 100)}%) · hồi {G.DOOM_CD:.0f}s · có ngay từ đầu"
            else:
                info = f"Mở khoá ở màn {sp['unlock']} · Mana {sp['cost']}"
            text(screen, f["s"], info, (170, 162, 205), (row.x + 52, row.y + 26), shadow=False)
            text(screen, f["s"], wrap(f["s"], SPELL_ROLE[sid], 420)[0], (215, 208, 240),
                 (row.x + 52, row.y + 42), shadow=False)
            x = row.x + 490
            for i, g in enumerate(sp["seq"]):
                if i:
                    arrow(screen, x - 22, row.y + 24)
                draw_gesture(screen, g, x + 18, row.y + 24, 0.62)
                text(screen, f["s"], G.GESTURE_NAMES[g], (255, 232, 160), (x + 18, row.y + 50), "center", shadow=False)
                x += 88
            y += 64

    def _guide_controls(self, screen):
        f = self.f
        panels = [
            ("Tay TRÁI: chạy như joystick và chiêu đặc biệt", [
                "Đặt tay quanh TÂM (dấu + trong khung camera). Đưa tay lệch hướng nào thì nhân vật chạy hướng đó, lệch càng xa chạy càng nhanh; về tâm là đứng yên. Nhấn F2 để đặt tâm tại vị trí tay hiện tại. Đổi sang kiểu chỉ ngón trỏ trong Cài đặt.",
                "Làm các cử chỉ khác (chữ V, 3 ngón, bàn tay mở, trỏ + út) và giữ khoảng 0,45 giây để dùng chiêu đặc biệt, xem tab Chiêu chém."]),
            ("Tay PHẢI: kết ấn và chém", [
                "Kết ấn: làm đúng cử chỉ, giữ ~0,4 giây, nghỉ giữa các ấn không quá 1,2 giây. Bị đánh trúng sẽ ngắt chuỗi.",
                "Chém: vung tay phải CHÉO thật nhanh (như chém kiếm) để chém quái theo hướng vung."]),
            ("Bàn phím và chuột (dự phòng)", [
                "W A S D hoặc mũi tên: chạy · 1-5: cử chỉ G1-G5 · F: chém · Z X C V: bốn chiêu tay trái · R: làm mới thẻ · F2: đặt tâm joystick.",
                "Esc: tạm dừng · F1: bật/tắt khung camera · F11: toàn màn hình. Menu bấm bằng chuột."]),
        ]
        y = 122
        for title, lines in panels:
            h = 36 + sum(len(wrap(f["s"], ln, W - 120)) * 17 + 4 for ln in lines)
            pygame.draw.rect(screen, (24, 18, 42), (34, y, W - 68, h), border_radius=10)
            pygame.draw.rect(screen, (70, 58, 110), (34, y, W - 68, h), 1, border_radius=10)
            text(screen, f["m"], title, (255, 232, 160), (54, y + 6))
            yy = y + 34
            for ln in lines:
                for sub in wrap(f["s"], ln, W - 120):
                    text(screen, f["s"], sub, (222, 216, 244), (54, yy), shadow=False)
                    yy += 17
                yy += 4
            y += h + 10

    def _guide_skills(self, screen):
        f = self.f
        text(screen, f["s"], "Tay trái: làm cử chỉ và giữ ~0,45 giây để dùng chiêu (chỉ tốn thời gian hồi, không tốn Mana).",
             (190, 180, 225), (W // 2, 126), "center", shadow=False)
        rows = [("slash", "Chém", (160, 235, 255), "Vung tay phải chéo thật nhanh để chém quái theo hướng vung.",
                 "Hồi 0,45s · Phím F · Mở khoá ngay từ màn 1", None)]
        for sid, sk in G.SKILLS.items():
            rows.append((sid, sk["name"], tuple(min(255, v + 40) for v in sk["color"]), sk["desc"],
                         f"Hồi {sk['cd']:.0f}s · Phím {sk['key']} · Mở khoá ở màn {sk['unlock']}", sk["gesture"]))
        y = 142
        for sid, name, col, desc, info, gest in rows:
            row = pygame.Rect(34, y, W - 68, 62)
            pygame.draw.rect(screen, (24, 18, 42), row, border_radius=10)
            pygame.draw.rect(screen, (70, 58, 110), row, 1, border_radius=10)
            pygame.draw.circle(screen, col, (row.x + 28, row.centery), 15)
            text(screen, f["m"], name, col, (row.x + 56, row.y + 3))
            text(screen, f["s"], wrap(f["s"], desc, 470)[0], (222, 216, 244), (row.x + 56, row.y + 27), shadow=False)
            text(screen, f["s"], info, (160, 152, 195), (row.x + 56, row.y + 44), shadow=False)
            if gest:
                draw_gesture(screen, gest, row.x + 640, row.y + 28, 0.62)
                text(screen, f["s"], "Tay trái:", (160, 152, 195), (row.x + 690, row.y + 14), shadow=False)
                text(screen, f["s"], G.GESTURE_NAMES[gest], (255, 232, 160), (row.x + 690, row.y + 32), shadow=False)
            else:       # biểu tượng vung chéo
                pygame.draw.arc(screen, (160, 235, 255), (row.x + 618, row.y + 6, 50, 50), 0.4, 2.2, 4)
                pygame.draw.line(screen, (255, 255, 255), (row.x + 622, row.y + 12), (row.x + 664, row.y + 50), 4)
                pygame.draw.polygon(screen, (255, 255, 255), [(row.x + 668, row.y + 54), (row.x + 654, row.y + 50), (row.x + 664, row.y + 40)])
                text(screen, f["s"], "Tay phải:", (160, 152, 195), (row.x + 690, row.y + 14), shadow=False)
                text(screen, f["s"], "Vung chéo", (255, 232, 160), (row.x + 690, row.y + 32), shadow=False)
            y += 66

    def _guide_cards(self, screen):
        f = self.f
        text(screen, f["s"], "Mỗi lần lên cấp chọn 1 trong 3 thẻ: bấm chuột, phím 1-2-3, hoặc giơ tay phải 1 ngón / chữ V / 3 ngón. Làm mới bằng vàng (R).",
             (190, 180, 225), (W // 2, 126), "center", shadow=False)
        examples = {"warrior": "cuong_kiem", "summoner": "bay_dan", "arcane": "ma_tran",
                    "curse": "giao_uoc", "survival": "ho_menh", "growth": "tri_thuc"}
        w, h, gap = 290, 160, 10
        x0 = (W - 3 * w - 2 * gap) // 2
        for i, sid in enumerate(C.SET_ORDER):
            sv = C.SETS[sid]
            col = sv["color"]
            r = pygame.Rect(x0 + (i % 3) * (w + gap), 142 + (i // 3) * (h + 8), w, h)
            pygame.draw.rect(screen, (24, 18, 42), r, border_radius=10)
            head = pygame.Rect(r.x, r.y, r.w, 28)
            pygame.draw.rect(screen, tuple(int(c * 0.55) for c in col), head,
                             border_top_left_radius=10, border_top_right_radius=10)
            text(screen, f["s"], f"{sv['name']} · {sv['tag']}", (255, 255, 255), head.center, "center", shadow=False)
            ex = C.CARD_BY_ID[examples[sid]]
            yy = r.y + 36
            text(screen, f["s"], f"Ví dụ: {ex['name']}", tuple(min(255, c + 45) for c in col), (r.x + 12, yy), shadow=False)
            yy += 18
            for ln in wrap(f["s"], ex["desc"], r.w - 24)[:3]:
                text(screen, f["s"], ln, (225, 220, 245), (r.x + 12, yy), shadow=False)
                yy += 17
            yy = r.y + 36 + 18 + 17 * 3 + 4
            names = " · ".join(c["name"] for c in C.CARDS if c["set"] == sid)
            for ln in wrap(f["s"], names, r.w - 24)[:3]:
                text(screen, f["s"], ln, (150, 144, 185), (r.x + 12, yy), shadow=False)
                yy += 16
            pygame.draw.rect(screen, col, r, 2, border_radius=10)

    def _guide_tips(self, screen):
        f = self.f
        tips = [
            "Quái chết rơi cục EXP tím: đi lại gần để hút. Lên cấp thì mỗi lần triệu hồi ra nhiều linh thú hơn và mạnh hơn.",
            "Máu và Mana hồi rất chậm. Quái thỉnh thoảng rơi hạt máu đỏ (quái trâu dễ rơi hơn): đi lại gần để nhặt.",
            "Vòng đỏ dưới chân là đòn của boss, nổ sau khoảng 1 giây: chạy ra khỏi vòng, hoặc dùng Lướt Bóng / Khiên Bóng.",
            "Quái áp sát: chém chéo hoặc dùng Sóng Chấn. Linh thú đông: bật Cuồng Nộ. Linh thú chỉ sống 14 giây và tốn Mana.",
            "Ngồi cách camera 50-80 cm, nền sáng đều, đưa cả hai tay vào khung hình. Nếu nhân vật tự trôi hoặc phải vươn tay quá xa, nhấn F2 để đặt lại tâm joystick.",
            "Mỗi lần lên cấp chọn 1 trong 3 thẻ (tab Thẻ). Kết hợp thẻ cùng bộ để xây lối chơi, ví dụ Linh Thú + Ma Thuật.",
            "Thiên Phạt Hư Không tiêu hết Mana: dùng khi quái đông hoặc để làm choáng cả bản đồ trước khi đánh boss.",
            "Nếu tay trái/phải bị nhận ngược, nhấn F3 để đảo lại. Chết thì cấp, thẻ và vàng được giữ như lúc bắt đầu màn.",
        ]
        y = 134
        for t in tips:
            lines = wrap(f["s"], t, W - 130)
            h = len(lines) * 19 + 16
            pygame.draw.rect(screen, (24, 18, 42), (34, y, W - 68, h), border_radius=8)
            pygame.draw.circle(screen, (170, 120, 255), (54, y + h // 2), 5)
            for i, ln in enumerate(lines):
                text(screen, f["s"], ln, (225, 218, 245), (74, y + 8 + i * 19), shadow=False)
            y += h + 8

    def _draw_settings(self, screen):
        f = self.f
        text(screen, f["l"], "CÀI ĐẶT", (235, 225, 255), (W // 2, 40), "center")
        text(screen, f["m"], "Âm thanh", (255, 232, 160), (170, 100))
        for key, label, rect in self.sliders:
            v = getattr(self.s, key)
            text(screen, f["m"], label, (225, 218, 245), (170, rect.centery), "midleft")
            pygame.draw.rect(screen, (40, 32, 66), rect, border_radius=5)
            pygame.draw.rect(screen, (150, 100, 255), (rect.x, rect.y, int(rect.w * v), rect.h), border_radius=5)
            kx = int(rect.x + rect.w * v)
            hot = self.drag == key or rect.inflate(24, 30).collidepoint(self.mouse)
            pygame.draw.circle(screen, (255, 255, 255) if hot else (215, 200, 255), (kx, rect.centery), 11 if hot else 9)
            text(screen, f["s"], f"{int(round(v * 100))}%", (205, 200, 230), (rect.right + 22, rect.centery), "midleft")
        if not self.a.ok:
            text(screen, f["s"], "Không có thiết bị âm thanh (hoặc thiếu numpy): game chạy không có tiếng.",
                 (255, 140, 140), (300, 106), "midleft", shadow=False)
        text(screen, f["m"], "Hiển thị và điều khiển", (255, 232, 160), (170, 262))
        text(screen, f["m"], "Chế độ hiển thị", (225, 218, 245), (170, 310), "midleft")
        text(screen, f["m"], "Khung camera trong game", (225, 218, 245), (170, 354), "midleft")
        text(screen, f["m"], "Tay trái điều khiển chạy", (225, 218, 245), (170, 398), "midleft")
        hint = ("Joystick: đặt tay trái lệch khỏi tâm hướng nào thì chạy hướng đó, lệch càng xa chạy càng nhanh."
                if self.s.move_mode == "joystick" else
                "Chỉ ngón trỏ: ngón trỏ chỉ hướng nào thì chạy hướng đó (8 hướng).")
        text(screen, f["s"], hint, (170, 162, 205), (W // 2, 467), "center", shadow=False)