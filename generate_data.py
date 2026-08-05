"""
Generates synthetic student profiles so the app has data to demo matching
against immediately. Run once: `python generate_data.py`
"""
import random
from db import init_db, add_student, student_count, FACTORS

random.seed(42)

FIRST_NAMES = [
    "Aarav", "Vihaan", "Ishaan", "Rohan", "Kabir", "Arjun", "Dev", "Karan",
    "Rahul", "Aditya", "Priya", "Ananya", "Diya", "Sneha", "Kavya", "Riya",
    "Neha", "Isha", "Meera", "Tanya", "Aryan", "Yash", "Nikhil", "Varun",
    "Sanya", "Pooja", "Simran", "Anika", "Zara", "Naina",
]

STATES = ["Karnataka", "Maharashtra", "Delhi", "Tamil Nadu", "Kerala",
          "West Bengal", "Punjab", "Rajasthan", "Gujarat", "UP"]

GENDERS = ["Male", "Female"]
BLOCKS = ["Block A", "Block B", "Block C"]
BUDGETS = ["Low (< ₹5k/mo)", "Medium (₹5k-9k/mo)", "High (> ₹9k/mo)"]


def random_profile(name):
    weights = {f: random.randint(1, 5) for f in FACTORS}
    return {
        "name": name,
        "gender": random.choice(GENDERS),
        "hostel_block": random.choice(BLOCKS),
        "budget_range": random.choice(BUDGETS),
        "sleep_schedule": random.choice(["Early Riser", "Night Owl"]),
        "cleanliness": random.randint(1, 5),
        "food_habit": random.choice(["Vegetarian", "Non-Vegetarian"]),
        "cooks_at_home": random.choice(["Yes", "No"]),
        "study_style": random.choice(["Silent", "Background Noise/Music"]),
        "study_time": random.choice(["Early Studier", "Night Studier"]),
        "noise_tolerance": random.randint(1, 5),
        "guest_frequency": random.randint(1, 5),
        "smoking": random.choices(["No", "Yes"], weights=[85, 15])[0],
        "home_state": random.choice(STATES),
        "weights": weights,
    }


def main():
    init_db()
    if student_count() > 0:
        print(f"DB already has {student_count()} students. Skipping generation. "
              f"Delete hostel_matcher.db to regenerate.")
        return
    names_used = set()
    count = 0
    while count < 36:
        name = random.choice(FIRST_NAMES)
        suffix = random.randint(1, 99)
        full_name = f"{name} #{suffix}"
        if full_name in names_used:
            continue
        names_used.add(full_name)
        add_student(random_profile(full_name))
        count += 1
    print(f"Inserted {count} synthetic student profiles into hostel_matcher.db")


if __name__ == "__main__":
    main()
