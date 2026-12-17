# 🌑 Shadow Summoner: Arena of Echoes

> Game hành động góc nhìn từ trên xuống, **điều khiển hoàn toàn bằng cử chỉ bàn tay qua webcam**.
> Bạn vào vai **Kael**, Thợ Săn yếu nhất, dùng đôi tay **kết ấn** để triệu hồi những linh hồn bóng tối chiến đấu thay mình.

![Python](https://img.shields.io/badge/Python-3.9%E2%80%933.12-blue)
![pygame](https://img.shields.io/badge/pygame-2.x-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hand%20Landmarker-orange)
![OpenCV](https://img.shields.io/badge/OpenCV-webcam-red)

Đồ án môn **Thị giác máy tính** · chủ đề: *nhận dạng chuỗi cử chỉ tay theo thời gian thực (Sequential Gesture Recognition)*.

<p align="center">
  <img src="docs/menu.png" width="49%" alt="Menu chính">
  <img src="docs/gameplay.png" width="49%" alt="Đang chiến đấu">
</p>

---

## 📑 Mục lục

1. [Điểm nổi bật](#-điểm-nổi-bật)
2. [Yêu cầu hệ thống](#-yêu-cầu-hệ-thống)
3. [Cài đặt](#-cài-đặt)
4. [Chạy game](#-chạy-game)
5. [Cách chơi](#-cách-chơi)
6. [Các chế độ chơi](#-các-chế-độ-chơi)
7. [Cốt truyện](#-cốt-truyện)
8. [Kiểm tra độ chính xác cử chỉ](#-kiểm-tra-độ-chính-xác-cử-chỉ)
9. [Cách hoạt động](#-cách-hoạt-động)
10. [Cấu trúc thư mục](#-cấu-trúc-thư-mục)
11. [Tùy biến](#-tùy-biến)
12. [Xử lý sự cố](#-xử-lý-sự-cố)
13. [Hướng phát triển](#-hướng-phát-triển)
14. [Ghi công](#-ghi-công)

---

## ✨ Điểm nổi bật

- 🖐️ **Hai tay hai nhiệm vụ**: tay **trái** điều khiển nhân vật chạy (như joystick) và dùng chiêu đặc biệt, tay **phải** kết ấn triệu hồi và vung chém.
- 🔮 **Kết ấn theo chuỗi**: mỗi linh thú là một chuỗi 1–3 cử chỉ; làm sai hoặc chậm là bị ngắt chuỗi. Nhận dạng cử chỉ *theo thời gian* chứ không chỉ theo từng khung hình.
- 🐺 **4 loại linh thú** + một ấn đặc biệt **Thiên Phạt Hư Không** giáng sét toàn bản đồ.
- 🗺️ **Chiến dịch 4 màn** với 4 boss, mỗi màn một môi trường riêng; thêm chế độ **Vô tận** có tính điểm và bảng kỷ lục.
- 🃏 **27 thẻ nâng cấp** chia 6 bộ, mỗi lần lên cấp chọn 1 trong 3 thẻ ngẫu nhiên.
- 📖 **Cốt truyện** 5 chương chạy chữ dần trên nền tranh, mở khóa sau mỗi màn.
- 📊 **Chế độ Kiểm tra cử chỉ**: tự đo độ chính xác, độ trễ, ma trận nhầm lẫn và xuất báo cáo `.json/.csv/.png` cho đồ án.
- 🎨 Toàn bộ hình ảnh (nhân vật, quái, nền) và âm thanh **được tạo bằng code**, không cần tải thêm tài nguyên, và có thể thay bằng ảnh của bạn.
- ⌨️ Có **phím dự phòng** nên vẫn chơi được khi không có camera.

<p align="center">
  <img src="docs/boss.png" width="49%" alt="Đánh boss">
  <img src="docs/endless.png" width="49%" alt="Chế độ Vô tận">
</p>

---

## 💻 Yêu cầu hệ thống

| Thành phần | Yêu cầu |
|---|---|
| Hệ điều hành | Windows 10/11, macOS hoặc Linux |
| Python | **3.9 – 3.12** (khuyến nghị 3.10 hoặc 3.11) |
| Webcam | Bất kỳ webcam nào (khuyến nghị 720p, đủ sáng, nền không quá rối). *Không có camera vẫn chơi được bằng bàn phím* |
| Màn hình | Cửa sổ 960×540 (tự co giãn, có chế độ toàn màn hình) |

### Thư viện Python

| Thư viện | Dùng để |
|---|---|
| `pygame` | Vòng lặp game, đồ họa, âm thanh, giao diện |
| `mediapipe` | Phát hiện 21 điểm mốc trên bàn tay (Hand Landmarker, Tasks API) |
| `opencv-python` | Đọc webcam, vẽ khung hiển thị camera |
| `numpy` | Xử lý ảnh/mảng, tổng hợp âm thanh, tạo ảnh nền |

> Python 3.13 trở lên có thể chưa có bản `mediapipe` tương ứng. Nếu `pip install` báo lỗi, hãy dùng Python 3.10 – 3.12.

---

## 🔧 Cài đặt

### 1. Tải mã nguồn

```bash
git clone https://github.com/<tên-tài-khoản>/<tên-repo>.git
cd <tên-repo>
```

### 2. Tạo môi trường ảo (khuyến nghị)

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Cài thư viện

```bash
pip install -r requirements.txt
```

Hoặc cài thủ công:

```bash
pip install pygame mediapipe opencv-python numpy
```

### 4. Mô hình nhận dạng bàn tay

File **`hand_landmarker.task`** phải nằm cùng thư mục với `main.py` (đã có sẵn trong repo). Nếu bị thiếu, tải bản chính thức của Google MediaPipe:

```bash
# Linux / macOS
curl -L -o hand_landmarker.task https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
```

Trên Windows, mở đường link trên bằng trình duyệt, lưu file vào thư mục game. (Nếu đường link thay đổi, xem mục *Hand Landmarker* trong tài liệu MediaPipe.)

### 5. Tạo hình ảnh (chỉ cần chạy một lần)

Nếu thư mục `assets/` chưa có, tạo ảnh nhân vật và ảnh nền bằng hai lệnh:

```bash
python make_sprites.py        # nhân vật, quái, linh thú, boss  ->  assets/sprites/
python make_backgrounds.py    # nền, sàn, vật trang trí, tranh phong cảnh  ->  assets/backgrounds/
```

> Bỏ qua bước này game vẫn chạy được, nhưng sẽ dùng hình khối đơn giản thay cho ảnh.

---

## 🎬 Chạy game

```bash
python main.py
```

Tùy chọn dòng lệnh:

| Tùy chọn | Ý nghĩa |
|---|---|
| `--camera N` | Dùng camera số N (mặc định `0`). Thử `1`, `2` nếu có nhiều camera |
| `--no-camera` | Không dùng camera, chỉ chơi bằng bàn phím |
| `--no-swap-hands` | Tắt đảo nhãn trái/phải (xem [Xử lý sự cố](#-xử-lý-sự-cố)) |

Ví dụ: `python main.py --camera 1`

**Mẹo đặt camera:** ngồi cách camera khoảng 50–80 cm, để **cả hai bàn tay** nằm trong khung hình, đủ sáng và tránh ngược sáng. Nhấn **F1** để bật/tắt khung hiển thị camera (có vẽ khung xương bàn tay) giúp bạn căn tay.

---

## 🎮 Cách chơi

### Mục tiêu

Chạy quanh bản đồ, **triệu hồi linh thú** để diệt quái, nhặt **cục EXP tím** để lên cấp và chọn thẻ nâng cấp. Diệt đủ số quái của màn thì **boss** xuất hiện, hạ boss để **thu phục linh hồn** (ARISE) và sang màn kế tiếp.

### Tay trái: chạy và chiêu đặc biệt

- Đặt tay quanh **tâm** (dấu `+` trong khung camera). Đưa tay lệch hướng nào thì Kael chạy hướng đó, **lệch càng xa chạy càng nhanh**, về tâm là đứng yên.
- Nhấn **F2** để đặt tâm tại vị trí tay trái hiện tại. Trong **Cài đặt** có thể đổi sang kiểu **chỉ ngón trỏ** (8 hướng).
- Làm cử chỉ và **giữ ~0,45 giây** để dùng chiêu đặc biệt (chỉ tốn thời gian hồi, không tốn Mana):

| Chiêu | Cử chỉ tay trái | Phím dự phòng | Hồi chiêu | Mở khóa | Tác dụng |
|---|---|:-:|:-:|:-:|---|
| Lướt Bóng | ✌️ Chữ V | `Z` | 4s | Màn 1 | Lao nhanh theo hướng chạy, không bị thương lúc lướt |
| Sóng Chấn | 3 ngón | `X` | 9s | Màn 1 | Chấn động xung quanh: gây sát thương, đẩy lùi, làm choáng |
| Khiên Bóng | 🖐️ Bàn tay mở | `C` | 15s | Màn 2 | Khiên chặn tối đa 60 sát thương trong 6 giây |
| Cuồng Nộ | 🤟 Trỏ + út | `V` | 20s | Màn 3 | Linh thú đánh và chạy nhanh hơn trong 7 giây |

### Tay phải: kết ấn và chém

**Kết ấn**: làm đúng cử chỉ, **giữ ~0,4 giây** rồi chuyển sang cử chỉ kế tiếp. Nghỉ giữa hai ấn **không quá 1,2 giây**, quá thời gian hoặc làm sai sẽ bị ngắt chuỗi. Bị quái đánh trúng cũng làm đứt chuỗi.

Bảng cử chỉ tay phải:

| Mã | Cử chỉ | Phím dự phòng |
|:-:|---|:-:|
| `G1` | ✊ Nắm tay | `1` |
| `G2` | 🖐️ Bàn tay mở | `2` |
| `G3` | ☝️ Một ngón | `3` |
| `G4` | ✌️ Chữ V | `4` |
| `G5` | 3 ngón | `5` |

Các ấn triệu hồi:

| Linh thú | Chuỗi ấn | Mana | Mở khóa | Vai trò |
|---|---|:-:|:-:|---|
| 🐺 **Sói Bóng** | `G4` | 15 | Màn 1 | Chạy nhanh, cận chiến |
| 🕷️ **Nhện Bóng** | `G3` → `G4` | 25 | Màn 2 | Bắn tầm xa |
| 🛡️ **Hiệp Sĩ Bóng** | `G5` → `G1` | 30 | Màn 3 | Trâu máu, đỡ đòn |
| 🐉 **Rồng Bóng** | `G1` → `G4` → `G2` | 50 | Màn 4 | Sát thương cao, tầm xa |
| ⚡ **Thiên Phạt Hư Không** | `G2` → `G5` → `G2` | tiêu hết | Màn 1 | Giáng sét lên **toàn bản đồ**. Cần ≥ 40% Mana, hồi 18s |

**Chém**: vung tay phải **chéo thật nhanh** (như chém kiếm) để chém quái theo hướng vung (hồi 0,45s, phím dự phòng `F`).

Ngoài ra Kael tự bắn đạn phép bóng tối vào quái gần nhất.

### Thẻ nâng cấp

Mỗi lần lên cấp, chọn **1 trong 3 thẻ** ngẫu nhiên. Có **27 thẻ** chia 6 bộ: *Chiến Binh*, *Linh Thú*, *Ma Thuật*, *Nguyền Rủa* (đánh đổi sức mạnh), *Sinh Tồn*, *Tài Nguyên*. Thẻ có thể nhận nhiều lần (cộng dồn) đến mức tối đa.
Không ưng ý có thể **làm mới** (phím `R`) bằng vàng: 20 vàng, mỗi lần làm mới tiếp theo đắt thêm 10.

### Bàn phím và chuột (dự phòng)

| Phím | Chức năng |
|---|---|
| `W A S D` / mũi tên | Chạy |
| `1` – `5` | Cử chỉ `G1` – `G5` (kết ấn) |
| `F` | Chém |
| `Z` `X` `C` `V` | Bốn chiêu tay trái |
| `R` | Làm mới thẻ |
| `Enter` / `Space` / bấm chuột | Tiếp tục ở các màn hình kể chuyện, kết quả |
| `Esc` | Tạm dừng · quay lại · **bỏ qua** cảnh cốt truyện |
| `F1` | Bật/tắt khung camera |
| `F2` | Đặt tâm joystick tại vị trí tay trái hiện tại |
| `F3` | Đảo tay trái/phải (nếu camera nhận ngược) |
| `F11` | Toàn màn hình |

Ở các màn hình kể chuyện hoặc kết quả, thay vì bấm phím bạn có thể **giữ bàn tay phải mở khoảng 0,8 giây** để tiếp tục.

### Mẹo chơi

- Đừng đứng yên kết ấn giữa đám quái: vừa **chạy bằng tay trái** vừa kết ấn bằng tay phải.
- Giữ Mana đủ cho ấn đắt (Rồng Bóng 50). Mana tự hồi dần theo thời gian.
- Boss có **vùng đỏ cảnh báo** trên sàn: nhấp nháy càng nhanh là càng sắp nổ. Boss còn có **đòn sóng xung kích** quanh người (vòng cam bám theo boss, có dấu `!`), hãy chạy ra ngoài vòng trước khi nó nổ.
- **Hiệp Sĩ Bóng** đứng chắn trước để giữ quái cho các linh thú tầm xa bắn.
- Thẻ *Nguyền Rủa* mạnh nhưng có đánh đổi, hãy cân nhắc.

---

## 🎯 Các chế độ chơi

### Chiến dịch (4 màn)

| Màn | Bối cảnh | Boss | Số quái cần diệt |
|:-:|---|---|:-:|
| 1 | Cổng bỏ hoang | Goblin Chúa | 60 |
| 2 | Rừng sương mù | Nhện Mặt Nạ | 90 |
| 3 | Hầm băng | Hiệp sĩ Băng | 120 |
| 4 | Ngai Hư Không | Vua Hư Không | 160 |

Màn mới mở khóa thêm linh thú và chiêu đặc biệt. Thua boss thì chơi lại màn đó với cấp và thẻ như lúc bắt đầu màn.

### Vô tận

Sống sót qua các **đợt** quái ngày càng mạnh. **Cứ 5 đợt gặp một boss**, boss đi vòng qua 4 vùng và mạnh dần sau mỗi vòng. Bắt đầu từ Lv.1, linh thú mở khóa dần theo đợt.

**Cách tính điểm:**

| Nguồn điểm | Điểm |
|---|---|
| Diệt quái nhỏ / quái chạy nhanh / ogre | 10 / 15 / 40 (nhân hệ số combo) |
| Combo | Mỗi lần gọi linh thú liên tiếp +5% điểm, tối đa ×2,5 |
| Hoàn thành đợt | 100 × số đợt, cộng thưởng nhanh nếu xong trong 60 giây |
| Hạ boss | 3.000 điểm (tăng dần theo mỗi vòng) |
| Sống sót | 2 điểm mỗi giây |

Khi thua, game hiện điểm, số đợt, thời gian và **bảng top 5**. **Top 10 kỷ lục** được lưu trong `save.json`.

<p align="center">
  <img src="docs/story.png" width="49%" alt="Cốt truyện">
  <img src="docs/codex.png" width="49%" alt="Menu Cốt truyện">
</p>

---

## 📖 Cốt truyện

Mười năm trước, những **Cánh Cổng** đen xé toạc bầu trời, bóng tối tràn ra và nuốt chửng ai bước vào. Loài người đáp trả bằng các **Thợ Săn**. **Kael** là Thợ Săn xếp hạng thấp nhất, chỉ được thuê vác hành lý cho các đội mạnh hơn, cho đến ngày Cổng Bỏ Hoang nuốt cả đội của người thầy duy nhất đối xử tử tế với cậu. Trong bóng tối, một **Tiếng Vọng** cất lên: những linh hồn đã ngã xuống vẫn gọi tên cậu, và chỉ cần đôi tay biết **kết ấn**, chúng sẽ đáp lời.

Cốt truyện gồm **5 chương**, chạy chữ dần trên nền tranh. Chương mở đầu phát khi vào Màn 1, các chương còn lại **mở khóa sau khi hạ boss từng màn**:

| Chương | Mở khóa | Tên chương |
|---|---|---|
| Mở đầu | Ngay từ đầu | Kẻ yếu nhất |
| 1 | Hạ boss Màn 1 | Linh hồn đầu tiên |
| 2 | Hạ boss Màn 2 | Khu rừng không nói thật |
| 3 | Hạ boss Màn 3 | Lời thề đóng băng |
| Kết | Hạ boss Màn 4 | Quân chủ bóng tối |

- Trong cảnh cốt truyện: `Enter`/`Space`/bấm chuột (hoặc **giữ bàn tay phải mở**) để hiện hết chữ rồi sang trang; `Esc` để bỏ qua.
- Vào **Menu → Cốt truyện** để xem lại mọi chương đã mở và biết chương nào còn khóa.
- Mỗi chương chỉ tự phát **một lần**; chương đã xem sẽ không chặn đường khi bạn chơi lại.

> Cốt truyện được **sáng tác riêng**, lấy cảm hứng từ thể loại "Thợ Săn yếu nhất thức tỉnh sức mạnh triệu hồi bóng tối". Muốn chỉnh lời, sửa danh sách `CHAPTERS` trong `story.py`.

---

## 📊 Kiểm tra độ chính xác cử chỉ

Từ menu chọn **Kiểm tra cử chỉ**. Game yêu cầu bạn làm lần lượt các cử chỉ tay phải `G1`–`G5` (mỗi cử chỉ 5 lần, thứ tự ngẫu nhiên) và đo theo đúng luật *giữ 0,4 giây* của game:

- **Độ chính xác** từng cử chỉ và toàn bộ.
- **Độ trễ xác nhận** trung bình.
- **Ma trận nhầm lẫn** (cử chỉ yêu cầu và cử chỉ nhận được).

<p align="center"><img src="docs/gesture_test.png" width="70%" alt="Kết quả kiểm tra cử chỉ"></p>

Kết quả lưu trong thư mục `reports/`:

| File | Nội dung |
|---|---|
| `gesture_eval_<ngày_giờ>.json` | Toàn bộ số liệu và từng lượt đo |
| `gesture_eval_<ngày_giờ>.csv` | Bảng từng lượt + ma trận nhầm lẫn (mở bằng Excel) |
| `gesture_eval_<ngày_giờ>.png` | Ảnh chụp màn hình kết quả để đưa vào báo cáo |
| `play_stats.csv` | Mỗi ván chơi thật một dòng: số ấn đúng/sai/hết giờ, số lần triệu hồi, độ chính xác kết ấn |

> Gợi ý cho báo cáo: đo ở **nhiều điều kiện** (đủ sáng, thiếu sáng, nền rối, người khác nhau) rồi so sánh.

---

## 🧠 Cách hoạt động

```
Webcam ──► OpenCV (đọc khung hình, lật gương)
              │
              ▼
   MediaPipe Hand Landmarker  ──►  21 điểm mốc / mỗi bàn tay
              │
              ├─ phân biệt tay trái / tay phải
              ├─ Tay TRÁI : vị trí lòng bàn tay → hướng chạy (joystick)
              │             cử chỉ (V, 3 ngón, mở, trỏ+út) → chiêu đặc biệt
              └─ Tay PHẢI : cử chỉ tĩnh G1..G5  ──► Máy trạng thái kết ấn
                            vung chéo nhanh      ──► Chém
                                                      │
                                                      ▼
                                       pygame: triệu hồi / chiến đấu / giao diện
```

- **Phân loại cử chỉ** (`hand_input.py`): bản demo dùng **luật đếm ngón duỗi/gập** từ các điểm mốc nên chạy ngay, không cần huấn luyện. Muốn dùng mô hình học máy (MLP/SVM…), chỉ cần thay hàm `classify_gesture()`, phần còn lại của game giữ nguyên.
- **Nhận dạng chuỗi** (`SpellFSM` trong `game.py`): một cử chỉ phải ổn định **0,4s** mới được ghi nhận; khoảng nghỉ tối đa **1,2s** giữa hai cử chỉ; chuỗi khớp với một ấn thì triệu hồi, không khớp thì báo "Sai ấn!".
- **Chém**: theo dõi quỹ đạo cổ tay trong một cửa sổ thời gian ngắn, vung đủ nhanh và đủ chéo thì tính là một nhát chém.
- Camera chạy ở **luồng riêng** để không làm giật game.

---

## 📁 Cấu trúc thư mục

```
.
├── main.py              Điểm vào: vòng lặp chính, nối camera, menu, game, cốt truyện
├── game.py              Toàn bộ logic game: màn chơi, quái, boss, linh thú, điểm, HUD
├── hand_input.py        Webcam + MediaPipe: nhận dạng tay, cử chỉ, joystick, chém
├── ui.py                Menu, hướng dẫn, cài đặt, chọn màn, màn Cốt truyện
├── story.py             Kịch bản 5 chương và bộ phát chữ chạy dần
├── cards.py             27 thẻ nâng cấp và cách tính chỉ số
├── settings.py          Cài đặt + tiến độ + kỷ lục (lưu vào save.json)
├── audio.py             Âm thanh tự tổng hợp bằng code (không cần file âm thanh)
├── sprites.py           Nạp và phát animation nhân vật từ ảnh
├── backgrounds.py       Nạp ảnh nền, sàn lát, hiệu ứng khí quyển
├── gesture_test.py      Chế độ Kiểm tra cử chỉ
├── gesture_icons.py     Vẽ hình bàn tay minh họa cử chỉ
├── make_sprites.py      Tạo ảnh nhân vật  → assets/sprites/
├── make_backgrounds.py  Tạo ảnh nền       → assets/backgrounds/
├── hand_landmarker.task Mô hình MediaPipe nhận dạng bàn tay
├── requirements.txt     Danh sách thư viện
├── assets/              Ảnh tạo bởi hai file make_*.py (sprites/, backgrounds/)
├── docs/                Ảnh minh họa dùng trong README
├── reports/             (tự tạo) Báo cáo đo cử chỉ và thống kê ván chơi
└── save.json            (tự tạo) Cài đặt, màn đã qua, kỷ lục, chương đã xem
```

---

## 🎨 Tùy biến

- **Thay hình ảnh**: chép đè file cùng tên vào `assets/sprites/` hoặc `assets/backgrounds/`, giữ nguyên kích thước ô và bố cục. Quy ước mô tả ở đầu `sprites.py` và `backgrounds.py`. Thiếu file nào game tự dùng hình khối cũ cho phần đó.
- **Đổi cốt truyện**: sửa `CHAPTERS` trong `story.py`.
- **Cân bằng game**: các hằng số đặt ở đầu `game.py` (`SPELLS`, `MONSTERS`, `STAGES`, `SKILLS`, điểm Vô tận…).
- **Tắt rung màn hình**: đặt `SHAKE_SCALE = 0` ở đầu `game.py`.
- **Chơi lại từ đầu / xóa kỷ lục**: xóa file `save.json`.

---

## 🩺 Xử lý sự cố

| Vấn đề | Cách xử lý |
|---|---|
| Không mở được camera / màn đen | Thử `python main.py --camera 1` (hoặc 2, 3). Đóng các ứng dụng khác đang dùng camera. Trên macOS cấp quyền camera cho Terminal / IDE |
| Tay trái và tay phải bị nhận ngược | Nhấn **F3** để đảo ngay trong game. Hoặc chạy với `--no-swap-hands` |
| Cử chỉ nhận không ổn định | Tăng ánh sáng, tránh ngược sáng, để cả bàn tay trong khung, giữ cử chỉ chắc tay đủ 0,4s. Dùng chế độ **Kiểm tra cử chỉ** để xem cử chỉ nào hay bị nhầm |
| Nhân vật chạy lệch khi tay để yên | Nhấn **F2** khi tay trái đang ở vị trí thoải mái để đặt lại tâm joystick |
| `pip install mediapipe` lỗi | Dùng Python 3.10 – 3.12, cập nhật `pip` (`python -m pip install -U pip`) |
| Báo thiếu `hand_landmarker.task` | Tải lại file theo [mục 4](#4-mô-hình-nhận-dạng-bàn-tay) và đặt cạnh `main.py` |
| Không có tiếng | Cần `numpy` và thiết bị âm thanh; thiếu thì game vẫn chạy, chỉ im lặng |
| Game thấy hình khối thay vì ảnh | Chạy `python make_sprites.py` và `python make_backgrounds.py` |
| Chữ tiếng Việt bị lỗi ô vuông | Cài một phông hỗ trợ tiếng Việt (Segoe UI, Arial, Tahoma hoặc DejaVu Sans); game tự tìm trong các phông này |
| Chạy chậm | Tắt khung camera (`F1`), đóng ứng dụng nặng, thử chế độ cửa sổ thay vì toàn màn hình |

Không có camera? Chạy `python main.py --no-camera` và chơi bằng bàn phím (xem [bảng phím](#bàn-phím-và-chuột-dự-phòng)).

---

## 🚀 Hướng phát triển

- Thay bộ phân loại theo luật bằng **mô hình học máy** (MLP/SVM trên các điểm mốc, hoặc CNN) và so sánh độ chính xác bằng chế độ Kiểm tra cử chỉ.
- Thêm nhạc nền và hiệu ứng âm thanh riêng cho từng vùng và boss.
- Thêm loại quái và vật cản riêng cho từng màn, thêm thẻ riêng cho chế độ Vô tận.
- Hỗ trợ chơi bằng tay thuận khác (đảo vai trò hai tay) và hiệu chỉnh cử chỉ theo từng người.
- Đóng gói thành file chạy độc lập (ví dụ PyInstaller).

---

## 🙏 Ghi công

- **Nhận dạng bàn tay:** [MediaPipe Hand Landmarker](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker) (Google, giấy phép Apache 2.0).
- **Đồ họa & âm thanh:** [pygame](https://www.pygame.org), [OpenCV](https://opencv.org), [NumPy](https://numpy.org).
- Hình ảnh nhân vật, nền và âm thanh trong game do mã nguồn tự tạo (`make_sprites.py`, `make_backgrounds.py`, `audio.py`).

