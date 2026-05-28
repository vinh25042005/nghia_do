import os
import subprocess
from datetime import datetime, timedelta
import sys
import traci  # Đổi sang traci để quản lý lỗi tốt hơn và tránh lỗi Segmentation Fault giữa các ngày

# --- TỰ ĐỘNG XÁC ĐỊNH ĐƯỜNG DẪN GỐC ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
os.chdir(PROJECT_ROOT)

CONFIG_FILE = os.path.join(PROJECT_ROOT, "nghia_do.sumocfg")
GENERATE_TRIPS_SCRIPT = os.path.join(PROJECT_ROOT, "scripts", "lo_trinh_24h.py")
ORIGINAL_OUTPUT = "output.xml" 
OUTPUT_FOLDER = os.path.join(PROJECT_ROOT, "ket_qua_tong_hop")

# --- CẤU HÌNH ---
START_INDEX = 1
OFFSET_RUNS = 15

if len(sys.argv) > 2:
    START_INDEX = int(sys.argv[1])
    OFFSET_RUNS = int(sys.argv[2])
    
START_DATE = datetime(2026, 6, 1)

def run_automation():
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)
        print(f"--- Đã tạo thư mục: {OUTPUT_FOLDER} ---")

    if not os.path.exists(GENERATE_TRIPS_SCRIPT):
        print(f"Lỗi: Không tìm thấy file {GENERATE_TRIPS_SCRIPT}")
        return

    for i in range(START_INDEX, START_INDEX + OFFSET_RUNS):
        current_date = START_DATE + timedelta(days=i-1)
        date_str = current_date.strftime("%d-%m-%Y")
        run_id = date_str
        current_seed = str(i+6000) 
        
        print(f"\n{'='*50}")
        print(f"BẮT ĐẦU NGÀY {date_str} | SEED: {current_seed}")
        print("="*50)

        # Bước 1: Sinh kịch bản trips
        print(f"[{run_id}] 1. Đang tạo kịch bản xe ngẫu nhiên...")
        current_date = START_DATE + timedelta(days=(i - START_INDEX))
        weekday = current_date.weekday()  # 0 là Thứ 2, 6 là Chủ nhật
        subprocess.run(["python3", GENERATE_TRIPS_SCRIPT, str(current_seed), str(weekday)], check=True)

        # Bước 2: Chạy SUMO với TraCI
        output_prefix = f"ket_qua_tong_hop/{run_id}_"
        
        print(f"[{run_id}] 2. Đang chạy mô phỏng SUMO")
        
        cmd = [
            "sumo", 
            "-c", CONFIG_FILE, 
            "--output-prefix", output_prefix,
            "--seed", current_seed, 
            "--route-files", "trips_24h_random.rou.xml",
            "--step-length", "1.0",
            "--default.action-step-length", "1.0",
            "--lateral-resolution", "0.7",
            "--no-warnings", 
            "--no-step-log", 
            "--xml-validation", "never",
            "--time-to-teleport", "300",
            "--weight-files", "center_penalty.xml",
            "--weights.random-factor", "2.5",
            "--routing-algorithm", "astar",           
            "--device.rerouting.probability", "0.35",  
            "--device.rerouting.adaptation-interval", "300",
            "--device.rerouting.period", "300",        
            "--ignore-route-errors", "true",        

            # ==== THÊM CÁC DÒNG BẢO HIỂM NÀY ĐỂ CHỐNG SẬP SUMO C++ ====
            "--collision.action", "teleport",         
            "--ignore-junction-blocker", "30", # Chống kẹt xe cứng nhắc ở ngã tư
            "--collision.check-junctions", "false", # VÔ HIỆU HÓA KIỂM TRA VA CHẠM TRONG NGÃ TƯ (Fix lỗi cluster)


            "--device.rerouting.threads", "10",     
        ]
        
        try:
            # Khởi động mô phỏng qua TraCI
            traci.start(cmd)
            sim_threads = traci.simulation.getOption("threads")
            route_threads = traci.simulation.getOption("device.rerouting.threads")
            print(f"🔥 [XÁC NHẬN LÕI SUMO] Đang cày bằng {sim_threads} luồng vật lý & {route_threads} luồng tìm đường!")
            step_count = 0
            max_steps = 86400 * 1  # 24h
            
            while traci.simulation.getTime() < max_steps:
                try:
                    # Chạy từng bước thời gian
                    traci.simulationStep()
                except traci.TraCIException as step_e:
                    # Nếu gặp lỗi xe lách làn sai lane hoặc đứt gãy lộ trình, chỉ ghi nhận log
                    # Vòng lặp while vẫn chạy tiếp để chuyển sang giây tiếp theo thay vì bỏ cuộc
                    current_time_err = traci.simulation.getTime()
                    print(f"  [Bỏ qua lỗi xe] Giây {current_time_err:.1f}s: {step_e}")
                
                step_count += 1
                
                # In tiến trình mỗi 100 bước
                if step_count % 100 == 0:
                    try:
                        current_time = traci.simulation.getTime()
                        print(f"  [Tiến độ] Thời gian: {current_time:.1f}s, Xe còn: {traci.simulation.getMinExpectedNumber()}")
                    except Exception:
                        pass
            
            traci.close()
            print(f"[{run_id}] Mô phỏng hoàn tất sau {step_count} bước")
            
        except Exception as day_e:
            print(f"LỖI hệ thống nghiêm trọng ở ngày {date_str}: {day_e}")
            try:
                traci.close()
            except:
                pass
            continue

        # Bước 3: Kiểm tra file output
        expected_file = f"{output_prefix}{ORIGINAL_OUTPUT}"
        if os.path.exists(expected_file):
            file_size = os.path.getsize(expected_file) / 1024  # KB
            print(f"✅ THÀNH CÔNG: {expected_file} ({file_size:.1f} KB)")
        else:
            print(f"❌ Không tìm thấy output tại {expected_file}")

    print("\n" + "X"*40)
    print(f"HOÀN TẤT {OFFSET_RUNS} NGÀY GIẢ LẬP!")
    print(f"Dữ liệu tại: {OUTPUT_FOLDER}")
    print("X"*40)

if __name__ == "__main__":
    run_automation()