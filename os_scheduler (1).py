import tkinter as tk
from tkinter import ttk, messagebox
import random
import math
from collections import deque


def fcfs(processes):
    procs = sorted(processes, key=lambda p: (p["arrival"], p["pid"]))
    time = 0
    completed = []
    gantt = []
    for p in procs:
        if time < p["arrival"]:
            gantt.append({"pid": "IDLE", "start": time, "end": p["arrival"]})
            time = p["arrival"]
        start = time
        time += p["burst"]
        gantt.append({"pid": p["pid"], "start": start, "end": time})
        tat = time - p["arrival"]
        wt = tat - p["burst"]
        rt = start - p["arrival"]
        completed.append({**p, "start": start, "finish": time,
                         "turnaround": tat, "waiting": wt, "response": rt})
    return completed, gantt


def sjf_non_preemptive(processes):
    procs = [p.copy() for p in processes]
    n = len(procs)
    completed = []
    time = 0
    done = [False] * n
    gantt = []

    for _ in range(n):
        available = [
            p for p in procs
            if p["arrival"] <= time and not done[procs.index(p)]
        ]

        if not available:
            next_arrival = min(
                p["arrival"] for p in procs if not done[procs.index(p)]
            )
            gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
            time = next_arrival
            available = [
                p for p in procs
                if p["arrival"] <= time and not done[procs.index(p)]
            ]

        chosen = min(available, key=lambda p: (p["burst"], p["pid"]))
        idx = procs.index(chosen)

        start_time = time
        time += chosen["burst"]
        done[idx] = True

        gantt.append({"pid": chosen["pid"], "start": start_time, "end": time})

        turnaround = time - chosen["arrival"]
        waiting = turnaround - chosen["burst"]
        rt = start_time - chosen["arrival"]

        completed.append({
            "pid":        chosen["pid"],
            "arrival":    chosen["arrival"],
            "burst":      chosen["burst"],
            "priority":   chosen.get("priority", 0),
            "start":      start_time,
            "finish":     time,
            "turnaround": turnaround,
            "waiting":    waiting,
            "response":   rt
        })

    return completed, gantt


def hpf_non_preemptive(processes):
    procs = [p.copy() for p in processes]
    n = len(procs)
    completed = []
    time = 0
    done = [False] * n
    gantt = []

    for _ in range(n):
        available = [
            p for p in procs
            if p["arrival"] <= time and not done[procs.index(p)]
        ]

        if not available:
            next_arrival = min(
                p["arrival"] for p in procs if not done[procs.index(p)]
            )
            gantt.append({"pid": "IDLE", "start": time, "end": next_arrival})
            time = next_arrival
            available = [
                p for p in procs
                if p["arrival"] <= time and not done[procs.index(p)]
            ]

        chosen = max(available, key=lambda p: (p["priority"], -p["pid"]))
        idx = procs.index(chosen)

        start_time = time
        time += chosen["burst"]
        done[idx] = True

        gantt.append({"pid": chosen["pid"], "start": start_time, "end": time})

        turnaround = time - chosen["arrival"]
        waiting = turnaround - chosen["burst"]
        rt = start_time - chosen["arrival"]

        completed.append({
            "pid":        chosen["pid"],
            "arrival":    chosen["arrival"],
            "burst":      chosen["burst"],
            "priority":   chosen["priority"],
            "start":      start_time,
            "finish":     time,
            "turnaround": turnaround,
            "waiting":    waiting,
            "response":   rt
        })

    return completed, gantt


