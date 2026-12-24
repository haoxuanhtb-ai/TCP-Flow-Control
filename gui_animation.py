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
        self.fig = Figure(figsize=(8.6, 2.3), dpi=100, layout="constrained")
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


def messages(row, probe):
    """Diễn lại các trao đổi trong một bước, theo đúng thứ tự của step."""
    t, sent, read, used, free, ack, event = row
    events = []
    if sent:
        events.append((1, f"DATA   {sent} byte", "#64caff"))
    elif probe:
        events.append((1, "PROBE", "#e6a4ff"))
    if sent or probe:
        # ACK đầu tiên được gửi trước khi ứng dụng đọc bộ đệm.
        events.append((-1, f"ACK {ack}    rwnd = {free - read}", "#64e3c2"))
    if read:
        events.append((0, f"Ứng dụng đọc {read} byte", "#ffd48a"))
        events.append((-1, f"ACK {ack}    rwnd = {free}", "#64e3c2"))
    return events or [(0, "Cửa sổ đóng • Chờ thăm dò", "#ffd48a")]


class Link(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, height=96, highlightthickness=0, bg="#102037")
        self.state_view = (0, [], 0)
        self.bind("<Configure>", lambda e: self.paint(*self.state_view))

    def paint(self, second, events, progress):
        self.state_view = second, events, progress
        self.delete("all")
        w = max(self.winfo_width(), 800)
        def label(x, y, text, color="white", size=12):
            self.create_text(x, y, text=text, fill=color, font=("Helvetica", size, "bold"))
        for x, title, name in [(73, "SENDER", "Bên gửi"), (w-73, "RECEIVER", "Bên nhận")]:
            self.create_rectangle(x-60, 15, x+60, 81, fill="#1d3855", outline="#3e5c78")
            label(x, 37, title)
            label(x, 58, name, "#b4c9dc", 11)
        a, b = 147, w-147
        self.create_line(a, 44, b, 44, arrow="last", fill="#5689ad", width=2)
        self.create_line(b, 71, a, 71, arrow="last", fill="#478d80", width=2)
        if not events:
            label(w/2, 18, "DATA  →     •     ←  ACK", "#c7d8ec")
            return
        phase = min(progress * len(events), len(events)-0.00001)
        i = int(phase)
        direction, text, color = events[i]
        label(w/2, 17, f"Giây {second}    ·    {i+1}/{len(events)}    ·    {text}", color, 13)
        f = min(1, (phase-i)*1.15)
        if direction:
            x = a+(b-a)*f if direction == 1 else b-(b-a)*f
            y = 44 if direction == 1 else 71
            self.create_rectangle(x-10, y-6, x+10, y+6, fill=color, outline="")
            self.create_line(x-9, y-5, x, y+1, x+9, y-5, fill="#102037", width=2)
        else:
            self.create_oval(b-6, 51, b+6, 63, fill=color, outline="")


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
        form.pack(fill="x", pady=3)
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
        self.stats.pack(anchor="w", pady=(3, 3))
        self.bar = ttk.Progressbar(frame, maximum=100)
        self.bar.pack(fill="x", pady=(0, 4))

        self.export = ttk.Button(controls, text="Lưu biểu đồ", command=self.save_chart)
        self.export.pack(side="left", padx=6)
        self.slow = tk.BooleanVar(value=True)
        ttk.Checkbutton(controls, text="Xem chậm", variable=self.slow).pack(side="left")
        self.link = Link(frame)
        self.link.pack(fill="x", pady=(0, 5))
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
        self.table = ttk.Treeview(grid, columns=columns, show="headings", height=4)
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
        self.link.paint(0, [], 0)
        self.events = []
        self.frame_no = 0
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
            if self.events:
                self.animate()
            else:
                self.tick()

    def animate(self):
        # Dùng cùng một bộ hẹn giờ cho hoạt ảnh và bước mô phỏng.
        self.job = None
        self.link.paint(self.sim.current_time, self.events, self.frame_no / 48)
        if self.frame_no < 48:
            self.frame_no += 1
            self.job = self.root.after(self.delay, self.animate)
            return
        self.events = []
        if self.sim.sender.data_remaining == 0:
            self.running = False
            self.play.config(text="Đã gửi hết", state="disabled")
            self.single.config(state="disabled")
            self.status.config(text=f"Đã gửi hết sau {self.sim.current_time} giây mô phỏng")
        elif self.running:
            self.job = self.root.after(40, self.tick)
        else:
            self.single.config(state="normal")
            self.play.config(state="normal")

    def tick(self):
        if self.events:
            self.single.config(state="disabled")
            self.play.config(state="disabled")
            self.animate()
            return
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
        self.events = messages(row, self.sim.sender.probe_count > old_count)
        self.frame_no = 0
        self.delay = 60 if self.slow.get() else 20
        if not self.running:
            self.single.config(state="disabled")
            self.play.config(state="disabled")
        self.animate()


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
