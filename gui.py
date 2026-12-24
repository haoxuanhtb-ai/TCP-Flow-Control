"""Chạy file này cùng thư mục với simulation.py, sender.py và receiver.py."""
import tkinter as tk
from tkinter import ttk, messagebox
from simulation import Simulation, step


class App:
    def __init__(self, root):
        self.root = root
        root.title("T5 • Điều khiển luồng TCP")
        root.minsize(840, 540)
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Điều khiển luồng TCP",
                  font=("Helvetica", 21, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Ứng dụng ngừng đọc từ giây 4 đến hết giây 7. "
                  "Khi cửa sổ đóng, bên gửi thăm dò mỗi 2 giây.").pack(anchor="w", pady=6)
        form = ttk.Frame(frame)
        form.pack(fill="x", pady=8)
        self.fields = []
        for i, (label, value) in enumerate([
            ("Bộ đệm (byte)", 1000), ("Tổng dữ liệu (byte)", 3000),
            ("Gửi tối đa (byte/bước)", 400), ("Đọc (byte/giây)", 100)
        ]):
            form.columnconfigure(i, weight=1)
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w")
            entry = ttk.Entry(form, width=15)
            entry.insert(0, str(value))
            entry.grid(row=1, column=i, sticky="ew", padx=(0, 10))
            self.fields.append(entry)

        controls = ttk.Frame(frame)
        controls.pack(fill="x", pady=6)
        self.play = ttk.Button(controls, command=self.toggle)
        self.play.pack(side="left")
        self.single = ttk.Button(controls, text="Từng bước", command=self.tick)
        self.single.pack(side="left", padx=6)
        ttk.Button(controls, text="Đặt lại", command=self.reset).pack(side="left")
        self.status = ttk.Label(controls)
        self.status.pack(side="right")
        self.stats = ttk.Label(frame, font=("Helvetica", 14, "bold"))
        self.stats.pack(anchor="w", pady=(10, 5))
        self.bar = ttk.Progressbar(frame, maximum=100)
        self.bar.pack(fill="x", pady=(0, 12))

        grid = ttk.Frame(frame)
        grid.pack(fill="both", expand=True)
        columns = ("Giây", "Gửi", "Đọc", "Đang chứa", "rwnd", "ACK", "Sự kiện")
        self.table = ttk.Treeview(grid, columns=columns, show="headings", height=12)
        for name, width in zip(columns, (50, 65, 65, 100, 75, 75, 275)):
            self.table.heading(name, text=name)
            self.table.column(name, width=width, anchor="center")
        scroll = ttk.Scrollbar(grid, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        ttk.Label(frame, text="Các cột Gửi, Đọc, Đang chứa và rwnd tính bằng byte. "
                  "ACK là số thứ tự byte tiếp theo bên nhận chờ.").pack(anchor="w", pady=(8, 0))
        self.job = None
        self.reset()

    def reset(self):
        if self.job is not None:
            self.root.after_cancel(self.job)
        self.job = self.sim = None
        self.running = False
        self.table.delete(*self.table.get_children())
        self.bar["value"] = 0
        self.stats.config(text="Bộ đệm nhận đang trống")
        self.status.config(text="Sẵn sàng")
        self.play.config(text="Bắt đầu", state="normal")
        self.single.config(state="normal")
        for entry in self.fields:
            entry.config(state="normal")

    def toggle(self):
        if self.running:
            self.root.after_cancel(self.job)
            self.job = None
            self.running = False
            self.play.config(text="Tiếp tục")
            self.single.config(state="normal")
            self.status.config(text="Tạm dừng")
        else:
            self.running = True
            self.play.config(text="Tạm dừng")
            self.single.config(state="disabled")
            self.tick()

    def tick(self):
        self.job = None
        if self.sim is None:
            try:
                values = [int(e.get()) for e in self.fields]
                if min(values) <= 0:
                    raise ValueError
            except ValueError:
                self.reset()
                messagebox.showerror("Kiểm tra thông số", "Hãy nhập số nguyên lớn hơn 0 vào cả 4 ô.")
                return
            self.sim = Simulation(*values)
            for entry in self.fields:
                entry.config(state="disabled")

        row = step(self.sim)
        item = self.table.insert("", "end", values=row)
        self.table.see(item)
        r, s = self.sim.receiver, self.sim.sender
        self.bar["value"] = 100 * r.buffer_used / r.buffer_size
        self.stats.config(text=f"Bộ đệm {r.buffer_used}/{r.buffer_size} byte     "
                          f"rwnd = {s.rwnd} byte     Đã gửi {s.total_sent} byte     "
                          f"Probe {s.probe_count}")
        self.status.config(text="Đang chạy" if self.running else "Từng bước")
        if s.data_remaining == 0:
            self.running = False
            self.play.config(text="Đã gửi hết", state="disabled")
            self.single.config(state="disabled")
            self.status.config(text=f"Đã gửi hết sau {row[0]} giây mô phỏng")
        elif self.running:
            # Hẹn bước kế tiếp để cửa sổ vẫn phản hồi khi người dùng bấm nút.
            self.job = self.root.after(1000, self.tick)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
