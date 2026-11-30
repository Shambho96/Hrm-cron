# HRM-Crons

Scheduled report automation & custom client cron workers for **DeskFloow HRM**, orchestrated internally via **Cronicle** (`https://cronicle.deskfloow.in`).

## Structure

```text
HRM-Crons/
├── Utils/                    # Shared DB, Resend Email, WhatsApp, S3, Logging
├── report_automation/        # Master scheduled report runner (--frequency DAILY|WEEKLY|MONTHLY)
├── custom_reports/           # Bespoke per-client SQL reports
├── .env.example
└── requirements.txt
```

## Local Run

```bash
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

python report_automation/main.py --frequency DAILY
```

## Cronicle Master Events (`https://cronicle.deskfloow.in`)

| Event | Schedule (IST) | Command |
| :--- | :--- | :--- |
| `HRM Daily Reports` | `09:00` every day | `/opt/HRM-Crons/.venv/bin/python /opt/HRM-Crons/report_automation/main.py --frequency DAILY` |
| `HRM Weekly Reports` | `09:00` every Monday | `/opt/HRM-Crons/.venv/bin/python /opt/HRM-Crons/report_automation/main.py --frequency WEEKLY` |
| `HRM Monthly Reports` | `09:00` on the 1st | `/opt/HRM-Crons/.venv/bin/python /opt/HRM-Crons/report_automation/main.py --frequency MONTHLY` |
