"""
cards.py - Thẻ nâng cấp: 6 bộ, 27 thẻ. Mỗi lần lên cấp chọn 1 trong 3 thẻ ngẫu nhiên.

Mỗi thẻ có thể nhận nhiều lần (stack) tới `max`. Hiệu ứng khai báo trong `fx` là danh sách
(phép, chỉ_số, giá_trị):
    "add": chỉ_số += giá_trị * số_lần_nhận
    "mul": chỉ_số *= giá_trị ** số_lần_nhận
compute_stats(owned) gộp tất cả thẻ đang có thành một bảng chỉ số cho game.py dùng.
"""
import random

SETS = {
    "warrior": dict(name="Chiến Binh", color=(235, 120, 80), tag="Tăng sức mạnh Kael"),
    "summoner": dict(name="Linh Thú", color=(175, 115, 255), tag="Cường hóa triệu hồi"),
    "arcane": dict(name="Ma Thuật", color=(90, 200, 255), tag="Cường hóa phép thuật"),
    "curse": dict(name="Nguyền Rủa", color=(215, 75, 155), tag="Đánh đổi sức mạnh"),
    "survival": dict(name="Sinh Tồn", color=(100, 225, 140), tag="Phòng thủ và hồi phục"),
    "growth": dict(name="Tài Nguyên", color=(240, 200, 80), tag="Phát triển nhân vật"),
}
SET_ORDER = list(SETS)

# Giá trị gốc của mọi chỉ số (không có thẻ nào)
BASE_STATS = dict(
    kael_dmg=1.0,       # nhân sát thương đạn phép và chém của Kael
    move=1.0,           # nhân tốc độ di chuyển
    kael_range=1.0,     # nhân tầm đánh (đạn phép, chém)
    slash_cd=1.0,       # nhân thời gian hồi chém
    kael_atk=1.0,       # nhân tốc độ bắn đạn phép
    armor=0.0,          # giáp: giảm sát thương nhận (0..0,6)
    hp_flat=0.0,        # máu tối đa cộng thêm
    hp_mult=1.0,        # nhân máu tối đa
    hp_regen=0.0,       # máu hồi thêm mỗi giây
    summon_dmg=1.0,     # nhân sát thương linh thú
    summon_speed=1.0,   # nhân tốc độ di chuyển linh thú
    summon_atk=1.0,     # nhân tốc độ tấn công linh thú
    summon_cap=0,       # cộng thêm số linh thú tối đa
    cast_cd=1.0,        # nhân thời gian hồi giữa hai lần triệu hồi
    wolf_extra=0,       # Sói Bóng thêm mỗi lần triệu hồi
    skill_dmg=1.0,      # nhân sát thương kỹ năng (Sóng Chấn, Thiên Phạt, lửa rồng lan)
    skill_cd=1.0,       # nhân thời gian hồi chiêu (chiêu tay trái, Thiên Phạt)
    area=1.0,           # nhân phạm vi kỹ năng
    effect=1.0,         # nhân thời gian choáng / làm chậm
    mana_cost=1.0,      # nhân Mana tiêu hao khi triệu hồi
    kill_heal=0.0,      # máu hồi khi linh thú hạ quái
    poison=0.0,         # sát thương độc mỗi giây (trong 4 giây)
    hit_slow=0.0,       # giây làm chậm thêm sau mỗi đòn đánh
    aegis=0,            # cấp Linh Hồn Hộ Mệnh
    mana_regen=1.0,     # nhân tốc độ hồi Mana
    exp=1.0,            # nhân EXP nhận được
    mana_flat=0.0,      # Mana tối đa cộng thêm
    drop=1.0,           # nhân tỉ lệ rơi hạt máu
    gold=1.0,           # nhân vàng nhận được
)

