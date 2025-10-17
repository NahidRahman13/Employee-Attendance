# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T02:32:13.613556Z","iopub.execute_input":"2025-10-17T02:32:13.613952Z","iopub.status.idle":"2025-10-17T02:32:13.628304Z","shell.execute_reply.started":"2025-10-17T02:32:13.613926Z","shell.execute_reply":"2025-10-17T02:32:13.626829Z"},"jupyter":{"outputs_hidden":false}}
import json
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime


# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T01:55:59.954865Z","iopub.execute_input":"2025-10-17T01:55:59.955366Z","iopub.status.idle":"2025-10-17T01:56:00.008373Z","shell.execute_reply.started":"2025-10-17T01:55:59.955310Z","shell.execute_reply":"2025-10-17T01:56:00.007055Z"},"jupyter":{"outputs_hidden":false}}
with open("/kaggle/input/attendance-logs/attendance_logs_1.log", "r", encoding="utf-8") as f:
    content = f.read()

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T01:56:00.010956Z","iopub.execute_input":"2025-10-17T01:56:00.011241Z","iopub.status.idle":"2025-10-17T01:56:00.056725Z","shell.execute_reply.started":"2025-10-17T01:56:00.011218Z","shell.execute_reply":"2025-10-17T01:56:00.055758Z"},"jupyter":{"outputs_hidden":false}}
lines = content.split("\n")

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T01:56:00.057731Z","iopub.execute_input":"2025-10-17T01:56:00.058089Z","iopub.status.idle":"2025-10-17T01:56:00.079286Z","shell.execute_reply.started":"2025-10-17T01:56:00.058062Z","shell.execute_reply":"2025-10-17T01:56:00.078172Z"},"jupyter":{"outputs_hidden":false}}
print("Total attendance", len(lines))

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T01:56:00.080494Z","iopub.execute_input":"2025-10-17T01:56:00.080945Z","iopub.status.idle":"2025-10-17T01:56:00.102496Z","shell.execute_reply.started":"2025-10-17T01:56:00.080911Z","shell.execute_reply":"2025-10-17T01:56:00.101433Z"},"jupyter":{"outputs_hidden":false}}
for ix in np.random.randint( 0, len(lines), 10): 
    print(lines[ix])

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T02:37:46.359047Z","iopub.execute_input":"2025-10-17T02:37:46.359424Z","iopub.status.idle":"2025-10-17T02:37:46.366739Z","shell.execute_reply.started":"2025-10-17T02:37:46.359399Z","shell.execute_reply":"2025-10-17T02:37:46.365677Z"},"jupyter":{"outputs_hidden":false}}
from datetime import datetime

def detect_type(x: str):
    try:
        i = int(x)
        try:
            dt = datetime.fromtimestamp(i)
            return "timestamp"
        except (OverflowError, OSError, ValueError):
            return "int"
    except ValueError:
        return "str"

def get_date_and_time(timestamp):
    timestamp = int(timestamp)
    dt = datetime.fromtimestamp(timestamp)
    date =  dt.strftime("%Y-%m-%d")
    time = dt.strftime("%H:%M:%S")
    return date, time


rows = []
error_text = ""
total_skipped = 0

for i, line in tqdm(enumerate(lines)): 
    new_row = {} 
    d = line.split(" ")
    d = [x for x in d if x!= "Device"] #Removing Redundant "Device" word


    if len(d)<4:
        error_text += f"\nEnough Data is not found! at line: {i}"

    if detect_type(d[0]) not in  ["int", "timestamp"]:
        error_text += "\n Entry ID problem!\n"
        total_skipped +=1   
        continue    
    else:
        new_row["employee_id"] = int(d[0]) 
    name = ""
    cur_indx = 1
    for name_part in d[1:]:
        if detect_type(name_part) != "str":
            break
        else:
            name+= name_part
            cur_indx +=1

    if name == "":
        error_text += f"\nNo name given at line : {i+1}"
        
        total_skipped +=1
        continue
    else:
        new_row["name"] = name
    
    if detect_type(d[cur_indx]) == "timestamp":
        date, time = get_date_and_time(d[cur_indx])
        new_row['date'] = date
        new_row['time'] = time
        cur_indx +=1
    else:
        error_text += f"Timestamp not given at line : {i+1}"
        
        total_skipped +=1
        continue
    
    if detect_type(d[cur_indx]) != "str":
        error_text += f"Device Name problem at line : {i+1}"
        total_skipped +=1
       
        continue
    else:
        new_row['device'] = d[cur_indx] 

    
    rows.append(new_row)

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T02:52:30.922967Z","iopub.execute_input":"2025-10-17T02:52:30.923305Z","iopub.status.idle":"2025-10-17T02:52:30.929035Z","shell.execute_reply.started":"2025-10-17T02:52:30.923280Z","shell.execute_reply":"2025-10-17T02:52:30.927874Z"},"jupyter":{"outputs_hidden":false}}
print("Total defected rows : ", total_skipped)
print(error_text)

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T02:53:29.122495Z","iopub.execute_input":"2025-10-17T02:53:29.122805Z","iopub.status.idle":"2025-10-17T02:53:29.128173Z","shell.execute_reply.started":"2025-10-17T02:53:29.122782Z","shell.execute_reply":"2025-10-17T02:53:29.127094Z"},"jupyter":{"outputs_hidden":false}}
print(lines[1])

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T02:52:05.058060Z","iopub.execute_input":"2025-10-17T02:52:05.058503Z","iopub.status.idle":"2025-10-17T02:52:05.068752Z","shell.execute_reply.started":"2025-10-17T02:52:05.058473Z","shell.execute_reply":"2025-10-17T02:52:05.067452Z"},"jupyter":{"outputs_hidden":false}}
len(rows)

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T03:34:33.734519Z","iopub.execute_input":"2025-10-17T03:34:33.734843Z","iopub.status.idle":"2025-10-17T03:34:33.864772Z","shell.execute_reply.started":"2025-10-17T03:34:33.734818Z","shell.execute_reply":"2025-10-17T03:34:33.863773Z"},"jupyter":{"outputs_hidden":false}}
df = pd.DataFrame(rows)


