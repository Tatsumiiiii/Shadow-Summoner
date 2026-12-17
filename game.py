"""
game.py - Shadow Summoner: Arena of Echoes  (bản kiểu game .io)

Nhân vật chạy tự do trên bản đồ rộng, quái liên tục kéo đến, linh thú tự chiến đấu,
quái chết rơi cục EXP để nhặt. Diệt đủ số quái thì boss xuất hiện; hạ boss để
sang màn mới và mở khoá ấn mới.

inp có các thuộc tính:
    move         (x, y) mỗi thành phần -1..1    hướng di chuyển (tay trái hoặc phím)
    gesture      'G1'..'G5' hoặc None           cử chỉ tay phải đang nhận dạng
    key_gestures list[str]                      cử chỉ gõ bằng phím 1-5 (dự phòng)
    advance      bool                           Enter/Space
"""
import csv
import math
import os
import random
import time

import pygame

import cards as C
import sprites as SP
import backgrounds as BG
import story as ST
from gesture_icons import draw_gesture as draw_hand

W, H = 960, 540
WORLD_W, WORLD_H = 2400, 1800
PLAYER_SPEED = 240.0

LEVEL_EXP = [0, 150, 375, 675, 1050, 1500, 2025, 2625, 3300, 4050]   # EXP tích luỹ để đạt cấp 1..10
LEVEL_COUNT = [1, 2, 2, 3, 3, 4, 4, 5, 5, 6]                        # số linh thú mỗi lần triệu hồi
MAX_LEVEL = len(LEVEL_EXP)
START_LEVEL = [1, 2, 4, 6]               # cấp khởi đầu khi chọn thẳng từ menu chọn màn
SUMMON_CAP_BASE = 5       # số linh thú tối đa ở cấp 1, mỗi cấp +1 (thẻ Linh Thú cộng thêm)
CAST_CD = 0.7             # thời gian hồi giữa hai lần triệu hồi (thẻ có thể giảm)
SUMMON_LIFE = 14.0
EXP_BOSS = 80
ORB_MAGNET = 80.0

# ---- cân bằng sinh tồn ----
HP_REGEN = 0.6            # máu tự hồi mỗi giây (trước đây 1,5)
MANA_REGEN = 6.0          # mana tự hồi mỗi giây (trước đây 9)
LEVELUP_HEAL = 15         # hồi máu khi lên cấp
# Quái thường thỉnh thoảng rơi hạt máu. Tỉ lệ cơ bản theo loại quái:
HEAL_CHANCE = {"grunt": 0.05, "runner": 0.05, "brute": 0.20}
HEAL_AMOUNT = {"grunt": 10, "runner": 10, "brute": 20}
HEAL_PITY = 0.004         # mỗi quái chết mà chưa rơi máu thì tỉ lệ cộng thêm (tối đa HEAL_PITY_MAX)
HEAL_PITY_MAX = 0.10
HEAL_LOW_HP = 0.35        # máu dưới mức này (so với tối đa) thì tỉ lệ nhân HEAL_LOW_MULT
HEAL_LOW_MULT = 1.8
HEAL_LIFE = 20.0          # hạt máu tồn tại bao lâu (giây)
HEAL_MAX_ON_MAP = 3

# ---- Kael tự tấn công (đạn phép bóng tối) ----
KAEL_ATK_CD = 0.9
KAEL_ATK_RANGE = 230
KAEL_ATK_DMG = 12

# ---- Thiên Phạt Hư Không: chuỗi ấn gây sát thương toàn bản đồ, tiêu hết Mana ----
DOOM_DMG = 150            # sát thương khi dùng hết 100% Mana (ít Mana hơn thì yếu hơn)
DOOM_MIN_MANA = 0.4       # cần ít nhất 40% Mana
DOOM_CD = 18.0
DOOM_BOSS_MULT = 0.6      # boss chịu 60% sát thương

# ---- vàng (dùng để làm mới thẻ khi lên cấp) ----
GOLD = {"grunt": (1, 2), "runner": (1, 2), "brute": (4, 7)}
REROLL_BASE = 20
REROLL_STEP = 10

# ---- animation (sprite) ----
ATK_ANIM = {"monster": 0.34, "summon": 0.32, "dragon": 0.42, "boss": 0.8}   # thời lượng animation đánh (giây)
DIE_TIME = 0.42                      # thời lượng animation chết của quái
ENDLESS_SCORE = {"grunt": 10, "runner": 15, "brute": 40}   # điểm cơ bản mỗi quái (nhân với hệ số combo)
ENDLESS_BOSS_EVERY = 5               # cứ 5 đợt gặp một boss; boss lần lượt theo 4 vùng rồi lặp lại, mạnh dần
SHAKE_SCALE = 1.0                    # độ mạnh rung màn hình (0 = tắt)
REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")
PLAYER_GROUND = 20                   # bàn chân Kael thấp hơn tâm bao nhiêu px
MONSTER_BAR_DY = {"grunt": 41, "runner": 40, "brute": 70}                 # độ cao thanh máu trên đầu sprite
SUMMON_BAR_DY = {"wolf": 32, "spider": 38, "knight": 56, "dragon": 46}
BOSS_BAR_DY = [104, 62, 96, 106]

GESTURE_NAMES = {
    "G1": "Nắm tay", "G2": "Bàn tay mở", "G3": "1 ngón",
    "G4": "Chữ V", "G5": "3 ngón", "G6": "Trỏ + út",
}

# ---- chém (tay phải vung chéo) ----
SLASH_DMG = 26
SLASH_REACH = 118
SLASH_CD = 0.45
SLASH_HALF_ANGLE = math.radians(62)

# ---- chiêu đặc biệt của TAY TRÁI (làm cử chỉ, giữ ~0,45 giây; chỉ tốn thời gian hồi chiêu) ----
DASH_SPEED = 1400.0
DASH_TIME = 0.16
SHOCK_RADIUS = 170
SHOCK_DMG = 42
SHIELD_HP = 60
SHIELD_TIME = 6.0
FRENZY_TIME = 7.0
SKILLS = {
    "dash": dict(name="Lướt Bóng", gesture="G4", key="Z", cd=4.0, unlock=1, color=(130, 200, 255),
                 desc="Lao nhanh theo hướng chạy, không bị thương lúc lướt."),
    "shock": dict(name="Sóng Chấn", gesture="G5", key="X", cd=9.0, unlock=1, color=(255, 170, 90),
                  desc="Chấn động xung quanh: gây sát thương, đẩy lùi, làm choáng."),
    "shield": dict(name="Khiên Bóng", gesture="G2", key="C", cd=15.0, unlock=2, color=(120, 160, 255),
                   desc="Khiên chặn tối đa 60 sát thương trong 6 giây."),
    "frenzy": dict(name="Cuồng Nộ", gesture="G6", key="V", cd=20.0, unlock=3, color=(255, 90, 110),
                   desc="Linh thú đánh nhanh và chạy nhanh hơn trong 7 giây."),
}

SPELLS = {
    "wolf": dict(name="Sói Bóng", seq=("G4",), cost=15, hp=40, dmg=10, speed=270,
                 range=20, cd=0.55, ranged=False, color=(130, 90, 220), unlock=1),
    "spider": dict(name="Nhện Bóng", seq=("G3", "G4"), cost=25, hp=35, dmg=6, speed=170,
                   range=170, cd=0.8, ranged=True, color=(170, 70, 210), unlock=2),
    "knight": dict(name="Hiệp Sĩ Bóng", seq=("G5", "G1"), cost=30, hp=170, dmg=13, speed=150,
                   range=24, cd=0.8, ranged=False, color=(90, 110, 230), unlock=3),
    "dragon": dict(name="Rồng Bóng", seq=("G1", "G4", "G2"), cost=50, hp=80, dmg=26, speed=170,
                   range=210, cd=1.0, ranged=True, color=(200, 60, 160), unlock=4),
    # Ấn đặc biệt: không triệu hồi thú mà giáng sét lên TOÀN BẢN ĐỒ, tiêu hết Mana. Có ngay từ đầu.
    "doom": dict(name="Thiên Phạt Hư Không", seq=("G2", "G5", "G2"), cost=0, hp=0, dmg=0, speed=0,
                 range=0, cd=0, ranged=False, color=(255, 225, 130), unlock=1, special=True),
}

MONSTERS = {
    "grunt": dict(hp=34, speed=72, dmg=7, r=14, exp=5, color=(110, 140, 90)),
    "runner": dict(hp=20, speed=132, dmg=6, r=11, exp=6, color=(205, 115, 70)),
    "brute": dict(hp=135, speed=50, dmg=14, r=23, exp=14, color=(125, 80, 155)),
}
MIX = [
    {"grunt": 1.0},
    {"grunt": 0.65, "runner": 0.35},
    {"grunt": 0.5, "runner": 0.3, "brute": 0.2},
    {"grunt": 0.4, "runner": 0.3, "brute": 0.3},
]

STAGES = [
    dict(name="Cổng bỏ hoang", boss="Goblin Chúa", boss_hp=1650, boss_dmg=20, boss_speed=62,
         kills=60, warn=1.6, interval=3.6, aoe=1,
         floor=(40, 31, 27), line=(52, 42, 36),
         story=["Kael sống sót trong một Cổng bị bỏ rơi.",
                "Hệ Thống Cổ Ấn thức tỉnh trong tay cậu.",
                "Chạy quanh hang động, kết ấn gọi linh thú để diệt quái."]),
    dict(name="Rừng sương mù", boss="Nhện Mặt Nạ", boss_hp=2400, boss_dmg=22, boss_speed=70,
         kills=90, warn=1.4, interval=3.2, aoe=1,
         floor=(24, 42, 34), line=(32, 54, 44),
         story=["Sương mù che kín mọi lối đi.",
                "Nhện Mặt Nạ giăng lưới giữa rừng ma.",
                "Một lệnh ấn mới vừa được mở khoá."]),
    dict(name="Hầm băng", boss="Hiệp sĩ Băng", boss_hp=3400, boss_dmg=24, boss_speed=78,
         kills=120, warn=1.2, interval=2.8, aoe=2,
         floor=(30, 52, 76), line=(42, 66, 92),
         story=["Hơi lạnh buốt thấu xương.",
                "Hiệp sĩ Băng canh giữ tầng sâu nhất.",
                "Cậu cần một chiến binh phòng thủ."]),
    dict(name="Ngai Hư Không", boss="Vua Hư Không", boss_hp=4800, boss_dmg=26, boss_speed=86,
         kills=160, warn=1.0, interval=2.4, aoe=3,
         floor=(40, 22, 60), line=(54, 32, 78),
         story=["Vua Hư Không từng là Triệu Hồi Sư đời trước,",
                "bị chính quân đoàn của mình nuốt chửng.",
                "Sức mạnh nào cũng cần được kiểm soát."]),
]


# ----------------------------------------------------------------------
# Tiện ích
# ----------------------------------------------------------------------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def lit(color, on):
    """Sáng lên khi trúng đòn (trộn 35% với màu trắng)."""
    if not on:
        return color
    return tuple(int(c * 0.65 + 255 * 0.35) for c in color)


def fade(color, p):
    k = max(0.0, 1.0 - p)
    return tuple(int(c * k) for c in color)


def draw_text(surf, font, s, color, pos, anchor="topleft", shadow=True):
    img = font.render(s, True, color)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(font.render(s, True, (0, 0, 0)), rect.move(2, 2))
    surf.blit(img, rect)
    return rect


def bar(surf, x, y, w, h, frac, color, back=(28, 28, 44)):
    frac = clamp(frac, 0, 1)
    pygame.draw.rect(surf, back, (x, y, w, h), border_radius=4)
    if frac > 0:
        pygame.draw.rect(surf, color, (x, y, int(w * frac), h), border_radius=4)
    pygame.draw.rect(surf, (190, 190, 215), (x, y, w, h), 1, border_radius=4)


