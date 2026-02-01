# Scheduling the ETL Pipeline

This guide explains how to schedule the **ESUS Notifica ETL** script to run automatically in incremental mode (`--update`).

The script must be executed using the Python interpreter within your virtual environment (`.venv`) to ensure all dependencies are available.

## 🐧 Linux & 🍎 macOS (Cron)

On Unix-based systems, we use `cron` to schedule tasks.

### 1. Identify Absolute Paths
First, find the absolute path to your project directory.
Open a terminal in your project folder and run `pwd`.

Let's assume your project path is:
`/home/user/projects/data_sus/SG_v2`

You will need two paths:
1. **Python Executable**: `/home/user/projects/data_sus/SG_v2/.venv/bin/python`
2. **Main Script**: `/home/user/projects/data_sus/SG_v2/main.py`

### 2. Edit Crontab
Open your crontab config:
```bash
crontab -e
```

### 3. Add the Schedule
Add a new line to the file. For example, to run **every hour**:

```cron
0 * * * * cd /home/user/projects/data_sus/SG_v2 && .venv/bin/python main.py --update >> etl_cron.log 2>&1
```

**Explanation:**
- `0 * * * *`: Run at minute 0 of every hour.
- `cd /... &&`: Navigate to the directory first to ensure `.env` and relative paths work nicely.
- `.venv/bin/python`: Use the virtual environment's Python.
- `>> etl_cron.log 2>&1`: Append standard output and errors to a log file.

### 4. Verify
List your active cron jobs to confirm:
```bash
crontab -l
```

---

## 🪟 Windows (Task Scheduler)

On Windows, use **Task Scheduler** to run the script.

### 1. Identify Paths
Assume your project folder is:
`C:\Users\Name\Documents\projects\data_sus\SG_v2`

You need:
1. **Python Executable**: `C:\Users\Name\Documents\projects\data_sus\SG_v2\.venv\Scripts\python.exe`
2. **Main Script**: `main.py`
3. **Start In Directory**: `C:\Users\Name\Documents\projects\data_sus\SG_v2`

### 2. Create a Basic Task
1. Press `Win + R`, type `taskschd.msc`, and hit Enter.
2. In the right sidebar, click **Create Basic Task...**.
3. **Name**: "ESUS Notifica ETL Update".
4. **Trigger**: Select "Daily".
5. **Action**: Select "Start a program".

### 3. Configure the Action
- **Program/script**: Browse and select your virtual env python:
  `C:\Users\Name\Documents\projects\data_sus\SG_v2\.venv\Scripts\python.exe`
  
- **Add arguments**: 
  `main.py --update`
  
- **Start in (IMPORTANT)**: 
  `C:\Users\Name\Documents\projects\data_sus\SG_v2`
  *(This is critical so the script can find your `.env` file)*

### 4. Finish and Set Repeat
1. Click **Finish**.
2. Find your task in the list, right-click it and select **Properties**.
3. Go to the **Triggers** tab, select the "Daily" trigger, and click **Edit**.
4. Under "Advanced settings", check **Repeat task every:** and select **1 hour** (for a duration of "Indefinitely").
5. Click OK twice to save.

### 5. Troubleshooting (Windows)
If the window pops up and closes too fast to see errors:
- You can change "Program/script" to `cmd.exe`.
- Arguments: `/k "C:\Path\To\.venv\Scripts\python.exe main.py --update"`
- This will keep the window open after execution so you can see any output.