df.head(10)

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T03:34:39.222309Z","iopub.execute_input":"2025-10-17T03:34:39.223537Z","iopub.status.idle":"2025-10-17T03:34:39.310783Z","shell.execute_reply.started":"2025-10-17T03:34:39.223487Z","shell.execute_reply":"2025-10-17T03:34:39.309778Z"},"jupyter":{"outputs_hidden":false}}
#Removing duplicate entry on: employee_id, date, time, device
before_duplication = len(df)
df = df.drop_duplicates(subset=["employee_id", "date", "time", "device"], keep="first")
after_duplication = len(df) 

print("Total duplication removed : ", before_duplication - after_duplication)

df.head(10)

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T03:56:28.113539Z","iopub.execute_input":"2025-10-17T03:56:28.113996Z","iopub.status.idle":"2025-10-17T03:56:28.249099Z","shell.execute_reply.started":"2025-10-17T03:56:28.113960Z","shell.execute_reply":"2025-10-17T03:56:28.248126Z"},"jupyter":{"outputs_hidden":false}}
df["datetime"] = pd.to_datetime(df["date"] + " " + df["time"])

# --- Summarize attendance per employee per day ---
summary = (
    df.groupby(["employee_id", "date"])
    .agg(
        first_punch=("datetime", "min"),
        last_punch=("datetime", "max"),
        total_punches=("datetime", "count")
    )
    .reset_index()
)

# --- Calculate working hours ---
summary["working_hours"] = (summary["last_punch"] - summary["first_punch"]).dt.total_seconds() / 3600

# --- Define shift timing ---
late_limit = datetime.strptime("09:30:00", "%H:%M:%S").time()
early_limit = datetime.strptime("17:00:00", "%H:%M:%S").time()

# --- Late Entry / Early Exit ---
summary["late_entry"] = (summary["first_punch"].dt.time > late_limit).astype(int)
summary["early_exit"] = (summary["last_punch"].dt.time < early_limit).astype(int)

# --- Format time columns ---
summary["first_punch"] = summary["first_punch"].dt.strftime("%H:%M")
summary["last_punch"] = summary["last_punch"].dt.strftime("%H:%M")
summary["working_hours"] = summary["working_hours"].apply(
    lambda x: f"{int(x):02d}:{int((x%1)*60):02d}"
)
summary = summary.sort_values(by=["employee_id", "date"], ascending=[True, True])

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T03:56:31.400080Z","iopub.execute_input":"2025-10-17T03:56:31.400405Z","iopub.status.idle":"2025-10-17T03:56:31.411163Z","shell.execute_reply.started":"2025-10-17T03:56:31.400381Z","shell.execute_reply":"2025-10-17T03:56:31.410415Z"},"jupyter":{"outputs_hidden":false}}
summary.head()

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T03:56:55.615134Z","iopub.execute_input":"2025-10-17T03:56:55.615482Z","iopub.status.idle":"2025-10-17T03:56:55.710716Z","shell.execute_reply.started":"2025-10-17T03:56:55.615458Z","shell.execute_reply":"2025-10-17T03:56:55.709764Z"},"jupyter":{"outputs_hidden":false}}
# --- Build JSON structure ---
result = {}
for date, group in summary.groupby("date"):
    result[date] = [
        {
            "emp_code": str(row.employee_id),
            "first_punch": row.first_punch,
            "last_punch": row.last_punch,
            "total_punches": int(row.total_punches),
            "working_hours": row.working_hours,
            "late_entry": int(row.late_entry),
            "early_exit": int(row.early_exit),
        }
        for _, row in group.iterrows()
    ]

# --- Save to JSON file ---
with open("attendance_summary.json", "w") as f:
    json.dump(result, f, indent=4)

# %% [code] {"execution":{"iopub.status.busy":"2025-10-17T04:14:27.858637Z","iopub.execute_input":"2025-10-17T04:14:27.859065Z","iopub.status.idle":"2025-10-17T04:14:28.921524Z","shell.execute_reply.started":"2025-10-17T04:14:27.859037Z","shell.execute_reply":"2025-10-17T04:14:28.920197Z"},"jupyter":{"outputs_hidden":false}}
output_file = "attendance_summary.xlsx"
summary.to_excel(output_file, index=False)

# %% [code] {"jupyter":{"outputs_hidden":false}}
