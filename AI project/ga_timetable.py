import random


def parse_instance(filename):
    data = {
        "name": "", "courses": [], "rooms": [],
        "curricula": {}, "unavailability": set(),
        "days": 0, "periods_per_day": 0,
    }

    with open(filename) as f:
        lines = [l.strip() for l in f if l.strip()]

    section = None
    for line in lines:
        if line == "END.":
            break

        if line.startswith("Name:"):
            data["name"] = line.split(":",1)[1].strip(); continue
        if line.startswith("Days:"):
            data["days"] = int(line.split(":",1)[1].strip()); continue
        if line.startswith("Periods_per_day:"):
            data["periods_per_day"] = int(line.split(":",1)[1].strip()); continue
        if line.startswith(("Courses:","Rooms:","Curricula:","Constraints:")):
            continue

        if line == "COURSES:":                       section = "courses";  continue
        if line == "ROOMS:":                         section = "rooms";    continue
        if line == "CURRICULA:":                     section = "curricula";continue
        if line == "UNAVAILABILITY_CONSTRAINTS:":    section = "unavail";  continue

        parts = line.split()

        if section == "courses":
            cid, teacher, lectures, min_days, students = parts
            data["courses"].append({
                "id": cid, "teacher": teacher,
                "lectures": int(lectures),
                "min_days": int(min_days),
                "students": int(students),
            })

        elif section == "rooms":
            rid, cap = parts
            data["rooms"].append({"id": rid, "capacity": int(cap)})

        elif section == "curricula":
            qid = parts[0]
            members = parts[2:]
            data["curricula"][qid] = members

        elif section == "unavail":
            cid, day, period = parts
            data["unavailability"].add((cid, int(day), int(period)))

    return data


def random_slot(course_id, data):
    for _ in range(100):
        d = random.randint(0, data["days"] - 1)
        p = random.randint(0, data["periods_per_day"] - 1)
        r = random.choice(data["rooms"])["id"]
        if (course_id, d, p) not in data["unavailability"]:
            return d, p, r
    return 0, 0, data["rooms"][0]["id"]


def create_chromosome(data):
    genes = []
    for c in data["courses"]:
        for _ in range(c["lectures"]):
            genes.append((c["id"],) + random_slot(c["id"], data))
    return genes


def repair(chromosome, data):
    teacher_map  = {c["id"]: c["teacher"] for c in data["courses"]}

    new_chrom = []
    used_teacher = {}
    used_room = {}
    used_curr = {}

    for cid, d, p, r in chromosome:

        for _ in range(50):
            key = (d, p)
            teacher = teacher_map[cid]
            conflict = False

            if (cid, d, p) in data["unavailability"]:
                conflict = True

            if teacher in used_teacher.get(key, set()):
                conflict = True

            if r in used_room.get(key, set()):
                conflict = True

            for qid, members in data["curricula"].items():
                if cid in members:
                    if qid in used_curr.get(key, set()):
                        conflict = True

            if not conflict:
                break

            d = random.randint(0, data["days"] - 1)
            p = random.randint(0, data["periods_per_day"] - 1)
            r = random.choice(data["rooms"])["id"]

        key = (d, p)
        used_teacher.setdefault(key, set()).add(teacher)
        used_room.setdefault(key, set()).add(r)

        for qid, members in data["curricula"].items():
            if cid in members:
                used_curr.setdefault(key, set()).add(qid)

        new_chrom.append((cid, d, p, r))

    return new_chrom


