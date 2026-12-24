"""Trạng thái và bước thời gian dùng chung cho dòng lệnh và giao diện."""
from receiver import Receiver
from sender import Sender


class Simulation:
    def __init__(self, buffer_size=1000, total_data=3000, packet_size=400,
                 read_speed=100, probe_interval=2):
        for value in (buffer_size, total_data, packet_size, read_speed, probe_interval):
            if type(value) is not int or value <= 0:
                raise ValueError("Tất cả các thông số phải là số nguyên dương.")
        self.sender = Sender(total_data)
        self.receiver = Receiver(buffer_size)
        self.packet_size = packet_size
        self.read_speed = read_speed
        self.current_time = 0
        self.probe_interval = probe_interval
        self.probe_timer = 0
        self.sender.receive_ack(*self.receiver.send_ack())

    def run(self):
        while self.sender.data_remaining:
            yield step(self)


def step(sim):
    """Một giây mô phỏng. Gửi trước, ứng dụng đọc sau."""
    if sim.sender.data_remaining == 0:
        raise StopIteration("Đã gửi hết dữ liệu.")
    sim.current_time += 1
    t = sim.current_time
    s, r = sim.sender, sim.receiver
    previous = s.rwnd
    sent = 0
    event = ""
    if s.rwnd > 0:
        sim.probe_timer = 0
        sent = s.send_data(r, sim.packet_size)
    else:
        sim.probe_timer += 1
        event = "Chờ cửa sổ mở"
        if sim.probe_timer >= sim.probe_interval:
            s.send_probe(r)
            sim.probe_timer = 0
            event = "Probe"

    read = 0
    if not 4 <= t <= 7:
        read = r.read_data(sim.read_speed)
        if read:
            s.receive_ack(*r.send_ack())
    if not s.rwnd:
        event = (event + " · " if event else "") + "Zero Window"
    elif previous == 0:
        event = (event + " · " if event else "") + "Mở lại cửa sổ"
    elif sent == read and sent and previous == s.rwnd:
        event = "Truyền ổn định"
    return t, sent, read, r.buffer_used, s.rwnd, s.ack_number, event
