"""
story.py - Cốt truyện của Shadow Summoner: kịch bản các chương + bộ phát (chữ chạy dần trên nền tranh).

Cốt truyện là sáng tác riêng, lấy cảm hứng từ mô-típ "thợ săn yếu nhất thức tỉnh sức mạnh triệu hồi bóng tối".

Mỗi chương mở khóa sau khi hạ boss của một màn:
    prologue  luôn mở (xem trước Màn 1)          ch1  sau Màn 1 (Goblin Chúa)    ch2  sau Màn 2 (Nhện Mặt Nạ)
    ch3  sau Màn 3 (Hiệp Sĩ Băng)               ch4  sau Màn 4 (Vua Hư Không) - chương kết

Muốn sửa lời: chỉnh trực tiếp CHAPTERS bên dưới. Mỗi trang là danh sách dòng:
    ("n", "lời dẫn")          ("d", "Tên người nói", "lời thoại")
Mỗi trang có thể đổi nền bằng bg=  ("menu" hoặc số 0-3 là tranh phong cảnh của màn tương ứng).
"""
import math

import pygame

SPEAKER_COLOR = {
    "Kael": (150, 205, 255),
    "Tiếng Vọng": (205, 150, 255),
    "Thầy Orren": (255, 212, 150),
    "Grakh": (140, 215, 125),
    "Vesperra": (240, 150, 205),
    "Valdric": (175, 228, 255),
    "Morvane": (215, 125, 255),
}
NARRATION = (226, 221, 240)

