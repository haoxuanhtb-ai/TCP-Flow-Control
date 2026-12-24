# T5 · Mô phỏng điều khiển luồng TCP

Bài tập lớn Mạng máy tính. Chương trình cho thấy cửa sổ nhận (rwnd) thay đổi thế nào khi ứng dụng đọc chậm hoặc tạm ngừng đọc. Mỗi bước tương ứng một giây mô phỏng. Không cần kết nối mạng khi chạy.

## Chạy trong PyCharm hoặc Terminal

Dùng Python 3.11 có Tkinter. Mở thư mục chứa các tệp Python. Nhập các lệnh sau trong Terminal của môi trường Python đang dùng. Trên macOS có thể thay `python` bằng `python3`.

```sh
python -m pip install -r requirements.txt
python gui_animation.py
```

Nếu cần kiểm tra Tkinter, chạy `python -m tkinter`. Đóng cửa sổ thử trước khi mở lại chương trình. Có thể chọn Run trên tệp `gui_animation.py` trong PyCharm.

Các lệnh dưới đây dùng được ngay với Python 3.11, kể cả trên máy không có màn hình hoặc Matplotlib.

```sh
python main.py --kb 2
python main.py --all
python -m unittest -v
```

## Kịch bản

Bốn ô nhập theo thứ tự từ trái qua phải, đơn vị byte, riêng mức đọc là byte/giây. Mỗi lần chạy gửi 3.000 byte. Nhấn **Đặt lại** trước khi đổi cấu hình.

| Mã | Bộ đệm | Tổng | Gửi tối đa | Đọc | Gửi hết | Probe | Chờ đọc |
|---|---:|---:|---:|---:|---:|---:|---:|
| KB1 | 1000 | 3000 | 100 | 100 | 30 s | 0 | 400 |
| KB2 | 1000 | 3000 | 400 | 100 | 25 s | 2 | 900 |
| KB3 | 1000 | 3000 | 400 | 50 | 45 s | 2 | 950 |
| KB4 | 500 | 3000 | 400 | 100 | 30 s | 2 | 400 |
| KB5 | 2000 | 3000 | 400 | 100 | 15 s | 1 | 1900 |

## Quan sát KB2

Chọn **Từng bước** với các giá trị mặc định. Ứng dụng không đọc từ giây 4 đến hết giây 7. Thanh tiến trình biểu diễn mức đầy bộ đệm.

- Giây 1 nhận 400, ứng dụng đọc 100. Bộ đệm còn 300, rwnd bằng 700 và ACK bằng 401.
- Giây 4 chỉ còn chỗ cho 100 byte. Sau lần gửi này, rwnd bằng 0.
- Giây 6 và 8 có thăm dò. Ở giây 8, bên nhận trả lời Probe với rwnd bằng 0 rồi ứng dụng đọc 100 byte. ACK vẫn là 1301 và rwnd tăng lên 100.
- Giây 9 gửi tiếp 100 byte. Đến giây 25, ACK bằng 3001, còn 900 byte chưa đọc.

## Tổ chức chương trình

- `sender.py` tính lượng gửi bằng giá trị nhỏ nhất giữa giới hạn mỗi bước, lượng chưa gửi và cửa sổ đầu bước.
- `receiver.py` giữ bộ đệm và số byte đã nhận. Lấy số byte đã nhận cộng 1 để tính ACK.
- `simulation.py` chứa lớp Simulation và hàm step dùng chung cho mọi giao diện.
- `main.py` in bảng trên dòng lệnh. `gui.py` hiển thị bảng, `gui_chart.py` thêm biểu đồ và `gui_animation.py` thêm hoạt ảnh.
- `test_tcp.py` kiểm tra năm kịch bản, cửa sổ đóng, các trường hợp biên và đầu vào.
- `Kiem_chung_T5/` chứa chương trình đối chiếu độc lập và dữ liệu CSV. Lệnh `python Kiem_chung_T5/kiem_chung.py` tạo lại bốn tệp CSV trong thư mục này.

## Giới hạn

Mô hình cơ sở nhận dữ liệu theo thứ tự, ACK tức thời, không có dữ liệu đang bay ở đầu mỗi bước. Probe chỉ truy vấn trạng thái, không tăng số byte dữ liệu. Khoảng thăm dò cố định hai bước phục vụ minh họa. Chương trình dừng khi bên gửi hết dữ liệu. Các kết quả sau thời điểm đó là dự báo. Phép thử làm mất thông báo mở cửa sổ chỉ có trong chương trình đối chiếu.

Tài liệu đối chiếu gồm [RFC 9293, mục 3.8.6](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.8.6) và [RFC 5681](https://www.rfc-editor.org/rfc/rfc5681.html).
