import xml.etree.ElementTree as ET
import math

def create_smart_penalty(net_file, output_weight_file, penalty_radius=600):
    tree = ET.parse(net_file)
    root = tree.getroot()
    
    # 1. Tìm tọa độ trung tâm của bản đồ
    location = root.find('location')
    boundary = location.get('convBoundary').split(',')
    x_min, y_min, x_max, y_max = map(float, boundary)
    
    center_x = (x_min + x_max) / 2
    center_y = (y_min + y_max) / 2
    
    print(f"🌍 Tọa độ tâm bản đồ: X={center_x:.1f}, Y={center_y:.1f}")
    
    meandata = ET.Element('meandata')
    interval = ET.SubElement(meandata, 'interval', {'begin': '0', 'end': '86400', 'id': 'smart_penalty'})
    
    count = 0
    for edge in root.findall('edge'):
        edge_id = edge.get('id')
        if edge_id.startswith(':'): continue
        
        lanes = edge.findall('lane')
        if not lanes: continue
        
        # 2. Lấy chiều dài và tốc độ gốc của con đường
        length = float(lanes[0].get('length', '0'))
        speed = float(lanes[0].get('speed', '13.89')) # 13.89 m/s ~ 50km/h
        
        # Lấy tọa độ của con đường này
        shape = lanes[0].get('shape').split(' ')[0]
        ex, ey = map(float, shape.split(','))
        
        # Đo khoảng cách từ đường này tới tâm
        dist = math.sqrt((ex - center_x)**2 + (ey - center_y)**2)
        
        # 3. Nếu nằm trong bán kính 600m của trung tâm -> Phạt!
        if dist <= penalty_radius:
            base_time = length / speed  # Thời gian gốc (đi lúc đường trống)
            
            # ÉP ĐI CHẬM GẤP 3 LẦN (Giả lập kẹt xe)
            jam_time = base_time * 3.0 
            
            # Ghi vào file cấu hình
            ET.SubElement(interval, 'edge', {'id': edge_id, 'traveltime': f"{jam_time:.2f}"})
            count += 1

    # Xuất file
    ET.indent(meandata, space="    ")
    ET.ElementTree(meandata).write(output_weight_file, encoding="UTF-8", xml_declaration=True)
    print(f"✅ HOÀN TẤT! Đã tạo 'Vùng đi chậm' cho {count} tuyến đường ở trung tâm.")

if __name__ == "__main__":
    # Thay tên file nếu bản đồ của bạn tên khác
    create_smart_penalty('nghia_do.net.xml', 'center_penalty.xml', penalty_radius=600)