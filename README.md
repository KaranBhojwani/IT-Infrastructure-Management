---

# IT Infrastructure Management Software

Project ID: P03
Course: UE23CS341A
Academic Year: 2025
Semester: 5th Sem
Campus: RR
Branch: CSE
Section: E
Team: MONKS

---

## 📋 Project Description

This project focuses on managing IT infrastructure within an organization—including hardware assets, software assets, license tracking, compliance checks, and user role management.
It was developed as part of the UE23CS341A course at PES University.

The system helps ensure:

* Proper tracking of company assets
* Installation of licensed software only
* License expiry alerts
* Compliance scanning
* Role-based dashboards for Admins and Employees

---

## 🧑‍💻 Development Team (MONKS)

* [@kShaman771](https://github.com/kShaman771) — Scrum Master
* [@Nandini-Inuguru](https://github.com/Nandini-Inuguru) — Developer
* [@KaranBhojwani](https://github.com/KaranBhojwani) — Developer
* [@Mani200601](https://github.com/Mani200601) — Developer

---

## 👨‍🏫 Teaching Assistants

* [@RakshithKakunje9](https://github.com/RakshithKakunje9)
* [@Thaman-N](https://github.com/Thaman-N)
* [@v-s-v-i-s-h-w-a-s](https://github.com/v-s-v-i-s-h-w-a-s)

---

## 👨‍⚖ Faculty Supervisor

* [@rbanginwar](https://github.com/rbanginwar)

---

## 🚀 Getting Started

### *Prerequisites*

Ensure you have the following installed:

* *Python 3.11* (or 3.10/3.12)
* *git*
* *PowerShell / Terminal*
* *MySQL Server* (for database)

---

### *Installation*

#### 1️⃣ Clone the repository

powershell
git clone https://github.com/pestechnology/PESU_RR_CSE_E_P03_IT_infrastructure_management_software_MONKS.git
cd PESU_RR_CSE_E_P03_IT_infrastructure_management_software_MONKS


---

#### 2️⃣ Create & activate a virtual environment (recommended)

powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1


---

#### 3️⃣ Install required dependencies

powershell
python -m pip install --upgrade pip
pip install -r requirements.txt


---

### *Run the application*

powershell
python app.py


Your application runs at:
👉 [http://127.0.0.1:5000/](http://127.0.0.1:5000/)

---

## 📁 Project Structure (Updated & Accurate)


PESU_RR_CSE_E_P03_IT_infrastructure_management_software_MONKS/
│
├── app.py                       # Main Flask app
├── db_config.py                 # MySQL DB connection
├── init_itim.sql                # Database schema + seed data
├── requirements.txt             # Python dependencies
│
├── models/
│   ├── licensing.py             # DB operations for licenses
│   ├── notifications.py         # Expiry notifications
│
├── utils/
│   ├── compliance.py            # Compliance scan logic
│   ├── notify.py                # Notification helpers
│
├── templates/                   # HTML Templates
│   ├── login.html
│   ├── manage_assets.html
│   ├── manage_licenses.html
│   ├── add_asset.html
│   ├── add_license.html
│   ├── update_asset.html
│   ├── edit_license.html
│   ├── compliance_report.html
│   └── admin_dashboard.html
│
├── static/
│   └── style.css                # CSS
│
├── tests/
│   ├── test_auth.py
│   ├── test_assets.py
│   └── test_licenses.py
│
├── scripts/
│   └── run_local_tests.sh       # Local test runner script
│
├── .github/
│   └── workflows/
│       └── ci_pipeline.yml      # GitHub Actions CI/CD pipeline
│
├── .flake8                      # Flake8 config
├── .pylintrc                    # Pylint config
└── README.md                    # This file


---

## 🛠 Development Guidelines

### *Branching Strategy*

* *main* → Production
* *dev* → Integration / Sprint Work
* *feature/** → Feature development
* *bugfix/** → Hotfixes & patches

---

### *Commit Message Format*

Use Conventional Commits:

* feat: New feature
* fix: Bug fix
* docs: Documentation
* style: Formatting (no logic changes)
* refactor: Code restructure
* test: Testing updates

---

### *Pull Request Workflow*

1. Create feature branch
2. Commit changes
3. Push & create PR into dev
4. Request review
5. Squash & merge

---

## 🧪 Testing

We use *pytest* for unit testing.

Run tests:

powershell
pytest -q


Run tests with coverage:

powershell
pytest --cov=. --cov-report=term-missing


---

## 📄 License

This project is developed solely for educational purposes under PES University's UE23CS341A curriculum.

---

## 📌 Course Info

* Course: UE23CS341A
* Institution: PES University
* Academic Year: 2025
* Semester: 5th Sem

---

## Credits

Team project by **Team MONKS** (UE23CS341A, PES University, 5th semester, 2025): @kShaman771 (Scrum Master), @Nandini-Inuguru, @KaranBhojwani, @Mani200601. Originally developed in the private course repository pestechnology/PESU_RR_CSE_E_P03_IT_infrastructure_management_software_MONKS (dev branch).

Before publishing, a hard-coded database password was removed from the history. To run, set the DB_PASSWORD and SECRET_KEY environment variables.