CARDS = [
    # ---------------- Chiến Binh ----------------
    dict(id="cuong_kiem", set="warrior", name="Cuồng Kiếm", max=5,
         desc="+15% sát thương của Kael (đạn phép và chém).",
         fx=[("add", "kael_dmg", 0.15)]),
    dict(id="buoc_gio", set="warrior", name="Bước Chân Gió", max=4,
         desc="+10% tốc độ di chuyển.",
         fx=[("add", "move", 0.10)]),
    dict(id="mat_ung", set="warrior", name="Mắt Ưng", max=4,
         desc="+15% tầm đánh của Kael (đạn phép và chém).",
         fx=[("add", "kael_range", 0.15)]),
    dict(id="nhip_kiem", set="warrior", name="Nhịp Kiếm", max=4,
         desc="Chém hồi nhanh hơn 15%, đạn phép bắn nhanh hơn 10%.",
         fx=[("mul", "slash_cd", 0.85), ("add", "kael_atk", 0.10)]),
    dict(id="giap_sat", set="warrior", name="Giáp Chiến Binh", max=4,
         desc="+15 máu tối đa và +4% giáp.",
         fx=[("add", "hp_flat", 15), ("add", "armor", 0.04)]),
    # ---------------- Linh Thú ----------------
    dict(id="thu_hung_ton", set="summoner", name="Thú Hung Tợn", max=5,
         desc="+15% sát thương linh thú.",
         fx=[("add", "summon_dmg", 0.15)]),
    dict(id="mong_vuot", set="summoner", name="Móng Vuốt Nhanh", max=4,
         desc="+10% tốc độ di chuyển và tốc độ tấn công của linh thú.",
         fx=[("add", "summon_speed", 0.10), ("add", "summon_atk", 0.10)]),
    dict(id="quan_doan", set="summoner", name="Quân Đoàn Đông Đảo", max=4,
         desc="+2 số linh thú tối đa cùng lúc.",
         fx=[("add", "summon_cap", 2)]),
    dict(id="trieu_hoi_nhanh", set="summoner", name="Triệu Hồi Nhanh", max=4,
         desc="Giảm 12% thời gian hồi giữa hai lần triệu hồi.",
         fx=[("mul", "cast_cd", 0.88)]),
    dict(id="bay_dan", set="summoner", name="Bầy Đàn Bóng Tối", max=3,
         desc="Mỗi lần triệu hồi Sói Bóng được thêm 1 Sói.",
         fx=[("add", "wolf_extra", 1)]),
    # ---------------- Ma Thuật ----------------
    dict(id="ma_luc", set="arcane", name="Ma Lực Cuộn Trào", max=5,
         desc="+15% sát thương kỹ năng (Sóng Chấn, Thiên Phạt, lửa rồng lan).",
         fx=[("add", "skill_dmg", 0.15)]),
    dict(id="co_ngu", set="arcane", name="Dòng Chảy Cổ Ngữ", max=4,
         desc="Giảm 12% thời gian hồi chiêu (chiêu tay trái và Thiên Phạt).",
         fx=[("mul", "skill_cd", 0.88)]),
    dict(id="ma_tran", set="arcane", name="Ma Trận Cổ Đại", max=4,
         desc="+20% phạm vi ảnh hưởng của kỹ năng (Sóng Chấn, lửa rồng lan).",
         fx=[("add", "area", 0.20)]),
    dict(id="cong_huong", set="arcane", name="Cộng Hưởng Hiệu Ứng", max=4,
         desc="+25% thời gian choáng và làm chậm kẻ địch.",
         fx=[("add", "effect", 0.25)]),
    # ---------------- Nguyền Rủa ----------------
    dict(id="giao_uoc", set="curse", name="Giao Ước Máu", max=3,
         desc="+30% sát thương linh thú nhưng -15% máu tối đa của Kael.",
         fx=[("add", "summon_dmg", 0.30), ("mul", "hp_mult", 0.85)]),
    dict(id="cuong_huyet", set="curse", name="Cuồng Huyết", max=3,
         desc="+20% tốc độ tấn công (Kael và linh thú) nhưng tiêu hao Mana nhiều hơn 20%.",
         fx=[("add", "kael_atk", 0.20), ("add", "summon_atk", 0.20), ("add", "mana_cost", 0.20)]),
    dict(id="khat_mau", set="curse", name="Khát Máu", max=4,
         desc="Mỗi quái bị linh thú hạ gục hồi 2 máu cho Kael.",
         fx=[("add", "kill_heal", 2.0)]),
    dict(id="noc_doc", set="curse", name="Nọc Độc", max=4,
         desc="Đòn đánh gây độc: 3 sát thương mỗi giây trong 4 giây.",
         fx=[("add", "poison", 3.0)]),
    dict(id="suong_lanh", set="curse", name="Sương Lạnh Nguyền", max=3,
         desc="Đòn đánh làm chậm kẻ địch thêm 0,8 giây.",
         fx=[("add", "hit_slow", 0.8)]),
    # ---------------- Sinh Tồn ----------------
    dict(id="the_phach", set="survival", name="Thể Phách Bền Bỉ", max=4,
         desc="+25 máu tối đa và +3% giáp.",
         fx=[("add", "hp_flat", 25), ("add", "armor", 0.03)]),
    dict(id="tai_sinh", set="survival", name="Tái Sinh", max=4,
         desc="Hồi thêm 0,6 máu mỗi giây.",
         fx=[("add", "hp_regen", 0.6)]),
    dict(id="ho_menh", set="survival", name="Linh Hồn Hộ Mệnh", max=4,
         desc="Lá chắn hấp thụ 40 sát thương, hồi lại sau 30 giây (mỗi cấp mạnh hơn, hồi nhanh hơn).",
         fx=[("add", "aegis", 1)]),
    dict(id="mana_song", set="survival", name="Dòng Mana Sống", max=4,
         desc="+25% tốc độ hồi Mana.",
         fx=[("add", "mana_regen", 0.25)]),
    # ---------------- Tài Nguyên ----------------
    dict(id="tri_thuc", set="growth", name="Tri Thức Cổ Xưa", max=5,
         desc="+20% EXP nhận được.",
         fx=[("add", "exp", 0.20)]),
    dict(id="be_mana", set="growth", name="Bể Mana Sâu", max=5,
         desc="+20 Mana tối đa.",
         fx=[("add", "mana_flat", 20)]),
    dict(id="van_may", set="growth", name="Vận May", max=4,
         desc="+30% tỉ lệ rơi hạt máu.",
         fx=[("add", "drop", 0.30)]),
    dict(id="tay_vang", set="growth", name="Bàn Tay Vàng", max=4,
         desc="+25% vàng nhận được khi tiêu diệt quái.",
         fx=[("add", "gold", 0.25)]),
]
CARD_BY_ID = {c["id"]: c for c in CARDS}


