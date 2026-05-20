import tkinter as tk
from tkinter import messagebox
import threading
from ga_timetable import run_ga

class SchedulerApp:
    def __init__(self, root):
        self.root = root
        root.title("Timetable Generator")
        root.geometry("800x700")
        self.course_rows = []
        self.build_ui()

    def build_ui(self):
        frame = tk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        tk.Label(frame, text="Days").pack(anchor="w")
        self.days_entry = tk.Entry(frame)
        self.days_entry.insert(0, "2")
        self.days_entry.pack(fill="x")

        tk.Label(frame, text="Periods per Day").pack(anchor="w")
        self.periods_entry = tk.Entry(frame)
        self.periods_entry.insert(0, "2")
        self.periods_entry.pack(fill="x")

        tk.Label(frame, text="Rooms").pack(anchor="w")
        self.rooms_entry = tk.Entry(frame)
        self.rooms_entry.insert(0, "3")
        self.rooms_entry.pack(fill="x")

        tk.Label(frame, text="Courses").pack(anchor="w")

        header = tk.Frame(frame)
        header.pack(fill="x")
        tk.Label(header, text="Course", width=20).grid(row=0, column=0)
        tk.Label(header, text="Lecturer", width=20).grid(row=0, column=1)
        tk.Label(header, text="Sessions", width=10).grid(row=0, column=2)

        self.course_frame = tk.Frame(frame)
        self.course_frame.pack(fill="x")

        self.add_course_row()

        tk.Button(frame, text="Add Course", command=self.add_course_row).pack()
        tk.Button(frame, text="Run", command=self.run_solver).pack()

        tk.Label(frame, text="Curricula (G1: c1 c2)").pack(anchor="w")
        self.curricula_text = tk.Text(frame, height=5)
        self.curricula_text.insert("1.0", "G1: c1 c2\nG2: c3")
        self.curricula_text.pack(fill="x")

        self.output = tk.Text(frame, height=15)
        self.output.pack(fill="both", expand=True)

    def add_course_row(self):
        row = tk.Frame(self.course_frame)
        row.pack(fill="x")

        c = tk.StringVar()
        l = tk.StringVar()
        s = tk.StringVar()

        tk.Entry(row, textvariable=c, width=20).grid(row=0, column=0)
        tk.Entry(row, textvariable=l, width=20).grid(row=0, column=1)
        tk.Entry(row, textvariable=s, width=10).grid(row=0, column=2)

        self.course_rows.append((c, l, s))

    def get_input(self):
        days = int(self.days_entry.get().strip())
        periods = int(self.periods_entry.get().strip())

        rooms = [f"R{i+1}" for i in range(int(self.rooms_entry.get()))]

        timeslots = []
        for d in range(days):
            for p in range(periods):
                timeslots.append((d, p))

        courses = {}
        for c, l, s in self.course_rows:
            cid = c.get().strip()
            if not cid:
                continue
            courses[cid] = {
                "lecturer": l.get().strip(),
                "sessions": int(s.get())
            }

        curricula = {}
        for line in self.curricula_text.get("1.0", "end").splitlines():
            line = line.strip()
            if ":" in line:
                g, cs = line.split(":")
                curricula[g.strip()] = cs.strip().split()

        return rooms, timeslots, courses, curricula, days, periods

    def build_data(self, rooms, timeslots, courses, curricula, days, periods):
        data = {
            "name": "GUI",
            "courses": [],
            "rooms": [{"id": r, "capacity": 50} for r in rooms],
            "curricula": curricula,
            "unavailability": set(),
            "days": days,
            "periods_per_day": periods
        }

        for cid, info in courses.items():
            data["courses"].append({
                "id": cid,
                "teacher": info["lecturer"],
                "lectures": info["sessions"],
                "min_days": 1,
                "students": 10
            })

        return data

    def run_solver(self):
        rooms, timeslots, courses, curricula, days, periods = self.get_input()
        data = self.build_data(rooms, timeslots, courses, curricula, days, periods)

        self.output.delete("1.0", "end")
        self.output.insert("end", "Running...\n")

        def worker():
            best = run_ga(data, pop_size=50, generations=200)
            self.root.after(0, lambda: self.show(best))

        threading.Thread(target=worker).start()

    def show(self, best):
        self.output.insert("end", "\nDONE\n\n")
        for cid, d, p, r in best:
            self.output.insert("end", f"{cid} -> Day {d} Period {p} Room {r}\n")

def main():
    root = tk.Tk()
    SchedulerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
