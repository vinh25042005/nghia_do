import subprocess
import scipts.master_run as master_run 
import os

# --- CẤU HÌNH HỆ THỐNG ---
NODES = ["master14", "worker141", "worker142"]
USER = "dis" # Username trên các máy ảo
REMOTE_PATH = "/home/dis/sumo_project" 

def distribute_tasks():
    num_nodes = len(NODES)
    total_start = master_run.START_INDEX
    total_runs = master_run.OFFSET_RUNS
    
    base_runs = total_runs // num_nodes
    remainder = total_runs % num_nodes
    
    current_start = total_start
    processes = []

    print(f"--- TỔNG {total_runs} NGÀY TRÊN {num_nodes} MÁY ---")

    for i in range(num_nodes):
        runs_for_this_node = base_runs + (1 if i < remainder else 0)
        if runs_for_this_node == 0: continue

        node_ip = NODES[i]
        print(f"[*] Gửi máy {node_ip}: Chạy {runs_for_this_node} ngày, từ Index {current_start}")

        inner_cmd = f"cd {REMOTE_PATH} && python3 scripts/master_run.py {current_start} {runs_for_this_node}"
        
        # PHẢI BỔ SUNG SSH NẾU KHÔNG PHẢI MÁY LOCAL
        if node_ip == "master14": # Nếu là chính nó (Master)
            full_cmd = inner_cmd
        else: # Nếu là máy Worker
            full_cmd = f"ssh {USER}@{node_ip} '{inner_cmd}'"
        
        p = subprocess.Popen(full_cmd, shell=True)
        processes.append(p)
        
        current_start += runs_for_this_node

    # Đợi cả 3 máy hoàn thành
    for p in processes:
        p.wait()

    print("\n" + "="*50)
    print("XONG! Tất cả các máy ảo đã hoàn thành")
    print("="*50)

    print("\n" + "="*50)
    print("GOM DỮ LIỆU TỪ CÁC WORKER VỀ MASTER...")
    print("="*50)

    workers = ["10.148.0.3", "10.148.0.4"] 
    
    dest_folder = master_run.OUTPUT_FOLDER

    for ip in workers:
        print(f"[*] Đang lấy dữ liệu từ {ip}...")
        
        # SỬA LẠI ĐƯỜNG DẪN RSYNC Ở ĐÂY
        # Dùng trực tiếp master_run.OUTPUT_FOLDER
        sync_cmd = f"rsync -avz {USER}@{ip}:{dest_folder}/ {dest_folder}/"
        
        subprocess.run(sync_cmd, shell=True)

    print("\n✅ TẤT CẢ DỮ LIỆU ĐÃ ĐƯỢC TẬP TRUNG TẠI MÁY MASTER!")

if __name__ == "__main__":
    distribute_tasks()