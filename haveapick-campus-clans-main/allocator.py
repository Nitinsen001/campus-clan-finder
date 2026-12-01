import pandas as pd
import numpy as np
import random
from typing import List, Dict, Tuple, Optional

DEFAULT_CLANS = [
    {"name": "Phoenix (Agni)", "color": "#FF4B4B", "icon": "🔥", "badge": "Fire & Passion"},
    {"name": "Poseidon (Jal)", "color": "#1E88E5", "icon": "🌊", "badge": "Wisdom & Flow"},
    {"name": "Titans (Prithvi)", "color": "#43A047", "icon": "🛡️", "badge": "Strength & Resilience"},
    {"name": "Valiant (Vayu)", "color": "#FB8C00", "icon": "⚡", "badge": "Speed & Innovation"},
]

def allocate_clans_balanced(
    df: pd.DataFrame,
    enrollment_col: str,
    dept_col: Optional[str] = None,
    clan_names: Optional[List[str]] = None,
    seed: Optional[int] = 42
) -> pd.DataFrame:
    """
    Equally and fairly divides members into 4 clans.
    If dept_col is provided, ensures stratified round-robin allocation
    so that every department has an equal representation across all 4 clans.
    """
    if clan_names is None or len(clan_names) != 4:
        clan_names = [c["name"] for c in DEFAULT_CLANS]

    df_result = df.copy()
    num_clans = 4

    # Set random seed if provided for reproducible shuffling
    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)

    clan_assignments = [None] * len(df_result)

    if dept_col and dept_col in df_result.columns:
        # Department-wise balanced allocation
        # We maintain a global pointer or round-robin offset to ensure overall balance
        offset = 0
        # Group indices by department
        dept_groups = {}
        for idx, dept in enumerate(df_result[dept_col]):
            dept_name = str(dept).strip()
            if dept_name not in dept_groups:
                dept_groups[dept_name] = []
            dept_groups[dept_name].append(idx)

        # For each department, shuffle the members and assign round-robin
        for dept_name, indices in dept_groups.items():
            shuffled_indices = indices.copy()
            np.random.shuffle(shuffled_indices)
            for i, original_idx in enumerate(shuffled_indices):
                assigned_clan = clan_names[(offset + i) % num_clans]
                clan_assignments[original_idx] = assigned_clan
            # Shift the offset by remainder so the next department continues evenly
            offset = (offset + len(shuffled_indices)) % num_clans
    else:
        # Simple balanced random allocation across all members
        all_indices = list(range(len(df_result)))
        np.random.shuffle(all_indices)
        for i, original_idx in enumerate(all_indices):
            assigned_clan = clan_names[i % num_clans]
            clan_assignments[original_idx] = assigned_clan

    df_result["Clan"] = clan_assignments
    return df_result


def generate_sample_data(num_students: int = 120) -> pd.DataFrame:
    """
    Generates a realistic sample dataset of college students from multiple departments.
    """
    departments = [
        ("Computer Science & Engineering", "CS"),
        ("Electronics & Communication", "EC"),
        ("Mechanical Engineering", "ME"),
        ("Civil Engineering", "CE"),
        ("Information Technology", "IT"),
        ("Electrical Engineering", "EE"),
    ]

    first_names = [
        "Aarav", "Aditi", "Ananya", "Aryan", "Chinmay", "Dev", "Divya", "Ishaan",
        "Kavya", "Manish", "Neha", "Pooja", "Rahul", "Riya", "Rohan", "Sakshi",
        "Siddharth", "Sneha", "Tanmay", "Varun", "Vikas", "Yash", "Priya", "Amit"
    ]
    last_names = [
        "Sharma", "Verma", "Joshi", "Patel", "Singh", "Kumar", "Gupta", "Mishra",
        "Pandey", "Mehta", "Shah", "Reddy", "Nair", "Iyer", "Chauhan", "Yadav"
    ]

    records = []
    counter = 1
    for dept_full, dept_code in departments:
        # about 20 students per department
        dept_count = num_students // len(departments)
        for _ in range(dept_count):
            fn = random.choice(first_names)
            ln = random.choice(last_names)
            name = f"{fn} {ln}"
            roll = f"0101{dept_code}231{counter:03d}"
            counter += 1
            records.append({
                "Enrollment_No": roll,
                "Name": name,
                "Department": dept_full,
                "Year": random.choice(["2nd Year", "3rd Year", "4th Year"]),
            })

    return pd.DataFrame(records)
