"""
hand_input.py - Đọc webcam, nhận dạng hai bàn tay bằng MediaPipe (Tasks API).

  * Tay TRÁI  -> hai kiểu điều khiển chạy (chọn trong Cài đặt):
                 - JOYSTICK (mặc định): vị trí lòng bàn tay so với một TÂM trong khung camera.
                   Tay lệch hướng nào thì chạy hướng đó, lệch càng xa chạy càng nhanh.
                 - CHỈ NGÓN TRỎ: ngón trỏ chỉ hướng nào chạy hướng đó (8 hướng).
                 Ngoài ra tay trái làm cử chỉ (V, 3 ngón, bàn tay mở, trỏ + út) để dùng chiêu đặc biệt.
  * Tay PHẢI  -> cử chỉ tĩnh G1..G5 (luật theo số ngón)  -> kết ấn triệu hồi
                 và VUNG CHÉO nhanh (như chém kiếm) -> chém quái

Đây là bản DEMO: cử chỉ được phân loại bằng LUẬT (đếm ngón duỗi) để chạy ngay,
không cần huấn luyện. Khi có mô hình học máy (MLP/SVM) thì chỉ cần thay hàm
classify_gesture() là xong, phần còn lại của game không đổi.
"""
import math
import os
import threading
import time
from collections import Counter, deque, namedtuple

try:
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
    IMPORT_ERROR = None
except Exception as exc:  # thiếu thư viện -> game vẫn chạy bằng bàn phím
    cv2 = mp = mp_python = vision = None
    IMPORT_ERROR = exc

PREVIEW_W, PREVIEW_H = 240, 180

CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
]

# (trỏ, giữa, nhẫn, út) có duỗi hay không -> mã cử chỉ. Ngón cái bỏ qua.
PATTERNS = {
    (False, False, False, False): "G1",  # nắm tay
    (True, True, True, True): "G2",      # bàn tay mở
    (True, False, False, False): "G3",   # 1 ngón (trỏ)
    (True, True, False, False): "G4",    # chữ V
    (True, True, True, False): "G5",     # 3 ngón
}
FINGER_JOINTS = ((8, 6), (12, 10), (16, 14), (20, 18))  # (đầu ngón, khớp PIP)
EXTEND_RATIO = 1.2

# cử chỉ chỉ dùng cho TAY TRÁI (chiêu đặc biệt): ngón trỏ + ngón út duỗi ("rock")
EXTRA_PATTERNS = {(True, False, False, True): "G6"}

# --- nhận dạng vung tay chéo (tay phải) ---
SWING_WINDOW = 0.30          # xét chuyển động của tay trong khoảng thời gian này (giây)
SWING_MIN_DIST = 0.20        # tay phải dịch ít nhất bằng chừng này bề rộng ảnh
SWING_MIN_SPEED = 0.75       # và nhanh ít nhất chừng này bề rộng ảnh mỗi giây
SWING_RATIO = (0.45, 2.2)    # |dy|/|dx| nằm trong khoảng này mới là CHÉO (không tính vung ngang/dọc)
SWING_COOLDOWN = 0.55        # sau mỗi lần chém, chờ chừng này giây

POINT_MIN_LEN = 0.45                 # ngón chỉ ngắn hơn mức này (so với bàn tay) = chỉ vào camera -> bỏ qua
SECTOR_KEEP = math.radians(27.5)    # giữ hướng cũ nếu góc mới lệch chưa quá ngưỡng (chống nhảy giữa 2 hướng)

# --- joystick bằng vị trí tay trái ---
JOY_HALF = (0.20, 0.22)        # tay lệch bao xa khỏi tâm (theo bề rộng/cao ảnh) thì chạy hết tốc độ
JOY_DEAD = 0.18                # vùng chết quanh tâm (tỉ lệ so với JOY_HALF) để tay run không làm trôi
DEFAULT_CENTER = (0.30, 0.55)  # tâm mặc định; nhấn F2 để đặt lại tại vị trí tay hiện tại

Snapshot = namedtuple("Snapshot", "left_dir left_pos gesture left_gesture swing frame num_hands")