def compute_stats(owned):
    """owned: {id_thẻ: số_lần_nhận} -> bảng chỉ số (dict) cho game."""
    st = dict(BASE_STATS)
    for cid, n in owned.items():
        card = CARD_BY_ID.get(cid)
        if not card or n <= 0:
            continue
        for op, key, val in card["fx"]:
            if op == "add":
                st[key] += val * n
            else:
                st[key] *= val ** n
    st["armor"] = min(0.6, st["armor"])
    return st


def available(owned):
    return [c for c in CARDS if owned.get(c["id"], 0) < c["max"]]


def draw_choices(owned, n=3, exclude=(), rng=random):
    """Rút n thẻ khác nhau, ưu tiên khác bộ để người chơi có lựa chọn đa dạng."""
    pool = [c for c in available(owned) if c["id"] not in exclude]
    if len(pool) < n:                      # không đủ thẻ mới thì cho phép lặp lại thẻ vừa thấy
        pool = available(owned)
    rng.shuffle(pool)
    picked, used_sets = [], set()
    for c in pool:
        if c["set"] not in used_sets:
            picked.append(c["id"])
            used_sets.add(c["set"])
        if len(picked) == n:
            return picked
    for c in pool:
        if c["id"] not in picked:
            picked.append(c["id"])
        if len(picked) == n:
            break
    return picked