def evaluate(chromosome, data):
    hard = 0
    soft = 0

    teacher_map  = {c["id"]: c["teacher"]  for c in data["courses"]}
    students_map = {c["id"]: c["students"] for c in data["courses"]}
    min_days_map = {c["id"]: c["min_days"] for c in data["courses"]}
    room_cap     = {r["id"]: r["capacity"] for r in data["rooms"]}

    slot_teachers  = {}
    slot_rooms     = {}
    slot_curricula = {}
    course_days    = {}

    for cid, d, p, r in chromosome:
        key = (d, p)

        if (cid, d, p) in data["unavailability"]:
            hard += 1

        if room_cap[r] < students_map[cid]:
            soft += 1

        slot_teachers.setdefault(key, []).append(teacher_map[cid])
        slot_rooms.setdefault(key, []).append(r)
        course_days.setdefault(cid, set()).add(d)

        for qid, members in data["curricula"].items():
            if cid in members:
                slot_curricula.setdefault(key, []).append(qid)

    for teachers in slot_teachers.values():
        for t in set(teachers):
            if teachers.count(t) > 1:
                hard += teachers.count(t) - 1

    for rooms in slot_rooms.values():
        for r in set(rooms):
            if rooms.count(r) > 1:
                hard += rooms.count(r) - 1

    for cur_list in slot_curricula.values():
        for q in set(cur_list):
            if cur_list.count(q) > 1:
                hard += cur_list.count(q) - 1

    for cid, min_d in min_days_map.items():
        if len(course_days.get(cid, set())) < min_d:
            soft += min_d - len(course_days.get(cid, set()))

    return hard, soft


def fitness(chromosome, data):
    h, s = evaluate(chromosome, data)
    if h > 0:
        return -1000000 - h
    return -s


def select(population, fitnesses):
    a, b = random.sample(range(len(population)), 2)
    return population[a] if fitnesses[a] > fitnesses[b] else population[b]


def crossover(p1, p2):
    point = random.randint(1, len(p1) - 1)
    return p1[:point] + p2[point:]


def mutate(chromosome, data, rate=0.05):
    return [
        (cid,) + random_slot(cid, data) if random.random() < rate else (cid, d, p, r)
        for cid, d, p, r in chromosome
    ]


def run_ga(data, pop_size=50, generations=300, mutation_rate=0.05):
    print(f"Instance : {data['name']}")
    print(f"Courses  : {len(data['courses'])}  Rooms: {len(data['rooms'])}")
    print(f"Days     : {data['days']}  Periods/day: {data['periods_per_day']}")
    print(f"Running GA — pop={pop_size}, gens={generations}, mutation={mutation_rate}\n")

    population = [repair(create_chromosome(data), data) for _ in range(pop_size)]

    best_chromosome = None
    best_fit = float("-inf")
    fitness_history=[]

    for gen in range(generations):
        fitnesses = [fitness(c, data) for c in population]

        gen_best = max(range(pop_size), key=lambda i: fitnesses[i])
        if fitnesses[gen_best] > best_fit:
            best_fit = fitnesses[gen_best]
            best_chromosome = population[gen_best]

        if gen % 50 == 0:
            h, s = evaluate(best_chromosome, data)
            print(f"  Gen {gen:4d} | penalty = {-best_fit:5.0f}  (HC={h}, SC={s})")

        next_pop = [best_chromosome]

        while len(next_pop) < pop_size:
            child = crossover(select(population, fitnesses), select(population, fitnesses))
            child = mutate(child, data, mutation_rate)
            child = repair(child, data)
            next_pop.append(child)

        population = next_pop

    return best_chromosome


def print_timetable(chromosome, data):
    grid = {}
    for cid, d, p, r in chromosome:
        grid.setdefault((d, p), []).append(f"{cid}({r})")

    print("\n=== Best Timetable ===")
    print(f"{'':10}" + "".join(f"Day {d:<18}" for d in range(data["days"])))
    for p in range(data["periods_per_day"]):
        row = f"Period {p+1:<3} "
        for d in range(data["days"]):
            cell = ", ".join(grid.get((d, p), ["-"]))
            row += f"{cell:22}"
        print(row)

    h, s = evaluate(chromosome, data)
    print(f"\nViolations — Hard: {h}, Soft: {s}")
    print("All hard constraints satisfied!" if h == 0 else "Warning: hard constraints still violated.")


if __name__ == "__main__":
    import sys
    filename = sys.argv[1] if len(sys.argv) > 1 else "fis0506-1.ctt"
    data = parse_instance(filename)
    best = run_ga(data, pop_size=50, generations=300, mutation_rate=0.05)
    print_timetable(best, data)