def finger_pattern(lm, w=640, h=480):
    """(trỏ, giữa, nhẫn, út) duỗi hay không. Đầu ngón xa cổ tay hơn khớp PIP đáng kể thì là duỗi.
    Cách đo này không phụ thuộc hướng bàn tay."""
    def dist(a, b):
        return math.hypot((a.x - b.x) * w, (a.y - b.y) * h)

    wrist = lm[0]
    return tuple(dist(wrist, lm[tip]) > dist(wrist, lm[pip]) * EXTEND_RATIO
                 for tip, pip in FINGER_JOINTS)


def classify_gesture(lm, w=640, h=480, extra=False):
    """lm: danh sách 21 landmark (có .x, .y chuẩn hoá). Trả về 'G1'..'G5' hoặc None.
    extra=True (dùng cho tay trái) nhận thêm G6 = ngón trỏ + ngón út."""
    pat = finger_pattern(lm, w, h)
    if extra and pat in EXTRA_PATTERNS:
        return EXTRA_PATTERNS[pat]
    return PATTERNS.get(pat)


def detect_swing(hist, w, now):
    """hist: [(thời điểm, x_px, y_px)] của tâm bàn tay phải.
    Trả về vector đơn vị (ux, uy) nếu tay vừa VUNG CHÉO đủ nhanh và đủ xa, ngược lại None."""
    pts = [p for p in hist if now - p[0] <= SWING_WINDOW]
    if len(pts) < 3:
        return None
    t0, x0, y0 = pts[0]
    t1, x1, y1 = pts[-1]
    dx, dy, dt = x1 - x0, y1 - y0, t1 - t0
    dist = math.hypot(dx, dy)
    if dt < 0.06 or dist < SWING_MIN_DIST * w or dist / dt < SWING_MIN_SPEED * w:
        return None
    if abs(dx) < 1e-6 or abs(dy) < 1e-6:
        return None
    if not (SWING_RATIO[0] <= abs(dy) / abs(dx) <= SWING_RATIO[1]):
        return None
    return dx / dist, dy / dist


def point_sector(lm, w=640, h=480, last=None):
    """Tay đang CHỈ bằng ngón trỏ -> chỉ số hướng 0..7, ngược lại None.

    0 = phải, 1 = chéo xuống phải, 2 = xuống, 3 = chéo xuống trái, 4 = trái,
    5 = chéo lên trái, 6 = lên, 7 = chéo lên phải (ảnh đã lật gương nên 'phải'
    là bên phải của người chơi).
    """
    if finger_pattern(lm, w, h) != (True, False, False, False):
        return None
    dx = (lm[8].x - lm[5].x) * w          # từ gốc ngón trỏ tới đầu ngón trỏ
    dy = (lm[8].y - lm[5].y) * h
    size = math.hypot((lm[9].x - lm[0].x) * w, (lm[9].y - lm[0].y) * h) or 1.0
    if math.hypot(dx, dy) < POINT_MIN_LEN * size:
        return None
    ang = math.atan2(dy, dx)
    if last is not None:
        diff = (ang - last * math.pi / 4 + math.pi) % math.tau - math.pi
        if abs(diff) <= SECTOR_KEEP:
            return last
    return round(ang / (math.pi / 4)) % 8


def sector_vector(k):
    a = k * math.pi / 4
    return math.cos(a), math.sin(a)


def palm_center(lm):
    """Tâm lòng bàn tay (x, y) chuẩn hoá 0..1."""
    return (sum(lm[i].x for i in (0, 5, 9, 13, 17)) / 5.0,
            sum(lm[i].y for i in (0, 5, 9, 13, 17)) / 5.0)


def joystick_move(pos, center=DEFAULT_CENTER, half=JOY_HALF, dead=JOY_DEAD):
    """Vị trí tay -> vector chạy (mx, my), độ dài 0..1 (lệch càng xa càng nhanh). y hướng xuống."""
    jx = (pos[0] - center[0]) / half[0]
    jy = (pos[1] - center[1]) / half[1]
    mag = math.hypot(jx, jy)
    if mag < dead:
        return 0.0, 0.0
    scale = min(1.0, (mag - dead) / (1.0 - dead)) / mag
    return jx * scale, jy * scale


