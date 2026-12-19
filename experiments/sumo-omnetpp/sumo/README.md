# S1 · Người đi bộ bước ra phía trước xe buýt

Đây là cảnh tổng hợp phục vụ kiểm thử thời gian nhận thông tin. Mạng đường được tạo bằng `netconvert`. SUMO sinh vị trí của ba phương tiện và hai người đi bộ. Python tính điều kiện quan sát từ FCD. Chương trình không dùng ảnh thật, dữ liệu cá nhân hoặc bộ phát hiện đối tượng học máy.

## Tạo lại dữ liệu

Dùng Python 3.9 trở lên và đặt `netconvert`, `sumo` của Eclipse SUMO 1.22.0 trong PATH. Trên Linux có thể cài bằng `python3 -m pip install eclipse-sumo==1.22.0` trong môi trường ảo. Chạy từ thư mục chứa tệp này. Nếu đã dùng trình cài đặt của dự án, hãy chạy `source ../scripts/env.sh` trước để đặt đường dẫn.

```sh
python3 generate.py --seed 101 --out run101 --keep-xml
python3 generate.py --seed 101 --out clear101 --clear-view
python3 generate.py --seed 101 --out wide101 --ego-range-m 75
python3 -B -m unittest -v test_scene.py
```

`--keep-xml` giữ lại mạng đường, tuyến, FCD và thống kê thô. Thư mục `example` dùng seed 101 với cấu hình mặc định. Chọn thư mục mới cho từng cấu hình vì chương trình ghi đè các tệp đầu ra cùng tên. Dùng `--seed` để thay đổi vị trí dừng xe buýt, thời điểm và tốc độ đi bộ, cùng vị trí ban đầu của xe và hai đối tượng cạnh tranh. Các khoảng lấy mẫu dùng để tạo cảnh có che khuất và cạnh tranh xử lý. Chúng không đại diện cho phân bố giao thông thực tế.

## Hình học và đồng hồ

- Hệ trục phẳng theo mét, x hướng đông, y hướng bắc. Góc SUMO tính theo độ, quay theo chiều kim đồng hồ từ hướng bắc. Điểm tham chiếu của xe là giữa đầu xe. Điểm của người đi bộ lấy trực tiếp từ FCD.
- Xe nhận (`ego`) chạy về phía đông với tốc độ 9 m/s, tâm làn y = −1,6. Xe buýt (`bus`) dài 12 m, rộng 2,5 m, dừng ở làn sát lề có tâm y = −4,8. Đầu xe nằm trong khoảng x = 109,0–110,8.
- Người đi bộ mục tiêu (`ped`) đi về phía bắc tại x = 112. Điểm mốc là mẫu FCD đầu tiên có điểm tham chiếu của người này trong vùng x ∈ [111,5, 112,5], y ∈ [−3,2, 0]. Xe còn cách vạch khi kết thúc cửa sổ. Thời điểm này không phải thời điểm va chạm.
- Xe đạp (`bike`) và người đi bộ thứ hai (`walker`) đi về phía tây ở y = 3,8 và 1,4. Họ tạo nhu cầu xử lý cho bộ lập lịch. Mỗi lần chạy chỉ có một mục tiêu được đánh giá.
- Làn đường và lối đi giao nhau về hình học nhưng tách biệt trong đồ thị SUMO. Mô hình `nonInteracting` giữ quỹ đạo độc lập với mạng và không mô phỏng nhường đường. Chương trình kiểm tra xe nhận chưa chạm vùng giao nhau trong toàn bộ lần chạy, vì thống kê va chạm của SUMO không bao quát giao cắt hình học này.
- RSU ở (118, −1,6), cao danh định 6 m. Bộ quan sát dùng hình học phẳng, chưa xét độ cao. Tầm quan sát cục bộ là nửa đĩa phía trước xe bán kính 40 m. Vùng xử lý của RSU là đĩa bán kính 8 m. Đoạn thẳng từ bộ quan sát đến điểm mục tiêu phải không cắt hình chữ nhật đặc của xe buýt. Đây là các tham số cảm biến giả định, độc lập với phạm vi truyền vô tuyến.
- Tín hiệu cá nhân chỉ đủ điều kiện phát trong vùng 8 m, kể cả khi đường nhìn bị chặn. Nhánh bật hay tắt do mô phỏng mạng quyết định. Không cấp mã mục tiêu hoặc thời điểm giao cắt trong tương lai cho bộ lập lịch.

## Tệp giao tiếp

| Tệp | Nội dung |
| --- | --- |
| `trace.csv` | Mỗi thực thể hiện diện có một dòng mỗi 50 ms theo đồng hồ SUMO đến hết mốc giao cắt. |
| `scene.json` | Thời điểm giao cắt, tham số, kiểm tra hình học và SHA-256 của hai bảng. Trường `los` là thời điểm tuyệt đối đầu tiên thỏa cả điều kiện tầm nhìn và khoảng cách trên lưới 50 ms. |
| `observations.csv` | 50 mẫu mỗi 100 ms từ −5000 đến −100 ms so với mốc giao cắt. Các cột 0/1 ghi điều kiện quan sát tại xe, tại RSU cho từng đối tượng và điều kiện phát tín hiệu cá nhân. |

Ở seed 101, mốc giao cắt là 6650 ms. Mẫu hợp lệ đầu tiên của RSU cho mục tiêu ở −2400 ms, của xe ở −300 ms. Khi bỏ vật cản chỉ trong bộ quan sát của xe (`--clear-view`), mẫu đầu tiên trên xe ở −2400 ms. Tăng bán kính lên 75 m cho phép xe quan sát người đi bộ từ đầu cửa sổ trước khi xe buýt che khuất. Khi đó phải ghi nhận khả năng bị giới hạn bởi đầu cửa sổ. Hai phép kiểm soát này dùng cùng một quỹ đạo. Các con số trên là thời điểm lấy mẫu, chưa bao gồm xử lý hoặc truyền tin.

Cấu hình mặc định kiểm tra điều kiện có sẵn ba đối tượng tại −2000 ms và chưa có quan sát nào trước khi đối chứng sớm kết thúc. Nếu thiết kế cảnh thay đổi và kiểm tra thất bại, cần báo lỗi thiết kế hoặc mở rộng miền thử nghiệm có chủ đích. Không âm thầm thay seed để đạt kết quả mong muốn.
