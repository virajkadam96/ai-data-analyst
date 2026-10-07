import csv
import random
from datetime import datetime, timedelta

def generate_ecommerce_data(filename="datasets/ecommerce_sales.csv", n_rows=600):
    random.seed(42)
    categories = {
        "Technology": ["Phones", "Laptops", "Accessories", "Printers"],
        "Furniture": ["Chairs", "Tables", "Bookcases", "Furnishings"],
        "Office Supplies": ["Binders", "Paper", "Storage", "Art", "Appliances"]
    }
    segments = ["Consumer", "Corporate", "Home Office"]
    regions = ["North", "South", "East", "West"]
    payment_modes = ["Credit Card", "UPI", "Net Banking", "Cash on Delivery"]
    start_date = datetime(2023, 1, 1)

    headers = [
        "Order_ID", "Order_Date", "Customer_ID", "Segment", "Region",
        "Category", "Sub_Category", "Sales", "Quantity", "Discount", "Profit", "Payment_Mode"
    ]

    rows = []
    for i in range(1, n_rows + 1):
        order_id = f"ORD-{2023000 + i}"
        days_offset = random.randint(0, 720)
        order_date = (start_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
        cust_id = f"CUST-{random.randint(101, 250)}"
        segment = random.choice(segments)
        region = random.choice(regions)
        cat = random.choice(list(categories.keys()))
        sub_cat = random.choice(categories[cat])
        
        # Realistic sales pricing
        if cat == "Technology":
            base_price = random.uniform(200.0, 1500.0)
        elif cat == "Furniture":
            base_price = random.uniform(80.0, 600.0)
        else:
            base_price = random.uniform(10.0, 150.0)
            
        qty = random.randint(1, 8)
        sales = round(base_price * qty, 2)
        discount = random.choice([0.0, 0.05, 0.1, 0.15, 0.2, 0.3])
        profit_margin = random.uniform(-0.15, 0.35) - (discount * 0.5)
        profit = round(sales * profit_margin, 2)
        payment = random.choice(payment_modes)

        # Inject some realistic dirty data for data analyst testing
        # 1. Occasional missing values (~3%)
        if i in [15, 42, 88, 125, 230, 310, 412]:
            payment = ""  # Missing payment
        if i in [23, 105, 290]:
            sub_cat = ""  # Missing sub_cat
        if i in [54, 189]:
            segment = ""  # Missing segment

        # 2. Outlier
        if i == 50:
            sales = 18500.0  # huge outlier
            profit = 4200.0

        rows.append([
            order_id, order_date, cust_id, segment, region,
            cat, sub_cat, sales, qty, discount, profit, payment
        ])

    # Inject 5 duplicate rows
    duplicates = [rows[10], rows[45], rows[99], rows[150], rows[220]]
    rows.extend(duplicates)

    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"Generated {len(rows)} rows in {filename}")

def generate_employee_data(filename="datasets/employee_attrition.csv", n_rows=400):
    random.seed(123)
    departments = ["Sales", "Research & Development", "Human Resources"]
    roles = {
        "Sales": ["Sales Executive", "Sales Representative", "Manager"],
        "Research & Development": ["Research Scientist", "Software Engineer", "Laboratory Technician", "Research Director"],
        "Human Resources": ["HR Specialist", "HR Manager"]
    }
    work_life = [1, 2, 3, 4]  # 1: Bad, 4: Best
    
    headers = [
        "Employee_ID", "Age", "Department", "Job_Role", "Monthly_Income",
        "Years_At_Company", "Work_Life_Balance", "OverTime", "Performance_Rating", "Attrition"
    ]

    rows = []
    for i in range(1, n_rows + 1):
        emp_id = f"EMP-{1000 + i}"
        age = random.randint(22, 58)
        dept = random.choice(departments)
        role = random.choice(roles[dept])
        
        years = min(random.randint(0, 15), age - 21)
        base_salary = 3000 + (years * 600) + (random.randint(-500, 2500))
        if "Director" in role or "Manager" in role:
            base_salary += 5000
        monthly_income = max(2500, base_salary)
        
        wlb = random.choice(work_life)
        overtime = random.choice(["Yes", "No"])
        perf = random.choice([2, 3, 3, 3, 4])
        
        # Attrition probability higher if low pay, overtime, low wlb
        attr_score = (1 if overtime == "Yes" else 0) + (4 - wlb) + (1 if monthly_income < 4500 else 0)
        attrition = "Yes" if attr_score >= 3 and random.random() < 0.6 else "No"

        # Occasional missing values
        if i in [12, 67, 180]:
            monthly_income = ""
        if i in [45, 99]:
            dept = ""

        rows.append([
            emp_id, age, dept, role, monthly_income,
            years, wlb, overtime, perf, attrition
        ])

    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"Generated {len(rows)} rows in {filename}")

if __name__ == "__main__":
    generate_ecommerce_data()
    generate_employee_data()
