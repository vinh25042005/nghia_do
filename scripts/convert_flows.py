import xml.etree.ElementTree as ET
import random
import os

# --- CẤU HÌNH ĐƯỜNG DẪN ---
NET_FILE = "nghia_do.net.xml"               
INPUT_FILE = "calibrators.add.xml"          
OUTPUT_FILE = "luu_luong_chinh_xac.rou.xml" 

# --- DANH SÁCH 15 ĐOẠN ĐƯỜNG MỤC TIÊU ---
TARGET_EDGES = [
    "1169767227#3", "38134037#8", "38134037#9", "332762597#6", "332762597#7",
    "686200074#1", "771257039#1", "148202883#0", "956690101#0", "1240365578#1",
    "37447736#3", "1349483151#1", "-37765328#1", "776703518#4", "615426402#1"
]

def get_random_destinations(net_file, total_count=100, fringe_ratio=1.0):
    """
    Tự động quét file net.xml và lấy 100 đích đến.
    Ép tỷ lệ 100% đi ra rìa bản đồ (fringe) để loại bỏ hoàn toàn lỗi đường cụt nội bộ.
    """
    print(f"🔍 Đang phân tích mạng lưới '{net_file}' và lọc đường lỗi...")
    if not os.path.exists(net_file):
        raise FileNotFoundError(f"Không tìm thấy file {net_file}")

    tree = ET.parse(net_file)
    root = tree.getroot()

    dead_ends = {j.get('id') for j in root.findall('junction') if j.get('type') == 'dead_end'}
    fringe_pool = []
    internal_pool = []

    for edge in root.findall('edge'):
        edge_id = edge.get('id')
        if edge_id.startswith(':') or edge_id in TARGET_EDGES:
            continue
            
        # --- BỘ LỌC THÔNG MINH ---
        # Quét các làn đường (lane) bên trong đoạn đường (edge)
        valid_for_moped = False
        for lane in edge.findall('lane'):
            allow = lane.get('allow')
            disallow = lane.get('disallow')
            
            # Nếu không cấm tất cả, và (không giới hạn loại xe HOẶC có cho phép xe máy)
            if disallow != "all" and (allow is None or "moped" in allow):
                valid_for_moped = True
                break # Chỉ cần 1 làn cho xe máy đi là đường này hợp lệ
                
        if not valid_for_moped:
            continue # Bỏ qua các đường cấm xe máy/chỉ dành cho đi bộ
        
        # Phân loại đích
        if edge.get('to') in dead_ends:
            fringe_pool.append(edge_id)
        else:
            internal_pool.append(edge_id)

    # Lấy ngẫu nhiên 100% từ rìa bản đồ
    fringe_count = int(total_count * fringe_ratio)
    internal_count = total_count - fringe_count

    selected_fringe = random.sample(fringe_pool, min(fringe_count, len(fringe_pool)))
    selected_internal = random.sample(internal_pool, min(internal_count, len(internal_pool)))

    final_pool = selected_fringe + selected_internal
    random.shuffle(final_pool)

    print(f"✅ Đã chọn ngẫu nhiên {len(final_pool)} đích đến HỢP LỆ ({len(selected_fringe)} cửa ngõ, {len(selected_internal)} nội bộ).")
    return final_pool

def convert_calibrator_to_flow():
    print(f"Đang đọc dữ liệu từ file {INPUT_FILE}...")
    try:
        tree = ET.parse(INPUT_FILE)
        root = tree.getroot()
        # Gọi hàm với fringe_ratio = 1.0 (100% ra rìa map)
        destination_pool = get_random_destinations(NET_FILE, 100, 1.0)
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        return

    out_root = ET.Element("routes")
    flow_count = 0
    all_flows = []
    
    for cal in root.findall('calibrator'):
        edge_id = cal.get('edge')
        
        if edge_id in TARGET_EDGES:
            for interval in cal.findall('interval'):
                begin = interval.get('begin')
                end = interval.get('end')
                vph = float(interval.get('vehsPerHour', 0))
                
                if vph > 0:
                    num_dests = len(destination_pool)
                    vph_per_dest = vph / num_dests 
                    prob = vph_per_dest / 3600.0 
                    
                    for i, to_edge in enumerate(destination_pool):
                        flow_id = f"flow_{edge_id.replace('#', '_')}_{begin}_{end}_dest{i+1}"
                        
                        all_flows.append({
                            "id": flow_id,
                            "type": "type_xemay",
                            "begin": float(begin), 
                            "end": end,
                            "probability": f"{prob:.6f}",
                            "from": edge_id,
                            "to": to_edge,
                            
                            # Cấu hình chuẩn nhất hiện tại
                            "departLane": "best", 
                            "departSpeed": "0",   
                            "departPos": "base"   
                        })
                        flow_count += 1

    all_flows.sort(key=lambda x: x['begin'])

    for f_data in all_flows:
        f_data['begin'] = str(f_data['begin']) 
        ET.SubElement(out_root, "flow", attrib=f_data)

    ET.indent(out_root, space="    ")
    tree_out = ET.ElementTree(out_root)
    tree_out.write(OUTPUT_FILE, encoding="UTF-8", xml_declaration=True)
    
    print(f"🎉 THÀNH CÔNG! Đã tạo {flow_count} luồng xe (flows).")
    print(f"👉 File kết quả: {OUTPUT_FILE}")

if __name__ == "__main__":
    convert_calibrator_to_flow()