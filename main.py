"""
main.py - Shadow Summoner: Arena of Echoes
Chạy:  python main.py
Tuỳ chọn:
    --camera N      chọn camera số N (mặc định 0)
    --no-swap-hands tắt việc đảo nhãn trái/phải (mặc định đã đảo cho đúng)
    --no-camera     chỉ chơi bằng bàn phím

Phím: Esc tạm dừng / quay lại · F1 bật tắt khung camera · F2 đặt tâm joystick · F3 đảo tay trái/phải · F11 toàn màn hình
Menu và các màn hình đều bấm được bằng chuột.
"""
import argparse
import os
from types import SimpleNamespace

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

from audio import Audio
from game import Game, W, H
from gesture_test import GestureTest
from hand_input import HandInput, joystick_move
from settings import Settings
from ui import UI

# Phím dự phòng khi không có camera: F = chém, Z X C V = 4 chiêu tay trái, R = làm mới thẻ
KEY_SKILLS = {pygame.K_z: "dash", pygame.K_x: "shock", pygame.K_c: "shield", pygame.K_v: "frenzy"}

KEY_GESTURES = {
    pygame.K_1: "G1", pygame.K_2: "G2", pygame.K_3: "G3",
    pygame.K_4: "G4", pygame.K_5: "G5",
}


def make_font(size, bold=False):
    path = pygame.font.match_font("segoeui,arial,tahoma,dejavusans,freesans", bold=bold)
    return pygame.font.Font(path, size) if path else pygame.font.Font(None, size + 6)


