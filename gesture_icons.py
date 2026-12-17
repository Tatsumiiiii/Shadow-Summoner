"""gesture_icons.py - Vẽ bàn tay minh hoạ cho các cử chỉ G1..G6 (dùng chung cho HUD và màn kiểm tra)."""
import pygame

# ngón trỏ, giữa, áp út, út: 1 = duỗi, 0 = gập
PATTERNS = {
    "G1": (0, 0, 0, 0), "G2": (1, 1, 1, 1), "G3": (1, 0, 0, 0),
    "G4": (1, 1, 0, 0), "G5": (1, 1, 1, 0), "G6": (1, 0, 0, 1),
}


def draw_gesture(surf, g, cx, cy, sc=1.0, color=(235, 215, 255)):
    """Vẽ bàn tay đơn giản minh hoạ cử chỉ (ngón duỗi / gập)."""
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
            pygame.draw.rect(surf, tuple(int(c * 0.8) for c in color), (x, palm.top - h + int(5 * sc), fw, h),
                             border_radius=fw // 2)
    pygame.draw.rect(surf, color, palm, border_radius=int(8 * sc))
    pygame.draw.ellipse(surf, color, (palm.left - int(10 * sc), palm.top + int(7 * sc), int(15 * sc), int(9 * sc)))
