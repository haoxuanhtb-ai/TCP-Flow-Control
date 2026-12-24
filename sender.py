"""Bên gửi sử dụng ACK tức thời và cửa sổ gần nhất do bên nhận thông báo."""


class Sender:
    def __init__(self, total_data):
        if type(total_data) is not int or total_data <= 0:
            raise ValueError("Tổng dữ liệu phải là số nguyên dương.")
        self.total_data = total_data
        self.total_sent = 0
        self.ack_number = 1
        self.rwnd = 0
        self.probe_count = 0

    @property
    def data_remaining(self):
        return self.total_data - self.total_sent

    def receive_ack(self, ack, rwnd):
        if not self.ack_number <= ack <= self.total_sent + 1 or rwnd < 0:
            raise ValueError("ACK hoặc cửa sổ không hợp lệ.")
        self.ack_number, self.rwnd = ack, rwnd

    def send_data(self, receiver, packet_size):
        if type(packet_size) is not int or packet_size <= 0:
            raise ValueError("Mức gửi phải là số nguyên dương.")
        size = min(packet_size, self.data_remaining, self.rwnd)
        if size:
            receiver.receive_data(size)
            self.total_sent += size
            self.receive_ack(*receiver.send_ack())
        return size

    def send_probe(self, receiver):
        # Mô hình chỉ hỏi lại trạng thái. Probe không được tính vào tải hữu ích.
        self.probe_count += 1
        self.receive_ack(*receiver.send_ack())
