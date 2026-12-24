ĐỀ TÀI T5 – BỘ KIỂM CHỨNG SỐ LIỆU

Đây là chương trình tính đối chiếu độc lập của báo cáo. Chương trình không
dựng cửa sổ Tkinter và không gửi dữ liệu trên mạng. Năm cấu hình đầu vào
và các kết quả cuối để kiểm tra được ghi ở đầu tệp kiem_chung.py.

Cách chạy
1. Giải nén tệp ZIP vào thư mục có quyền ghi.
2. Mở Terminal tại thư mục có kiem_chung.py.
3. Chạy python3 kiem_chung.py hoặc chọn Run trong PyCharm với Python 3.
   Chạy bình thường để các câu lệnh assert có hiệu lực. Không cần cài gói ngoài.
4. Chương trình tạo lại bốn bảng CSV trong thư mục chứa mã. Hãy sao chép bảng
   trước khi chỉnh dữ liệu thủ công vì lần chạy sau sẽ ghi đè bảng hiện có.

Các bảng dùng UTF-8 có BOM, dấu phẩy giữa cột và dấu chấm thập phân.
Đơn vị dung lượng là byte, thời gian tính theo giây mô phỏng.

nhat_ky_145_buoc.csv
KB là số kịch bản. t là giây mô phỏng. B_start và W_start là số byte
đang chờ đọc và cửa sổ mà bên gửi biết khi bước bắt đầu. S là số byte
dữ liệu mới gửi. probe bằng 1 khi có thăm dò. W_before_read là cửa sổ
bên gửi biết sau pha gửi hoặc chờ, trước lúc đọc. D là số byte ứng dụng
đọc trong bước. B là lượng còn chờ đọc, free là chỗ trống thực, W_end
là cửa sổ cuối bước mà bên gửi biết. ACK là số thứ tự đang chờ.
R, L, Q lần lượt là tổng đã nhận, tổng đã đọc và phần chưa gửi.
lost_update bằng 1 ở bước mà thông báo sau khi đọc bị bỏ qua.

tong_hop.csv
C là dung lượng, P là mức gửi mỗi bước, V là tốc độ đọc, N là tổng dữ
liệu. T là giây gửi hết, probes là số lần thăm dò, G là N/T (byte/s).
T_read_est là thời điểm đọc hết dự kiến khi tiếp tục đọc đều.

nguong_bo_dem.csv
Thay C ở cấu hình KB2. W7 là cửa sổ cuối giây 7. S8 là số byte gửi ở
giây 8. first_zero là giây đầu tiên kết thúc với W = 0, bỏ trống nếu
không có. zero_steps là số bước kết thúc khi cửa sổ đóng.

mat_cap_nhat.csv
Phép thử riêng với cấu hình KB2, mất cập nhật sau đọc ở giây 8 và ngừng
đọc thêm ở giây 9–12. probing = 1 bật thăm dò, probing = 0 tắt thăm dò.
Đây là tình huống giả định bổ sung. Hai nhánh chỉ chạy đến giây 14.

Đối chiếu trong báo cáo
Bảng 5.4 và 5.5 – lọc KB = 2 trong nhật ký.
Bảng 6.1 và 6.5 – xem tong_hop.csv và cột ACK của bước cuối từng KB.
Bảng 6.2 – các phép assert ở cuối chương trình.
Bảng 6.3 – xem nguong_bo_dem.csv.
Bảng 6.4 – lọc t từ 8 đến 14 trong mat_cap_nhat.csv.
