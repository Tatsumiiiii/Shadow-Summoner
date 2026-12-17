"""settings.py - Cài đặt người chơi (âm lượng, toàn màn hình...) lưu trong save.json."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")


def _unit(v, default):
    try:
        return max(0.0, min(1.0, float(v)))
    except (TypeError, ValueError):
        return default


class Settings:
    def __init__(self):
        self.master = 0.8       # âm lượng tổng
        self.music = 0.5        # nhạc nền
        self.sfx = 0.8          # hiệu ứng
        self.fullscreen = False
        self.show_cam = True    # khung camera trong game
        self.move_mode = "joystick"      # tay trái: "joystick" (đặt tay lệch khỏi tâm) hoặc "point" (chỉ ngón trỏ)
        self.joy_center = [0.30, 0.55]  # tâm joystick trong khung camera (0..1)
        self.cleared = []       # chỉ số các màn đã hoàn thành
        self.story_seen = []    # các chương cốt truyện đã xem
        self.highscores = []    # bảng kỷ lục chế độ Vô tận: [{score, wave, kills, time, level, date}, ...]

    @classmethod
    def load(cls):
        s = cls()
        try:
            with open(PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
            s.master = _unit(d.get("master"), s.master)
            s.music = _unit(d.get("music"), s.music)
            s.sfx = _unit(d.get("sfx"), s.sfx)
            s.fullscreen = bool(d.get("fullscreen", False))
            s.show_cam = bool(d.get("show_cam", True))
            if d.get("move_mode") in ("joystick", "point"):
                s.move_mode = d["move_mode"]
            jc = d.get("joy_center")
            if isinstance(jc, list) and len(jc) == 2:
                s.joy_center = [_unit(jc[0], 0.30), _unit(jc[1], 0.55)]
            s.cleared = [int(i) for i in d.get("cleared", []) if str(i).isdigit() or isinstance(i, int)]
            s.story_seen = [x for x in d.get("story_seen", []) if isinstance(x, str)]
            hs = []
            for h in d.get("highscores", []):
                if isinstance(h, dict) and isinstance(h.get("score"), (int, float)):
                    hs.append(dict(score=int(h["score"]), wave=int(h.get("wave", 0)), kills=int(h.get("kills", 0)),
                                   time=int(h.get("time", 0)), level=int(h.get("level", 1)), date=str(h.get("date", ""))))
            s.highscores = sorted(hs, key=lambda h: h["score"], reverse=True)[:10]
        except (OSError, ValueError, TypeError):
            pass
        return s

    def save(self):
        try:
            with open(PATH, "w", encoding="utf-8") as f:
                json.dump({
                    "master": round(self.master, 3), "music": round(self.music, 3),
                    "sfx": round(self.sfx, 3), "fullscreen": self.fullscreen,
                    "show_cam": self.show_cam, "cleared": sorted(set(self.cleared)),
                    "move_mode": self.move_mode, "joy_center": [round(v, 3) for v in self.joy_center],
                    "highscores": self.highscores[:10],
                    "story_seen": sorted(set(self.story_seen)),
                }, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def mark_cleared(self, stage_idx):
        if stage_idx not in self.cleared:
            self.cleared.append(stage_idx)
            self.save()