"""
gesture_test.py - Chế độ "Kiểm tra cử chỉ": đo độ chính xác nhận dạng cử chỉ tay phải để đưa vào báo cáo.

Cách đo: game yêu cầu làm lần lượt từng cử chỉ G1..G5 (mỗi cử chỉ N lần, thứ tự ngẫu nhiên). Cử chỉ đầu tiên
được GIỮ ổn định đủ HOLD giây (giống luật kết ấn trong game) được tính là kết quả nhận dạng của lượt đó.
    đúng  = kết quả trùng cử chỉ yêu cầu          nhầm = kết quả là cử chỉ khác (ghi vào ma trận nhầm lẫn)
    trễ   = thời gian từ lúc hiện yêu cầu đến lúc xác nhận   không nhận = hết giờ mà không có cử chỉ nào được xác nhận
Kết quả lưu vào  reports/gesture_eval_<ngày_giờ>.json / .csv / .png  (png là ảnh màn hình kết quả).
"""
import csv
import json
import math
import os
import random
import time

import pygame

from game import draw_text, bar, GESTURE_NAMES, W, H
from gesture_icons import draw_gesture

GESTS = ["G1", "G2", "G3", "G4", "G5"]
HOLD = 0.4          # giống SpellFSM.HOLD
PREP = 1.3          # thời gian chuẩn bị (hạ tay) trước mỗi lượt
WINDOW = 5.0        # thời gian tối đa để làm cử chỉ
FEEDBACK = 0.8      # hiện kết quả từng lượt
REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")


