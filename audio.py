"""
audio.py - Âm thanh cho game, TỰ TỔNG HỢP bằng code (numpy) nên không cần file .wav/.mp3.

  Audio(settings).play("cast")      phát hiệu ứng
  Audio(settings).start_music()     nhạc nền lặp
  Audio(settings).apply()           áp dụng lại âm lượng sau khi chỉnh cài đặt

Không có thiết bị âm thanh hoặc thiếu numpy thì game vẫn chạy, chỉ im lặng.
"""
import time

import pygame

try:
    import numpy as np
except Exception:       # numpy thiếu -> tắt âm thanh
    np = None

RATE = 22050
# khoảng cách tối thiểu giữa hai lần phát cùng một âm (giây), tránh ồn khi quá nhiều sự kiện
THROTTLE = {"bolt": 0.12, "hit": 0.09, "kill": 0.05, "orb": 0.05, "tick": 0.05}
# độ lớn riêng từng âm
GAIN = {"bolt": 0.22, "pick": 0.9, "heal": 0.8, "hit": 0.35, "orb": 0.5, "kill": 0.7, "click": 0.8}


class Audio:
    def __init__(self, settings):
        self.st = settings
        self.ok = False
        self.sounds = {}
        self.music = None
        self._last = {}
        self._music_ch = None
        self.rate, self.ch = RATE, 1
        if np is None:
            print("[Âm thanh] Thiếu numpy - game chạy không có tiếng")
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            self.rate, _, self.ch = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(20)
            self._build()
            self.ok = True
        except Exception as exc:
            print("[Âm thanh] Không khởi tạo được:", exc)

    # ------------------------------------------------------------------
    # điều khiển
    # ------------------------------------------------------------------
    def play(self, name, vol=1.0):
        if not self.ok or name not in self.sounds:
            return
        gap = THROTTLE.get(name)
        now = time.monotonic()
        if gap and now - self._last.get(name, 0.0) < gap:
            return
        self._last[name] = now
        snd = self.sounds[name]
        snd.set_volume(max(0.0, min(1.0, self.st.master * self.st.sfx * GAIN.get(name, 1.0) * vol)))
        snd.play()

    def start_music(self):
        if not self.ok or self.music is None:
            return
        self.apply()
        if self._music_ch is None or not self._music_ch.get_busy():
            self._music_ch = self.music.play(loops=-1)

    def apply(self):
        """Áp dụng âm lượng nhạc nền theo cài đặt (hiệu ứng lấy âm lượng lúc phát)."""
        if self.ok and self.music is not None:
            self.music.set_volume(max(0.0, min(1.0, self.st.master * self.st.music * 0.6)))

    # ------------------------------------------------------------------
    # tổng hợp
    # ------------------------------------------------------------------
    def _t(self, dur):
        return np.arange(int(self.rate * dur)) / self.rate

    def _env(self, n, a, r):
        e = np.ones(n)
        na, nr = max(1, min(n, int(a * self.rate))), max(1, min(n, int(r * self.rate)))
        e[:na] = np.linspace(0.0, 1.0, na)
        e[n - nr:] *= np.linspace(1.0, 0.0, nr)
        return e

    def _wave(self, ph, kind):
        if kind == "tri":
            return 2 / np.pi * np.arcsin(np.sin(ph))
        if kind == "square":
            return np.sign(np.sin(ph)) * 0.5
        if kind == "saw":
            return (ph / (2 * np.pi) % 1.0) * 2 - 1
        return np.sin(ph)

    def tone(self, f, dur, wave="sine", a=0.005, r=0.08, decay=0.0):
        t = self._t(dur)
        w = self._wave(2 * np.pi * f * t, wave) * self._env(len(t), a, r)
        return w * np.exp(-decay * t) if decay else w

    def sweep(self, f0, f1, dur, wave="sine", a=0.005, r=0.08):
        t = self._t(dur)
        f = np.linspace(f0, f1, len(t))
        return self._wave(2 * np.pi * np.cumsum(f) / self.rate, wave) * self._env(len(t), a, r)

    def noise(self, dur, a=0.002, r=0.05, decay=0.0):
        t = self._t(dur)
        w = np.random.uniform(-1, 1, len(t)) * self._env(len(t), a, r)
        return w * np.exp(-decay * t) if decay else w

    def mix(self, *parts):
        """parts: (mảng, thời điểm bắt đầu giây, độ lớn)"""
        end = max(int(off * self.rate) + len(a) for a, off, _ in parts)
        out = np.zeros(end)
        for a, off, g in parts:
            i = int(off * self.rate)
            out[i:i + len(a)] += a * g
        return out

    def _snd(self, arr, peak=0.85):
        m = float(np.max(np.abs(arr))) or 1.0
        a = np.clip(arr / m * peak, -1, 1)
        a = (a * 32767).astype(np.int16)
        if self.ch == 2:
            a = np.column_stack([a, a])
        return pygame.sndarray.make_sound(np.ascontiguousarray(a))

    def _build(self):
        T, S, N, M = self.tone, self.sweep, self.noise, self.mix
        C5, E5, G5, C6 = 523.25, 659.25, 783.99, 1046.5
        s = self.sounds
        s["click"] = self._snd(T(880, 0.07, "sine", r=0.05, decay=18))
        s["tick"] = self._snd(T(660, 0.08, "sine", r=0.06, decay=14))
        s["wrong"] = self._snd(S(240, 110, 0.28, "square", r=0.1))
        s["cast"] = self._snd(M((S(260, 980, 0.38, "tri", a=0.02, r=0.12), 0, 0.8),
                                (T(1320, 0.3, "sine", decay=7), 0.12, 0.3),
                                (T(1760, 0.25, "sine", decay=9), 0.2, 0.2)))
        s["hit"] = self._snd(M((N(0.05, r=0.04, decay=40), 0, 0.6), (T(320, 0.05, "tri", decay=30), 0, 0.5)))
        s["kill"] = self._snd(S(520, 150, 0.13, "tri", r=0.06))
        s["orb"] = self._snd(M((T(1400, 0.06, "sine", decay=25), 0, 0.6), (T(1900, 0.07, "sine", decay=25), 0.03, 0.5)))
        s["levelup"] = self._snd(M(*[(T(f, 0.28, "tri", a=0.01, r=0.15, decay=3), i * 0.11, 0.7)
                                      for i, f in enumerate((C5, E5, G5, C6))]))
        s["heal"] = self._snd(M((T(660, 0.12, "sine", decay=8), 0, 0.6), (T(880, 0.14, "sine", decay=8), 0.07, 0.6), (T(1175, 0.2, "sine", decay=6), 0.14, 0.6)))
        s["slash"] = self._snd(M((N(0.14, a=0.004, r=0.09, decay=12), 0, 0.55), (S(1100, 320, 0.14, "saw", r=0.08), 0, 0.3)))
        s["dash"] = self._snd(M((N(0.2, a=0.01, r=0.12, decay=7), 0, 0.5), (S(280, 900, 0.18, "tri", r=0.1), 0, 0.4)))
        s["shock"] = self._snd(M((N(0.35, decay=7), 0, 0.6), (S(220, 55, 0.4, "sine", r=0.2), 0, 1.0), (S(500, 1300, 0.3, "tri", r=0.2), 0, 0.3)))
        s["shield"] = self._snd(M((T(520, 0.5, "sine", a=0.05, r=0.3), 0, 0.5), (T(780, 0.5, "sine", a=0.08, r=0.3), 0.08, 0.5), (T(1040, 0.5, "sine", a=0.1, r=0.3), 0.16, 0.4)))
        s["frenzy"] = self._snd(M((S(110, 320, 0.7, "saw", a=0.1, r=0.3), 0, 0.6), (T(660, 0.5, "square", decay=4), 0.1, 0.25), (T(990, 0.4, "square", decay=5), 0.25, 0.2)))
        s["block"] = self._snd(M((T(1500, 0.1, "square", decay=35), 0, 0.5), (N(0.06, decay=30), 0, 0.5)))
        s["doom"] = self._snd(M((S(80, 28, 1.3, "sine", a=0.01, r=0.7), 0, 1.0), (N(0.9, decay=3.5), 0, 0.7),
                                (S(200, 1500, 0.9, "tri", a=0.1, r=0.4), 0.05, 0.35), (T(110, 1.2, "saw", a=0.02, r=0.6, decay=2), 0, 0.3)))
        s["pick"] = self._snd(M((T(880, 0.18, "sine", decay=9), 0, 0.6), (T(1320, 0.25, "sine", decay=7), 0.07, 0.6), (T(1760, 0.3, "sine", decay=6), 0.14, 0.4)))
        s["bolt"] = self._snd(M((S(1700, 600, 0.07, "sine", r=0.05), 0, 0.6), (N(0.03, decay=40), 0, 0.2)))
        s["hurt"] = self._snd(M((S(190, 60, 0.24, "saw", r=0.1), 0, 0.7), (N(0.12, decay=18), 0, 0.5)))
        s["slam"] = self._snd(M((N(0.3, decay=10), 0, 0.7), (S(130, 38, 0.3, "sine", r=0.15), 0, 1.0)))
        s["boss"] = self._snd(M((S(95, 48, 1.1, "saw", a=0.08, r=0.45), 0, 0.7),
                                (S(150, 72, 1.1, "square", a=0.08, r=0.45), 0, 0.25)))
        s["arise"] = self._snd(M(*[(T(f, 2.2, "sine", a=0.5, r=0.9), 0, 0.5) for f in (110, 164.8, 220, 329.6)],
                                  (S(200, 900, 1.8, "tri", a=0.7, r=0.7), 0, 0.35)))
        s["gameover"] = self._snd(M((S(440, 110, 1.0, "tri", a=0.02, r=0.4), 0, 0.8),
                                    (S(330, 82, 1.0, "square", a=0.02, r=0.4), 0.1, 0.25)))
        s["victory"] = self._snd(M(*[(T(f, 0.5, "tri", a=0.01, r=0.2, decay=1.5), i * 0.16, 0.7)
                                      for i, f in enumerate((C5, E5, G5, C6, G5, C6))],
                                    *[(T(f, 1.6, "sine", a=0.1, r=0.8), 0.95, 0.4) for f in (261.6, 329.6, 392.0, 523.3)]))
        self.music = self._snd(self._music(), peak=0.7)

    def _music(self):
        """Vòng nhạc 4 hợp âm (Am - F - C - G), pad + arpeggio + bass, dài ~12,8 giây."""
        beat = 0.8
        chords = [
            ((220.0, 261.63, 329.63), 110.0),
            ((174.61, 220.0, 261.63), 87.31),
            ((261.63, 329.63, 392.0), 130.81),
            ((196.0, 246.94, 293.66), 98.0),
        ]
        bar = 4 * beat
        parts = []
        for i, (notes, bass) in enumerate(chords):
            t0 = i * bar
            for f in notes:
                parts.append((self.tone(f, bar, "sine", a=0.5, r=0.5), t0, 0.22))
            parts.append((self.tone(bass, bar, "tri", a=0.05, r=0.3), t0, 0.35))
            order = (0, 1, 2, 1, 0, 1, 2, 1)
            for k, idx in enumerate(order):
                f = notes[idx] * 2
                parts.append((self.tone(f, beat / 2, "tri", a=0.005, r=0.2, decay=6), t0 + k * beat / 2, 0.25))
        return self.mix(*parts)