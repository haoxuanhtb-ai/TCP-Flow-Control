"""Chạy nhanh trên Terminal. Không cần thư viện ngoài."""
import argparse
from simulation import Simulation

# Thứ tự bốn ô trên giao diện: bộ đệm, tổng cần gửi, gửi tối đa, tốc độ đọc.
CASES = {
    1: (1000, 3000, 100, 100),
    2: (1000, 3000, 400, 100),
    3: (1000, 3000, 400, 50),
    4: (500, 3000, 400, 100),
    5: (2000, 3000, 400, 100),
}


def main():
    parser = argparse.ArgumentParser(description="T5 – Điều khiển luồng TCP")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--kb", type=int, choices=CASES, default=2, help="Chạy một kịch bản")
    options.add_argument("--all", action="store_true", help="Tổng hợp cả năm kịch bản")
    args = parser.parse_args()
    for key in (CASES if args.all else [args.kb]):
        sim = Simulation(*CASES[key])
        if not args.all:
            print("Giây    Gửi    Đọc  Chứa   rwnd    ACK   Sự kiện")
        for t, sent, read, used, win, ack, event in sim.run():
            if not args.all:
                print(f"{t:4} {sent:6} {read:6} {used:5} {win:6} {ack:6}   {event}")
        print(f"KB{key} | {sim.current_time} s | ACK {sim.sender.ack_number} | "
              f"rwnd {sim.sender.rwnd} B | chờ đọc {sim.receiver.buffer_used} B | "
              f"{sim.sender.probe_count} Probe")


if __name__ == "__main__":
    main()
