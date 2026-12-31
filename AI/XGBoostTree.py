import numpy as np


class DecisionTreeBooster:
    def __init__(
        self,
        max_depth=6,
        reg_gamma=0.2,
        reg_lambda=1,
        reg_alpha=0.8,
        min_child_weight=None,
        max_delta_step=0,
        max_leaves=None,
    ):
        self.max_depth = max_depth
        self.reg_gamma = reg_gamma
        self.reg_lambda = reg_lambda
        self.reg_alpha = reg_alpha
        self.min_child_weight = min_child_weight
        self.max_delta_step = max_delta_step
        self.max_leaves = max_leaves

        self.leaf_count = 0

    def l_one_soft_threshold(self, gradients):
        return np.sign(gradients) * np.maximum(np.abs(gradients) - self.reg_alpha, 0.0)

    def max_delta(self, val):
        return np.clip(val, -self.max_delta_step, self.max_delta_step)

    def leaf_weight(self, gradients, hessians):
        weight = -self.l_one_soft_threshold(gradients) / (hessians + self.reg_lambda)

        if self.max_delta_step > 0:
            weight = self.max_delta(weight)

        return weight

    def node_score(self, gradients, hessians):
        weight = self.leaf_weight(gradients, hessians)

        objective = (
            gradients * weight
            + 0.5 * (hessians + self.reg_lambda) * weight**2
            + self.reg_alpha * np.abs(weight)
        )

        return -objective

    def get_best_split(self, X, gradients, hessians):
        num_features = range(X.shape[1])

        best_gain = -np.inf
        best_feature_index = None
        best_threshold = None
        for i in num_features:
            order = np.argsort(X[:, i])
            X_sorted = X[order, i]
            gradients_sorted = gradients[order]
            hessians_sorted = hessians[order]

            boundaries = np.flatnonzero(X_sorted[:-1] < X_sorted[1:])
            if len(boundaries) == 0:
                continue

            grads_sum = np.cumsum(gradients_sorted)
            hess_sum = np.cumsum(hessians_sorted)

            left_grads = grads_sum[boundaries]
            right_grads = grads_sum[-1] - grads_sum[boundaries]

            left_hessians = hess_sum[boundaries]
            right_hessians = hess_sum[-1] - hess_sum[boundaries]

            left_gain = self.node_score(left_grads, left_hessians)
            right_gain = self.node_score(right_grads, right_hessians)
            parent_gain = self.node_score(grads_sum[-1], hess_sum[-1])

            gains = 0.5 * (left_gain + right_gain - parent_gain) - self.reg_gamma

            if self.min_child_weight is not None:
                gain_mask = (left_hessians >= self.min_child_weight) & (
                    right_hessians >= self.min_child_weight
                )

                gains[~gain_mask] = -np.inf

            best_idx = np.argmax(gains)
            if gains[best_idx] > best_gain:
                best_gain = gains[best_idx]

                best_feature_index = i

                boundary = boundaries[best_idx]
                best_threshold = (X_sorted[boundary] + X_sorted[boundary + 1]) / 2

        if best_gain <= 0:
            return None

        return {
            "idx": best_feature_index,
            "gain": best_gain,
            "threshold": best_threshold,
        }

    def create_leaf(self, gradients, hessians, depth):
        self.leaf_count += 1
        val = self.leaf_weight(
            np.sum(gradients),
            np.sum(hessians),
        )

        return {"is_leaf": True, "level": depth, "value": val}

    def build_tree(self, X, gradients, hessians, depth):
        if depth >= self.max_depth:
            return self.create_leaf(gradients, hessians, depth)

        best_split = self.get_best_split(X, gradients, hessians)

        if best_split is None:
            return self.create_leaf(gradients, hessians, depth)

        if self.max_leaves is not None:
            if self.leaf_count + 2 > self.max_leaves:
                return self.create_leaf(gradients, hessians, depth)

        tree = {
            "feature_idx": best_split["idx"],
            "gain": best_split["gain"],
            "threshold": best_split["threshold"],
            "is_leaf": False,
            "level": depth,
            "children": {"left": {}, "right": {}},
        }

        left_mask = X[:, best_split["idx"]] <= best_split["threshold"]
        right_mask = X[:, best_split["idx"]] > best_split["threshold"]

        left = X[left_mask]
        right = X[right_mask]

        left_grads = gradients[left_mask]
        right_grads = gradients[right_mask]

        left_hessians = hessians[left_mask]
        right_hessians = hessians[right_mask]

        tree["children"]["left"] = self.build_tree(
            left, left_grads, left_hessians, depth + 1
        )
        tree["children"]["right"] = self.build_tree(
            right, right_grads, right_hessians, depth + 1
        )

        return tree

    def fit(self, X, gradients, hessians):
        X = np.asarray(X)
        gradients = np.asarray(gradients)
        hessians = np.asarray(hessians)

        self.tree = {}
        self.leaf_count = 0

        self.tree = self.build_tree(X, gradients, hessians, 0)
        return self

    def pred(self, X, tree):
        if tree["is_leaf"]:
            return tree["value"]

        feature_idx = tree["feature_idx"]
        threshold = tree["threshold"]

        if X[feature_idx] <= threshold:
            return self.pred(X, tree["children"]["left"])
        else:
            return self.pred(X, tree["children"]["right"])

    def predict(self, X):
        X = np.asarray(X)

        preds = []
        for i in X:
            preds.append(self.pred(i, self.tree))
        return np.asarray(preds)
