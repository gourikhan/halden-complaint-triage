"""Shared helpers: data loading, the split, the classical pipeline, metrics and MLflow logging."""
import json, os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, StratifiedGroupKFold
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix, classification_report

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config as C

os.makedirs(C.RESULTS, exist_ok=True)


def load(path=C.SAMPLE_CSV):
    df = pd.read_csv(path)
    df["narrative"] = df["narrative"].astype(str)
    return df


def opening(s, n=60):
    return s.str[:n]


def stratified_split(df, seed=C.SEED):
    return train_test_split(df, test_size=C.TEST_SIZE, random_state=seed, stratify=df["desk"])


def grouped_split(df, seed=C.SEED):
    """Complaints sharing the same first 60 characters always land on the same side."""
    groups = opening(df["narrative"])
    sgkf = StratifiedGroupKFold(n_splits=round(1 / C.TEST_SIZE), shuffle=True, random_state=seed)
    tr, te = next(sgkf.split(df, df["desk"], groups))   # one fold of five = ~20% test, stratified, groups intact
    return df.iloc[tr], df.iloc[te]


BASE_PARAMS = dict(ngram_min=1, ngram_max=2, min_df=2, max_features=200_000, sublinear_tf=True,
                   C=4.0, class_weight=None, max_iter=2000)


def build_pipeline(p):
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(p["ngram_min"], p["ngram_max"]), min_df=p["min_df"],
                                  max_features=p["max_features"], sublinear_tf=p["sublinear_tf"],
                                  lowercase=True, strip_accents="unicode")),
        ("lr", LogisticRegression(C=p["C"], class_weight=p["class_weight"], max_iter=p["max_iter"])),
    ])


def scores(y_true, y_pred):
    acc = accuracy_score(y_true, y_pred)
    mf1 = f1_score(y_true, y_pred, labels=C.DESKS, average="macro", zero_division=0)
    return {"accuracy": round(acc, 4), "macro_f1": round(mf1, 4),
            "misroutes_per_1000": round((1 - acc) * 1000, 1)}


def plot_cm(y_true, y_pred, path, title):
    cm = confusion_matrix(y_true, y_pred, labels=C.DESKS)
    fig, ax = plt.subplots(figsize=(8, 7))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(8)); ax.set_yticks(range(8))
    ax.set_xticklabels(C.DESKS, rotation=45, ha="right"); ax.set_yticklabels(C.DESKS)
    ax.set_xlabel("Predicted desk"); ax.set_ylabel("True desk"); ax.set_title(title)
    for i in range(8):
        for j in range(8):
            ax.text(j, i, cm[i, j], ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)
    pd.DataFrame(cm, index=C.DESKS, columns=C.DESKS).to_csv(path.replace(".png", ".csv"))
    return cm


def mlflow_setup():
    import mlflow
    mlflow.set_tracking_uri(C.MLFLOW_URI)
    mlflow.set_experiment(C.EXPERIMENT)
    return mlflow


def run_classical(name, train, test, params, tags=None, extra_eval=None, save_model_as=None):
    """Train on train only, score on test, log params, metrics, confusion matrix and report."""
    mlflow = mlflow_setup()
    pipe = build_pipeline(params)
    pipe.fit(train["narrative"], train["desk"])
    pred = pipe.predict(test["narrative"])
    s = scores(test["desk"], pred)
    cm_path = f"{C.RESULTS}/cm_{name}.png"
    plot_cm(test["desk"], pred, cm_path, f"{name}: held-out confusion matrix")
    rep = classification_report(test["desk"], pred, labels=C.DESKS, zero_division=0, output_dict=True)
    rep_path = f"{C.RESULTS}/report_{name}.json"
    json.dump(rep, open(rep_path, "w"), indent=1)
    with mlflow.start_run(run_name=name):
        mlflow.set_tags({"router": "classical", **(tags or {})})
        mlflow.log_params({**params, "seed": C.SEED, "test_size": C.TEST_SIZE,
                           "n_train": len(train), "n_test": len(test)})
        mlflow.log_metrics(s)
        for desk in C.DESKS:
            mlflow.log_metric(f"f1_{desk.replace(' ', '_')}", round(rep[desk]["f1-score"], 4))
        if extra_eval:
            for label, df in extra_eval.items():
                ps = scores(df["desk"], pipe.predict(df["narrative"]))
                mlflow.log_metrics({f"{label}_{k}": v for k, v in ps.items()})
        mlflow.log_artifact(cm_path); mlflow.log_artifact(cm_path.replace(".png", ".csv"))
        mlflow.log_artifact(rep_path)
    if save_model_as:
        import joblib
        joblib.dump(pipe, save_model_as)
    return pipe, pred, s, rep