CHAPTERS = [
    dict(id="prologue", num=0, title="Chương mở đầu", sub="Kẻ yếu nhất", after_stage=None, bg="menu", pages=[
        dict(bg="menu", lines=[
            ("n", "Mười năm trước, bầu trời trên các thành phố bị xé toạc."),
            ("n", "Những Cánh Cổng đen mở ra khắp nơi. Từ bên trong, bóng tối tràn ra, và ai bước vào đều không trở về."),
        ]),
        dict(bg="menu", lines=[
            ("n", "Loài người đáp trả bằng các Thợ Săn: những người mang trong mình sức mạnh để đóng các Cổng lại."),
            ("n", "Kẻ có kiếm sắc, kẻ điều khiển lửa, kẻ chữa lành vết thương. Và rồi có Kael."),
        ]),
        dict(bg=0, lines=[
            ("n", "Kael là Thợ Săn xếp hạng thấp nhất, chỉ được thuê để vác hành lý và đánh dấu đường cho các đội mạnh hơn."),
            ("d", "Thầy Orren", "Giữ mình sống sót, cậu bé. Kẻ yếu không có nghĩa vụ phải làm anh hùng."),
            ("n", "Ông là người duy nhất từng đối xử tử tế với cậu."),
        ]),
        dict(bg=0, lines=[
            ("n", "Hôm nay, đội săn của thầy Orren tiến vào Cổng Bỏ Hoang, nơi đã nuốt cả ngôi làng của Kael năm xưa."),
            ("n", "Họ đã tính toán mọi thứ, trừ một điều: Cánh Cổng này đang chờ họ."),
        ]),
        dict(bg=0, lines=[
            ("n", "Tiếng gầm vang lên. Đội hình tan vỡ chỉ trong chớp mắt."),
            ("d", "Thầy Orren", "Chạy đi, Kael! Đừng quay đầu lại!"),
            ("n", "Kael ngã giữa đống đổ nát, nhìn bóng những người cuối cùng bị bóng tối nuốt chửng."),
        ]),
        dict(bg=0, lines=[
            ("n", "Trong bóng tối tuyệt đối, một âm thanh vang lên. Không phải từ bên ngoài, mà từ chính những cái bóng dưới chân cậu."),
            ("d", "Tiếng Vọng", "Ngươi còn nghe thấy chúng chứ? Những kẻ đã ngã xuống vẫn chưa thôi gọi tên ngươi."),
            ("d", "Kael", "Ai... đang nói vậy?"),
        ]),
        dict(bg=0, lines=[
            ("d", "Tiếng Vọng", "Một Tiếng Vọng. Ta là phần còn lại sau cái chết. Ngươi muốn sống chứ?"),
            ("d", "Tiếng Vọng", "Hãy kết ấn bằng đôi tay của ngươi. Mỗi ấn là một lời gọi, mỗi lời gọi sẽ có một linh hồn đáp lại."),
            ("n", "Kael nhìn xuống đôi bàn tay mình. Lần đầu tiên, chúng không còn run."),
        ]),
        dict(bg=0, lines=[
            ("d", "Kael", "Nếu đó là cách duy nhất để cứu thầy... tôi sẽ gọi."),
            ("n", "Bóng tối cuộn lên quanh cậu. Cậu chưa biết rằng cái giá của sức mạnh này mới chỉ bắt đầu."),
        ]),
    ]),

    dict(id="ch1", num=1, title="Chương 1", sub="Linh hồn đầu tiên", after_stage=0, bg=0, pages=[
        dict(lines=[
            ("n", "Goblin Chúa Grakh đổ gục, tiếng gầm cuối cùng tắt lịm trong hang động."),
            ("n", "Kael đứng giữa đống đổ nát, thở dốc, không tin nổi vào những gì vừa xảy ra."),
        ]),
        dict(lines=[
            ("d", "Tiếng Vọng", "Đừng quay đi. Giờ là lúc ngươi thu phục nó."),
            ("d", "Kael", "Thu phục... một con quái vật?"),
            ("d", "Tiếng Vọng", "Không phải quái vật. Nó từng là một Thợ Săn như ngươi, trước khi Cánh Cổng bóp méo nó. Hãy lắng nghe."),
        ]),
        dict(lines=[
            ("n", "Giữa đống tro tàn, cái bóng của Grakh thì thầm thứ ngôn ngữ mà Kael bỗng nhiên hiểu được."),
            ("d", "Grakh", "Tên... ta từng có một cái tên. Đừng để chúng nuốt ta thêm lần nữa."),
            ("n", "Kael đưa tay ra. Hai tiếng vang lên trong đầu cậu như một mệnh lệnh cổ xưa: ARISE."),
        ]),
        dict(lines=[
            ("n", "Bóng của Grakh đứng dậy, không còn là kẻ thù mà là chiến binh đầu tiên của cậu."),
            ("d", "Tiếng Vọng", "Mỗi linh hồn là một Tiếng Vọng. Ngươi thu phục càng nhiều, đội quân bóng càng lớn. Nhưng hãy nhớ: chúng sống bằng ý chí của ngươi."),
        ]),
        dict(lines=[
            ("n", "Trong tàn tích, Kael tìm thấy cuốn sổ cũ của thầy Orren. Trang cuối chỉ có một dòng viết vội:"),
            ("n", "\"Bốn Cánh Cổng. Bốn kẻ canh giữ. Và một chiếc ngai đang chờ chủ nhân.\""),
            ("d", "Kael", "Thầy vẫn còn ở đâu đó. Em sẽ tìm thấy thầy."),
        ]),
    ]),

    dict(id="ch2", num=2, title="Chương 2", sub="Khu rừng không nói thật", after_stage=1, bg=1, pages=[
        dict(lines=[
            ("n", "Sương mù trong khu rừng dày đến nỗi tiếng bước chân cũng bị nuốt mất."),
            ("n", "Dẫn đường cho Kael là những bóng sói, những linh hồn đầu tiên đã chọn đi theo cậu."),
        ]),
        dict(lines=[
            ("n", "Ở trung tâm khu rừng, thứ chờ cậu là một con nhện khổng lồ đeo chiếc mặt nạ trắng."),
            ("n", "Mỗi khi nó cất tiếng, giọng nói lại giống hệt một người cậu từng quen."),
        ]),
        dict(lines=[
            ("d", "Vesperra", "Kael... là em sao? Sao em lại ở đây một mình?"),
            ("n", "Đó là giọng của thầy Orren. Kael sững lại, bàn tay đang giơ lên bỗng run rẩy."),
        ]),
        dict(lines=[
            ("d", "Tiếng Vọng", "Đừng tin. Cánh Cổng nuôi mình bằng nỗi sợ. Nó mượn giọng người ngươi thương để khiến ngươi buông tay."),
            ("d", "Kael", "Nhưng nếu... nếu thầy thật sự ở trong đó thì sao?"),
        ]),
        dict(lines=[
            ("n", "Kael nhắm mắt, kết ấn. Một đàn bóng lao ra từ màn sương."),
            ("n", "Khi chiếc mặt nạ nứt vỡ, bên dưới không phải gương mặt của thầy, mà là một Thợ Săn xa lạ đã mất tích từ nhiều năm trước."),
        ]),
        dict(lines=[
            ("d", "Vesperra", "Cảm ơn... vì đã không để ta quên tên mình. Vesperra. Ta là Vesperra."),
            ("n", "Linh hồn cô tan vào bóng tối, thanh thản. Trước khi biến mất, cô để lại một lời cảnh báo."),
        ]),
        dict(lines=[
            ("d", "Vesperra", "Ở phía bắc, có kẻ đã mở tất cả các Cánh Cổng. Hắn thu thập Tiếng Vọng của người chết như thu thập quân cờ."),
            ("d", "Vesperra", "Đừng để hắn gọi tên ngươi."),
        ]),
    ]),

    dict(id="ch3", num=3, title="Chương 3", sub="Lời thề đóng băng", after_stage=2, bg=2, pages=[
        dict(lines=[
            ("n", "Ở phương bắc, mọi thứ đều đóng băng. Cả một vương quốc cổ nằm im dưới lớp băng dày, không một tiếng gió."),
            ("n", "Giữa đại sảnh pha lê, một hiệp sĩ khổng lồ đứng canh, thanh kiếm cắm sâu xuống nền băng."),
        ]),
        dict(lines=[
            ("d", "Valdric", "Dừng lại, kẻ mang bóng tối. Ngươi mang mùi của hắn. Mùi của Vua Hư Không."),
            ("d", "Kael", "Tôi không phải người của hắn. Tôi đến để đóng các Cánh Cổng lại."),
        ]),
        dict(lines=[
            ("n", "Valdric không tin. Lưỡi kiếm hắn giáng xuống, lạnh buốt như chính cái chết."),
            ("n", "Trận chiến kéo dài đến khi Kael gần kiệt sức, còn đàn bóng của cậu che chắn cho cậu như những bức tường."),
        ]),
        dict(lines=[
            ("n", "Khi Valdric gục xuống, lớp băng quanh thân hắn bắt đầu tan."),
            ("d", "Valdric", "Ta thấy rồi... Họ không bị ngươi ép buộc. Họ tự nguyện đi theo ngươi."),
        ]),
        dict(lines=[
            ("d", "Valdric", "Hàng thế kỷ trước, vương quốc này đã phong ấn Vua Hư Không, Morvane, một Triệu Hồi Sư từng yếu ớt như ngươi."),
            ("d", "Valdric", "Mười năm trước ấn phong vỡ. Đó là lúc các Cánh Cổng mở ra."),
        ]),
        dict(lines=[
            ("d", "Valdric", "Hãy mang lấy lời thề của ta, và đừng trở thành hắn."),
            ("n", "Thanh kiếm băng tan thành ánh sáng, hòa vào cái bóng dưới chân Kael."),
            ("d", "Kael", "Tôi sẽ không trở thành hắn."),
        ]),
    ]),

    dict(id="ch4", num=4, title="Chương kết", sub="Quân chủ bóng tối", after_stage=3, bg=3, pages=[
        dict(lines=[
            ("n", "Ngai Hư Không là một đại sảnh vô tận, nơi mọi cái bóng đều mang hình dạng của một linh hồn."),
            ("n", "Trên ngai là Morvane, Vua Hư Không, đôi mắt tím phát sáng trong hốc mắt trống rỗng."),
        ]),
        dict(lines=[
            ("d", "Morvane", "Ta đã thấy ngươi bước qua bốn Cánh Cổng. Ngươi gọi họ là bạn. Ta cũng từng gọi họ như vậy."),
            ("d", "Morvane", "Ta từng là kẻ yếu nhất. Ta cũng chỉ muốn cứu những người mình thương."),
        ]),
        dict(lines=[
            ("d", "Kael", "Vậy tại sao ngươi mở các Cánh Cổng?"),
            ("d", "Morvane", "Khi ngươi nắm trong tay cả một đội quân người chết, ngươi sẽ nhận ra mình sợ buông tay hơn là sợ mất mát."),
        ]),
        dict(lines=[
            ("n", "Cuộc chiến cuối cùng bùng nổ. Hàng trăm bóng của Morvane lao vào đội quân của Kael, nhưng đội quân nhỏ bé của cậu không lùi một bước."),
            ("n", "Từng linh hồn từng được cậu giải thoát đáp lời: Grakh, Vesperra, Valdric, và vô số cái tên chưa từng được gọi."),
        ]),
        dict(lines=[
            ("n", "Morvane gục xuống, chiếc vương miện rơi khỏi đầu hắn, nứt làm đôi."),
            ("d", "Morvane", "Ngai sẽ chọn người kế vị. Hãy ngồi lên đi... và đừng bao giờ đứng dậy nữa."),
        ]),
        dict(lines=[
            ("n", "Kael nhìn chiếc ngai. Cậu có thể làm bất cứ điều gì với sức mạnh này."),
            ("d", "Tiếng Vọng", "Ngươi sẽ làm gì, Quân Chủ?"),
            ("d", "Kael", "Tôi sẽ không ngồi lên đó. Tôi sẽ giải thoát tất cả."),
        ]),
        dict(lines=[
            ("n", "Chiếc ngai vỡ vụn trong ánh sáng tím. Những linh hồn bị giam cầm bay lên, từng chút một, như tro tàn trong gió."),
            ("n", "Một vài bóng ở lại, tự nguyện. Họ đã chọn đi cùng Kael."),
        ]),
        dict(lines=[
            ("n", "Trời sáng. Ở phía xa, những Cánh Cổng cuối cùng đóng lại."),
            ("d", "Tiếng Vọng", "Chưa hết đâu. Mỗi Cánh Cổng đóng lại, một Cánh Cổng khác sẽ mở ra ở một nơi nào đó."),
            ("n", "Nơi chân trời, một vết nứt đen mới xuất hiện. Kael mỉm cười, và kết ấn."),
        ]),
        dict(lines=[
            ("n", "Đấu Trường Vô Tận đã mở. Bao nhiêu đợt bóng tối nữa, Quân Chủ có thể đứng vững?"),
        ]),
    ]),
]

