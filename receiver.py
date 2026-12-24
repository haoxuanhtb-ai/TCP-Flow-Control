"""Bộ đệm nhận hữu hạn. Các thao tác đều tính theo byte."""


class Receiver:
    def __init__(self, buffer_size):
        if type(buffer_size) is not int or buffer_size <= 0:
            raise ValueError("Dung lượng bộ đệm phải là số nguyên dương.")
        self.buffer_size = buffer_size
        self.buffer_used = 0
        self.total_received = 0

    @property
    def rwnd(self):
        return self.buffer_size - self.buffer_used

    def receive_data(self, size):
        """Nhận dữ liệu đúng thứ tự. Không cho phép vượt cửa sổ."""
        if type(size) is not int or not 0 <= size <= self.rwnd:
            raise ValueError("Số byte nhận nằm ngoài cửa sổ hiện hành.")
        self.buffer_used += size
        self.total_received += size
        return size

    def read_data(self, limit):
        if type(limit) is not int or limit < 0:
            raise ValueError("Giới hạn đọc không hợp lệ.")
        read = min(limit, self.buffer_used)
        self.buffer_used -= read
        return read

    def send_ack(self):
        # Byte đầu mang số 1. Đọc dữ liệu chỉ làm thay đổi rwnd.
        return 1 + self.total_received, self.rwnd

    def display(self):
        print(f"Bộ đệm {self.buffer_used}/{self.buffer_size} byte, rwnd = {self.rwnd}")
