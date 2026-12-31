import json
from pathlib import Path

import numpy as np

if __package__:
    from .XGBoostTree import DecisionTreeBooster
else:
    from XGBoostTree import DecisionTreeBooster


class XGBoostClassifier:
    def __init__(
        self,
        n_estimators=100,
        learning_rate=0.1,
        random_state=None,
        subsample=1,
        colsample_bytree=1,
    ):
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.random_state = random_state
        self.rng = np.random.default_rng(self.random_state)

        self.trees = []

    def fit(self, X, y):
        columns = getattr(X, "columns", None)
        X = np.asarray(X)
        y = np.asarray(y)

        self.feature_names = (
            list(columns) if columns is not None else list(range(X.shape[1]))
        )
        num_samples = X.shape[0]

        self.classes, class_counts = np.unique(y, return_counts=True)

        class_probs = class_counts / len(y)
        self.init_scores = np.log(class_probs[1] / class_probs[0])

        scores = np.full(num_samples, self.init_scores)

        for _ in range(self.n_estimators):
            p = 1 / (1 + np.exp(-scores))
            gradients = p - y
            hessians = p * (1 - p)

            tree = DecisionTreeBooster()
            tree.fit(X, gradients, hessians)

            self.trees.append(tree)

            preds = tree.predict(X)

            scores += self.learning_rate * preds
        return self

    def predict(self, X):
        X = np.asarray(X)

        n_samples = X.shape[0]

        scores = np.full(n_samples, self.init_scores)

        for tree in self.trees:
            preds = tree.predict(X)
            scores += self.learning_rate * preds

        pred_probs = 1 / (1 + np.exp(-scores))
        return (pred_probs >= 0.5).astype(int)

    def export_json(self, path):
        if not self.trees:
            raise ValueError("Fit the model before exporting it.")

        model = {
            "feature_names": self.feature_names,
            "classes": self.classes.tolist(),
            "init_scores": float(self.init_scores),
            "learning_rate": float(self.learning_rate),
            "trees": [tree.tree for tree in self.trees],
        }
        data = json.dumps(model, indent=2, allow_nan=False, default=np.generic.item)
        Path(path).write_text(data + "\n", encoding="utf-8")

    def eval(self, y_true, y_pred):
        import matplotlib.pyplot as plt
        import seaborn as sns
        from sklearn.metrics import classification_report, confusion_matrix

        print(classification_report(y_true, y_pred))

        conf_max = confusion_matrix(y_true, y_pred)

        sns.heatmap(conf_max, fmt="d", annot=True, cmap="Oranges")
        plt.xlabel("Predicted")
        plt.ylabel("Actual")
        plt.show()


if __name__ == "__main__":
    import pandas as pd

    base_dir = Path(__file__).resolve().parent

    df = pd.read_csv(base_dir / "data" / "cleaned.csv")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df[df["result"].isin([0, 1])].copy()
    df = df.sort_values("date").reset_index(drop=True)

    df = df.drop(
        columns=[
            "fight_id",
            "red_fighter_id",
            "red_name",
            "blue_fighter_id",
            "blue_name",
        ],
        errors="ignore",
    )

    df = pd.get_dummies(df, dtype=int)

    train = df[df["date"].dt.year < 2024].copy()
    val = df[df["date"].dt.year == 2024].copy()
    test = df[df["date"].dt.year >= 2025].copy()

    X_train = train.drop(columns=["result", "date"])
    X_val = val.drop(columns=["result", "date"])
    X_test = test.drop(columns=["result", "date"])

    y_train = train["result"]
    y_val = val["result"]
    y_test = test["result"]

    XGBC = XGBoostClassifier()
    XGBC.fit(X_train, y_train)
    XGBC.export_json(base_dir / "model.json")

    y_pred = XGBC.predict(X_val)
    XGBC.eval(y_val, y_pred)