def assign_hands(hands):
    """hands: [(nhãn, landmarks)]. Trả về (tay_trái, tay_phải), mỗi cái có thể None.

    Khi thấy đủ hai tay thì KHÔNG tin nhãn của MediaPipe (hay bị ngược) mà phân theo vị trí:
    ảnh đã lật gương nên tay ở nửa trái màn hình là tay trái. Chỉ khi thấy đúng một tay
    mới dùng nhãn (đã được đảo nếu swap_hands=True).
    """
    if len(hands) >= 2:
        a, b = sorted(hands[:2], key=lambda h: h[1][0].x)
        return a[1], b[1]
    left = right = None
    for label, lms in hands:
        if label == "Left" and left is None:
            left = lms
        elif label == "Right" and right is None:
            right = lms
    return left, right


class HandInput:
    def __init__(self, model_path="hand_landmarker.task", camera_index=0,
                 swap_hands=True):
        self.model_path = model_path
        self.camera_index = camera_index
        self.swap_hands = swap_hands
        self.mode = "joystick"           # "joystick" | "point" (chỉ để vẽ gợi ý trên khung camera)
        self.joy_center = DEFAULT_CENTER
        self._last_left_pos = None
        self.available = False
        self.status = "Chưa khởi động camera"
        self._lock = threading.Lock()
        self._snap = Snapshot(None, None, None, None, (0, None), None, 0)
        self._stop = threading.Event()
        self._thread = None
        self._cap = None
        self._detector = None
        self._votes = deque(maxlen=5)
        self._dir_votes = deque(maxlen=5)
        self._lvotes = deque(maxlen=5)
        self._hist = deque(maxlen=16)
        self._swing_serial = 0
        self._swing_dir = None
        self._swing_ready = 0.0
        self._flash_until = 0.0
        self._last_sector = None

    # ------------------------------------------------------------------
    def start(self):
        if IMPORT_ERROR is not None:
            self.status = f"Thiếu thư viện ({IMPORT_ERROR}) - dùng bàn phím"
            return False
        if not os.path.exists(self.model_path):
            self.status = f"Không thấy {self.model_path} - dùng bàn phím"
            return False
        try:
            options = vision.HandLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=self.model_path),
                num_hands=2,
                running_mode=vision.RunningMode.VIDEO,
            )
            self._detector = vision.HandLandmarker.create_from_options(options)
        except Exception as exc:
            self.status = f"Lỗi tạo mô hình MediaPipe: {exc}"
            return False

        cap = cv2.VideoCapture(self.camera_index)
        if not cap.isOpened():
            self.status = f"Không mở được camera {self.camera_index} - dùng bàn phím"
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._cap = cap

        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self.available = True
        self.status = "Camera đang chạy"
        return True

    def calibrate(self):
        """Đặt tâm joystick tại vị trí tay trái hiện tại. Trả về False nếu không thấy tay trái."""
        pos = self._last_left_pos
        if pos is None:
            return False
        self.joy_center = (round(pos[0], 3), round(pos[1], 3))
        return True

    def get(self):
        with self._lock:
            return self._snap

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
        if self._cap is not None:
            self._cap.release()
        if self._detector is not None:
            try:
                self._detector.close()
            except Exception:
                pass

    # ------------------------------------------------------------------
    def _loop(self):
        last_ts = 0
        while not self._stop.is_set():
            ok, frame = self._cap.read()
            if not ok:
                time.sleep(0.01)
                continue

            frame = cv2.flip(frame, 1)                 # lật gương
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = rgb.shape[:2]

            ts = int(time.monotonic() * 1000)
            if ts <= last_ts:
                ts = last_ts + 1
            last_ts = ts
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            try:
                result = self._detector.detect_for_video(mp_image, ts)
            except Exception as exc:
                self.status = f"Lỗi nhận dạng: {exc}"
                time.sleep(0.05)
                continue

            hands = []
            for lms, handed in zip(result.hand_landmarks, result.handedness):
                label = handed[0].category_name
                if self.swap_hands:
                    label = "Left" if label == "Right" else "Right"
                hands.append((label, lms))

            left, right = assign_hands(hands)
            raw_sec = point_sector(left, w, h, self._last_sector) if left else None
            self._dir_votes.append(raw_sec)
            sec, n_sec = Counter(self._dir_votes).most_common(1)[0]
            if sec is None or n_sec < 3:
                sec = None
            self._last_sector = sec
            left_dir = sector_vector(sec) if sec is not None else None
            left_pos = palm_center(left) if left else None
            self._last_left_pos = left_pos
            raw = classify_gesture(right, w, h) if right else None
            self._votes.append(raw)
            gesture, count = Counter(self._votes).most_common(1)[0]
            if count < 3:
                gesture = None

            # chiêu tay trái: cử chỉ (đã lọc nhiễu bằng bỏ phiếu)
            self._lvotes.append(classify_gesture(left, w, h, extra=True) if left else None)
            lgest, lcount = Counter(self._lvotes).most_common(1)[0]
            if lcount < 3:
                lgest = None

            # chém: vung tay phải chéo nhanh
            now = time.monotonic()
            if right:
                cx = sum(right[i].x for i in (0, 5, 9, 13, 17)) / 5.0 * w
                cy = sum(right[i].y for i in (0, 5, 9, 13, 17)) / 5.0 * h
                self._hist.append((now, cx, cy))
            else:
                self._hist.clear()
            if now >= self._swing_ready:
                sw = detect_swing(list(self._hist), w, now)
                if sw is not None:
                    self._swing_serial += 1
                    self._swing_dir = sw
                    self._swing_ready = now + SWING_COOLDOWN
                    self._flash_until = now + 0.3
                    self._hist.clear()

            preview = rgb.copy()
            if self.mode == "joystick":
                self._draw_joystick(preview, left_pos, w, h)
            self._draw(preview, left, (80, 255, 120), "T", w, h, left_dir if self.mode == "point" else None)
            self._draw(preview, right, (255, 170, 60), gesture or "P", w, h)
            if now < self._flash_until:
                cv2.putText(preview, "CHEM!", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 2.4, (255, 255, 120), 6)
            if lgest not in (None, "G3"):
                cv2.putText(preview, lgest, (20, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (120, 255, 200), 4)
            preview = cv2.resize(preview, (PREVIEW_W, PREVIEW_H))

            with self._lock:
                self._snap = Snapshot(left_dir, left_pos, gesture, lgest, (self._swing_serial, self._swing_dir),
                                      preview, len(hands))

    def _draw_joystick(self, img, pos, w, h):
        """Vẽ tâm joystick (vòng ngoài = chạy hết tốc độ, vòng trong = vùng chết) và đường nối tới tay trái."""
        cx, cy = int(self.joy_center[0] * w), int(self.joy_center[1] * h)
        hx, hy = int(JOY_HALF[0] * w), int(JOY_HALF[1] * h)
        cv2.ellipse(img, (cx, cy), (hx, hy), 0, 0, 360, (255, 255, 255), 2)
        cv2.ellipse(img, (cx, cy), (max(3, int(hx * JOY_DEAD)), max(3, int(hy * JOY_DEAD))), 0, 0, 360, (170, 170, 170), 2)
        cv2.drawMarker(img, (cx, cy), (255, 255, 255), cv2.MARKER_CROSS, 18, 2)
        if pos is not None:
            px, py = int(pos[0] * w), int(pos[1] * h)
            active = joystick_move(pos, self.joy_center) != (0.0, 0.0)
            col = (60, 230, 255) if active else (150, 150, 150)
            cv2.line(img, (cx, cy), (px, py), col, 5)
            cv2.circle(img, (px, py), 11, col, -1)

    @staticmethod
    def _draw(img, lms, color, label, w, h, direction=None):
        if not lms:
            return
        pts = [(int(p.x * w), int(p.y * h)) for p in lms]
        if direction is not None:          # mũi tên hướng chạy
            ox, oy = (pts[0][0] + pts[9][0]) // 2, (pts[0][1] + pts[9][1]) // 2
            ex, ey = int(ox + direction[0] * 110), int(oy + direction[1] * 110)
            cv2.arrowedLine(img, (ox, oy), (ex, ey), (60, 230, 255), 8, tipLength=0.35)
        for a, b in CONNECTIONS:
            cv2.line(img, pts[a], pts[b], color, 3)
        for p in pts:
            cv2.circle(img, p, 5, (255, 60, 60), -1)
        cv2.putText(img, label, (pts[0][0] - 10, pts[0][1] + 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.4, color, 3)