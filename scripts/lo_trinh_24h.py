import os
import random
import sys
import subprocess
import shutil

# --- LẤY SEED TỪ DÒNG LỆNH ---
current_seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
random.seed(current_seed)

# --- CẤU HÌNH ---
# Lấy đường dẫn tuyệt đối để tránh lạc đường khi nhảy vào thư mục tạm
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NET_FILE = os.path.join(PROJECT_ROOT, "nghia_do.net.xml")
SUMO_TOOLS_PATH = "/usr/share/sumo/tools/randomTrips.py"
OUTPUT_FILE = os.path.join(PROJECT_ROOT, "trips_24h_random.rou.xml")

HOURLY_PERIODS = [
    1.08, 1.08, 1.08, 0.97, 0.97, 0.86,  # 0h-6h: Đêm vắng
    0.32,   # 6h-7h:
    0.17,   # 7h-8h:
    0.22,  # 8h-9h
    0.5,   # 9h-10h: 
    0.5,      # 10h-11h: 
    0.3,      # 11h-12h: 
    0.3,      # 12h-13h: 
    0.680,  # 13h-14h: 
    0.420,  # 14h-15h: 
    0.7,   # 15h-16h: 
    0.29,  # 16h-17h:5
    0.15, # 17h-18h: 
    0.22,  # 18h-19h: 
    0.7,      # 19h-20h: 
    0.450,  # 20h-21h: 
    0.450,  # 21h-22h: 
    1.179,  # 22h-23h: 
    1.031   # 23h-24h: 
]
# --- LẤY THAM SỐ TỪ DÒNG LỆNH ---
current_seed = int(sys.argv[1])
weekday = int(sys.argv[2]) # 0=Thứ 2, ..., 6=Chủ nhật
random.seed(current_seed)

# --- LOGIC ĐIỀU CHỈNH LƯU LƯỢNG ---
def get_daily_factor(weekday):
    # Chủ nhật: Giảm 30% lưu lượng (nhân period với 1.43)
    if weekday == 6:
        return 1.43
    
    # Ngày thường: Lệch ngẫu nhiên 3-5% dựa trên seed
    random.seed(current_seed) 
    variation = random.uniform(0.988, 0.985)
    return 1.0 / variation

# Áp dụng nhân hệ số
factor = get_daily_factor(weekday)
HOURLY_PERIODS = [p * factor for p in HOURLY_PERIODS]

def generate_24h_trips():
    all_trips = []
    print(f"🚀 [Seed {current_seed}] Đang tạo lộ trình trong thư mục riêng...")

    # Tạo một thư mục tạm riêng biệt cho SEED này để tránh xung đột file
    temp_work_dir = os.path.join(PROJECT_ROOT, f"tmp_gen_{current_seed}")
    if os.path.exists(temp_work_dir):
        shutil.rmtree(temp_work_dir)
    os.makedirs(temp_work_dir)

    try:
        for hour, period in enumerate(HOURLY_PERIODS):
            begin = hour * 3600
            end = (hour + 1) * 3600
            
            # Tên file tạm bên trong thư mục riêng
            temp_xml = f"h{hour}.xml"
            
            cmd = [
                "python3", SUMO_TOOLS_PATH,
                "-n", NET_FILE,
                "-b", str(begin),
                "-e", str(end),
                "-p", str(period),
                "--seed", str(current_seed),
                "--fringe-factor", "10",
                "--allow-fringe",
                "--prefix", f"veh{current_seed}_{hour}_",
                "-o", temp_xml,
                "--no-validate" # Tắt validate để tăng tốc và bớt đẻ file .tmp
            ]
            
            # Chạy trong thư mục tạm riêng của nó (cwd=temp_work_dir)
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=temp_work_dir)
            
            target_path = os.path.join(temp_work_dir, temp_xml)
            if os.path.exists(target_path):
                with open(target_path, "r") as f:
                    for line in f:
                        if "<trip" in line:
                            # --- SỬA Ở ĐÂY: Ép 100% xe máy, không dùng random.random() nữa ---
                            v_type = "type_xemay"
                            if 'type="' not in line:
                                new_line = line.replace('/>', f' type="{v_type}"/>')
                                all_trips.append(new_line)
                            else:
                                all_trips.append(line)

        # Ghi file kết quả cuối cùng ra ngoài
        with open(OUTPUT_FILE, "w") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write('<routes>\n')
            
            # --- CẬP NHẬT Ở ĐÂY: Thêm minGap, minGapLat=0.05 và latAlignment="compact" ---
            # Bạn tìm đến đoạn ghi file vType trong lo_trinh_24h.py và thay bằng đoạn này:
            f.write('    <vType id="type_xemay" vClass="moped" length="2.0" width="0.6" accel="2.0" decel="4.5" sigma="0.2" maxSpeed="12.0" color="yellow" \n')
            f.write('           latAlignment="compact" minGapLat="0.1" minGap="0.2" maxSpeedLat="0.5" \n')
            f.write('           laneChangeModel="SL2015" lcSublane="1.0" lcPushy="0.0" lcStrategic="1.0" lcAssertive="0.5" lcCooperative="1.0" lcKeepRight="0" \n')
            f.write('           jmIgnoreKeepClearTime="0" jmTimegapMinor="0.5" jmDriveAfterRedTime="0.0" />\n')
            # Đã xóa toàn bộ định nghĩa type_oto
            
            for trip in all_trips:
                f.write(trip)
            f.write('</routes>\n')
        
        print(f"✅ [Seed {current_seed}] THÀNH CÔNG! Đã tạo {len(all_trips)} trips (100% xe máy).")

    finally:
        # Xóa sạch thư mục tạm sau khi xong
        if os.path.exists(temp_work_dir):
            shutil.rmtree(temp_work_dir)

if __name__ == "__main__":
    generate_24h_trips()