BY_ID = {c["id"]: c for c in CHAPTERS}


def chapter_unlocked(cid, cleared):
    """Chương mở khóa khi đã hạ boss của màn tương ứng (cleared = danh sách chỉ số màn đã hoàn thành)."""
    after = BY_ID[cid]["after_stage"]
    return after is None or after in cleared


def after_stage_chapter(stage_idx):
    for c in CHAPTERS:
        if c["after_stage"] == stage_idx:
            return c["id"]
    return None


# ======================================================================
def _wrap(font, s, width):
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


class StoryPlayer:
    """Phát một chương: mỗi trang hiện chữ chạy dần trên nền tranh chuyển động chậm."""
    SPEED = 46.0                 # ký tự mỗi giây

    def __init__(self, fonts, bg_bank):
        self.f = fonts
        self.bg = bg_bank
        self.ch = None
        self.done = True
        self.t = 0.0
        self.events = []

    # ------------------------------------------------------------------
    def start(self, cid):
        self.ch = BY_ID[cid]
        self.pages = self.ch["pages"]
        self.i = 0
        self.done = False
        self.t_total = 0.0
        self.prev_bg = None
        self.title_t = 0.0
        self._begin_page(first=True)

    def _page_bg(self, page):
        return page.get("bg", self.ch["bg"])

    def _begin_page(self, first=False):
        page = self.pages[self.i]
        bg = self._page_bg(page)
        self.fade = 1.0 if (first or bg != getattr(self, "cur_bg", None)) else 0.0
        self.cur_bg = bg
        self.t = 0.0
        self.revealed = 0
        self.acc = 0.0
        self.pause = 0.55 if first or self.fade > 0 else 0.15
        self._layout(page)

    def _layout(self, page):
        font = self.f["m"]
        width = 800
        self.rows = []           # mỗi dòng đã ngắt: (chuỗi, số ký tự đầu thuộc tên người nói, màu tên, thụt lề)
        self.total = 0
        for ln in page["lines"]:
            if ln[0] == "d":
                who, txt = ln[1], ln[2]
                full = f"{who}: {txt}"
                plen = len(who) + 1
                col = SPEAKER_COLOR.get(who, (255, 255, 255))
                text_col = (255, 255, 255)
            else:
                full, plen, col, text_col = ln[1], 0, NARRATION, NARRATION
            pos = 0
            sub = _wrap(font, full, width)
            for k, s in enumerate(sub):
                self.rows.append(dict(s=s, start=pos, plen=plen, col=col, tcol=text_col, offset=self.total + pos,
                                      indent=(0 if k == 0 or ln[0] != "d" else 26)))
                pos += len(s) + 1
            self.total += len(full) + 1
            self.rows.append(dict(gap=True, offset=self.total))
        # tổng ký tự thực sự cần chạy = tổng dài các dòng (không tính dòng gap)
        self.total = max(1, self.total)

    # ------------------------------------------------------------------
    @property
    def typing(self):
        return self.revealed < self.total

    def update(self, dt):
        if self.done:
            return
        self.t += dt
        self.t_total += dt
        self.title_t += dt
        self.fade = max(0.0, self.fade - dt * 2.0)
        if self.pause > 0:
            self.pause -= dt
            return
        if not self.typing:
            return
        self.acc += dt * self.SPEED
        # lấy ký tự hiện tại để dừng nhẹ ở dấu câu
        text = self._flat()
        while self.acc >= 1 and self.revealed < self.total:
            self.acc -= 1
            ch = text[self.revealed] if self.revealed < len(text) else " "
            self.revealed += 1
            if ch in ".!?…":
                self.pause, self.acc = 0.26, 0.0
                break
            if ch in ",;:":
                self.pause, self.acc = 0.09, 0.0
                break

    def _flat(self):
        if getattr(self, "_flat_cache_i", None) != (self.ch["id"], self.i):
            parts = []
            for ln in self.pages[self.i]["lines"]:
                parts.append(f"{ln[1]}: {ln[2]}" if ln[0] == "d" else ln[1])
            self._flat_cache = " ".join(parts) + " "
            self._flat_cache_i = (self.ch["id"], self.i)
        return self._flat_cache

    def advance(self):
        """Bấm tiếp: đang chạy chữ thì hiện hết trang; hết chữ thì sang trang sau."""
        if self.done:
            return
        if self.pause > 0 and self.revealed == 0:
            self.pause = 0
            return
        if self.typing:
            self.revealed = self.total
            return
        if self.i + 1 < len(self.pages):
            self.i += 1
            self._begin_page()
        else:
            self.done = True

    def skip(self):
        self.done = True

    # ------------------------------------------------------------------
    def _bg_surface(self):
        bg = self.cur_bg
        if bg == "menu":
            return self.bg.menu
        return self.bg.vista.get(bg) if isinstance(bg, int) else None

    def draw(self, screen, W=960, H=540):
        f = self.f
        surf = self._bg_surface()
        if surf is not None:
            # chuyển động chậm: ảnh được phóng nhẹ rồi trượt qua lại
            k = 1.0 + 0.10
            big = self._big(surf, k, W, H)
            ox = int((big.get_width() - W) * (0.5 + 0.5 * math.sin(self.t_total * 0.12 + self.i)))
            oy = int((big.get_height() - H) * (0.5 + 0.5 * math.cos(self.t_total * 0.09 + self.i * 2)))
            screen.blit(big, (-ox, -oy))
        else:
            screen.fill((10, 8, 20))
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((6, 4, 14, 105))
        screen.blit(shade, (0, 0))
        # dải đen phía trên + lớp mờ dần phía dưới cho dễ đọc chữ
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, W, 58))
        screen.blit(self._panel(W, 250), (0, H - 250))
        # tiêu đề chương
        a = min(1.0, self.title_t / 1.2)
        self._text(screen, f["s"], self.ch["title"].upper(), tuple(int(c * a) for c in (170, 140, 230)), (W // 2, 20), "center")
        self._text(screen, f["m"], self.ch["sub"], tuple(int(c * a) for c in (240, 232, 255)), (W // 2, 42), "center")
        self._text(screen, f["s"], "Esc: bỏ qua", (130, 120, 165), (W - 16, 20), "midright", shadow=False)
        # chữ chạy dần
        x0, y = (W - 800) // 2, H - 176
        rev = self.revealed
        for row in self.rows:
            if row.get("gap"):
                y += 9
                continue
            n = max(0, min(len(row["s"]), rev - row["offset"]))
            if n > 0:
                self._draw_row(screen, f["m"], row, n, x0 + row["indent"], y)
            y += 29
        # dấu hiệu bấm tiếp tục + chấm trang
        if not self.typing and self.pause <= 0:
            if int(self.t_total * 2.2) % 2 == 0:
                last = self.i + 1 >= len(self.pages)
                self._text(screen, f["s"], "Enter / giữ bàn tay mở   " + ("> Kết thúc" if last else "> Tiếp"),
                           (255, 230, 150), (W - 24, H - 22), "midright")
        n = len(self.pages)
        for j in range(n):
            col = (255, 235, 160) if j == self.i else ((120, 108, 160) if j < self.i else (60, 52, 90))
            pygame.draw.circle(screen, col, (W // 2 - (n - 1) * 8 + j * 16, H - 16), 3)
        if self.fade > 0:
            fd = pygame.Surface((W, H), pygame.SRCALPHA)
            fd.fill((0, 0, 0, int(255 * self.fade)))
            screen.blit(fd, (0, 0))

    # ------------------------------------------------------------------
    def _panel(self, W, h):
        if getattr(self, "_panel_img", None) is None:
            img = pygame.Surface((W, h), pygame.SRCALPHA)
            for y in range(h):
                t = min(1.0, y / 90.0)
                pygame.draw.line(img, (3, 2, 10, int(232 * t * t * (3 - 2 * t))), (0, y), (W, y))
            self._panel_img = img
        return self._panel_img

    def _big(self, surf, k, W, H):
        key = (id(surf), k)
        if getattr(self, "_big_key", None) != key:
            self._big_key = key
            self._big_img = pygame.transform.smoothscale(surf, (int(W * k), int(H * k)))
        return self._big_img

    @staticmethod
    def _text(screen, font, s, col, pos, anchor="topleft", shadow=True):
        img = font.render(s, True, col)
        rect = img.get_rect(**{anchor: pos})
        if shadow:
            screen.blit(font.render(s, True, (0, 0, 0)), rect.move(2, 2))
        screen.blit(img, rect)

    def _draw_row(self, screen, font, row, n, x, y):
        s = row["s"][:n]
        plen_here = max(0, min(n, row["plen"] - row["start"]))      # phần tên người nói còn nằm trong dòng này
        if plen_here > 0 and row["start"] < row["plen"]:
            head, tail = s[:plen_here], s[plen_here:]
            self._text(screen, font, head, row["col"], (x, y))
            self._text(screen, font, tail, row["tcol"], (x + font.size(head)[0], y))
        else:
            self._text(screen, font, s, row["tcol"] if row["plen"] else row["col"], (x, y))
