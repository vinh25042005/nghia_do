import xml.etree.ElementTree as ET
import csv
import os
import re
from datetime import datetime

# --- CẤU HÌNH ---
INPUT_FOLDER = "ket_qua_tong_hop"
OUTPUT_FOLDER = "data_csv_final"

# Danh sách đầy đủ các cột bạn muốn xuất ra CSV
# Thêm 'interval_begin' và 'interval_end' vào đầu
FIELDNAMES = [
    'date', 'weekday', 'interval_begin', 'interval_end', 'id', 
    'sampledSeconds', 'flow', 'speed', 'density', 'occupancy', 
    'waitingTime', 'timeLoss', 'departed', 'arrived', 'entered', 'left'
]

def get_weekday(date_str):
    try:
        dt = datetime.strptime(date_str, "%d-%m-%Y")
        return dt.weekday() # 0=Thứ 2, 6=Chủ Nhật
    except:
        return -1

def convert_xml_to_csv(xml_path):
    file_name = os.path.basename(xml_path)
    
    # 1. Lấy ngày từ tên file (Ví dụ: 01-05-2026_...)
    date_match = re.search(r'\d{2}-\d{2}-\d{4}', file_name)
    date_str = date_match.group() if date_match else "unknown"
    weekday = get_weekday(date_str)
    
    if not os.path.exists(OUTPUT_FOLDER): os.makedirs(OUTPUT_FOLDER)
    csv_path = os.path.join(OUTPUT_FOLDER, file_name.replace('.xml', '.csv'))

    print(f"-> Đang xử lý: {file_name} | Ngày: {date_str}")

    # 2. Dùng iterparse với cả event 'start' và 'end'
    # 'start' để lấy info từ thẻ cha <interval>
    # 'end' để lấy dữ liệu từ thẻ con <edge>
    context = ET.iterparse(xml_path, events=('start', 'end'))
    
    current_begin = "0.00"
    current_end = "0.00"

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction='ignore')
        writer.writeheader()
        
        for event, elem in context:
            # KHI BẮT ĐẦU THẺ INTERVAL: Lưu lại mốc thời gian
            if event == 'start' and elem.tag == 'interval':
                current_begin = elem.get('begin')
                current_end = elem.get('end')
            
            # KHI KẾT THÚC THẺ EDGE: Ghi dữ liệu kèm mốc thời gian đã lưu
            if event == 'end' and elem.tag == 'edge':
                edge_id = elem.get('id')
                
                # Bỏ qua các cạnh nội bộ ngã tư (bắt đầu bằng dấu :)
                if edge_id.startswith(':'):
                    elem.clear()
                    continue
                
                # Tạo dictionary chứa dữ liệu dòng hiện tại
                row_data = {
                    'date': date_str.replace('-', '/'),
                    'weekday': weekday,
                    'interval_begin': current_begin,
                    'interval_end': current_end
                }
                # Gộp tất cả thuộc tính có trong thẻ <edge> (flow, speed, sampledSeconds...)
                row_data.update(elem.attrib)
                
                writer.writerow(row_data)
                
                # Giải phóng bộ nhớ cho thẻ edge đã xử lý xong
                elem.clear()

def process_all():
    if not os.path.exists(INPUT_FOLDER):
        print(f"Lỗi: Không thấy thư mục {INPUT_FOLDER}")
        return
        
    files = [f for f in os.listdir(INPUT_FOLDER) if f.endswith('01-05-2026_output.xml')]
    if not files:
        print(f"❌ Không tìm thấy file nào có đuôi _output.xml trong {INPUT_FOLDER}")
        return
    for f in files:
        convert_xml_to_csv(os.path.join(INPUT_FOLDER, f))
    print("\n✅ XONG!")

if __name__ == "__main__":
    process_all()