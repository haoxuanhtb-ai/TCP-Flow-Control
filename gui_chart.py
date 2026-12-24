"""Chạy file này cùng thư mục với simulation.py, sender.py và receiver.py."""
import tkinter as tk
from tkinter import ttk, messagebox
from simulation import Simulation, step
from tkinter import filedialog
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.ticker import MaxNLocator


class Chart:
    """Lưu số liệu ở cuối từng giây, kể cả trạng thái đầu tại giây 0."""
    def __init__(self):
        self.fig = Figure(figsize=(8.6, 2.6), dpi=100, layout="constrained")
        ax = self.ax = self.fig.subplots()
        ax.set_xlabel("Thời gian mô phỏng (giây)")
        ax.set_ylabel("Dung lượng (byte)")
        ax.xaxis.set_major_locator(MaxNLocator(nbins=14, integer=True))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.grid(True, color="#dee6ef", linewidth=0.7)
        ax.spines[["top", "right"]].set_visible(False)
        self.free, = ax.plot([], [], "o-", color="#1465bd", label="Cửa sổ nhận (rwnd)", ms=4, lw=2)
        self.used, = ax.plot([], [], "s--", color="#ae550d", label="Bộ đệm đã dùng", ms=4, lw=2)
        self.probes = ax.scatter([], [], marker="v", s=60, color="#952688",
                                 label="Probe", zorder=5)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncol=3,
                  fontsize=9, frameon=False)
        self.reset()

    def reset(self, capacity=None):
        self.times, self.windows, self.buffers, self.marks = [], [], [], []
        self.free.set_data([], [])
        self.used.set_data([], [])
        self.probes.set_offsets([[float("nan"), float("nan")]])
        self.ax.set_xlim(-0.2, 12.2)
        self.ax.set_ylim(-0.06 * (capacity or 1000), 1.06 * (capacity or 1000))
        if capacity:
            self.add(0, capacity, 0, False)

    def add(self, t, window, buffer, probe):
        self.times.append(t)
        self.windows.append(window)
        self.buffers.append(buffer)
        self.free.set_data(self.times, self.windows)
        self.used.set_data(self.times, self.buffers)
        if probe:
            self.marks.append((t, window))
            self.probes.set_offsets(self.marks)
        if t > 12:
            self.ax.set_xlim(-0.2, t + 0.4)


class App:
    def __init__(self, root):
        self.root = root
        root.title("T5 • Điều khiển luồng TCP")
        root.minsize(850, 605)
        frame = ttk.Frame(root, padding=12)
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

        self.export = ttk.Button(controls, text="Lưu biểu đồ", command=self.save_chart)
        self.export.pack(side="left", padx=6)
        panes = ttk.Panedwindow(frame, orient="vertical")
        panes.pack(fill="both", expand=True)
        grid = ttk.Frame(panes)
        plot = ttk.Frame(panes)
        panes.add(grid, weight=1)
        panes.add(plot, weight=2)
        self.chart = Chart()
        self.canvas = FigureCanvasTkAgg(self.chart.fig, master=plot)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        columns = ("Giây", "Gửi", "Đọc", "Đang chứa", "rwnd", "ACK", "Sự kiện")
        self.table = ttk.Treeview(grid, columns=columns, show="headings", height=6)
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

    def save_chart(self):
        path = filedialog.asksaveasfilename(
            title="Lưu biểu đồ", defaultextension=".png",
            initialfile="TCP_rwnd.png", filetypes=[("PNG", "*.png")])
        if path:
            try:
                self.chart.fig.savefig(path, dpi=200, bbox_inches="tight")
            except OSError as error:
                messagebox.showerror("Không lưu được biểu đồ", str(error))

    def reset(self):
        self.chart.reset()
        self.canvas.draw_idle()
        self.export.config(state="disabled")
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
            self.chart.reset(values[0])
            self.export.config(state="normal")
            for entry in self.fields:
                entry.config(state="disabled")

        old_count = self.sim.sender.probe_count
        row = step(self.sim)
        self.chart.add(row[0], row[4], row[3], self.sim.sender.probe_count > old_count)
        self.canvas.draw_idle()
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