class GestureTest:
    def __init__(self, fonts):
        self.f = fonts
        self.per = 5
        self.state = "intro"
        self.available = True
        self.start()

    # ------------------------------------------------------------------
    def start(self, per=None):
        self.per = per or self.per
        targets = GESTS * self.per
        random.shuffle(targets)
        for i in range(1, len(targets)):                # tránh hai lượt liền kề giống nhau
            if targets[i] == targets[i - 1]:
                for j in range(i + 1, len(targets)):
                    if targets[j] != targets[i]:
                        targets[i], targets[j] = targets[j], targets[i]
                        break
        self.targets = targets
        self.trials = []
        self.idx = 0
        self.state = "intro"
        self.t = 0.0
        self.saved = ""
        self.need_shot = False
        self.shot_path = ""
        self._begin_trial()

    def _begin_trial(self):
        self.t = 0.0
        self.cand, self.cand_t = None, 0.0
        self.first_detect = None
        self.frames = {}
        self.result = None

    @property
    def target(self):
        return self.targets[self.idx] if self.idx < len(self.targets) else None

    # ------------------------------------------------------------------
    def on_key(self, key):
        if self.state in ("intro", "done") and key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.state == "intro":
                self.state = "prep"
                self._begin_trial()
            else:
                self.start()
                self.state = "prep"

    def update(self, dt, raw, available=True):
        self.available = available
        if self.state in ("intro", "done") or not available:
            return
        self.t += dt
        if self.state == "prep":
            # đợi đủ thời gian chuẩn bị và tay đã rời cử chỉ yêu cầu (tránh tính nhầm cử chỉ lượt trước)
            if self.t >= PREP and raw != self.target:
                self.state = "go"
                self._begin_trial()
        elif self.state == "go":
            if raw is not None:
                self.frames[raw] = self.frames.get(raw, 0) + 1
                if raw == self.target and self.first_detect is None:
                    self.first_detect = self.t
            if raw != self.cand:
                self.cand, self.cand_t = raw, 0.0
            else:
                self.cand_t += dt
            if raw is not None and self.cand_t >= HOLD:
                self._finish(raw)
            elif self.t >= WINDOW:
                self._finish(None)
        elif self.state == "gap":
            if self.t >= FEEDBACK:
                self.idx += 1
                if self.idx >= len(self.targets):
                    self.state = "done"
                    self._finish_all()
                else:
                    self.state = "prep"
                    self._begin_trial()

    def _finish(self, pred):
        tgt = self.target
        ok = pred == tgt
        seen = max(self.frames, key=self.frames.get) if self.frames else None
        self.trials.append(dict(target=tgt, pred=pred or "none", ok=ok, latency=round(self.t, 3) if pred else None,
                                first_detect=round(self.first_detect, 3) if self.first_detect is not None else None,
                                most_seen=seen or "none"))
        self.result = (ok, pred)
        self.state = "gap"
        self.t = 0.0

    # ------------------------------------------------------------------
    def summary(self):
        rows = []
        conf = {g: {h: 0 for h in GESTS + ["none"]} for g in GESTS}
        for g in GESTS:
            ts = [t for t in self.trials if t["target"] == g]
            ok = [t for t in ts if t["ok"]]
            lat = [t["latency"] for t in ok if t["latency"] is not None]
            for t in ts:
                conf[g][t["pred"]] += 1
            rows.append(dict(gesture=g, name=GESTURE_NAMES[g], n=len(ts), correct=len(ok),
                             accuracy=(len(ok) / len(ts)) if ts else 0.0,
                             latency=(sum(lat) / len(lat)) if lat else None))
        n = len(self.trials)
        ok = sum(1 for t in self.trials if t["ok"])
        lats = [t["latency"] for t in self.trials if t["ok"] and t["latency"] is not None]
        return dict(rows=rows, confusion=conf, total=n, correct=ok, accuracy=(ok / n) if n else 0.0,
                    latency=(sum(lats) / len(lats)) if lats else None)

    def _finish_all(self):
        """Lưu kết quả ra thư mục reports/."""
        try:
            os.makedirs(REPORT_DIR, exist_ok=True)
            stamp = time.strftime("%Y%m%d_%H%M%S")
            base = os.path.join(REPORT_DIR, f"gesture_eval_{stamp}")
            sm = self.summary()
            with open(base + ".json", "w", encoding="utf-8") as fh:
                json.dump(dict(time=stamp, hold_seconds=HOLD, trials_per_gesture=self.per, summary=sm,
                               trials=self.trials), fh, ensure_ascii=False, indent=2)
            with open(base + ".csv", "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh)
                w.writerow(["luot", "cu_chi_yeu_cau", "ket_qua", "dung", "tre_xac_nhan_s", "lan_dau_thay_s", "hay_thay_nhat"])
                for i, t in enumerate(self.trials, 1):
                    w.writerow([i, t["target"], t["pred"], int(t["ok"]), t["latency"], t["first_detect"], t["most_seen"]])
                w.writerow([])
                w.writerow(["Ma tran nham lan (hang = yeu cau, cot = ket qua)"] + GESTS + ["none"])
                for g in GESTS:
                    w.writerow([g] + [sm["confusion"][g][h] for h in GESTS + ["none"]])
            self.saved = base
            self.need_shot = True
        except OSError as e:
            self.saved = ""
            self.err = str(e)

    # ------------------------------------------------------------------
    def draw(self, screen, cam_surf=None):
        f = self.f
        screen.fill((12, 9, 24))
        for y in range(0, H, 54):
            pygame.draw.line(screen, (20, 16, 38), (0, y), (W, y))
        draw_text(screen, f["l"], "KIỂM TRA CỬ CHỈ TAY PHẢI", (225, 205, 255), (W // 2, 34), "center")
        if cam_surf is not None:
            cw = 200
            ch = int(cw * cam_surf.get_height() / max(1, cam_surf.get_width()))
            screen.blit(pygame.transform.smoothscale(cam_surf, (cw, ch)), (W - cw - 14, 14))
            pygame.draw.rect(screen, (110, 96, 160), (W - cw - 14, 14, cw, ch), 2)

        if not self.available:
            draw_text(screen, f["m"], "Cần camera để kiểm tra (chưa thấy camera).", (255, 170, 170), (W // 2, H // 2), "center")
            draw_text(screen, f["s"], "Esc: về menu", (170, 160, 205), (W // 2, H // 2 + 36), "center")
            return
        if self.state == "intro":
            lines = [
                f"Game sẽ yêu cầu bạn làm lần lượt các cử chỉ tay PHẢI ({len(GESTS)} cử chỉ × {self.per} lần, thứ tự ngẫu nhiên).",
                "Khi hiện hình bàn tay mẫu: làm đúng cử chỉ và GIỮ ổn định khoảng 0,4 giây.",
                "Giữa các lượt hãy hạ tay hoặc thả lỏng. Mỗi lượt có tối đa 5 giây.",
                "Kết thúc sẽ có bảng độ chính xác, độ trễ, ma trận nhầm lẫn và file lưu trong thư mục reports/.",
            ]
            for i, ln in enumerate(lines):
                draw_text(screen, f["s"], ln, (215, 210, 235), (W // 2, 120 + i * 28), "center")
            x0 = W // 2 - (len(GESTS) - 1) * 80
            for i, g in enumerate(GESTS):
                draw_gesture(screen, g, x0 + i * 160, 290, 1.5)
                draw_text(screen, f["s"], f"{g} · {GESTURE_NAMES[g]}", (255, 230, 160), (x0 + i * 160, 350), "center")
            draw_text(screen, f["m"], "Nhấn Enter hoặc Space để bắt đầu", (255, 235, 170), (W // 2, 440), "center")
            draw_text(screen, f["s"], "Esc: về menu", (150, 140, 185), (W // 2, 480), "center")
            return
        if self.state == "done":
            self._draw_results(screen)
            return

        # --- đang đo
        total = len(self.targets)
        bar(screen, W // 2 - 200, 66, 400, 10, self.idx / total, (150, 100, 255))
        draw_text(screen, f["s"], f"Lượt {min(self.idx + 1, total)}/{total}", (190, 180, 225), (W // 2, 90), "center")
        tgt = self.target
        live = self.cand
        cx, cy = W // 2, 230
        glow = {"prep": (90, 80, 140), "go": (255, 230, 120), "gap": (120, 230, 150) if (self.result and self.result[0]) else (255, 110, 110)}[self.state]
        pygame.draw.circle(screen, (30, 24, 54), (cx, cy), 110)
        pygame.draw.circle(screen, glow, (cx, cy), 110, 4)
        draw_gesture(screen, tgt, cx, cy - 8, 3.0, (240, 225, 255) if self.state != "prep" else (150, 140, 190))
        draw_text(screen, f["l"], f"{tgt} · {GESTURE_NAMES[tgt]}", (255, 235, 170), (cx, cy + 142), "center")
        if self.state == "prep":
            draw_text(screen, f["m"], "Chuẩn bị... hạ tay xuống", (190, 180, 225), (cx, cy + 184), "center")
        elif self.state == "go":
            draw_text(screen, f["m"], "LÀM CỬ CHỈ VÀ GIỮ!", (255, 235, 140), (cx, cy + 184), "center")
            bar(screen, cx - 130, cy + 212, 260, 12, min(1.0, self.cand_t / HOLD) if self.cand else 0.0, (255, 230, 120))
            bar(screen, cx - 130, cy + 232, 260, 5, 1 - self.t / WINDOW, (130, 120, 190))
        else:
            ok, pred = self.result
            msg = "ĐÚNG!" if ok else ("KHÔNG NHẬN ĐƯỢC" if pred is None else f"NHẬN NHẦM: {pred} · {GESTURE_NAMES[pred]}")
            draw_text(screen, f["l"], msg, (130, 240, 160) if ok else (255, 130, 130), (cx, cy + 190), "center")
        if live and self.state == "go":
            draw_text(screen, f["s"], f"Camera đang thấy: {live} · {GESTURE_NAMES.get(live, '')}", (190, 180, 225), (cx, H - 26), "center")
        draw_text(screen, f["s"], "Esc: thoát", (120, 112, 155), (50, H - 20), "center", shadow=False)

    def _draw_results(self, screen):
        f = self.f
        sm = self.summary()
        draw_text(screen, f["m"], f"Độ chính xác chung: {sm['accuracy'] * 100:.0f}%  ({sm['correct']}/{sm['total']} lượt)"
                  + (f"   ·   Độ trễ xác nhận TB: {sm['latency']:.2f}s" if sm["latency"] else ""),
                  (255, 235, 170), (W // 2, 84), "center")
        # bảng theo cử chỉ
        x0, y0 = 40, 130
        heads = [("Cử chỉ", 0), ("Số lần", 190), ("Đúng", 250), ("Chính xác", 305), ("Trễ TB", 390)]
        for h, dx in heads:
            draw_text(screen, f["s"], h, (170, 150, 230), (x0 + dx, y0), shadow=False)
        for i, r in enumerate(sm["rows"]):
            y = y0 + 30 + i * 62
            pygame.draw.rect(screen, (24, 18, 44), (x0 - 8, y - 8, 470, 54), border_radius=8)
            draw_gesture(screen, r["gesture"], x0 + 20, y + 4, 0.7)
            draw_text(screen, f["s"], f"{r['gesture']} {r['name']}", (230, 220, 250), (x0 + 52, y + 6), shadow=False)
            draw_text(screen, f["s"], str(r["n"]), (210, 205, 230), (x0 + 190, y + 6), shadow=False)
            draw_text(screen, f["s"], str(r["correct"]), (210, 205, 230), (x0 + 250, y + 6), shadow=False)
            col = (130, 235, 150) if r["accuracy"] >= 0.9 else ((255, 220, 120) if r["accuracy"] >= 0.7 else (255, 130, 130))
            draw_text(screen, f["s"], f"{r['accuracy'] * 100:.0f}%", col, (x0 + 305, y + 6), shadow=False)
            bar(screen, x0 + 52, y + 30, 230, 6, r["accuracy"], col)
            draw_text(screen, f["s"], f"{r['latency']:.2f}s" if r["latency"] else "-", (210, 205, 230), (x0 + 390, y + 6), shadow=False)
        # ma trận nhầm lẫn
        mx, my, cell = 560, 160, 52
        draw_text(screen, f["s"], "Ma trận nhầm lẫn (hàng: yêu cầu · cột: kết quả)", (170, 150, 230), (mx + 6 * cell // 2 + 24, 130), "center", shadow=False)
        cols = GESTS + ["none"]
        for j, h in enumerate(cols):
            draw_text(screen, f["s"], "?" if h == "none" else h, (200, 190, 235), (mx + 40 + j * cell + cell // 2, my), "center", shadow=False)
        for i, g in enumerate(GESTS):
            draw_text(screen, f["s"], g, (200, 190, 235), (mx + 14, my + 28 + i * cell + cell // 2), "center", shadow=False)
            row_n = max(1, sum(sm["confusion"][g].values()))
            for j, h in enumerate(cols):
                v = sm["confusion"][g][h]
                k = v / row_n
                diag = (h == g)
                base = (40, 150, 80) if diag else (190, 70, 70)
                c = tuple(int(18 + (b - 18) * k) for b in base) if v else (22, 17, 40)
                r_ = pygame.Rect(mx + 40 + j * cell + 2, my + 28 + i * cell + 2, cell - 4, cell - 4)
                pygame.draw.rect(screen, c, r_, border_radius=6)
                if v:
                    draw_text(screen, f["m"], str(v), (255, 255, 255), r_.center, "center", shadow=False)
        draw_text(screen, f["s"], "? = không nhận được cử chỉ nào trong 5 giây", (140, 130, 175), (mx + 40, my + 28 + 5 * cell + 12), shadow=False)
        if self.saved:
            draw_text(screen, f["s"], f"Đã lưu: {os.path.relpath(self.saved, os.path.dirname(REPORT_DIR))}  (.json / .csv / .png)", (150, 230, 170), (W // 2, H - 52), "center", shadow=False)
        draw_text(screen, f["s"], "Enter: đo lại · Esc: về menu", (170, 160, 205), (W // 2, H - 26), "center")
        if self.need_shot and self.saved:
            try:
                pygame.image.save(screen, self.saved + ".png")
            except pygame.error:
                pass
            self.need_shot = False