def round_robin(processes, quantum):
    procs = [
        {**p, "remaining": p["burst"], "first_start": -1, "finish": -1}
        for p in sorted(processes, key=lambda x: (x["arrival"], x["pid"]))
    ]
    n = len(procs)
    time = 0.0
    gantt = []
    queue = deque()
    completed_count = 0
    in_queue = [False] * n

    i = 0
    while i < n and procs[i]["arrival"] <= time:
        queue.append(i)
        in_queue[i] = True
        i += 1

    while completed_count < n:
        if not queue:
            next_arr = min(p["arrival"] for p in procs if p["remaining"] > 0)
            gantt.append({"pid": "IDLE", "start": time, "end": next_arr})
            time = next_arr
            while i < n and procs[i]["arrival"] <= time:
                queue.append(i)
                in_queue[i] = True
                i += 1
            continue

        idx = queue.popleft()
        in_queue[idx] = False
        p = procs[idx]

        if p["first_start"] == -1:
            p["first_start"] = time

        run = min(quantum, p["remaining"])
        gantt.append({"pid": p["pid"], "start": time, "end": time + run})
        time += run
        p["remaining"] -= run
        p["remaining"] = round(p["remaining"], 10)

        while i < n and procs[i]["arrival"] <= time:
            queue.append(i)
            in_queue[i] = True
            i += 1

        if p["remaining"] > 0:
            queue.append(idx)
            in_queue[idx] = True
        else:
            p["finish"] = time
            completed_count += 1

    results = []
    for p in procs:
        tat = p["finish"] - p["arrival"]
        wt = tat - p["burst"]
        rt = p["first_start"] - p["arrival"]
        results.append({
            "pid":        p["pid"],
            "arrival":    p["arrival"],
            "burst":      p["burst"],
            "priority":   p.get("priority", 0),
            "start":      p["first_start"],
            "finish":     p["finish"],
            "turnaround": tat,
            "waiting":    wt,
            "response":   rt
        })
    return results, gantt


def multilevel_queue(processes, quantum):
    q1_procs = [p for p in processes if p["priority"] >= 5]
    q2_procs = [p for p in processes if p["priority"] < 5]

    q1_res, q1_gantt = round_robin(q1_procs, quantum) if q1_procs else ([], [])

    offset_time = q1_gantt[-1]["end"] if q1_gantt else 0

    for p in q2_procs:
        if p["arrival"] < offset_time:
            p["original_arrival"] = p["arrival"]
            p["arrival"] = offset_time

    q2_res, q2_gantt = fcfs(q2_procs) if q2_procs else ([], [])

    adjusted_q2_gantt = []
    for g in q2_gantt:
        if g["end"] <= offset_time:
            continue
        new_g = g.copy()
        if new_g["start"] < offset_time:
            new_g["start"] = offset_time
        adjusted_q2_gantt.append(new_g)

    for p in q2_res:
        if "original_arrival" in p:
            p["arrival"] = p["original_arrival"]
            p["turnaround"] = p["finish"] - p["arrival"]
            p["waiting"] = p["turnaround"] - p["burst"]
            p["response"] = p["start"] - p["arrival"]

    completed = q1_res + q2_res
    gantt = q1_gantt + adjusted_q2_gantt

    merged_gantt = []
    for g in gantt:
        if merged_gantt and merged_gantt[-1]["pid"] == "IDLE" and g["pid"] == "IDLE":
            merged_gantt[-1]["end"] = g["end"]
        else:
            merged_gantt.append(g)

    return completed, merged_gantt


class SchedulerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ECU - OS Scheduler Project (6 Members)")
        self.geometry("1100x750")
        self.configure(bg="#1e1e1e")

        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TFrame", background="#1e1e1e")
        self.style.configure("TLabel", background="#1e1e1e",
                             foreground="white", font=("Segoe UI", 11))
        self.style.configure("Header.TLabel", font=(
            "Segoe UI", 16, "bold"), foreground="#00bcd4")
        self.style.configure("TButton", background="#333333", foreground="white", font=(
            "Segoe UI", 10, "bold"), borderwidth=1)
        self.style.map("TButton", background=[("active", "#00bcd4")])
        self.style.configure("Treeview", background="#2b2b2b",
                             foreground="white", fieldbackground="#2b2b2b", rowheight=25)
        self.style.configure("Treeview.Heading", background="#333333",
                             foreground="#00bcd4", font=("Segoe UI", 10, "bold"))

        self.current_algo = "FCFS"
        self.process_entries = []

        self.setup_ui()

    def setup_ui(self):
        sidebar = ttk.Frame(self, width=200)
        sidebar.pack(side="left", fill="y", padx=10, pady=10)

        ttk.Label(sidebar, text="Algorithms",
                  style="Header.TLabel").pack(pady=20)

        algos = ["FCFS", "SJF (Non-Pre)", "HPF",
                 "Round Robin", "Multilevel Queue"]
        for algo in algos:
            btn = ttk.Button(sidebar, text=algo,
                             command=lambda a=algo: self.switch_algo(a))
            btn.pack(fill="x", pady=5, ipady=5)

        self.main_frame = ttk.Frame(self)
        self.main_frame.pack(side="right", fill="both",
                             expand=True, padx=10, pady=10)

        self.lbl_title = ttk.Label(
            self.main_frame, text=f"Currently Selected: {self.current_algo}", style="Header.TLabel", foreground="#e91e63")
        self.lbl_title.pack(anchor="w", pady=(0, 10))

        control_frame = ttk.Frame(self.main_frame)
        control_frame.pack(fill="x", pady=5)

        ttk.Label(control_frame, text="Processes (N):").grid(
            row=0, column=0, padx=5, pady=5)
        self.ent_n = ttk.Entry(control_frame, width=5)
        self.ent_n.insert(0, "4")
        self.ent_n.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(control_frame, text="Quantum:").grid(
            row=0, column=2, padx=5, pady=5)
        self.ent_q = ttk.Entry(control_frame, width=5)
        self.ent_q.insert(0, "4")
        self.ent_q.grid(row=0, column=3, padx=5, pady=5)

        ttk.Button(control_frame, text="Set Rows",
                   command=self.generate_rows).grid(row=0, column=4, padx=10)
        ttk.Button(control_frame, text="🎲 Randomize Data",
                   command=self.randomize_data).grid(row=0, column=5, padx=10)

        self.table_frame = tk.Frame(self.main_frame, bg="#1e1e1e")
        self.table_frame.pack(fill="x", pady=10)
        self.generate_rows()

        ttk.Button(self.main_frame, text="▶ RUN SCHEDULER",
                   command=self.run_scheduler).pack(pady=10, ipady=5, fill="x")

        ttk.Label(self.main_frame, text="Gantt Chart:",
                  style="Header.TLabel", foreground="#4caf50").pack(anchor="w")
        self.canvas = tk.Canvas(
            self.main_frame, height=100, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(fill="x", pady=5)

        ttk.Label(self.main_frame, text="Process Results & Analysis:",
                  style="Header.TLabel", foreground="#4caf50").pack(anchor="w", pady=(10, 0))

        cols = ("PID", "Arrival", "Burst", "Priority",
                "Start", "Finish", "TAT", "WT", "RT")
        self.tree = ttk.Treeview(
            self.main_frame, columns=cols, show="headings", height=8)
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=55, anchor="center")
        self.tree.pack(fill="x", pady=5)

        self.lbl_analysis = ttk.Label(self.main_frame, text="", font=(
            "Segoe UI", 11, "italic"), foreground="#ffeb3b")
        self.lbl_analysis.pack(anchor="w", pady=5)

    def switch_algo(self, algo):
        self.current_algo = algo
        self.lbl_title.config(text=f"Currently Selected: {self.current_algo}")

    def generate_rows(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()

        try:
            n = int(self.ent_n.get())
        except:
            return

        self.process_entries = []
        headers = ["PID", "Arrival Time", "Burst Time", "Priority (HPF/MLQ)"]
        for i, h in enumerate(headers):
            tk.Label(self.table_frame, text=h, bg="#333333", fg="white", font=(
                "Segoe UI", 10, "bold"), width=15).grid(row=0, column=i, padx=2, pady=2)

        for i in range(1, n + 1):
            tk.Label(self.table_frame, text=f"P{i}", bg="#2b2b2b", fg="#00bcd4", font=(
                "Segoe UI", 10, "bold")).grid(row=i, column=0, pady=2)

            ent_arr = tk.Entry(self.table_frame, width=10,
                               bg="#444444", fg="white", insertbackground="white")
            ent_arr.grid(row=i, column=1, pady=2)
            ent_arr.insert(0, "0")

            ent_burst = tk.Entry(
                self.table_frame, width=10, bg="#444444", fg="white", insertbackground="white")
            ent_burst.grid(row=i, column=2, pady=2)
            ent_burst.insert(0, "5")

            ent_pri = tk.Entry(self.table_frame, width=10,
                               bg="#444444", fg="white", insertbackground="white")
            ent_pri.grid(row=i, column=3, pady=2)
            ent_pri.insert(0, "1")

            self.process_entries.append(
                {"pid": i, "arr": ent_arr, "burst": ent_burst, "pri": ent_pri})

    def randomize_data(self):
        def get_poisson(lam):
            L = math.exp(-lam)
            k = 0
            p = 1.0
            while p > L:
                k += 1
                p *= random.random()
            return k - 1

        for entry in self.process_entries:
            arr = max(0, round(random.gauss(8.5, 1.4), 1))
            burst = max(1, round(random.gauss(10, 5.3), 1))
            pri = max(1, get_poisson(7.9))

            entry["arr"].delete(0, tk.END)
            entry["arr"].insert(0, str(arr))

            entry["burst"].delete(0, tk.END)
            entry["burst"].insert(0, str(burst))

            entry["pri"].delete(0, tk.END)
            entry["pri"].insert(0, str(pri))

    def run_scheduler(self):
        processes = []
        try:
            quantum = float(self.ent_q.get())
            for entry in self.process_entries:
                p = {
                    "pid": entry["pid"],
                    "arrival": float(entry["arr"].get()),
                    "burst": float(entry["burst"].get()),
                    "priority": int(entry["pri"].get())
                }
                processes.append(p)
        except ValueError:
            messagebox.showerror(
                "Input Error", "Please ensure all table inputs and Quantum are valid numbers.")
            return

        if not processes:
            return

        if self.current_algo == "FCFS":
            completed, gantt = fcfs(processes)
        elif self.current_algo == "SJF (Non-Pre)":
            completed, gantt = sjf_non_preemptive(processes)
        elif self.current_algo == "HPF":
            completed, gantt = hpf_non_preemptive(processes)
        elif self.current_algo == "Round Robin":
            completed, gantt = round_robin(processes, quantum)
        elif self.current_algo == "Multilevel Queue":
            completed, gantt = multilevel_queue(processes, quantum)

        self.draw_gantt(gantt)
        self.populate_table(completed)

    def draw_gantt(self, gantt):
        self.canvas.delete("all")
        if not gantt:
            return

        width = self.canvas.winfo_width()
        height = 60
        y_offset = 20

        total_time = gantt[-1]["end"]
        if total_time == 0:
            return

        colors = ["#2196f3", "#00bcd4", "#e91e63", "#ffeb3b",
                  "#f44336", "#4caf50", "#9c27b0", "#ff9800"]
        scale = (width - 40) / total_time

        for g in gantt:
            x1 = 20 + g["start"] * scale
            x2 = 20 + g["end"] * scale

            if g["pid"] == "IDLE":
                bg = "#111111"
                text = "IDLE"
                fg = "#777777"
            else:
                bg = colors[(g["pid"] - 1) % len(colors)]
                text = f"P{g['pid']}"
                fg = "black" if bg in ["#ffeb3b", "#00bcd4"] else "white"

            self.canvas.create_rectangle(
                x1, y_offset, x2, y_offset + height, fill=bg, outline="white")
            self.canvas.create_text(
                (x1 + x2) / 2, y_offset + height / 2, text=text, fill=fg, font=("Segoe UI", 10, "bold"))
            self.canvas.create_text(
                x1, y_offset + height + 10, text=f"{g['start']:.1f}", fill="white", font=("Segoe UI", 8))

        self.canvas.create_text(20 + total_time * scale, y_offset + height +
                                10, text=f"{total_time:.1f}", fill="white", font=("Segoe UI", 8))

    def populate_table(self, completed):
        for row in self.tree.get_children():
            self.tree.delete(row)

        total_tat = 0
        total_wt = 0
        total_rt = 0

        for p in sorted(completed, key=lambda x: x["pid"]):
            self.tree.insert("", "end", values=(
                f"P{p['pid']}", f"{p['arrival']:.1f}", f"{p['burst']:.1f}",
                p.get('priority',
                      '-'), f"{p['start']:.1f}", f"{p['finish']:.1f}",
                f"{p['turnaround']:.1f}", f"{p['waiting']:.1f}", f"{p['response']:.1f}"
            ))
            total_tat += p["turnaround"]
            total_wt += p["waiting"]
            total_rt += p["response"]

        n = len(completed)
        avg_tat = total_tat / n
        avg_wt = total_wt / n
        avg_rt = total_rt / n

        analysis_text = f"📊 Averages ➜ Turnaround Time: {avg_tat:.2f}  |  Waiting Time: {avg_wt:.2f}  |  Response Time: {avg_rt:.2f}\n"

        if avg_wt < 5:
            analysis_text += "💡 Conclusion: Excellent performance. Processes are experiencing minimal delays."
        elif avg_wt < 15:
            analysis_text += "💡 Conclusion: Acceptable performance. Consider tweaking quantum or priorities if delays increase."
        else:
            analysis_text += "💡 Conclusion: High wait times detected. FCFS or unoptimized queues might be causing the convoy effect."

        self.lbl_analysis.config(text=analysis_text)


if __name__ == "__main__":
    app = SchedulerGUI()
    app.update()
    app.mainloop()
