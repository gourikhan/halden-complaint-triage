"""Point the artifact paths stored in mlflow.db at this folder. MLflow stores absolute paths, so after the
repo is cloned or moved, run this once so `mlflow ui` can show the confusion matrices and other artifacts."""
import os, re, sqlite3
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect(os.path.join(root, "mlflow.db"))
fix = lambda p: re.sub(r"^(file://)?.*?/mlruns/", os.path.join(root, "mlruns") + "/", p) if p and "/mlruns/" in p else p
n = 0
for table, col, key in [("experiments", "artifact_location", "experiment_id"), ("runs", "artifact_uri", "run_uuid")]:
    for k, p in db.execute(f"select {key}, {col} from {table}").fetchall():
        if fix(p) != p:
            db.execute(f"update {table} set {col}=? where {key}=?", (fix(p), k)); n += 1
db.commit()
print(f"Updated {n} artifact paths to {root}/mlruns")