def set_display(fullscreen):
    """SCALED: giữ tỉ lệ 960x540, tự co giãn khi toàn màn hình, toạ độ chuột vẫn đúng."""
    flags = pygame.SCALED | (pygame.FULLSCREEN if fullscreen else 0)
    try:
        return pygame.display.set_mode((W, H), flags)
    except pygame.error:
        return pygame.display.set_mode((W, H))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--swap-hands", action="store_true", help=argparse.SUPPRESS)  # giữ lại cho tương thích
    ap.add_argument("--no-swap-hands", action="store_true")
    ap.add_argument("--no-camera", action="store_true")
    args = ap.parse_args()

    settings = Settings.load()
    pygame.init()
    pygame.display.set_caption("Shadow Summoner: Arena of Echoes")
    screen = set_display(settings.fullscreen)
    clock = pygame.time.Clock()
    fonts = {
        "s": make_font(15), "m": make_font(21), "l": make_font(30, True),
        "xl": make_font(46, True), "xxl": make_font(84, True),
    }

    audio = Audio(settings)
    audio.start_music()
    game = Game(fonts)
    game.highscores = settings.highscores        # bảng kỷ lục Vô tận (dùng chung danh sách để lưu vào save.json)
    game.story_seen = settings.story_seen        # chương cốt truyện đã xem
    ui = UI(fonts, settings, audio)
    gtest = GestureTest(fonts)

    hand = HandInput(camera_index=args.camera, swap_hands=not args.no_swap_hands)
    hand.joy_center = tuple(settings.joy_center)
    if not args.no_camera:
        hand.start()
    else:
        hand.status = "Đã tắt camera (--no-camera)"
    print("[Camera]", hand.status)

    scene = "menu"           # "menu": các màn hình menu · "game": đang trong game
    last_swing = 0           # số thứ tự lần vung chém đã xử lý
    running = True

    def calibrate_now():
        """F2 / nút trong Cài đặt: đặt tâm joystick tại vị trí tay trái hiện tại."""
        if not hand.available:
            msg = "Chưa có camera để đặt tâm"
        elif hand.calibrate():
            settings.joy_center = list(hand.joy_center)
            settings.save()
            msg = "Đã đặt tâm joystick tại vị trí tay trái"
        else:
            msg = "Không thấy tay trái trong khung camera"
        ui.set_notice(msg)
        game.say(msg, 2.0)

    def go_menu_main():
        nonlocal scene
        game.reset_to_menu()
        ui.open_main()
        scene = "menu"

    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        advance = False
        key_gestures = []
        key_skills = []
        key_slash = False
        key_reroll = False
        click = None

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F2:
                calibrate_now()
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F3:
                hand.swap_hands = not hand.swap_hands
                msg = "Đã đảo tay trái/phải" if hand.swap_hands else "Đã trả nhãn tay về mặc định"
                ui.set_notice(msg)
                game.say(msg, 2.0)
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                settings.fullscreen = not settings.fullscreen
                screen = set_display(settings.fullscreen)
                continue

            if scene == "test":                  # màn kiểm tra cử chỉ
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        go_menu_main()
                    else:
                        gtest.on_key(ev.key)
                continue

            if scene == "menu":
                act = ui.handle(ev)
                if act == "quit":
                    running = False
                elif act == "resume":
                    scene = "game"
                elif act == "menu":
                    go_menu_main()
                elif isinstance(act, tuple) and act[0] == "start":
                    game.start_from_menu(act[1])
                    scene = "game"
                elif act == ("display",):
                    screen = set_display(settings.fullscreen)
                elif act == ("calib",):
                    calibrate_now()
                elif act == "endless":
                    game.start_endless()
                    scene = "game"
                elif isinstance(act, tuple) and act[0] == "chapter":
                    game.play_chapter(act[1])
                    scene = "game"
                elif act == "gtest":
                    gtest.start()
                    scene = "test"
                continue

            # ---- đang trong game
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    if game.state in ("playing", "cards"):
                        ui.open_pause(screen.copy())
                        scene = "menu"
                    elif game.state == "cutscene":
                        game.skip_story()            # Esc: bỏ qua phần cốt truyện đang phát
                    else:
                        go_menu_main()
                elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    advance = True
                elif ev.key == pygame.K_F1:
                    settings.show_cam = not settings.show_cam
                elif ev.key == pygame.K_f:
                    key_slash = True
                elif ev.key == pygame.K_r:
                    key_reroll = True
                elif ev.key in KEY_SKILLS:
                    key_skills.append(KEY_SKILLS[ev.key])
                elif ev.key in KEY_GESTURES:
                    key_gestures.append(KEY_GESTURES[ev.key])
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if game.state == "cards":
                    click = ev.pos
                elif game.state in ("story", "gameover", "victory") or (game.state == "arise" and game.arise_t <= 0):
                    advance = True

        # ---- menu: chỉ cập nhật và vẽ giao diện
        if scene == "menu":
            if hand.available:
                last_swing = hand.get().swing[0]     # bỏ qua các lần vung lúc đang ở menu
            ui.update(dt)
            ui.draw(screen)
            pygame.display.flip()
            continue

        if scene == "test":
            raw, cam_t = None, None
            if hand.available:
                snap = hand.get()
                raw = snap.gesture
                if snap.frame is not None:
                    h_, w_ = snap.frame.shape[:2]
                    cam_t = pygame.image.frombuffer(snap.frame.tobytes(), (w_, h_), "RGB")
            gtest.update(dt, raw, hand.available)
            gtest.draw(screen, cam_t)
            pygame.display.flip()
            continue

        keys = pygame.key.get_pressed()
        kx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        ky = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])
        move = (float(kx), float(ky))

        gesture, cam_surf = None, None
        left_gesture, slash = None, None
        hand.mode = settings.move_mode
        if hand.available:
            snap = hand.get()
            gesture = snap.gesture
            left_gesture = snap.left_gesture
            if snap.swing[0] != last_swing:          # có một cú vung chéo mới
                last_swing = snap.swing[0]
                slash = snap.swing[1]
            if move == (0.0, 0.0):
                if settings.move_mode == "joystick":
                    if snap.left_pos is not None:      # tay trái lệch khỏi tâm hướng nào thì chạy hướng đó
                        move = joystick_move(snap.left_pos, hand.joy_center)
                elif snap.left_dir is not None:        # kiểu chỉ ngón trỏ
                    move = snap.left_dir
            if settings.show_cam and snap.frame is not None:
                h, w = snap.frame.shape[:2]
                cam_surf = pygame.image.frombuffer(snap.frame.tobytes(), (w, h), "RGB")

        inp = SimpleNamespace(move=move, gesture=gesture, key_gestures=key_gestures,
                              advance=advance, left_gesture=left_gesture, slash=slash,
                              key_slash=key_slash, key_skills=key_skills,
                              click=click, key_reroll=key_reroll, mouse=pygame.mouse.get_pos())
        game.update(dt, inp)
        if game.save_flag:                       # vừa có kỷ lục mới -> ghi save.json
            game.save_flag = False
            settings.save()

        # âm thanh + lưu tiến độ
        for name in game.events:
            audio.play(name)
            if name == "arise" and not game.endless:          # chỉ chiến dịch mới tính là hoàn thành màn
                settings.mark_cleared(game.stage_idx)
        game.events.clear()

        if game.state == "title":        # vừa thắng xong / xem lại xong một chương
            go_menu_main()
            if game.exit_request:
                game.exit_request = False
                ui.open_codex()
            continue

        game.draw(screen, cam_surf if settings.show_cam else None,
                  hand.status if settings.show_cam else "")
        pygame.display.flip()

    settings.save()
    hand.stop()
    pygame.quit()


if __name__ == "__main__":
    main()