def wrap_text(font, text, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.size(t)[0] <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def pick(weights):
    r, acc = random.random(), 0.0
    for k, w in weights.items():
        acc += w
        if r <= acc:
            return k
    return next(iter(weights))


# ----------------------------------------------------------------------
# Máy trạng thái nhận chuỗi kết ấn
# ----------------------------------------------------------------------
class SpellFSM:
    HOLD = 0.4      # giữ cử chỉ ổn định bao lâu mới tính
    GAP = 1.2       # nghỉ tối đa giữa hai cử chỉ
    REARM = 0.2     # phải rời cử chỉ vừa tính ít nhất bấy lâu mới tính lại được

    def __init__(self):
        self.spells = {}
        self.serial = 0
        self.reset()

    def set_spells(self, spells):
        self.spells = dict(spells)

    def reset(self, block=None):
        self.buffer = []
        self.since_last = 0.0
        self.cand = None
        self.cand_t = 0.0
        self.last_registered = block
        self.armed = block is None
        self.release_t = 0.0
        self.message = ""
        self.message_t = 0.0

    def _say(self, text):
        self.message, self.message_t = text, 1.4
        self.serial += 1

    def _is_prefix(self, seq):
        n = len(seq)
        return any(tuple(s[:n]) == tuple(seq) for s in self.spells.values())

    def _exact(self, seq):
        for sid, s in self.spells.items():
            if tuple(s) == tuple(seq):
                return sid
        return None

    def interrupt(self):
        if self.buffer:
            self.buffer = []
            self._say("Chuỗi ấn bị ngắt!")

    def push(self, g):
        """Đăng ký một cử chỉ đã xác nhận. Trả về id linh thú nếu chuỗi hoàn tất."""
        self.since_last = 0.0
        trial = self.buffer + [g]
        if self._is_prefix(trial):
            self.buffer = trial
        elif self._is_prefix([g]):
            self.buffer = [g]
        else:
            self.buffer = []
            self._say("Sai ấn!")
            return None
        sid = self._exact(self.buffer)
        if sid:
            self.buffer = []
            return sid
        return None

    def update(self, raw, dt):
        self.message_t = max(0.0, self.message_t - dt)
        if self.buffer:
            self.since_last += dt
            if self.since_last > self.GAP:
                self.buffer = []
                self._say("Hết thời gian kết ấn")

        if raw == self.last_registered:
            self.release_t = 0.0
        else:
            self.release_t += dt
            if self.release_t >= self.REARM:
                self.armed = True

        if raw != self.cand:
            self.cand, self.cand_t = raw, 0.0
        else:
            self.cand_t += dt

        if raw is not None and self.armed and self.cand_t >= self.HOLD:
            self.armed = False
            self.last_registered = raw
            self.release_t = 0.0
            return self.push(raw)
        return None

    @property
    def progress(self):
        if self.cand and self.armed:
            return min(1.0, self.cand_t / self.HOLD)
        return 0.0


class HoldTrigger:
    """Giữ một cử chỉ đủ lâu thì kích hoạt một lần; phải đổi cử chỉ rồi mới kích hoạt lại được."""

    def __init__(self, hold=0.45, rearm=0.3):
        self.hold, self.rearm = hold, rearm
        self.reset()

    def reset(self):
        self.cand, self.t = None, 0.0
        self.last, self.rel = None, 0.0
        self.armed = True

    def update(self, raw, dt):
        if raw == self.last:
            self.rel = 0.0
        else:
            self.rel += dt
            if self.rel >= self.rearm:
                self.armed = True
        if raw != self.cand:
            self.cand, self.t = raw, 0.0
        else:
            self.t += dt
        if raw is not None and self.armed and self.t >= self.hold:
            self.armed = False
            self.last = raw
            self.rel = 0.0
            return raw
        return None


# ----------------------------------------------------------------------
# Thực thể (toạ độ thế giới)
# ----------------------------------------------------------------------
class Entity:
    def __init__(self, x, y, hp, r):
        self.x, self.y = float(x), float(y)
        self.hp = self.max_hp = float(hp)
        self.r = r
        self.slow = 0.0
        self.cd = 0.0
        self.hit = 0.0
        self.stun = 0.0
        self.poison_t = 0.0       # còn bị độc bao lâu
        self.poison_dps = 0.0
        self.last = ""           # nguồn đòn cuối: "summon" | "kael"
        self.face = 1.0          # 1 = quay phải, -1 = quay trái (sprite tự lật theo)
        self.clock = random.random() * 3.0   # đồng hồ animation đi bộ
        self.atk_t = 0.0         # còn bao lâu nữa thì hết animation đánh


class Player(Entity):
    def __init__(self):
        super().__init__(WORLD_W / 2, WORLD_H / 2, 100, 17)
        self.mana = 60.0
        self.max_mana = 100.0
        self.vx = self.vy = 0.0
        self.inv = 0.0
        self.face = 1.0
        self.dash_t = 0.0
        self.dash_dir = (1.0, 0.0)
        self.shield_t = 0.0
        self.shield_hp = 0.0
        self.act = ""             # animation đang chơi: "cast" | "slash"
        self.act_t = 0.0          # còn bao lâu
        self.act_dur = 1.0


class Summon(Entity):
    def __init__(self, sid, x, y, mult):
        spec = SPELLS[sid]
        super().__init__(x, y, spec["hp"], 16 if sid != "knight" else 20)
        self.sid = sid
        self.dmg = spec["dmg"] * mult
        self.life = SUMMON_LIFE
        self.phase = random.random() * 6
        self.ang = random.random() * math.tau


class Monster(Entity):
    def __init__(self, kind, x, y, stage):
        m = MONSTERS[kind]
        super().__init__(x, y, m["hp"] * (1 + 0.45 * stage), m["r"])
        self.kind = kind
        self.speed = m["speed"] * (1 + 0.06 * stage)
        self.dmg = m["dmg"] + stage
        self.exp = m["exp"]
        self.color = m["color"]


class Boss(Entity):
    def __init__(self, cfg, x, y):
        super().__init__(x, y, cfg["boss_hp"], 54)
        self.cd = 2.2
        self.touch = 0.0
        self.minion_t = 8.0
        self.wave_cd = 6.0        # đòn sóng xung kích quanh người boss


class Orb:
    def __init__(self, x, y, val):
        self.x, self.y, self.val = x, y, val
        self.phase = random.random() * 6


class HealOrb:
    def __init__(self, x, y, amount):
        self.x, self.y, self.amount = x, y, amount
        self.life = HEAL_LIFE
        self.phase = random.random() * 6


class Fx:
    def __init__(self, kind, dur, **kw):
        self.kind, self.t, self.dur = kind, 0.0, dur
        self.__dict__.update(kw)


# ----------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------
class Game:
    def __init__(self, fonts):
        self.f = fonts
        self.props = [self._make_props(i) for i in range(len(STAGES))]
        self.fsm = SpellFSM()
        self.t = 0.0
        self.state = "title"
        self.level, self.exp = 1, 0
        self.stage_idx = 0
        self.pending_stage = 0
        self.snapshot = (1, 0)
        self.adv_hold = 0.0
        self.arise_t = 0.0
        self.msg, self.msg_t = "", 0.0
        self.banner = None
        self.combo, self.combo_t = 0, 0.0
        self.move_vec = (0.0, 0.0)
        self.cam_x = self.cam_y = 0.0
        self.events = []          # tên sự kiện âm thanh, main.py đọc rồi phát
        self._buf_len = 0
        self._serial = 0
        # --- thẻ nâng cấp, vàng (giữ xuyên suốt các màn)
        self.cards = {}
        self.st = C.compute_stats(self.cards)
        self.gold = 0
        self.pending_cards = 0
        self.card_choices = []
        self.card_rerolls = 0
        self.card_trigger = HoldTrigger(0.6, 0.4)
        self._last_gesture = None
        self.mouse = (0, 0)
        self.aegis_hp = 0.0
        self.aegis_t = 0.0
        self.endless = False             # đang chơi chế độ Vô tận?
        self.highscores = []             # bảng kỷ lục (danh sách dict), main.py nối với settings để lưu
        self.save_flag = False           # báo cho main.py biết cần ghi save.json
        self.spr = SP.SpriteBank()       # ảnh nhân vật (assets/sprites/*.png); thiếu ảnh thì vẽ hình khối
        self.spr.load()
        self.bg = BG.BackgroundBank()    # ảnh nền (assets/backgrounds/*.png); thiếu ảnh thì dùng nền cũ
        self.bg.load()
        self.story = ST.StoryPlayer(fonts, self.bg)   # phát cốt truyện (chữ chạy dần trên nền tranh)
        self.story_seen = []             # các chương đã xem (settings nối vào để lưu)
        self.story_cid, self.story_then = None, None
        self.exit_request = False        # xem lại chương từ menu xong -> báo main.py mở lại màn Cốt truyện
        self._clear_stage_objects()

    # -------------------- khởi tạo / chuyển trạng thái -----------------
    def _clear_stage_objects(self):
        self.player = Player()
        self.cast_t = 0.0
        self.doom_cd = 0.0
        self.kael_cd = 0.0
        self._apply_stats(initial=True)
        self.cfg = STAGES[self.stage_idx]
        self.summons, self.monsters, self.orbs = [], [], []
        self.skill_cd = {k: 0.0 for k in SKILLS}
        self.slash_cd = 0.0
        self.frenzy_t = 0.0
        self.left_trigger = HoldTrigger()
        self.heals = []
        self.no_drop = 0          # số quái chết liên tiếp chưa rơi máu
        self.zones, self.effects, self.popups = [], [], []
        self.corpses = []         # xác quái đang chơi animation chết
        self.stats = dict(seal_ok=0, seal_wrong=0, seal_timeout=0, casts=0, slashes=0, t=0.0)   # số liệu kết ấn
        self.seal_pulse = self.seal_bad = 0.0     # hiệu ứng ô ấn: vừa đúng / vừa sai
        self.shake_t = self.shake_dur = self.shake_a = 0.0
        self.sh_x = self.sh_y = 0
        self.score, self.score_flash, self._time_acc = 0, 0.0, 0.0       # chế độ Vô tận
        self.wave, self.wave_phase, self.wave_t = 0, "idle", 0.0
        self.wave_need, self.wave_spawned, self.wave_time = 0, 0, 0.0
        self.total_kills, self.endless_result = 0, None
        self.boss = None
        self.boss_pos = (WORLD_W / 2, WORLD_H / 2)
        self.phase = "hunt"
        self.kills = 0
        self.stage_t = 0.0
        self.spawn_t = 1.0
        self.intro_t = 0.0
        self._follow_camera(snap=True)

    def _ev(self, name):
        self.events.append(name)

    def start_from_menu(self, idx):
        """Bắt đầu màn `idx` được chọn từ menu: đặt cấp khởi đầu rồi hiện màn giới thiệu."""
        self.endless = False
        self.level = START_LEVEL[idx]
        self.exp = LEVEL_EXP[self.level - 1]
        self.cards, self.gold = {}, 0
        self.pending_cards = self.level - 1       # được chọn thẻ cho các cấp đã có
        self.st = C.compute_stats(self.cards)
        self.stage_idx = idx
        self._clear_stage_objects()
        self.fsm.reset()
        self.adv_hold = 0.0
        self.banner = None
        self.go_story(idx)

    def reset_to_menu(self):
        self.endless = False
        self.state = "title"
        self.level, self.exp = 1, 0
        self.cards, self.gold, self.pending_cards = {}, 0, 0
        self.st = C.compute_stats(self.cards)
        self.stage_idx = 0
        self._clear_stage_objects()
        self.fsm.reset()
        self.banner = None

    def _unlock_lv(self):
        """Cấp mở khóa linh thú / kỹ năng. Chiến dịch: theo màn. Vô tận: mở dần theo đợt (2 đợt một cấp)."""
        if self.endless:
            return min(4, 1 + max(0, self.wave - 1) // 2)
        return self.stage_idx + 1

    def unlocked(self):
        return {sid: s["seq"] for sid, s in SPELLS.items()
                if s["unlock"] <= self._unlock_lv()}

    def begin_stage(self, idx, held=None):
        self.stage_idx = idx
        self.snapshot = (self.level, self.exp, dict(self.cards), self.gold, self.pending_cards)
        self._clear_stage_objects()
        self.fsm.set_spells(self.unlocked())
        self.fsm.reset(block=held)
        self.combo, self.combo_t = 0, 0.0
        self.state = "playing"
        self.show_banner(self.cfg["name"], f"Màn {idx + 1}/{len(STAGES)}", 2.2)

    def go_story(self, idx):
        if idx == 0 and not self.endless:
            self._chapter_then("prologue", ("brief", 0))     # vào Màn 1: xem chương mở đầu nếu chưa xem
            return
        self.pending_stage = idx
        self.state = "story"

    # ---------------- cốt truyện ----------------
    def _play_chapter(self, cid, then):
        self.story_cid, self.story_then = cid, then
        self.story.start(cid)
        self.adv_hold = 0.0
        self.state = "cutscene"

    def _run_then(self, then):
        kind = then[0]
        if kind == "brief":
            self.pending_stage = then[1]
            self.state = "story"
        elif kind == "victory":
            self.state = "victory"
            self._ev("victory")
        elif kind == "menu":
            self.state = "title"
            self.exit_request = True

    def _chapter_then(self, cid, then):
        """Phát chương `cid` nếu chưa xem, rồi chạy bước `then`. Đã xem rồi thì đi thẳng tới bước tiếp."""
        if cid and cid not in self.story_seen and not self.endless:
            self._play_chapter(cid, then)
        else:
            self._run_then(then)

    def play_chapter(self, cid):
        """Xem lại một chương từ menu Cốt truyện."""
        self.endless = False
        self._play_chapter(cid, ("menu",))

    def _finish_cutscene(self):
        if self.story_cid not in self.story_seen:
            self.story_seen.append(self.story_cid)
            self.save_flag = True
        self._run_then(self.story_then)

    def skip_story(self):
        self.story.skip()
        self._finish_cutscene()

    def advance(self, held=None):
        s = self.state
        if s == "title":
            self.endless = False
            self.level, self.exp = 1, 0
            self.cards, self.gold, self.pending_cards = {}, 0, 0
            self.st = C.compute_stats(self.cards)
            self.go_story(0)
        elif s == "story":
            self.begin_stage(self.pending_stage, held)
        elif s == "cutscene":
            self.story.advance()
            if self.story.done:
                self._finish_cutscene()
        elif s == "arise" and self.arise_t <= 0:
            cid = ST.after_stage_chapter(self.stage_idx)            # chương cốt truyện mở khóa sau boss này
            if self.stage_idx + 1 < len(STAGES):
                self._chapter_then(cid, ("brief", self.stage_idx + 1))
            else:
                self._chapter_then(cid, ("victory",))
        elif s == "gameover" and self.endless:
            self.start_endless(held)                    # Vô tận: thua là chơi lại từ đầu
        elif s == "gameover":
            self.level, self.exp, cards, self.gold, self.pending_cards = self.snapshot
            self.cards = dict(cards)
            self.st = C.compute_stats(self.cards)
            self.begin_stage(self.stage_idx, held)
        elif s == "victory":
            self.stage_idx = 0
            self._clear_stage_objects()
            self.state = "title"

    # ===================== CHẾ ĐỘ VÔ TẬN =====================
    def start_endless(self, held=None):
        """Vô tận: sống sót qua các đợt quái ngày càng mạnh, mỗi 5 đợt có boss. Tính điểm, lưu kỷ lục."""
        self.endless = True
        self.level, self.exp = 1, 0
        self.cards, self.gold, self.pending_cards = {}, 0, 0
        self.st = C.compute_stats(self.cards)
        self.stage_idx = 0
        self.snapshot = (self.level, self.exp, dict(self.cards), self.gold, self.pending_cards)
        self._clear_stage_objects()
        self.fsm.reset(block=held)
        self.combo, self.combo_t = 0, 0.0
        self.adv_hold = 0.0
        self.banner = None
        self.phase = "endless"
        self.state = "playing"
        self._start_wave(1)

    def _endless_cfg(self, group):
        """Cấu hình vùng + boss cho nhóm 5 đợt thứ `group` (0,1,2...). Qua mỗi vòng 4 vùng boss mạnh hơn."""
        biome = group % len(STAGES)
        loop = group // len(STAGES)
        cfg = dict(STAGES[biome])
        cfg["boss_hp"] = cfg["boss_hp"] * (1 + 0.6 * loop)
        cfg["boss_dmg"] = cfg["boss_dmg"] * (1 + 0.15 * loop)
        cfg["interval"] = cfg["interval"] * max(0.6, 1 - 0.07 * loop)
        return biome, loop, cfg

    def _start_wave(self, n):
        old = set(self.unlocked())
        self.wave = n
        group = (n - 1) // ENDLESS_BOSS_EVERY
        biome, loop, cfg = self._endless_cfg(group)
        changed = biome != self.stage_idx
        self.stage_idx = biome
        self.cfg = cfg
        self.fsm.set_spells(self.unlocked())
        self.wave_spawned, self.wave_time = 0, 0.0
        boss_wave = n % ENDLESS_BOSS_EVERY == 0
        self.wave_need = 8 + 2 * n if boss_wave else 10 + 4 * n
        self.kills = 0
        self.wave_phase, self.wave_t = "intro", 2.6
        self.spawn_t = 1.2
        sub = "Boss sắp xuất hiện!" if boss_wave else f"{self.wave_need} quái"
        if changed and n > 1:
            sub = f"Vùng mới: {cfg['name']}"
            self.effects.append(Fx("flash", 0.9, color=(255, 255, 255)))
        self.show_banner(f"ĐỢT {n}", sub, 2.4)
        new = [SPELLS[s]["name"] for s in self.unlocked() if s not in old]
        if new and n > 1:
            self.say("Mở khóa: " + ", ".join(new), 3.0)

    def _endless_mix(self):
        w = self.wave
        brute = min(0.36, max(0.0, 0.045 * (w - 3)))
        runner = min(0.34, 0.07 * (w - 1))
        grunt = max(0.2, 1.0 - brute - runner)
        tot = grunt + brute + runner
        return {"grunt": grunt / tot, "runner": runner / tot, "brute": brute / tot}

    def _add_score(self, base, popup=None, mult=True):
        if not self.endless:
            return 0
        m = 1.0 + min(self.combo, 30) * 0.05 if mult else 1.0
        pts = int(round(base * m))
        self.score += pts
        self.score_flash = 0.4
        if popup:
            p = self.player
            self.popups.append([p.x, p.y - 60, popup.format(pts=self._fmt(pts)), (255, 225, 120), 0.0])
        return pts

    @staticmethod
    def _fmt(n):
        return f"{int(n):,}".replace(",", ".")

    def _wave_clear(self, boss=False):
        p = self.player
        bonus = 100 * self.wave + (0 if boss else max(0, int(60 - self.wave_time)) * 5)
        self._add_score(bonus, "Hoàn thành đợt! +{pts}", mult=False)
        p.hp = min(p.max_hp, p.hp + p.max_hp * (0.6 if boss else 0.3))
        p.mana = p.max_mana
        self._ev("levelup")
        self._start_wave(self.wave + 1)

    def _update_endless(self, dt):
        self.score_flash = max(0.0, self.score_flash - dt)
        if self.wave_phase == "intro":
            self.wave_t -= dt
            if self.wave_t <= 0:
                if self.wave % ENDLESS_BOSS_EVERY == 0:
                    self.wave_phase, self.wave_t = "boss_intro", 2.2
                    self.show_banner(self.cfg["boss"], "Boss xuất hiện!", 2.2)
                    self._ev("boss")
                else:
                    self.wave_phase = "fight"
            return
        if self.wave_phase == "boss_intro":
            self.wave_t -= dt
            if self.wave_t <= 0:
                p = self.player
                for _ in range(20):
                    a = random.random() * math.tau
                    bx, by = p.x + math.cos(a) * 420, p.y + math.sin(a) * 420
                    if 80 < bx < WORLD_W - 80 and 80 < by < WORLD_H - 80:
                        break
                else:
                    bx, by = WORLD_W / 2, WORLD_H / 2
                self.boss = Boss(self.cfg, bx, by)
                self.wave_phase = "boss"
            return

        self.wave_time += dt
        self._time_acc += dt * 2                    # sống sót: 2 điểm mỗi giây
        whole = int(self._time_acc)
        if whole:
            self.score += whole
            self._time_acc -= whole
        w = self.wave
        self.spawn_t -= dt
        if self.spawn_t <= 0:
            boss_on = self.wave_phase == "boss"
            self.spawn_t = max(0.14, 0.62 - 0.028 * w) * (2.2 if boss_on else 1.0)
            cap = min(110, 36 + 4 * w)
            if boss_on:
                cap = min(cap, 28)
            if len(self.monsters) < cap and (boss_on or self.wave_spawned < self.wave_need):
                if self._spawn_monster() and not boss_on:
                    self.wave_spawned += 1
        if self.wave_phase == "fight" and self.wave_spawned >= self.wave_need and not self.monsters:
            self._wave_clear()

    def _endless_boss_down(self):
        b = self.boss
        loop = ((self.wave - 1) // ENDLESS_BOSS_EVERY) // len(STAGES)
        self.shake(14.0, 0.8)
        for _ in range(3):
            self.effects.append(Fx("ring", 1.0 + random.random() * 0.5, x=b.x, y=b.y,
                                   color=(170, 90, 255), r0=20, r1=180 + random.random() * 80))
        self.boss = None
        self.zones = []
        self.monsters = []
        self.add_exp(EXP_BOSS)
        self.gold += int(round((40 + 15 * self.stage_idx) * self.st["gold"]))
        self._add_score(3000 * (1 + loop), "BOSS HẠ GỤC! +{pts}", mult=False)
        self._ev("arise")
        self._wave_clear(boss=True)

    def _finish_endless(self):
        """Gọi khi Kael gục ở chế độ Vô tận: ghi vào bảng kỷ lục."""
        rec = dict(score=int(self.score), wave=self.wave, kills=self.total_kills,
                   time=int(self.stats["t"]), level=self.level, date=time.strftime("%d/%m/%Y"))
        prev_best = max((h.get("score", 0) for h in self.highscores), default=0)
        rank, new_best = None, False
        if rec["score"] > 0:
            self.highscores.append(rec)
            self.highscores.sort(key=lambda h: h.get("score", 0), reverse=True)
            del self.highscores[10:]
            rank = next((i + 1 for i, h in enumerate(self.highscores) if h is rec), None)
            new_best = rec["score"] > prev_best
            self.save_flag = True
        self.endless_result = dict(rec=rec, rank=rank, new_best=new_best, prev_best=prev_best)

    def show_banner(self, text, sub="", dur=2.0):
        self.banner = dict(text=text, sub=sub, t=0.0, dur=dur)

    def say(self, text, dur=1.6):
        self.msg, self.msg_t = text, dur

    # -------------------- cập nhật ---------------------------------------
    def update(self, dt, inp):
        self.t += dt
        self.msg_t = max(0.0, self.msg_t - dt)
        self.shake_t = max(0.0, self.shake_t - dt)
        if self.shake_t > 0 and SHAKE_SCALE > 0:
            k = self.shake_a * SHAKE_SCALE * (self.shake_t / max(0.01, self.shake_dur))
            self.sh_x, self.sh_y = int(random.uniform(-k, k)), int(random.uniform(-k, k))
        else:
            self.sh_x = self.sh_y = 0
        if self.banner:
            self.banner["t"] += dt
            if self.banner["t"] >= self.banner["dur"]:
                self.banner = None

        self._last_gesture = inp.gesture
        self.mouse = getattr(inp, "mouse", self.mouse)
        if self.state == "cards":
            self._update_cards(dt, inp)
            return

        if self.state != "playing":
            adv = inp.advance
            if inp.gesture == "G2":
                self.adv_hold += dt
            else:
                self.adv_hold = 0.0
            if self.adv_hold >= 0.8:
                adv, self.adv_hold = True, 0.0
            if self.state == "arise":
                self.arise_t -= dt
                self._update_fx(dt)
            elif self.state == "cutscene":
                self.story.update(dt)
            if adv:
                self.advance(held=inp.gesture)
            return
        self._update_play(dt, inp)
        if self.state == "playing" and self.pending_cards > 0:
            self._open_cards()

    def _follow_camera(self, snap=False, dt=0.0):
        p = self.player
        tx = clamp(p.x - W / 2, 0, WORLD_W - W)
        ty = clamp(p.y - H / 2, 0, WORLD_H - H)
        if snap:
            self.cam_x, self.cam_y = tx, ty
        else:
            k = min(1.0, 9.0 * dt)
            self.cam_x += (tx - self.cam_x) * k
            self.cam_y += (ty - self.cam_y) * k

    def _update_play(self, dt, inp):
        p = self.player
        self.stage_t += dt
        p.hit = max(0.0, p.hit - dt)
        p.inv = max(0.0, p.inv - dt)
        p.act_t = max(0.0, p.act_t - dt)
        p.clock += dt
        st = self.st
        p.mana = min(p.max_mana, p.mana + MANA_REGEN * st["mana_regen"] * dt)
        p.hp = min(p.max_hp, p.hp + (HP_REGEN + st["hp_regen"]) * dt)
        self.cast_t = max(0.0, self.cast_t - dt)
        self.doom_cd = max(0.0, self.doom_cd - dt)
        self.combo_t = max(0.0, self.combo_t - dt)
        if self.combo_t == 0:
            self.combo = 0

        # --- di chuyển (kiểu cần điều khiển)
        mx, my = inp.move
        mag = math.hypot(mx, my)
        if mag > 1:
            mx, my, mag = mx / mag, my / mag, 1.0
        self.move_vec = (mx, my)
        if p.dash_t > 0:                       # đang lướt
            p.dash_t -= dt
            p.x = clamp(p.x + p.dash_dir[0] * DASH_SPEED * dt, 28, WORLD_W - 28)
            p.y = clamp(p.y + p.dash_dir[1] * DASH_SPEED * dt, 28, WORLD_H - 28)
            p.vx = p.vy = 0.0
        else:
            k = min(1.0, 12.0 * dt)
            spd = PLAYER_SPEED * st["move"]
            p.vx += (mx * spd - p.vx) * k
            p.vy += (my * spd - p.vy) * k
            p.x = clamp(p.x + p.vx * dt, 28, WORLD_W - 28)
            p.y = clamp(p.y + p.vy * dt, 28, WORLD_H - 28)
        if mag > 0.1:
            p.face = 1.0 if mx >= 0 else -1.0

        # --- kết ấn
        for g in inp.key_gestures:
            sid = self.fsm.push(g)
            if sid:
                self.cast(sid)
        sid = self.fsm.update(inp.gesture, dt)
        if sid:
            self.cast(sid)
        nb = len(self.fsm.buffer)
        if nb > self._buf_len:
            self._ev("tick")
            self.stats["seal_ok"] += 1
            self.seal_pulse = 0.35
        self._buf_len = nb
        self.seal_pulse = max(0.0, self.seal_pulse - dt)
        self.seal_bad = max(0.0, self.seal_bad - dt)
        self.stats["t"] += dt
        if self.fsm.serial != self._serial:
            self._serial = self.fsm.serial
            if self.fsm.message == "Sai ấn!":
                self._ev("wrong")
                self.stats["seal_wrong"] += 1
                self.seal_bad = 0.45
            elif self.fsm.message == "Hết thời gian kết ấn":
                self.stats["seal_timeout"] += 1
                self.seal_bad = 0.45

        # --- chém (tay phải vung chéo) và chiêu đặc biệt của tay trái
        self.slash_cd = max(0.0, self.slash_cd - dt)
        self.frenzy_t = max(0.0, self.frenzy_t - dt)
        for key in self.skill_cd:
            self.skill_cd[key] = max(0.0, self.skill_cd[key] - dt)
        if p.shield_t > 0:
            p.shield_t = max(0.0, p.shield_t - dt)
        slash_dir = getattr(inp, "slash", None)
        if slash_dir is not None or getattr(inp, "key_slash", False):
            self.do_slash(slash_dir)
        pose = self.left_trigger.update(getattr(inp, "left_gesture", None), dt)
        if pose:
            for sid, sk in SKILLS.items():
                if sk["gesture"] == pose and sk["unlock"] <= self._unlock_lv():
                    self.use_skill(sid, quiet=True)
        for sid in getattr(inp, "key_skills", []):
            self.use_skill(sid)

        self._update_kael(dt)
        self._tick_status(dt)
        self._update_spawns(dt)
        self._update_boss(dt)
        self._update_monsters(dt)
        self._update_summons(dt)
        self._update_orbs(dt)
        self._update_heals(dt)
        self._update_fx(dt)

        # --- dọn xác
        for m in [m for m in self.monsters if m.hp <= 0]:
            self.monsters.remove(m)
            if self.spr.has(m.kind):
                self.corpses.append(dict(kind=m.kind, x=m.x, y=m.y, face=m.face, t=0.0))
            self.kills += 1
            self._ev("kill")
            self._fx_burst(m.x, m.y, m.color)
            self.orbs.append(Orb(m.x, m.y, m.exp))
            self._maybe_drop_heal(m)
            self._on_kill(m)
            if self.endless:
                self.total_kills += 1
                self._add_score(ENDLESS_SCORE.get(m.kind, 10))
        for s in [s for s in self.summons if s.hp <= 0 or s.life <= 0]:
            self.summons.remove(s)
            self._fx_burst(s.x, s.y, SPELLS[s.sid]["color"])

        if self.boss and self.boss.hp <= 0:
            self._boss_defeated()
        elif p.hp <= 0:
            self.state = "gameover"
            self._ev("gameover")
            self._log_session("thua")
            if self.endless:
                self._finish_endless()
            self.fsm.reset()
        self._follow_camera(dt=dt)

    # --- quái spawn liên tục
    def _update_spawns(self, dt):
        if self.endless:
            self._update_endless(dt)
            return
        cfg = self.cfg
        if self.phase == "hunt" and self.kills >= cfg["kills"]:
            self.phase = "boss_intro"
            self.intro_t = 2.2
            self.show_banner(cfg["boss"], "Boss xuất hiện!", 2.2)
            self._ev("boss")
        elif self.phase == "boss_intro":
            self.intro_t -= dt
            if self.intro_t <= 0:
                p = self.player
                for _ in range(20):
                    a = random.random() * math.tau
                    bx, by = p.x + math.cos(a) * 420, p.y + math.sin(a) * 420
                    if 80 < bx < WORLD_W - 80 and 80 < by < WORLD_H - 80:
                        break
                else:
                    bx, by = WORLD_W / 2, WORLD_H / 2
                self.boss = Boss(cfg, bx, by)
                self.phase = "boss"

        self.spawn_t -= dt
        if self.spawn_t <= 0:
            base = max(0.18, 0.72 - 0.10 * self.stage_idx)
            ramp = 1.6 - min(0.6, self.stage_t / 150.0)
            self.spawn_t = base * ramp * (2.2 if self.phase in ("boss", "boss_intro") else 1.0)
            if len(self.monsters) < 60 + 8 * self.stage_idx:
                self._spawn_monster()

    def _spawn_monster(self, near=None):
        p = self.player
        for _ in range(12):
            a = random.random() * math.tau
            if near:
                d = random.uniform(40, 90)
                x, y = near[0] + math.cos(a) * d, near[1] + math.sin(a) * d
            else:
                d = random.uniform(540, 700)
                x, y = p.x + math.cos(a) * d, p.y + math.sin(a) * d
            if 30 < x < WORLD_W - 30 and 30 < y < WORLD_H - 30:
                if near or math.hypot(x - p.x, y - p.y) > 480:
                    break
        else:
            return False
        if self.endless:                                    # Vô tận: quái mạnh dần theo đợt
            w = self.wave
            m = Monster(pick(self._endless_mix()), x, y, self.stage_idx)
            m.hp = m.max_hp = m.hp * (1 + 0.11 * (w - 1))
            m.speed *= 1 + min(0.5, 0.012 * w)
            m.dmg *= 1 + min(1.5, 0.04 * (w - 1))
            m.exp *= 1 + 0.05 * (w - 1)
            self.monsters.append(m)
            return True
        kind = pick(MIX[self.stage_idx])
        m = Monster(kind, x, y, self.stage_idx)
        ts = min(1.9, 1 + 0.14 * self.stage_t / 60.0)      # càng ở lâu trong màn, quái càng trâu
        m.hp = m.max_hp = m.hp * ts
        m.speed *= 1 + 0.25 * (ts - 1)
        self.monsters.append(m)
        return True

    # --- boss
    def _update_boss(self, dt):
        b = self.boss
        if not b:
            return
        cfg, p = self.cfg, self.player
        b.slow = max(0.0, b.slow - dt)
        b.hit = max(0.0, b.hit - dt)
        b.touch = max(0.0, b.touch - dt)
        b.atk_t = max(0.0, b.atk_t - dt)
        rate = 0.6 if b.slow > 0 else 1.0

        dx, dy = p.x - b.x, p.y - b.y
        d = math.hypot(dx, dy) or 1.0
        if abs(dx) > 6:
            b.face = 1.0 if dx > 0 else -1.0
        b.clock += dt * rate * (1.0 if d > 80 else 0.3)
        if d > 80:
            sp = cfg["boss_speed"] * rate * dt
            b.x += dx / d * sp
            b.y += dy / d * sp
        elif b.touch <= 0:
            self.hurt_player(cfg["boss_dmg"] * 0.7)
            b.touch = 1.3
            b.atk_t = ATK_ANIM["boss"]

        b.cd -= dt * rate
        if b.cd <= 0:
            for _ in range(cfg["aoe"]):
                x = p.x + random.uniform(-70, 70)
                y = p.y + random.uniform(-70, 70)
                self.zones.append(dict(x=x, y=y, r=92, t=cfg["warn"], warn=cfg["warn"], fx=0.0))
            b.cd = cfg["interval"]
            b.atk_t = ATK_ANIM["boss"]

        b.wave_cd -= dt * rate
        if b.wave_cd <= 0:
            if d < 330:                      # chỉ tung sóng khi người chơi ở gần
                rr = 150 + 12 * self.stage_idx
                self.zones.append(dict(x=b.x, y=b.y, r=rr, t=1.1, warn=1.1, fx=0.0, kind="wave"))
                b.atk_t = ATK_ANIM["boss"]
                b.wave_cd = max(5.0, 9.0 - 0.8 * self.stage_idx)
            else:
                b.wave_cd = 1.0

        if self.stage_idx >= 2:
            b.minion_t -= dt
            if b.minion_t <= 0:
                for _ in range(3):
                    self._spawn_monster(near=(b.x, b.y))
                b.minion_t = 9.0

        for z in list(self.zones):
            if z["fx"] > 0:
                z["fx"] -= dt
                if z["fx"] <= 0:
                    self.zones.remove(z)
                continue
            wave = z.get("kind") == "wave"
            if wave:                         # vùng sóng bám theo boss trong lúc gồng
                z["x"], z["y"] = b.x, b.y
            z["t"] -= dt * rate
            if z["t"] <= 0:
                z["fx"] = 0.35
                self._ev("slam")
                self._fx_burst(z["x"], z["y"], (255, 130, 80), n=36 if wave else 16)
                if wave:
                    self.effects.append(Fx("ring", 0.5, x=z["x"], y=z["y"], color=(255, 170, 100), r0=30, r1=z["r"]))
                self.shake(11.0 if wave else 5.0, 0.45 if wave else 0.25)
                if math.hypot(p.x - z["x"], p.y - z["y"]) < z["r"] + p.r:
                    self.hurt_player(cfg["boss_dmg"] * (0.85 if wave else 1.0))
                for sm in self.summons:
                    if math.hypot(sm.x - z["x"], sm.y - z["y"]) < z["r"] + sm.r:
                        sm.hp -= cfg["boss_dmg"] * 0.7
                        sm.hit = 0.2

    # --- quái thường
    def _separate(self, units, gap, cell=48):
        grid = {}
        for u in units:
            grid.setdefault((int(u.x // cell), int(u.y // cell)), []).append(u)
        for (cx, cy), items in grid.items():
            near = []
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    near += grid.get((cx + ox, cy + oy), [])
            for a in items:
                for b in near:
                    if a is b:
                        continue
                    dx, dy = a.x - b.x, a.y - b.y
                    d = math.hypot(dx, dy)
                    if d < gap:
                        if d < 0.01:
                            dx, dy, d = random.uniform(-1, 1), random.uniform(-1, 1), 1.0
                        push = (gap - d) * 0.12
                        a.x += dx / d * push
                        a.y += dy / d * push

    def _update_monsters(self, dt):
        p = self.player
        self._separate(self.monsters, 24)
        for m in self.monsters:
            m.cd -= dt
            m.hit = max(0.0, m.hit - dt)
            m.slow = max(0.0, m.slow - dt)
            m.stun = max(0.0, m.stun - dt)
            m.atk_t = max(0.0, m.atk_t - dt)
            if m.stun > 0:
                continue
            speed = m.speed * (0.45 if m.slow > 0 else 1.0)

            blocker = None
            for s in self.summons:
                if math.hypot(s.x - m.x, s.y - m.y) < m.r + s.r + 4:
                    blocker = s
                    break
            if blocker:
                m.clock += dt * 0.3
                m.face = 1.0 if blocker.x >= m.x else -1.0
                if m.cd <= 0:
                    blocker.hp -= m.dmg
                    blocker.hit = 0.2
                    m.cd = 0.9
                    m.atk_t = ATK_ANIM["monster"]
                continue

            dx, dy = p.x - m.x, p.y - m.y
            d = math.hypot(dx, dy) or 1.0
            if abs(dx) > 4:
                m.face = 1.0 if dx > 0 else -1.0
            if d > m.r + p.r:
                m.clock += dt * (0.5 if m.slow > 0 else 1.0)
                m.x += dx / d * speed * dt
                m.y += dy / d * speed * dt
            else:
                m.clock += dt * 0.3
                if m.cd <= 0:
                    self.hurt_player(m.dmg)
                    m.cd = 1.0
                    m.atk_t = ATK_ANIM["monster"]

    # --- linh thú
    def _update_summons(self, dt):
        p = self.player
        st = self.st
        self._separate(self.summons, 26)
        enemies = list(self.monsters) + ([self.boss] if self.boss else [])
        for s in self.summons:
            spec = SPELLS[s.sid]
            fr = 1.7 if self.frenzy_t > 0 else 1.0
            spd = (1.3 if fr > 1 else 1.0) * st["summon_speed"]
            s.life -= dt
            s.cd -= dt * fr * st["summon_atk"]
            s.hit = max(0.0, s.hit - dt)
            s.phase += dt * 6
            s.ang += dt * 0.8
            s.atk_t = max(0.0, s.atk_t - dt)

            tgt, best = None, 1e18
            for e in enemies:
                d2 = (e.x - s.x) ** 2 + (e.y - s.y) ** 2
                if d2 < best and d2 < 340 ** 2 and (e.x - p.x) ** 2 + (e.y - p.y) ** 2 < 520 ** 2:
                    tgt, best = e, d2

            if tgt is None:           # đi theo chủ, xoay quanh
                hx = p.x + math.cos(s.ang) * 70
                hy = p.y + math.sin(s.ang) * 70
                dx, dy = hx - s.x, hy - s.y
                d = math.hypot(dx, dy)
                if d > 8:
                    step = min(d, max(spec["speed"], 220) * spd * dt)
                    s.x += dx / d * step
                    s.y += dy / d * step
                    s.clock += dt * spd
                    if abs(dx) > 2:
                        s.face = 1.0 if dx > 0 else -1.0
                else:
                    s.clock += dt * 0.3
                continue

            dx, dy = tgt.x - s.x, tgt.y - s.y
            d = math.hypot(dx, dy) or 1.0
            reach = spec["range"] + tgt.r
            if abs(dx) > 3:
                s.face = 1.0 if dx > 0 else -1.0
            if d > reach:
                step = spec["speed"] * spd * dt
                s.x += dx / d * step
                s.y += dy / d * step
                s.clock += dt * spd
            elif s.cd > 0:
                s.clock += dt * 0.3
            elif s.cd <= 0:
                s.atk_t = ATK_ANIM["dragon"] if s.sid == "dragon" else ATK_ANIM["summon"]
                s.cd = spec["cd"]
                dmg = s.dmg * st["summon_dmg"]
                self._damage(tgt, dmg)
                self._on_hit(tgt, "summon")
                self._ev("hit")
                if s.sid == "spider":
                    tgt.slow = max(tgt.slow, 2.5 * st["effect"])
                if s.sid == "dragon":     # lửa lan
                    rad = 60 * st["area"]
                    for e in enemies:
                        if e is not tgt and math.hypot(e.x - tgt.x, e.y - tgt.y) < rad:
                            self._damage(e, dmg * 0.5 * st["skill_dmg"])
                    self.effects.append(Fx("ring", 0.3, x=tgt.x, y=tgt.y, color=(255, 170, 90), r0=8, r1=rad))
                if spec["ranged"]:
                    self.effects.append(Fx("beam", 0.18, x1=s.x, y1=s.y, x2=tgt.x, y2=tgt.y,
                                           color=spec["color"], big=s.sid == "dragon"))
                else:
                    self.effects.append(Fx("slash", 0.2, x=tgt.x, y=tgt.y, color=spec["color"]))
                if dmg >= 16:
                    self.popups.append([tgt.x, tgt.y - tgt.r, str(int(dmg)), (255, 230, 160), 0.0])

    @staticmethod
    def _damage(e, dmg):
        e.hp -= dmg
        e.hit = 0.12

    # --- hạt máu (rơi hiếm)
    def _maybe_drop_heal(self, m):
        p = self.player
        chance = HEAL_CHANCE.get(m.kind, 0.05)
        chance += min(HEAL_PITY_MAX, self.no_drop * HEAL_PITY)
        chance *= self.st["drop"]
        if p.hp < p.max_hp * HEAL_LOW_HP:
            chance *= HEAL_LOW_MULT
        if len(self.heals) < HEAL_MAX_ON_MAP and random.random() < chance:
            self.heals.append(HealOrb(m.x + random.uniform(-10, 10), m.y + random.uniform(-10, 10),
                                      HEAL_AMOUNT.get(m.kind, 10)))
            self.no_drop = 0
        else:
            self.no_drop += 1

    def _update_heals(self, dt):
        p = self.player
        for h in list(self.heals):
            h.life -= dt
            h.phase += dt * 4
            if h.life <= 0:
                self.heals.remove(h)
                continue
            if p.hp >= p.max_hp:      # đầy máu thì để lại, chưa nhặt
                continue
            dx, dy = p.x - h.x, p.y - h.y
            d = math.hypot(dx, dy)
            if d < p.r + 12:
                self.heals.remove(h)
                gained = min(h.amount, p.max_hp - p.hp)
                p.hp += gained
                self._ev("heal")
                self.popups.append([p.x, p.y - 44, f"+{int(round(gained))} HP", (120, 255, 150), 0.0])
                self.effects.append(Fx("ring", 0.5, x=p.x, y=p.y, color=(90, 230, 130), r0=8, r1=50))
            elif d < 110:
                sp = (200 + (110 - d) * 4) * dt
                h.x += dx / d * sp
                h.y += dy / d * sp

    # --- cục EXP
    def _update_orbs(self, dt):
        p = self.player
        magnet = ORB_MAGNET + 8 * self.level
        for o in list(self.orbs):
            o.phase += dt * 5
            dx, dy = p.x - o.x, p.y - o.y
            d = math.hypot(dx, dy)
            if d < p.r + 8:
                self.orbs.remove(o)
                self._ev("orb")
                self.add_exp(o.val, o.x, o.y)
            elif d < magnet:
                sp = (260 + (magnet - d) * 5) * dt
                o.x += dx / d * sp
                o.y += dy / d * sp

    def _update_fx(self, dt):
        for fx in list(self.effects):
            fx.t += dt
            if fx.t >= fx.dur:
                self.effects.remove(fx)
        for cp in list(self.corpses):
            cp["t"] += dt
            if cp["t"] >= DIE_TIME:
                self.corpses.remove(cp)
        for pu in list(self.popups):
            pu[4] += dt
            pu[1] -= 38 * dt
            if pu[4] > 1.0:
                self.popups.remove(pu)

    # -------------------- hành động ---------------------------------------
    def max_summons(self):
        return SUMMON_CAP_BASE + (self.level - 1) + int(self.st["summon_cap"])

    def cast(self, sid):
        spec = SPELLS[sid]
        p = self.player
        self.stats["casts"] += 1
        self.stats["seal_ok"] += 1          # cử chỉ cuối của chuỗi (các cử chỉ trước đã được đếm khi đăng ký)
        self.seal_pulse = 0.35
        if spec.get("special"):
            self._cast_doom()
            return
        if self.cast_t > 0:
            self.say("Đang hồi triệu hồi...", 0.8)
            return
        cost = spec["cost"] * self.st["mana_cost"]
        if p.mana < cost:
            self.say("Không đủ Mana!")
            return
        p.mana -= cost
        count = LEVEL_COUNT[self.level - 1] + (int(self.st["wolf_extra"]) if sid == "wolf" else 0)
        mult = 1 + 0.25 * (self.level - 1)
        for i in range(count):
            a = random.random() * math.tau
            self.summons.append(Summon(sid, p.x + math.cos(a) * 40, p.y + math.sin(a) * 40, mult))
        while len(self.summons) > self.max_summons():
            self.summons.pop(0)
        self.cast_t = CAST_CD * self.st["cast_cd"]
        self.effects.append(Fx("ring", 0.6, x=p.x, y=p.y, color=spec["color"], r0=10, r1=90))
        self._ev("cast")
        self._act("cast", 0.45)
        self.say(f"Triệu hồi {spec['name']} x{count}!", 1.2)
        self.combo = self.combo + 1 if self.combo_t > 0 else 1
        self.combo_t = 6.0
        if self.combo >= 3:
            self.add_exp(2, p.x, p.y - 70, combo=True)

    def _cast_doom(self):
        """Thiên Phạt Hư Không: sát thương lên mọi kẻ địch trên bản đồ, tiêu hết Mana."""
        p, st = self.player, self.st
        if self.doom_cd > 0:
            self.say(f"Thiên Phạt đang hồi ({self.doom_cd:.0f}s)", 1.0)
            return
        if p.mana < p.max_mana * DOOM_MIN_MANA:
            self.say(f"Thiên Phạt cần ít nhất {int(DOOM_MIN_MANA * 100)}% Mana", 1.2)
            return
        frac = p.mana / p.max_mana
        p.mana = 0.0
        dmg = DOOM_DMG * frac * (1 + 0.25 * (self.level - 1)) * st["skill_dmg"]
        for m in self.monsters:
            self._damage(m, dmg)
            m.last = "doom"
            m.stun = max(m.stun, 1.2 * st["effect"])
            self.effects.append(Fx("bolt", 0.5, x=m.x, y=m.y, seed=random.random() * 100))
        if self.boss:
            self._damage(self.boss, dmg * DOOM_BOSS_MULT)
            self.boss.slow = max(self.boss.slow, 3.0 * st["effect"])
            self.effects.append(Fx("bolt", 0.5, x=self.boss.x, y=self.boss.y, seed=random.random() * 100))
            self.popups.append([self.boss.x, self.boss.y - self.boss.r, str(int(dmg * DOOM_BOSS_MULT)),
                                (255, 235, 170), 0.0])
        self.effects.append(Fx("doom", 1.0))
        for k, (r1, d) in enumerate(((700, 0.9), (1000, 1.2), (1400, 1.5))):
            self.effects.append(Fx("ring", d, x=p.x, y=p.y, color=(255, 225, 130), r0=20 + k * 10, r1=r1))
        self.doom_cd = DOOM_CD * st["skill_cd"]
        self._ev("doom")
        self._act("cast", 0.7)
        self.shake(10.0, 0.5)
        self.say("THIÊN PHẠT HƯ KHÔNG!", 1.4)
        self.fsm.reset(block=self._last_gesture)

    def _act(self, name, dur):
        """Cho Kael chơi animation niệm chú / chém. Chém đang diễn ra thì không bị niệm chú đè."""
        p = self.player
        if p.act_t > 0 and p.act == "slash" and name != "slash":
            return
        p.act, p.act_t, p.act_dur = name, dur, dur

    # --- Kael tự tấn công bằng đạn phép bóng tối
    def _update_kael(self, dt):
        p, st = self.player, self.st
        self.kael_cd -= dt * st["kael_atk"]
        if self.kael_cd > 0:
            return
        rng = KAEL_ATK_RANGE * st["kael_range"]
        best, tgt = 1e18, None
        for e in list(self.monsters) + ([self.boss] if self.boss else []):
            d = math.hypot(e.x - p.x, e.y - p.y)
            if d - e.r <= rng and d < best:
                best, tgt = d, e
        if tgt is None:
            return
        dmg = KAEL_ATK_DMG * (1 + 0.12 * (self.level - 1)) * st["kael_dmg"]
        self._damage(tgt, dmg)
        self._on_hit(tgt, "kael")
        self.effects.append(Fx("beam", 0.14, x1=p.x, y1=p.y - 6, x2=tgt.x, y2=tgt.y,
                               color=(120, 220, 255), big=False))
        self._ev("bolt")
        if math.hypot(*self.move_vec) <= 0.1:
            p.face = 1.0 if tgt.x >= p.x else -1.0
        self._act("cast", 0.28)
        self.kael_cd = KAEL_ATK_CD

    # --- hiệu ứng đòn đánh (độc, làm chậm) và theo dõi trạng thái
    def _on_hit(self, e, by):
        st = self.st
        e.last = by
        if st["poison"] > 0:
            e.poison_t = 4.0
            e.poison_dps = max(e.poison_dps, st["poison"])
        if st["hit_slow"] > 0:
            e.slow = max(e.slow, st["hit_slow"] * st["effect"])

    def _tick_status(self, dt):
        for e in list(self.monsters) + ([self.boss] if self.boss else []):
            if e.poison_t > 0:
                e.poison_t -= dt
                e.hp -= e.poison_dps * dt
        # Linh Hồn Hộ Mệnh: lá chắn tự hồi lại
        n = self.cards.get("ho_menh", 0)
        if n and self.aegis_hp <= 0:
            self.aegis_t -= dt
            if self.aegis_t <= 0:
                self.aegis_hp = self._aegis_cap()
                self._ev("shield")
                self.say("Linh Hồn Hộ Mệnh sẵn sàng!", 1.4)

    def _aegis_cap(self):
        n = self.cards.get("ho_menh", 0)
        return 40 + 10 * (n - 1) if n else 0

    def _aegis_recharge(self):
        n = self.cards.get("ho_menh", 0)
        return max(10, 30 - 4 * (n - 1))

    def _on_kill(self, m):
        st = self.st
        lo, hi = GOLD.get(m.kind, (1, 2))
        g = random.randint(lo, hi) * st["gold"]
        g = int(g) + (1 if random.random() < g - int(g) else 0)
        self.gold += g
        if g >= 4:
            self.popups.append([m.x, m.y - 18, f"+{g} vàng", (255, 215, 90), 0.0])
        if m.last == "summon" and st["kill_heal"] > 0:
            p = self.player
            p.hp = min(p.max_hp, p.hp + st["kill_heal"])

    # --- chém bằng tay phải
    def do_slash(self, direction):
        p = self.player
        if self.slash_cd > 0:
            return
        enemies = list(self.monsters) + ([self.boss] if self.boss else [])
        if direction is None:      # phím F: nhắm quái gần nhất, không có thì theo hướng đang chạy
            tgt = min(enemies, key=lambda e: (e.x - p.x) ** 2 + (e.y - p.y) ** 2, default=None)
            if tgt is not None and math.hypot(tgt.x - p.x, tgt.y - p.y) < 260:
                direction = (tgt.x - p.x, tgt.y - p.y)
            elif math.hypot(*self.move_vec) > 0.2:
                direction = self.move_vec
            else:
                direction = (p.face, 0.0)
        n = math.hypot(*direction) or 1.0
        ux, uy = direction[0] / n, direction[1] / n
        st = self.st
        reach = (SLASH_REACH + 3 * self.level) * st["kael_range"]
        dmg = SLASH_DMG * (1 + 0.25 * (self.level - 1)) * st["kael_dmg"]
        cos_lim = math.cos(SLASH_HALF_ANGLE)
        hit_any = False
        for e in enemies:
            vx, vy = e.x - p.x, e.y - p.y
            d = math.hypot(vx, vy) or 1.0
            if d - e.r > reach:
                continue
            if (vx * ux + vy * uy) / d >= cos_lim or d < e.r + 26:
                self._damage(e, dmg)
                hit_any = True
                self._on_hit(e, "kael")
                if e is not self.boss:
                    e.x = clamp(e.x + vx / d * 34, 20, WORLD_W - 20)
                    e.y = clamp(e.y + vy / d * 34, 20, WORLD_H - 20)
                self.popups.append([e.x, e.y - e.r, str(int(dmg)), (200, 245, 255), 0.0])
        p.face = 1.0 if ux >= 0 else -1.0
        self.effects.append(Fx("slash_arc", 0.24, x=p.x, y=p.y, ang=math.atan2(uy, ux), r=reach))
        self._ev("slash")
        self._act("slash", 0.3)
        self.stats["slashes"] += 1
        if hit_any:
            self.shake(3.0, 0.12)
        self.slash_cd = SLASH_CD * st["slash_cd"]

    # --- chiêu đặc biệt của tay trái
    def use_skill(self, sid, quiet=False):
        sk = SKILLS[sid]
        if sk["unlock"] > self._unlock_lv():
            if not quiet:
                self.say(f"{sk['name']} mở khoá ở màn {sk['unlock']}", 1.2)
            return
        if self.skill_cd[sid] > 0:
            if not quiet:
                self.say(f"{sk['name']} đang hồi chiêu ({self.skill_cd[sid]:.0f}s)", 1.0)
            return
        self.skill_cd[sid] = sk["cd"] * self.st["skill_cd"]
        getattr(self, "_skill_" + sid)()
        self.say(f"{sk['name']}!", 1.0)

    def _skill_dash(self):
        p = self.player
        mx, my = self.move_vec
        if math.hypot(mx, my) > 0.2:
            n = math.hypot(mx, my)
            ux, uy = mx / n, my / n
        else:
            ux, uy = p.face, 0.0
        p.dash_dir = (ux, uy)
        p.dash_t = DASH_TIME
        p.inv = max(p.inv, DASH_TIME + 0.3)
        d = DASH_SPEED * DASH_TIME
        self.effects.append(Fx("trail", 0.35, x1=p.x, y1=p.y, x2=p.x + ux * d, y2=p.y + uy * d,
                               color=SKILLS["dash"]["color"]))
        self._ev("dash")

    def _skill_shock(self):
        p, st = self.player, self.st
        rad = SHOCK_RADIUS * st["area"]
        dmg = SHOCK_DMG * (1 + 0.25 * (self.level - 1)) * st["skill_dmg"]
        for m in self.monsters:
            vx, vy = m.x - p.x, m.y - p.y
            d = math.hypot(vx, vy) or 1.0
            if d - m.r <= rad:
                self._damage(m, dmg)
                m.last = "kael"
                m.stun = max(m.stun, 0.9 * st["effect"])
                m.x = clamp(m.x + vx / d * 80, 20, WORLD_W - 20)
                m.y = clamp(m.y + vy / d * 80, 20, WORLD_H - 20)
                self.popups.append([m.x, m.y - m.r, str(int(dmg)), (255, 220, 150), 0.0])
        b = self.boss
        if b and math.hypot(b.x - p.x, b.y - p.y) - b.r <= rad:
            self._damage(b, dmg)
            b.slow = max(b.slow, 2.5 * st["effect"])
            self.popups.append([b.x, b.y - b.r, str(int(dmg)), (255, 220, 150), 0.0])
        c = SKILLS["shock"]["color"]
        self.effects.append(Fx("ring", 0.45, x=p.x, y=p.y, color=c, r0=20, r1=rad))
        self.effects.append(Fx("ring", 0.6, x=p.x, y=p.y, color=(255, 230, 190), r0=10, r1=rad * 0.8))
        self._ev("shock")

    def _skill_shield(self):
        p = self.player
        p.shield_t = SHIELD_TIME
        p.shield_hp = SHIELD_HP
        self.effects.append(Fx("ring", 0.5, x=p.x, y=p.y, color=SKILLS["shield"]["color"], r0=10, r1=60))
        self._ev("shield")

    def _skill_frenzy(self):
        p = self.player
        self.frenzy_t = FRENZY_TIME
        self.effects.append(Fx("ring", 0.7, x=p.x, y=p.y, color=SKILLS["frenzy"]["color"], r0=10, r1=130))
        self._ev("frenzy")

    def shake(self, amp, dur):
        """Rung màn hình: amp = biên độ (px), dur = thời gian (giây). Rung mạnh hơn thì thay thế rung yếu."""
        if amp * (dur) >= self.shake_a * self.shake_t:
            self.shake_a, self.shake_t, self.shake_dur = amp, dur, dur

    def _seal_accuracy(self):
        st = self.stats
        n = st["seal_ok"] + st["seal_wrong"] + st["seal_timeout"]
        return (st["seal_ok"] / n) if n else None

    def _log_session(self, result):
        """Ghi một dòng thống kê ván chơi vào reports/play_stats.csv (để lấy số liệu cho báo cáo)."""
        st = self.stats
        acc = self._seal_accuracy()
        try:
            os.makedirs(REPORT_DIR, exist_ok=True)
            path = os.path.join(REPORT_DIR, "play_stats.csv")
            new = not os.path.exists(path)
            with open(path, "a", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh)
                if new:
                    w.writerow(["thoi_gian", "man", "ket_qua", "thoi_luong_s", "an_dung", "an_sai", "het_gio_ket_an",
                                "so_lan_trieu_hoi", "so_lan_chem", "do_chinh_xac_ket_an_pct", "cap"])
                w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), f"vo_tan_dot{self.wave}" if self.endless else self.stage_idx + 1, result, round(st["t"], 1),
                            st["seal_ok"], st["seal_wrong"], st["seal_timeout"], st["casts"], st["slashes"],
                            "" if acc is None else round(acc * 100, 1), self.level])
        except OSError:
            pass

    def hurt_player(self, dmg):
        p = self.player
        if p.inv > 0:
            return
        dmg = max(1.0, dmg * (1 - self.st["armor"]))           # giáp
        if p.shield_t > 0:                     # khiên (chiêu tay trái) chặn sát thương
            p.shield_hp -= dmg
            p.inv = 0.2
            self._ev("block")
            self.popups.append([p.x, p.y - 44, "Chặn!", (140, 200, 255), 0.0])
            self.effects.append(Fx("ring", 0.3, x=p.x, y=p.y, color=(120, 170, 255), r0=24, r1=44))
            if p.shield_hp <= 0:
                p.shield_t = 0.0
                self.say("Khiên vỡ!", 1.0)
            return
        if self.aegis_hp > 0:                  # Linh Hồn Hộ Mệnh hấp thụ trước
            absorbed = min(self.aegis_hp, dmg)
            self.aegis_hp -= absorbed
            dmg -= absorbed
            self._ev("block")
            self.popups.append([p.x, p.y - 44, "Hộ mệnh!", (255, 225, 140), 0.0])
            self.effects.append(Fx("ring", 0.3, x=p.x, y=p.y, color=(255, 225, 140), r0=24, r1=46))
            if self.aegis_hp <= 0:
                self.aegis_t = self._aegis_recharge()
            if dmg <= 0.5:
                p.inv = 0.3
                return
        p.hp -= dmg
        p.hit = 0.35
        p.inv = 0.4
        self.shake(min(9.0, 3.0 + dmg * 0.15), 0.22)
        self._ev("hurt")
        self.fsm.interrupt()
        self.effects.append(Fx("flash", 0.25, color=(255, 40, 40)))
        self.popups.append([p.x, p.y - 40, f"-{int(dmg)}", (255, 90, 90), 0.0])

    def add_exp(self, n, x=None, y=None, combo=False):
        n = max(1, int(round(n * self.st["exp"])))
        self.exp += n
        if x is not None:
            label = f"+{n}" + (" combo" if combo else "")
            self.popups.append([x, y, label, (190, 150, 255), 0.0])
        while self.level < MAX_LEVEL and self.exp >= LEVEL_EXP[self.level]:
            self.level += 1
            self.pending_cards += 1                # mỗi cấp được chọn 1 thẻ
            self._ev("levelup")
            c = LEVEL_COUNT[self.level - 1]
            self.player.hp = min(self.player.max_hp, self.player.hp + LEVELUP_HEAL)
            self.show_banner(f"LÊN CẤP {self.level}!",
                             f"Mỗi lần gọi {c} linh thú · tối đa {self.max_summons()} · sát thương x{1 + 0.25 * (self.level - 1):.2f}", 2.4)
            self.effects.append(Fx("ring", 0.9, x=self.player.x, y=self.player.y,
                                   color=(255, 220, 90), r0=10, r1=160))

    # --- chỉ số từ thẻ
    def _apply_stats(self, initial=False):
        p, st = self.player, self.st
        new_hp = (100 + st["hp_flat"]) * st["hp_mult"]
        new_mana = 100 + st["mana_flat"]
        if initial:
            p.max_hp = p.hp = new_hp
            p.max_mana = new_mana
            p.mana = min(60.0, new_mana)
            self.aegis_hp = float(self._aegis_cap())
            self.aegis_t = 0.0
        else:
            dh, dm = new_hp - p.max_hp, new_mana - p.max_mana
            p.max_hp = new_hp
            p.hp = min(new_hp, p.hp + max(0.0, dh))
            p.max_mana = new_mana
            p.mana = min(new_mana, p.mana + max(0.0, dm))

    # --- chọn thẻ khi lên cấp
    def _open_cards(self):
        self.state = "cards"
        self.card_rerolls = 0
        self._deal_cards()

    def _deal_cards(self, exclude=()):
        self.card_choices = C.draw_choices(self.cards, 3, exclude=exclude)
        if not self.card_choices:                  # đã nhận hết thẻ
            self.pending_cards = 0
            self.state = "playing"
            return
        self.card_trigger = HoldTrigger(0.6, 0.4)  # phải thả cử chỉ cũ rồi mới chọn được
        self.card_trigger.last = self._last_gesture
        self.card_trigger.armed = False

    def reroll(self):
        cost = REROLL_BASE + REROLL_STEP * self.card_rerolls
        if self.gold < cost:
            self.say(f"Cần {cost} vàng để làm mới", 1.2)
            return
        self.gold -= cost
        self.card_rerolls += 1
        self._ev("click")
        self._deal_cards(exclude=set(self.card_choices))

    def pick_card(self, i):
        if not (0 <= i < len(self.card_choices)):
            return
        cid = self.card_choices[i]
        self.cards[cid] = self.cards.get(cid, 0) + 1
        self.st = C.compute_stats(self.cards)
        if cid == "ho_menh":
            self.aegis_hp = float(self._aegis_cap())
            self.aegis_t = 0.0
        self._apply_stats()
        self.pending_cards = max(0, self.pending_cards - 1)
        self._ev("pick")
        card = C.CARD_BY_ID[cid]
        self.popups.append([self.player.x, self.player.y - 64, card["name"], C.SETS[card["set"]]["color"], 0.0])
        self.card_rerolls = 0
        if self.pending_cards > 0:
            self._deal_cards()
        else:
            self.state = "playing"
            self.player.inv = max(self.player.inv, 1.0)

    def _card_layout(self):
        n = len(self.card_choices)
        cw, ch, gap = 270, 300, 24
        x0 = (W - n * cw - (n - 1) * gap) // 2
        rects = [pygame.Rect(x0 + i * (cw + gap), 120, cw, ch) for i in range(n)]
        reroll = pygame.Rect(W // 2 - 130, 120 + ch + 20, 260, 42)
        return rects, reroll

    def _update_cards(self, dt, inp):
        n = len(self.card_choices)
        sel = None
        for g in getattr(inp, "key_gestures", []):        # phím 1, 2, 3
            idx = {"G1": 0, "G2": 1, "G3": 2}.get(g)
            if idx is not None and idx < n:
                sel = idx
        pose = self.card_trigger.update(inp.gesture, dt)  # tay phải: 1 ngón / chữ V / 3 ngón
        if pose:
            idx = {"G3": 0, "G4": 1, "G5": 2}.get(pose)
            if idx is not None and idx < n:
                sel = idx
        click = getattr(inp, "click", None)
        if click is not None:
            rects, rr = self._card_layout()
            for i, r in enumerate(rects):
                if r.collidepoint(click):
                    sel = i
            if rr.collidepoint(click):
                self.reroll()
        if getattr(inp, "key_reroll", False):
            self.reroll()
        if sel is not None:
            self.pick_card(sel)

    def _boss_defeated(self):
        self._log_session("qua_man")
        if self.endless:
            self._endless_boss_down()
            return
        self.shake(14.0, 0.8)
        b = self.boss
        self.boss_pos = (b.x, b.y)
        self.boss = None
        self.zones = []
        self.monsters = []
        self.add_exp(EXP_BOSS)
        self.gold += int(round((40 + 15 * self.stage_idx) * self.st["gold"]))
        self.state = "arise"
        self._ev("arise")
        self.arise_t = 2.0
        self.fsm.reset()
        for _ in range(3):
            self.effects.append(Fx("ring", 1.4 + random.random() * 0.6, x=b.x, y=b.y,
                                   color=(170, 90, 255), r0=20, r1=200 + random.random() * 80))

    def _fx_burst(self, x, y, color, n=8):
        self.effects.append(Fx("burst", 0.5, x=x, y=y, color=color, n=n, seed=random.random() * 10))

    # -------------------- vẽ ----------------------------------------------
    def _make_props(self, i):
        rnd = random.Random(i * 131 + 7)
        return [(rnd.random(), rnd.uniform(60, WORLD_W - 60), rnd.uniform(60, WORLD_H - 60),
                 rnd.uniform(0.7, 1.4)) for _ in range(140)]

    def S(self, x, y):
        return int(x - self.cam_x + self.sh_x), int(y - self.cam_y + self.sh_y)

    def _on(self, x, y, m=80):
        sx, sy = self.S(x, y)
        return -m < sx < W + m and -m < sy < H + m

    def draw(self, screen, cam_surf=None, cam_status=""):
        if self.state == "cutscene":
            self.story.draw(screen)
            self._draw_cam(screen, cam_surf, cam_status)
            return
        if self.state in ("playing", "arise", "gameover", "cards"):
            self._draw_world(screen)
        else:
            self._draw_backdrop(screen)
        if self.state in ("playing", "cards"):
            self._draw_hud(screen)
        self._draw_fx_overlay(screen)
        self._draw_overlay(screen)
        self._draw_cam(screen, cam_surf, cam_status)

    def _draw_backdrop(self, screen):
        """Nền cho các màn hình không phải đang chơi: giới thiệu màn -> tranh phong cảnh của màn đó,
        khởi động / chiến thắng -> tranh menu."""
        if self.state == "story" and self.bg.has_vista(self.pending_stage):
            screen.blit(self.bg.vista[self.pending_stage], (0, 0))
        elif self.state != "story" and self.bg.menu is not None:
            screen.blit(self.bg.menu, (0, 0))
        else:
            screen.fill(self.cfg["floor"])
            self._draw_floor(screen)

    def _draw_cam(self, screen, cam_surf, cam_status):
        if cam_surf is None and not cam_status:
            return          # đã tắt khung camera
        x, y = W - 250, 10
        if cam_surf is not None:
            screen.blit(cam_surf, (x, y))
            pygame.draw.rect(screen, (200, 200, 230), (x, y, cam_surf.get_width(), cam_surf.get_height()), 2)
        else:
            pygame.draw.rect(screen, (24, 24, 36), (x, y, 240, 60), border_radius=6)
            pygame.draw.rect(screen, (120, 120, 150), (x, y, 240, 60), 1, border_radius=6)
            words, lines, cur = (cam_status or "Không có camera").split(), [], ""
            for w in words:
                t = (cur + " " + w).strip()
                if self.f["s"].size(t)[0] <= 224:
                    cur = t
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
            for i, ln in enumerate(lines[:3]):
                draw_text(screen, self.f["s"], ln, (210, 210, 230), (x + 8, y + 6 + i * 17), shadow=False)

    # --- thế giới
    def _draw_floor(self, screen):
        if self.bg.has_floor(self.stage_idx):
            self.bg.draw_floor(screen, self.stage_idx, self.cam_x - self.sh_x, self.cam_y - self.sh_y)
            return
        cfg = self.cfg
        step = 96
        ox, oy = -int(self.cam_x) % step, -int(self.cam_y) % step
        for x in range(ox, W + 1, step):
            pygame.draw.line(screen, cfg["line"], (x, 0), (x, H))
        for y in range(oy, H + 1, step):
            pygame.draw.line(screen, cfg["line"], (0, y), (W, y))

    def _draw_props(self, screen):
        k = self.stage_idx
        if self.bg.has_props(k):
            for kind, x, y, sc in sorted((p for p in self.props[k] if self._on(p[1], p[2], 130)), key=lambda p: p[2]):
                sx, sy = self.S(x, y)
                self.bg.draw_prop(screen, k, kind, sx, sy, sc)
            return
        for kind, x, y, sc in self.props[k]:
            if not self._on(x, y, 120):
                continue
            sx, sy = self.S(x, y)
            if k == 0:      # đá nhọn
                pygame.draw.polygon(screen, (22, 16, 15), [(sx - 22 * sc, sy + 10), (sx, sy - 40 * sc), (sx + 22 * sc, sy + 10)])
                pygame.draw.polygon(screen, (60, 48, 42), [(sx - 6, sy + 10), (sx, sy - 40 * sc), (sx + 22 * sc, sy + 10)])
            elif k == 1:    # cây
                pygame.draw.rect(screen, (24, 16, 12), (sx - 6, sy - 6, 12, 36))
                pygame.draw.polygon(screen, (14, 40, 28), [(sx - 36 * sc, sy + 2), (sx, sy - 70 * sc), (sx + 36 * sc, sy + 2)])
            elif k == 2:    # tinh thể băng
                pygame.draw.polygon(screen, (90, 150, 200), [(sx - 14, sy + 10), (sx, sy - 52 * sc), (sx + 14, sy + 10)])
                pygame.draw.polygon(screen, (160, 215, 245), [(sx - 2, sy + 10), (sx, sy - 52 * sc), (sx + 8, sy + 10)])
            else:           # tinh thể hư không
                pygame.draw.polygon(screen, (70, 30, 110), [(sx - 12, sy + 10), (sx, sy - 48 * sc), (sx + 12, sy + 10)])
                pygame.draw.polygon(screen, (150, 90, 220), [(sx - 2, sy + 10), (sx, sy - 48 * sc), (sx + 7, sy + 10)])

    def _draw_world(self, screen):
        screen.fill(self.cfg["floor"])
        self._draw_floor(screen)
        pygame.draw.rect(screen, (230, 80, 90), (-int(self.cam_x), -int(self.cam_y), WORLD_W, WORLD_H), 6)
        self._draw_props(screen)

        for o in self.orbs:
            if self._on(o.x, o.y):
                sx, sy = self.S(o.x, o.y)
                r = 5 + int(math.sin(o.phase) * 1.5)
                pygame.draw.polygon(screen, (190, 140, 255), [(sx, sy - r - 2), (sx + r, sy), (sx, sy + r + 2), (sx - r, sy)])
                pygame.draw.circle(screen, (240, 225, 255), (sx, sy), 2)

        for h in self.heals:
            if self._on(h.x, h.y) and (h.life > 4 or int(h.life * 6) % 2 == 0):
                sx, sy = self.S(h.x, h.y)
                r = 9 + int(math.sin(h.phase) * 1.5)
                pygame.draw.circle(screen, (40, 90, 60), (sx, sy), r + 5, 2)
                pygame.draw.circle(screen, (225, 70, 90), (sx, sy), r)
                pygame.draw.rect(screen, (255, 255, 255), (sx - 2, sy - 6, 4, 12))
                pygame.draw.rect(screen, (255, 255, 255), (sx - 6, sy - 2, 12, 4))

        for z in self.zones:
            self._draw_zone(screen, z)

        for cp in self.corpses:
            if self._on(cp["x"], cp["y"]):
                cx, cy = self.S(cp["x"], cp["y"])
                self.spr.draw(screen, cp["kind"], "die", cx, cy + MONSTERS[cp["kind"]]["r"] - 1,
                              prog=cp["t"] / DIE_TIME, flip=cp["face"] < 0)
        for m in sorted(self.monsters, key=lambda e: e.y):
            if self._on(m.x, m.y):
                self._draw_monster(screen, m)
        if self.boss:
            self._draw_boss(screen, self.boss)
        elif self.state == "arise":
            self._draw_boss_shadow(screen, *self.boss_pos)
        for s in sorted(self.summons, key=lambda e: e.y):
            if self._on(s.x, s.y):
                self._draw_summon(screen, s)
        if self.state != "gameover":
            self._draw_player(screen, self.player)
        for pu in self.popups:
            if self._on(pu[0], pu[1]):
                draw_text(screen, self.f["s"], pu[2], fade(pu[3], pu[4] ** 2), self.S(pu[0], pu[1]), "center")
        if self.bg.has_floor(self.stage_idx):
            self.bg.draw_ambient(screen, self.stage_idx, self.t, self.cam_x, self.cam_y)   # tàn lửa / sương / tuyết / bụi
            screen.blit(self.bg.vignette(self.stage_idx), (0, 0))                          # viền tối quanh màn hình

    def _draw_zone(self, screen, z):
        """Vùng cảnh báo đòn của boss. Càng gần lúc nổ thì nháy càng nhanh; vòng đỏ đặc là phần "sắp nổ"."""
        if not self._on(z["x"], z["y"], z["r"]):
            return
        sx, sy = self.S(z["x"], z["y"])
        r = int(z["r"])
        wave = z.get("kind") == "wave"
        surf = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
        c = (r + 4, r + 4)
        if z["fx"] > 0:
            a = int(210 * z["fx"] / 0.35)
            pygame.draw.circle(surf, (255, 240, 220, a), c, r)
            if wave:
                pygame.draw.circle(surf, (255, 190, 120, a), c, r, 8)
        else:
            prog = clamp(1 - z["t"] / z["warn"], 0.0, 1.0)
            speed = 10 + 26 * prog                                   # nháy nhanh dần
            pulse = 0.5 + 0.5 * math.sin(self.t * speed)
            col = (255, 150, 60) if wave else (255, 40, 40)
            pygame.draw.circle(surf, col + (int(40 + 40 * pulse + 40 * prog),), c, r)
            pygame.draw.circle(surf, (255, 90, 90, 90 + int(90 * prog)), c, max(2, int(r * prog)))
            ring_w = 5 if wave else 3
            pygame.draw.circle(surf, (255, 235, 150, 240) if prog > 0.75 else (255, 120, 120, 235), c, r, ring_w)
            if wave:                                                 # vành gạch chéo: "đứng ngoài vòng này!"
                n = 28
                for k in range(n):
                    a0 = math.tau * k / n + self.t * 0.8
                    p0 = (c[0] + math.cos(a0) * (r - 14), c[1] + math.sin(a0) * (r - 14))
                    p1 = (c[0] + math.cos(a0) * (r - 3), c[1] + math.sin(a0) * (r - 3))
                    pygame.draw.line(surf, (255, 220, 120, 220), p0, p1, 3)
            else:
                pygame.draw.line(surf, (255, 150, 150, 120), (c[0] - r, c[1]), (c[0] + r, c[1]), 1)
                pygame.draw.line(surf, (255, 150, 150, 120), (c[0], c[1] - r), (c[0], c[1] + r), 1)
        screen.blit(surf, (sx - r - 4, sy - r - 4))
        if z["fx"] <= 0:                                             # dấu "!" ở giữa vùng
            k = 1.0 + 0.15 * math.sin(self.t * 16)
            col = (255, 235, 150) if wave else (255, 255, 255)
            if not wave or (int(self.t * 8) % 2 == 0):
                draw_text(screen, self.f["l"] if not wave else self.f["xl"], "!", col, (sx, sy - (0 if not wave else 70)), "center")

    def _draw_player(self, screen, p):
        x, y = self.S(p.x, p.y)
        use_sprite = self.spr.has("kael")
        blink = p.hit > 0 and int(p.hit * 30) % 2 == 0
        if blink and not use_sprite:
            return
        magnet = int(ORB_MAGNET + 8 * self.level)
        pygame.draw.circle(screen, (70, 50, 120), (x, y), magnet, 1)
        pygame.draw.ellipse(screen, (10, 8, 16), (x - 18, y + 14, 36, 12))
        pygame.draw.circle(screen, (60, 40, 120), (x, y), 26, 2)
        if use_sprite:
            # chọn animation: bị thương > chém/niệm chú > chạy > đứng yên
            if p.hit > 0:
                anim, prog, t = "hurt", 1.0 - p.hit / 0.35, 0.0
            elif p.act_t > 0:
                anim, prog, t = p.act, 1.0 - p.act_t / p.act_dur, 0.0
            elif math.hypot(p.vx, p.vy) > 30 or p.dash_t > 0:
                anim, prog, t = "run", None, p.clock
            else:
                anim, prog, t = "idle", None, p.clock
            self.spr.draw(screen, "kael", anim, x, y + PLAYER_GROUND, t=t, prog=prog,
                          flip=p.face < 0, alpha=120 if blink else 255)
        else:
            pygame.draw.rect(screen, (40, 50, 110), (x - 13, y - 6, 26, 30), border_radius=6)
            pygame.draw.circle(screen, (225, 200, 175), (x, y - 14), 11)
            pygame.draw.rect(screen, (20, 20, 40), (x - 12, y - 26, 24, 11), border_radius=5)
            ex = 4 * p.face
            pygame.draw.circle(screen, (170, 110, 255), (x + ex - 4, y - 14), 2)
            pygame.draw.circle(screen, (170, 110, 255), (x + ex + 4, y - 14), 2)
            pygame.draw.line(screen, (200, 190, 255), (x + 15 * p.face, y + 20), (x + 26 * p.face, y - 14), 3)
        if p.shield_t > 0:
            blink = p.shield_t > 1.5 or int(p.shield_t * 8) % 2 == 0
            if blink:
                sh = pygame.Surface((90, 90), pygame.SRCALPHA)
                a = int(60 + 30 * math.sin(self.t * 8))
                pygame.draw.circle(sh, (110, 160, 255, a), (45, 45), 38)
                pygame.draw.circle(sh, (170, 210, 255, 220), (45, 45), 38, 3)
                screen.blit(sh, (x - 45, y - 45))
        if self.aegis_hp > 0:
            pygame.draw.circle(screen, (255, 225, 140), (x, y), 31 + int(1.5 * math.sin(self.t * 5)), 2)

    def _hpbar(self, screen, e, w=36, dy=None):
        dy = dy if dy is not None else e.r + 8
        x, y = self.S(e.x, e.y)
        bar(screen, int(x - w / 2), int(y - dy), w, 5, e.hp / e.max_hp, (220, 70, 80))

    def _draw_monster(self, screen, m):
        x, y = self.S(m.x, m.y)
        if self.spr.has(m.kind):
            self._draw_monster_sprite(screen, m, x, y)
            return
        col = lit(m.color, m.hit > 0)
        if m.slow > 0:
            pygame.draw.circle(screen, (150, 60, 190), (x, y), m.r + 5, 2)
        if m.poison_t > 0:
            pygame.draw.circle(screen, (110, 235, 120), (x, y), m.r + 8, 1)
        pygame.draw.ellipse(screen, (10, 8, 12), (x - m.r, y + m.r - 6, m.r * 2, 10))
        if m.kind == "runner":
            pygame.draw.polygon(screen, col, [(x, y - m.r - 4), (x + m.r + 2, y + m.r - 2), (x - m.r - 2, y + m.r - 2)])
            pygame.draw.circle(screen, (255, 240, 120), (x - 4, y + 1), 2)
            pygame.draw.circle(screen, (255, 240, 120), (x + 4, y + 1), 2)
        elif m.kind == "brute":
            pygame.draw.circle(screen, col, (x, y), m.r)
            pygame.draw.polygon(screen, (230, 225, 210), [(x - 14, y - 14), (x - 22, y - 32), (x - 6, y - 20)])
            pygame.draw.polygon(screen, (230, 225, 210), [(x + 14, y - 14), (x + 22, y - 32), (x + 6, y - 20)])
            pygame.draw.circle(screen, (255, 90, 90), (x - 7, y - 2), 3)
            pygame.draw.circle(screen, (255, 90, 90), (x + 7, y - 2), 3)
        else:
            pygame.draw.circle(screen, col, (x, y), m.r)
            pygame.draw.polygon(screen, col, [(x - 12, y - 6), (x - 22, y - 16), (x - 6, y - 12)])
            pygame.draw.polygon(screen, col, [(x + 12, y - 6), (x + 22, y - 16), (x + 6, y - 12)])
            pygame.draw.circle(screen, (255, 230, 60), (x - 5, y - 2), 3)
            pygame.draw.circle(screen, (255, 230, 60), (x + 5, y - 2), 3)
        if m.hp < m.max_hp:
            self._hpbar(screen, m, 30)

    def _draw_monster_sprite(self, screen, m, x, y):
        if m.slow > 0:
            pygame.draw.circle(screen, (150, 60, 190), (x, y), m.r + 5, 2)
        if m.poison_t > 0:
            pygame.draw.circle(screen, (110, 235, 120), (x, y), m.r + 8, 1)
        pygame.draw.ellipse(screen, (10, 8, 12), (x - m.r, y + m.r - 6, m.r * 2, 10))
        add = (110, 110, 110) if m.hit > 0 else None                 # nháy trắng khi trúng đòn
        mult = (170, 140, 255) if m.slow > 0 else ((150, 255, 150) if m.poison_t > 0 else None)
        if m.atk_t > 0:
            anim, prog, t = "attack", 1.0 - m.atk_t / ATK_ANIM["monster"], 0.0
        else:
            anim, prog, t = "move", None, m.clock
        self.spr.draw(screen, m.kind, anim, x, y + m.r - 1, t=t, prog=prog, flip=m.face < 0, add=add, mult=mult)
        if m.hp < m.max_hp:
            self._hpbar(screen, m, 30, MONSTER_BAR_DY.get(m.kind, m.r + 8))

    def _draw_boss(self, screen, b):
        x, y = self.S(b.x, b.y)
        if not (-120 < x < W + 120 and -120 < y < H + 120):
            return
        k = self.stage_idx
        flash = b.hit > 0
        pygame.draw.ellipse(screen, (8, 6, 10), (x - 56, y + 40, 112, 26))
        if b.slow > 0:
            pygame.draw.circle(screen, (150, 60, 190), (x, y), b.r + 10, 3)
        if b.poison_t > 0:
            pygame.draw.circle(screen, (110, 235, 120), (x, y), b.r + 16, 2)
        if self.spr.has(f"boss{k}"):
            if b.atk_t > 0:
                anim, prog, t = "attack", 1.0 - b.atk_t / ATK_ANIM["boss"], 0.0
            else:
                anim, prog, t = "move", None, b.clock
            self.spr.draw(screen, f"boss{k}", anim, x, y + 52, t=t, prog=prog, flip=b.face < 0,
                          add=(110, 110, 110) if flash else None)
            self._hpbar(screen, b, 90, BOSS_BAR_DY[min(k, len(BOSS_BAR_DY) - 1)])
            return
        if k == 0:      # Goblin Chúa
            c = lit((70, 140, 70), flash)
            pygame.draw.polygon(screen, c, [(x - 40, y - 10), (x - 80, y - 40), (x - 38, y - 30)])
            pygame.draw.polygon(screen, c, [(x + 40, y - 10), (x + 80, y - 40), (x + 38, y - 30)])
            pygame.draw.circle(screen, c, (x, y), 54)
            pygame.draw.circle(screen, (255, 220, 40), (x - 18, y - 8), 8)
            pygame.draw.circle(screen, (255, 220, 40), (x + 18, y - 8), 8)
            pygame.draw.polygon(screen, (240, 240, 220), [(x - 16, y + 18), (x - 8, y + 18), (x - 12, y + 34)])
            pygame.draw.polygon(screen, (240, 240, 220), [(x + 16, y + 18), (x + 8, y + 18), (x + 12, y + 34)])
        elif k == 1:    # Nhện Mặt Nạ
            c = lit((50, 30, 70), flash)
            for i in range(4):
                for sg in (-1, 1):
                    pygame.draw.lines(screen, c, False,
                                      [(x + sg * 30, y), (x + sg * (70 + i * 6), y - 30 + i * 22),
                                       (x + sg * (96 + i * 8), y + 20 + i * 18)], 5)
            pygame.draw.circle(screen, c, (x, y), 52)
            pygame.draw.ellipse(screen, (235, 235, 245), (x - 28, y - 34, 56, 64))
            pygame.draw.circle(screen, (200, 30, 60), (x - 10, y - 8), 5)
            pygame.draw.circle(screen, (200, 30, 60), (x + 10, y - 8), 5)
            pygame.draw.line(screen, (60, 40, 80), (x - 12, y + 16), (x + 12, y + 16), 3)
        elif k == 2:    # Hiệp sĩ Băng
            c = lit((120, 180, 225), flash)
            pygame.draw.rect(screen, c, (x - 46, y - 20, 92, 78), border_radius=10)
            pygame.draw.circle(screen, c, (x, y - 34), 28)
            pygame.draw.rect(screen, (20, 40, 70), (x - 18, y - 42, 36, 10), border_radius=3)
            pygame.draw.polygon(screen, (200, 235, 255), [(x - 10, y - 60), (x, y - 92), (x + 10, y - 60)])
            pygame.draw.polygon(screen, (200, 235, 255), [(x + 52, y - 10), (x + 62, y - 70), (x + 72, y - 10)])
        else:           # Vua Hư Không
            c = lit((50, 18, 80), flash)
            for r, a in ((86, 40), (70, 70)):
                pygame.draw.circle(screen, (a, 10, a + 40), (x, y), r, 3)
            pygame.draw.circle(screen, c, (x, y), 56)
            pygame.draw.polygon(screen, (230, 190, 70),
                                [(x - 36, y - 42), (x - 28, y - 78), (x - 12, y - 52), (x, y - 84),
                                 (x + 12, y - 52), (x + 28, y - 78), (x + 36, y - 42)])
            pygame.draw.circle(screen, (190, 120, 255), (x - 18, y - 6), 7)
            pygame.draw.circle(screen, (190, 120, 255), (x + 18, y - 6), 7)
        self._hpbar(screen, b, 90, b.r + 22)

    def _draw_boss_shadow(self, screen, wx, wy):
        x, y = self.S(wx, wy)
        k = clamp(self.arise_t / 2.0, 0, 1)
        key = f"boss{self.stage_idx}"
        if self.spr.has(key):             # bóng đen của boss mờ mờ hiện dần
            self.spr.draw(screen, key, "move", x, y + 52, t=self.t, mult=(80, 50, 140), alpha=int(40 + 215 * k))
            return
        r = int(54 + (1 - k) * 20)
        pygame.draw.circle(screen, (int(90 * k + 40), int(40 * k), int(140 * k + 80)), (x, y), r)
        pygame.draw.circle(screen, (230, 200, 255), (x - 16, y - 6), 6)
        pygame.draw.circle(screen, (230, 200, 255), (x + 16, y - 6), 6)

    def _draw_summon(self, screen, s):
        spec = SPELLS[s.sid]
        x, y0 = self.S(s.x, s.y)
        y = int(y0 + math.sin(s.phase) * 2)
        base = spec["color"]
        c = lit(base, s.hit > 0)
        dark = tuple(int(v * 0.45) for v in base)
        pygame.draw.ellipse(screen, (10, 8, 16), (x - 14, y + 10, 28, 9))
        pygame.draw.circle(screen, dark, (x, y), s.r + 8, 2)
        if self.frenzy_t > 0:
            pygame.draw.circle(screen, (255, 90, 110), (x, y), s.r + 11 + int(2 * math.sin(self.t * 12)), 2)
        if self.spr.has(s.sid):
            if s.atk_t > 0:
                dur = ATK_ANIM["dragon"] if s.sid == "dragon" else ATK_ANIM["summon"]
                anim, prog, t = "attack", 1.0 - s.atk_t / dur, 0.0
            else:
                anim, prog, t = "move", None, s.clock
            self.spr.draw(screen, s.sid, anim, x, y0 + 14, t=t, prog=prog, flip=s.face < 0,
                          add=(110, 110, 110) if s.hit > 0 else None)
            self._hpbar(screen, s, 28, SUMMON_BAR_DY.get(s.sid, s.r + 14))
            return
        eye = (255, 255, 255)
        if s.sid == "wolf":
            pygame.draw.ellipse(screen, c, (x - 18, y - 8, 36, 20))
            pygame.draw.circle(screen, c, (x, y - 12), 11)
            pygame.draw.polygon(screen, c, [(x - 10, y - 18), (x - 6, y - 32), (x - 1, y - 20)])
            pygame.draw.polygon(screen, c, [(x + 10, y - 18), (x + 6, y - 32), (x + 1, y - 20)])
            pygame.draw.circle(screen, eye, (x - 4, y - 12), 2)
            pygame.draw.circle(screen, eye, (x + 4, y - 12), 2)
        elif s.sid == "spider":
            for i in range(4):
                for sg in (-1, 1):
                    pygame.draw.lines(screen, dark, False,
                                      [(x, y), (x + sg * (14 + i * 3), y - 12 + i * 8),
                                       (x + sg * (24 + i * 3), y + 4 + i * 8)], 2)
            pygame.draw.circle(screen, c, (x, y), 12)
            pygame.draw.circle(screen, eye, (x - 4, y - 3), 2)
            pygame.draw.circle(screen, eye, (x + 4, y - 3), 2)
        elif s.sid == "knight":
            pygame.draw.rect(screen, c, (x - 15, y - 8, 30, 30), border_radius=6)
            pygame.draw.circle(screen, c, (x, y - 16), 11)
            pygame.draw.rect(screen, (10, 10, 30), (x - 8, y - 20, 16, 5), border_radius=2)
            pygame.draw.polygon(screen, dark, [(x - 24, y - 4), (x - 14, y - 4), (x - 14, y + 14), (x - 19, y + 22), (x - 24, y + 14)])
            pygame.draw.line(screen, (230, 230, 255), (x + 20, y + 14), (x + 20, y - 24), 3)
        else:
            pygame.draw.polygon(screen, dark, [(x - 8, y - 4), (x - 34, y - 22), (x - 26, y + 6)])
            pygame.draw.polygon(screen, dark, [(x + 8, y - 4), (x + 34, y - 22), (x + 26, y + 6)])
            pygame.draw.ellipse(screen, c, (x - 15, y - 12, 30, 28))
            pygame.draw.circle(screen, c, (x, y - 16), 10)
            pygame.draw.polygon(screen, c, [(x - 6, y - 24), (x - 3, y - 34), (x, y - 25)])
            pygame.draw.polygon(screen, c, [(x + 6, y - 24), (x + 3, y - 34), (x, y - 25)])
            pygame.draw.circle(screen, (255, 230, 120), (x - 4, y - 16), 2)
            pygame.draw.circle(screen, (255, 230, 120), (x + 4, y - 16), 2)
        self._hpbar(screen, s, 28, s.r + 14)

    def _draw_fx_overlay(self, screen):
        for fx in self.effects:
            p = fx.t / fx.dur
            if fx.kind == "ring":
                x, y = self.S(fx.x, fx.y)
                r = int(fx.r0 + (fx.r1 - fx.r0) * p)
                pygame.draw.circle(screen, fade(fx.color, p), (x, y), r, 4)
                pygame.draw.circle(screen, fade(fx.color, p), (x, y), int(r * 0.6), 2)
            elif fx.kind == "beam":
                w = max(1, int((6 if fx.big else 3) * (1 - p)))
                col = (255, 225, 170) if fx.big else tuple(min(255, c + 60) for c in fx.color)
                pygame.draw.line(screen, col, self.S(fx.x1, fx.y1), self.S(fx.x2, fx.y2), w)
            elif fx.kind == "slash":
                x, y = self.S(fx.x, fx.y)
                pygame.draw.line(screen, fade((255, 255, 255), p), (x - 14, y - 14), (x + 14, y + 14), 3)
                pygame.draw.line(screen, fade(fx.color, p), (x + 14, y - 14), (x - 14, y + 14), 3)
            elif fx.kind == "burst":
                x0, y0 = self.S(fx.x, fx.y)
                rnd = random.Random(int(fx.seed * 1000))
                for _ in range(fx.n):
                    a = rnd.random() * math.tau
                    d = (10 + rnd.random() * 36) * p
                    pygame.draw.circle(screen, fade(fx.color, p), (int(x0 + math.cos(a) * d), int(y0 + math.sin(a) * d)), 3)
            elif fx.kind == "slash_arc":
                px, py = self.S(fx.x, fx.y)
                start = fx.ang - SLASH_HALF_ANGLE
                head = start + 2 * SLASH_HALF_ANGLE * min(1.0, p * 2.4)
                steps = max(2, int(14 * min(1.0, p * 2.4)) + 2)
                for rr, col, w in ((0.72, (120, 220, 255), 5), (0.86, (200, 245, 255), 4), (1.0, (255, 255, 255), 3)):
                    pts = [(px + math.cos(start + (head - start) * i / (steps - 1)) * fx.r * rr,
                            py + math.sin(start + (head - start) * i / (steps - 1)) * fx.r * rr) for i in range(steps)]
                    pygame.draw.lines(screen, fade(col, max(0.0, p - 0.4)), False, pts, w)
            elif fx.kind == "trail":
                pygame.draw.line(screen, fade(fx.color, p), self.S(fx.x1, fx.y1), self.S(fx.x2, fx.y2),
                                 max(2, int(26 * (1 - p))))
            elif fx.kind == "bolt":
                bx, by = self.S(fx.x, fx.y)
                rnd = random.Random(int(fx.seed * 1000))
                pts, yy = [(bx, by)], by
                while yy > by - 520:
                    yy -= rnd.randint(40, 70)
                    pts.append((bx + rnd.randint(-22, 22), yy))
                pts.reverse()
                pygame.draw.lines(screen, fade((255, 240, 170), p), False, pts, max(1, int(6 * (1 - p))))
            elif fx.kind == "doom":
                s2 = pygame.Surface((W, H), pygame.SRCALPHA)
                s2.fill((255, 245, 210, int(210 * (1 - p) ** 2)))
                screen.blit(s2, (0, 0))
            elif fx.kind == "flash":
                s = pygame.Surface((W, H), pygame.SRCALPHA)
                s.fill((*fx.color, int(90 * (1 - p))))
                screen.blit(s, (0, 0))

    # --- HUD
    def _draw_hud(self, screen):
        f, p = self.f, self.player
        if self.endless:
            draw_text(screen, f["m"], f"Vô tận · Đợt {self.wave} · {self.cfg['name']}", (235, 225, 255), (20, 12))
        else:
            draw_text(screen, f["m"], f"Màn {self.stage_idx + 1} · {self.cfg['name']}", (235, 225, 255), (20, 12))
        bar(screen, 20, 42, 230, 16, p.hp / p.max_hp, (210, 60, 70))
        draw_text(screen, f["s"], f"HP {max(0, int(p.hp))}", (255, 255, 255), (26, 42), shadow=False)
        bar(screen, 20, 64, 230, 16, p.mana / p.max_mana, (70, 120, 235))
        draw_text(screen, f["s"], f"Mana {int(p.mana)}", (255, 255, 255), (26, 64), shadow=False)
        lo = LEVEL_EXP[self.level - 1]
        if self.level < MAX_LEVEL:
            hi = LEVEL_EXP[self.level]
            frac, txt = (self.exp - lo) / (hi - lo), f"Lv.{self.level}  EXP {self.exp}/{hi}"
        else:
            frac, txt = 1.0, f"Lv.{self.level} (tối đa)  EXP {self.exp}"
        bar(screen, 20, 86, 230, 16, frac, (170, 110, 255))
        draw_text(screen, f["s"], txt, (255, 255, 255), (26, 86), shadow=False)
        cnt = LEVEL_COUNT[self.level - 1] + int(self.st["wolf_extra"])
        draw_text(screen, f["s"], f"Linh thú {len(self.summons)}/{self.max_summons()} · gọi {cnt}/lần · Vàng {self.gold}",
                  (200, 190, 230), (20, 106))

        y = 134
        for sid, spec in SPELLS.items():
            if spec["unlock"] <= self._unlock_lv():
                seq = " → ".join(GESTURE_NAMES[g] for g in spec["seq"])
                if spec.get("special"):
                    ok = p.mana >= p.max_mana * DOOM_MIN_MANA and self.doom_cd <= 0
                    tail = "" if self.doom_cd <= 0 else f" · {self.doom_cd:.0f}s"
                    short = " → ".join("Mở" if g == "G2" else GESTURE_NAMES[g] for g in spec["seq"])
                    txt = f"Thiên Phạt (hết Mana): {short}{tail}"
                else:
                    cost = spec["cost"] * self.st["mana_cost"]
                    txt = f"{spec['name']} ({cost:.0f}): {seq}"
                    ok = p.mana >= cost
                col = tuple(min(255, v + 70) for v in spec["color"]) if ok else (120, 120, 140)
            else:
                txt, col = f"{spec['name']}: mở khoá ở màn {spec['unlock']}", (90, 90, 110)
            draw_text(screen, f["s"], txt, col, (20, y))
            y += 20

        y += 6
        ready = self.slash_cd <= 0
        draw_text(screen, f["s"], "Tay phải: vung CHÉO để chém" + ("" if ready else f"  ({self.slash_cd:.1f}s)"),
                  (160, 235, 255) if ready else (110, 130, 150), (20, y))
        y += 20
        for sid, sk in SKILLS.items():
            if sk["unlock"] <= self._unlock_lv():
                cd = self.skill_cd[sid]
                tail = "sẵn sàng" if cd <= 0 else f"{cd:.0f}s"
                txt = f"{sk['name']} ({GESTURE_NAMES[sk['gesture']]}) · {tail}"
                col = tuple(min(255, v + 60) for v in sk["color"]) if cd <= 0 else (110, 110, 130)
            else:
                txt, col = f"{sk['name']}: mở khoá ở màn {sk['unlock']}", (90, 90, 110)
            draw_text(screen, f["s"], txt, col, (20, y))
            y += 20

        self._draw_chips(screen)

        # tiến độ / boss
        if self.boss:
            b = self.boss
            bar(screen, W // 2 - 190, 12, 380, 18, b.hp / b.max_hp, (210, 70, 70))
            draw_text(screen, f["s"], f"{self.cfg['boss']}  {max(0, int(b.hp))}/{int(b.max_hp)}",
                      (255, 255, 255), (W // 2, 21), "center", shadow=False)
            self._draw_boss_arrow(screen)
        elif self.endless:
            if self.wave_phase == "fight":
                done = max(0, self.wave_spawned - len(self.monsters))
                bar(screen, W // 2 - 130, 12, 260, 14, min(1.0, done / max(1, self.wave_need)), (120, 200, 120))
                draw_text(screen, f["s"], f"Đợt {self.wave}: còn {max(0, self.wave_need - done)} quái",
                          (255, 255, 255), (W // 2, 19), "center", shadow=False)
            else:
                draw_text(screen, f["m"], f"ĐỢT {self.wave}", (255, 235, 170), (W // 2, 19), "center")
        elif self.phase == "hunt":
            bar(screen, W // 2 - 130, 12, 260, 14, self.kills / self.cfg["kills"], (120, 200, 120))
            draw_text(screen, f["s"], f"Tiêu diệt quái {self.kills}/{self.cfg['kills']} để gọi boss",
                      (255, 255, 255), (W // 2, 19), "center", shadow=False)

        if self.endless:                                    # điểm số ở giữa phía trên
            best = max([h.get("score", 0) for h in self.highscores] + [self.score])
            k = self.score_flash / 0.4
            col = tuple(int(c + (255 - c) * k) for c in (255, 215, 110))
            draw_text(screen, f["l"], f"ĐIỂM  {self._fmt(self.score)}", col, (W // 2, 50), "center")
            mm, ss = divmod(int(self.stats["t"]), 60)
            draw_text(screen, f["s"], f"Kỷ lục {self._fmt(best)}   ·   {mm:02d}:{ss:02d}   ·   {self.total_kills} quái",
                      (190, 180, 220), (W // 2, 74), "center", shadow=False)

        # chuỗi kết ấn
        fsm = self.fsm
        cx, cy = W // 2, H - 30
        buf = fsm.buffer
        shake_x = int(math.sin(self.t * 75) * 5 * min(1.0, self.seal_bad / 0.45)) if self.seal_bad > 0 else 0
        for i in range(3):
            x = cx - 60 + i * 60 + shake_x
            bad = self.seal_bad > 0
            pygame.draw.circle(screen, (30, 24, 50), (x, cy), 22)
            pygame.draw.circle(screen, (255, 100, 100) if bad else (110, 100, 150), (x, cy), 22, 2)
            if i < len(buf):
                grow = int(7 * self.seal_pulse / 0.35) if i == len(buf) - 1 else 0
                pygame.draw.circle(screen, (150, 100, 255), (x, cy), 18 + grow)
                if grow:
                    pygame.draw.circle(screen, (235, 215, 255), (x, cy), 22 + grow, 2)
                draw_hand(screen, buf[i], x, cy - 1, 0.5, (255, 255, 255))
        if fsm.cand and fsm.progress > 0 and len(buf) < 3:
            x = cx - 60 + len(buf) * 60 + shake_x
            rect = pygame.Rect(x - 22, cy - 22, 44, 44)
            pygame.draw.arc(screen, (255, 230, 120), rect, math.pi / 2, math.pi / 2 + math.tau * fsm.progress, 4)

        # gợi ý ấn tiếp theo + thanh thời gian còn lại để kết ấn
        if buf:
            nxt = {}
            for sid, seq in fsm.spells.items():
                if len(seq) > len(buf) and tuple(seq[:len(buf)]) == tuple(buf):
                    nxt.setdefault(seq[len(buf)], []).append(sid)
            opts = sorted(nxt.items())
            wd = 142
            x0 = cx - wd * len(opts) // 2 + wd // 2
            for j, (g, sids) in enumerate(opts):
                bx = x0 + j * wd
                col = SPELLS[sids[0]]["color"]
                light = tuple(min(255, v + 90) for v in col)
                pygame.draw.rect(screen, (24, 18, 42), (bx - 66, cy - 84, 132, 36), border_radius=8)
                pygame.draw.rect(screen, col, (bx - 66, cy - 84, 132, 36), 2, border_radius=8)
                draw_hand(screen, g, bx - 46, cy - 66, 0.55, light)
                name = SPELLS[sids[0]]["name"].split("(")[0].strip() + ("…" if len(sids) > 1 else "")
                draw_text(screen, f["s"], name, light, (bx - 26, cy - 66), "midleft", shadow=False)
            left = clamp(1 - fsm.since_last / fsm.GAP, 0.0, 1.0)
            bar(screen, cx - 90, cy + 26, 180, 5, left, (255, 220, 110) if left > 0.35 else (255, 100, 100))

        # cử chỉ camera đang thấy: hình bàn tay + hợp lệ hay không
        if fsm.cand:
            valid = fsm._is_prefix(buf + [fsm.cand]) or fsm._is_prefix([fsm.cand])
            col = (255, 230, 150) if valid else (255, 140, 140)
            draw_hand(screen, fsm.cand, cx + 140, cy - 2, 0.6, col)
            draw_text(screen, f["s"], f"{fsm.cand} · {GESTURE_NAMES.get(fsm.cand, '')}", col, (cx + 164, cy - 10), "midleft")
            if not valid:
                draw_text(screen, f["s"], "không thuộc ấn nào", (255, 140, 140), (cx + 164, cy + 8), "midleft", shadow=False)
        if self.combo >= 2:
            extra = f"  (điểm ×{1 + min(self.combo, 30) * 0.05:.2f})" if self.endless else ""
            draw_text(screen, f["s"], f"Combo x{self.combo}{extra}", (255, 200, 90), (cx - 140, cy - 8), "midright")
        if self.cast_t > 0:
            draw_text(screen, f["s"], f"Hồi triệu hồi {self.cast_t:.1f}s", (150, 145, 185), (cx - 140, cy + 12), "midright",
                      shadow=False)

        text = fsm.message if fsm.message_t > 0 else (self.msg if self.msg_t > 0 else "")
        if text:
            draw_text(screen, f["m"], text, (255, 235, 200), (W // 2, 108 if self.endless else 64), "center")

        self._draw_joystick(screen)
        self._draw_minimap(screen)

    def _draw_chips(self, screen):
        """Các thẻ đã nhận: ô vuông màu theo bộ, số là cấp thẻ."""
        owned = [(cid, n) for cid, n in self.cards.items() if n > 0]
        if not owned:
            return
        size, gap, x, y = 22, 3, 270, 38
        for cid, n in owned:
            if x + size > 700:
                x, y = 270, y + size + gap
            col = C.SETS[C.CARD_BY_ID[cid]["set"]]["color"]
            r = pygame.Rect(x, y, size, size)
            pygame.draw.rect(screen, tuple(int(c * 0.5) for c in col), r, border_radius=5)
            pygame.draw.rect(screen, col, r, 1, border_radius=5)
            draw_text(screen, self.f["s"], str(n), (255, 255, 255), r.center, "center", shadow=False)
            x += size + gap

    def _draw_cards(self, screen):
        f = self.f
        self._panel(screen, 208)
        draw_text(screen, f["l"], "NÂNG CẤP! CHỌN 1 THẺ", (255, 235, 190), (W // 2, 46), "center")
        draw_text(screen, f["s"], f"Còn {self.pending_cards} lần chọn · Vàng: {self.gold}",
                  (205, 200, 230), (W // 2, 82), "center")
        rects, rr = self._card_layout()
        keys = ["1 ngón", "Chữ V", "3 ngón"]
        pose_idx = {"G3": 0, "G4": 1, "G5": 2}
        for i, (cid, r) in enumerate(zip(self.card_choices, rects)):
            card = C.CARD_BY_ID[cid]
            sv = C.SETS[card["set"]]
            col = sv["color"]
            hover = r.collidepoint(self.mouse)
            r2 = r.move(0, -8 if hover else 0)
            pygame.draw.rect(screen, (22, 17, 40), r2, border_radius=12)
            head = pygame.Rect(r2.x, r2.y, r2.w, 34)
            pygame.draw.rect(screen, tuple(int(c * 0.55) for c in col), head,
                             border_top_left_radius=12, border_top_right_radius=12)
            draw_text(screen, f["s"], f"{sv['name']} · {sv['tag']}", (255, 255, 255), head.center, "center", shadow=False)
            y = r2.y + 48
            for ln in wrap_text(f["m"], card["name"], r2.w - 32)[:2]:
                draw_text(screen, f["m"], ln, tuple(min(255, c + 45) for c in col), (r2.x + 16, y))
                y += 26
            y += 6
            for ln in wrap_text(f["s"], card["desc"], r2.w - 32):
                draw_text(screen, f["s"], ln, (225, 220, 245), (r2.x + 16, y), shadow=False)
                y += 19
            have = self.cards.get(cid, 0)
            draw_text(screen, f["s"], f"Cấp thẻ: {have} → {have + 1}/{card['max']}", (255, 232, 160),
                      (r2.x + 16, r2.bottom - 66), shadow=False)
            draw_text(screen, f["s"], f"Phím {i + 1} · giơ {keys[i]}", (170, 162, 205),
                      (r2.x + 16, r2.bottom - 42), shadow=False)
            if self.card_trigger.armed and pose_idx.get(self.card_trigger.cand) == i:
                bar(screen, r2.x + 16, r2.bottom - 18, r2.w - 32, 8,
                    self.card_trigger.t / self.card_trigger.hold, col)
            pygame.draw.rect(screen, col, r2, 4 if hover else 2, border_radius=12)
        cost = REROLL_BASE + REROLL_STEP * self.card_rerolls
        ok = self.gold >= cost
        hv = rr.collidepoint(self.mouse)
        pygame.draw.rect(screen, (56, 44, 96) if (ok and hv) else (34, 28, 60) if ok else (28, 24, 40), rr, border_radius=10)
        pygame.draw.rect(screen, (230, 195, 90) if ok else (90, 84, 110), rr, 2, border_radius=10)
        draw_text(screen, f["m"], f"Làm mới (R) · {cost} vàng", (255, 232, 160) if ok else (120, 114, 140),
                  rr.center, "center", shadow=False)
        if self.msg_t > 0:
            draw_text(screen, f["m"], self.msg, (255, 190, 170), (W // 2, rr.bottom + 28), "center")
        draw_text(screen, f["s"], "Bấm chuột vào thẻ, phím 1 / 2 / 3, hoặc giơ tay phải 1 ngón / chữ V / 3 ngón (giữ ~0,6 giây)",
                  (170, 162, 205), (W // 2, H - 22), "center", shadow=False)

    def _draw_joystick(self, screen):
        cx, cy, r = 62, H - 62, 38
        pygame.draw.circle(screen, (20, 18, 32), (cx, cy), r)
        pygame.draw.circle(screen, (110, 100, 150), (cx, cy), r, 2)
        mx, my = self.move_vec
        pygame.draw.circle(screen, (150, 100, 255), (int(cx + mx * (r - 10)), int(cy + my * (r - 10))), 10)
        draw_text(screen, self.f["s"], "Hướng chạy", (180, 175, 210), (cx, cy - r - 12), "center")

    def _draw_minimap(self, screen):
        mw, mh = 150, 112
        x0, y0 = W - mw - 12, H - mh - 12
        pygame.draw.rect(screen, (14, 12, 24), (x0, y0, mw, mh))
        sx, sy = mw / WORLD_W, mh / WORLD_H
        view = pygame.Rect(int(x0 + self.cam_x * sx), int(y0 + self.cam_y * sy), int(W * sx), int(H * sy))
        pygame.draw.rect(screen, (70, 66, 100), view, 1)
        for o in self.orbs:
            pygame.draw.circle(screen, (170, 120, 255), (int(x0 + o.x * sx), int(y0 + o.y * sy)), 1)
        for h in self.heals:
            pygame.draw.circle(screen, (90, 230, 130), (int(x0 + h.x * sx), int(y0 + h.y * sy)), 2)
        for m in self.monsters:
            screen.set_at((int(x0 + m.x * sx), int(y0 + m.y * sy)), (230, 90, 90))
        for s in self.summons:
            pygame.draw.circle(screen, (150, 110, 255), (int(x0 + s.x * sx), int(y0 + s.y * sy)), 2)
        if self.boss:
            pygame.draw.circle(screen, (255, 70, 70), (int(x0 + self.boss.x * sx), int(y0 + self.boss.y * sy)), 4)
        pygame.draw.circle(screen, (255, 255, 255), (int(x0 + self.player.x * sx), int(y0 + self.player.y * sy)), 3)
        pygame.draw.rect(screen, (190, 190, 215), (x0, y0, mw, mh), 1)

    def _draw_boss_arrow(self, screen):
        b = self.boss
        bx, by = self.S(b.x, b.y)
        if -40 < bx < W + 40 and -40 < by < H + 40:
            return
        ang = math.atan2(by - H / 2, bx - W / 2)
        ex = W / 2 + math.cos(ang) * (W / 2 - 36)
        ey = H / 2 + math.sin(ang) * (H / 2 - 36)
        ex, ey = clamp(ex, 30, W - 30), clamp(ey, 30, H - 30)
        pts = [(ex + math.cos(ang) * 18, ey + math.sin(ang) * 18),
               (ex + math.cos(ang + 2.5) * 14, ey + math.sin(ang + 2.5) * 14),
               (ex + math.cos(ang - 2.5) * 14, ey + math.sin(ang - 2.5) * 14)]
        pygame.draw.polygon(screen, (255, 80, 80), pts)

    # --- lớp phủ theo trạng thái
    def _panel(self, screen, alpha=170):
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        s.fill((6, 4, 14, alpha))
        screen.blit(s, (0, 0))

    def _draw_endless_over(self, screen):
        f = self.f
        r = self.endless_result
        rec = r["rec"]
        self._panel(screen, 205)
        draw_text(screen, f["xl"], "KAEL ĐÃ GỤC NGÃ", (255, 110, 110), (W // 2, 60), "center")
        draw_text(screen, f["xxl"], self._fmt(rec["score"]), (255, 225, 120), (W // 2, 140), "center")
        draw_text(screen, f["s"], "ĐIỂM", (200, 190, 230), (W // 2, 190), "center")
        if r["new_best"]:
            k = 0.5 + 0.5 * math.sin(self.t * 6)
            draw_text(screen, f["l"], "KỶ LỤC MỚI!", tuple(int(c * (0.7 + 0.3 * k)) for c in (255, 235, 140)), (W // 2, 222), "center")
        elif r["rank"]:
            draw_text(screen, f["m"], f"Hạng {r['rank']} trong bảng kỷ lục", (190, 215, 255), (W // 2, 222), "center")
        mm, ss = divmod(rec["time"], 60)
        draw_text(screen, f["m"], f"Đợt {rec['wave']}   ·   {rec['kills']} quái   ·   {mm:02d}:{ss:02d}   ·   Lv.{rec['level']}",
                  (225, 215, 245), (W // 2, 258), "center")
        self._draw_seal_stats(screen, 286)
        # bảng kỷ lục
        x0, y0 = W // 2 - 230, 316
        draw_text(screen, f["s"], "BẢNG KỶ LỤC", (170, 150, 230), (W // 2, y0), "center", shadow=False)
        for i, h in enumerate(self.highscores[:5]):
            y = y0 + 22 + i * 24
            mine = h is rec
            col = (255, 235, 150) if mine else (210, 205, 230)
            if mine:
                pygame.draw.rect(screen, (60, 44, 100), (x0 - 10, y - 3, 480, 22), border_radius=6)
            hm, hs = divmod(h.get("time", 0), 60)
            draw_text(screen, f["s"], f"{i + 1}.", col, (x0, y), shadow=False)
            draw_text(screen, f["s"], self._fmt(h.get("score", 0)), col, (x0 + 40, y), shadow=False)
            draw_text(screen, f["s"], f"đợt {h.get('wave', 0)} · {h.get('kills', 0)} quái · {hm:02d}:{hs:02d}", col, (x0 + 170, y), shadow=False)
            draw_text(screen, f["s"], h.get("date", ""), (150, 140, 185), (x0 + 470, y), "topright", shadow=False)
        self._hold_hint(screen, H - 40, "Giữ BÀN TAY MỞ 0,8 giây, Enter hoặc bấm chuột để chơi lại · Esc: về menu")

    def _draw_seal_stats(self, screen, y):
        st = self.stats
        acc = self._seal_accuracy()
        if acc is None:
            return
        txt = (f"Kết ấn: {st['seal_ok']} đúng · {st['seal_wrong']} sai · {st['seal_timeout']} hết giờ"
               f"  →  chính xác {acc * 100:.0f}%   (chém {st['slashes']} lần)")
        draw_text(screen, self.f["s"], txt, (190, 215, 255), (W // 2, y), "center")

    def _hold_hint(self, screen, y, text="Giữ BÀN TAY MỞ 0,8 giây, Enter hoặc bấm chuột để tiếp tục"):
        draw_text(screen, self.f["s"], text, (210, 205, 235), (W // 2, y), "center")
        if self.adv_hold > 0:
            bar(screen, W // 2 - 110, y + 16, 220, 8, self.adv_hold / 0.8, (255, 230, 120))

    def _draw_overlay(self, screen):
        f = self.f
        st = self.state
        if st == "playing" and self.banner:
            b = self.banner
            k = b["t"] / b["dur"]
            a = 1 - max(0, (k - 0.7) / 0.3)
            draw_text(screen, f["xl"], b["text"], tuple(int(c * a) for c in (255, 235, 190)),
                      (W // 2, H // 2 - 60), "center")
            draw_text(screen, f["m"], b["sub"], tuple(int(c * a) for c in (210, 200, 240)),
                      (W // 2, H // 2 - 14), "center")
        if st == "title":
            self._panel(screen, 150 if self.bg.menu is not None else 200)
            draw_text(screen, f["xl"], "SHADOW SUMMONER", (200, 160, 255), (W // 2, 70), "center")
            draw_text(screen, f["l"], "Arena of Echoes", (230, 220, 255), (W // 2, 118), "center")
            lines = [
                "Tay TRÁI: chỉ bằng ngón trỏ theo hướng muốn chạy (8 hướng); nắm tay hoặc hạ tay là dừng.",
                "Tay PHẢI: kết ấn (giữ mỗi cử chỉ ~0,4 giây) để triệu hồi linh thú tự chiến đấu.",
                "Diệt quái, nhặt cục EXP tím để lên cấp; diệt đủ quái thì boss xuất hiện.",
                "Không có camera: phím ← ↑ ↓ → hoặc W A S D để chạy, phím 1-5 thay cho cử chỉ.",
            ]
            y = 170
            for ln in lines:
                draw_text(screen, f["s"], ln, (215, 210, 235), (W // 2, y), "center")
                y += 24
            y += 10
            draw_text(screen, f["s"], "Cử chỉ:  1 Nắm tay · 2 Bàn tay mở · 3 Một ngón · 4 Chữ V · 5 Ba ngón",
                      (255, 230, 160), (W // 2, y), "center")
            y += 32
            for spec in SPELLS.values():
                seq = " → ".join(GESTURE_NAMES[g] for g in spec["seq"])
                draw_text(screen, f["s"], f"{spec['name']}: {seq}", tuple(min(255, v + 70) for v in spec["color"]),
                          (W // 2, y), "center")
                y += 22
            self._hold_hint(screen, H - 60, "Giữ BÀN TAY MỞ 0,8 giây (hoặc nhấn Enter) để bắt đầu")
        elif st == "story":
            self._panel(screen, 125 if self.bg.has_vista(self.pending_stage) else 215)
            cfg = STAGES[self.pending_stage]
            draw_text(screen, f["s"], f"MÀN {self.pending_stage + 1}", (170, 140, 230), (W // 2, 120), "center")
            draw_text(screen, f["xl"], cfg["name"], (235, 225, 255), (W // 2, 160), "center")
            y = 240
            for ln in cfg["story"]:
                draw_text(screen, f["m"], ln, (215, 210, 235), (W // 2, y), "center")
                y += 32
            yy = y + 16
            for spec in [s for s in SPELLS.values() if s["unlock"] == self.pending_stage + 1]:
                seq = " → ".join(GESTURE_NAMES[g] for g in spec["seq"])
                draw_text(screen, f["s"], f"Ấn mở khoá: {spec['name']}  ({seq})",
                          tuple(min(255, v + 80) for v in spec["color"]), (W // 2, yy), "center")
                yy += 24
            for sk in [s for s in SKILLS.values() if s["unlock"] == self.pending_stage + 1]:
                draw_text(screen, f["s"], f"Chiêu tay trái mới: {sk['name']}  ({GESTURE_NAMES[sk['gesture']]})",
                          tuple(min(255, v + 70) for v in sk["color"]), (W // 2, yy), "center")
                yy += 24
            draw_text(screen, f["s"], f"Diệt {cfg['kills']} quái để gọi boss: {cfg['boss']}",
                      (255, 170, 170), (W // 2, yy + 6), "center")
            self._hold_hint(screen, H - 60)
        elif st == "arise":
            self._panel(screen, 90)
            k = clamp(1 - self.arise_t / 2.0, 0, 1)
            draw_text(screen, f["xxl"], "ARISE", tuple(int(c * k) for c in (210, 160, 255)),
                      (W // 2, H // 2 - 20), "center")
            draw_text(screen, f["m"], f"Thu phục linh hồn: {self.cfg['boss']}",
                      tuple(int(c * k) for c in (230, 220, 255)), (W // 2, H // 2 + 40), "center")
            if k > 0.6:
                self._draw_seal_stats(screen, H // 2 + 78)
            if self.arise_t <= 0:
                self._hold_hint(screen, H - 60)
        elif st == "cards":
            self._draw_cards(screen)
        elif st == "gameover" and self.endless and self.endless_result:
            self._draw_endless_over(screen)
        elif st == "gameover":
            self._panel(screen, 190)
            draw_text(screen, f["xl"], "KAEL ĐÃ GỤC NGÃ", (255, 110, 110), (W // 2, H // 2 - 50), "center")
            draw_text(screen, f["m"], "Cấp và EXP được giữ như lúc bắt đầu màn này.", (220, 215, 240),
                      (W // 2, H // 2 + 6), "center")
            self._draw_seal_stats(screen, H // 2 + 44)
            self._hold_hint(screen, H - 60, "Giữ BÀN TAY MỞ 0,8 giây, Enter hoặc bấm chuột để thử lại màn · Esc: về menu")
        elif st == "victory":
            self._panel(screen, 205)
            draw_text(screen, f["xxl"], "QUÂN CHỦ BÓNG TỐI", (210, 160, 255), (W // 2, 150), "center")
            for i, ln in enumerate(["Kael đã hạ Vua Hư Không và thu phục cả quân đoàn bóng.",
                                    "Sức mạnh đi cùng sự kiểm soát: từng cử chỉ, từng nhịp ấn.",
                                    f"Cấp cuối cùng: Lv.{self.level}   Tổng EXP: {self.exp}   Vàng: {self.gold}   Thẻ: {sum(self.cards.values())}"]):
                draw_text(screen, f["m"], ln, (225, 215, 245), (W // 2, 250 + i * 34), "center")
            self._hold_hint(screen, H - 60, "Giữ BÀN TAY MỞ 0,8 giây (hoặc nhấn Enter) để về màn hình chính")