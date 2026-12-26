"""稼働データから故障を判定するモデルを作り、グラフ4枚を images/ に保存する"""
from pathlib import Path

import lightgbm as lgb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from matplotlib.colors import LinearSegmentedColormap
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split

HERE = Path(__file__).parent
IMG = HERE / "images"
EXAMPLE = 7167     # 1件分の内訳に使う記録(テスト側、過負荷で実際に故障した記録)

# ---- 4枚共通の見た目 ----
INK, SUB, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA, YELLOW, RED = "#257de0", "#f47230", "#00b894", "#f2a600", "#ec4647"
plt.rcParams.update({
    "font.family": "BIZ UDPGothic", "font.size": 13, "axes.unicode_minus": False,
    "text.color": INK, "axes.labelcolor": SUB, "axes.labelsize": 13,
    "xtick.color": SUB, "ytick.color": SUB, "axes.edgecolor": AXIS,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
})
SIZE = (10, 6.2)


def new_fig(title, subtitle, left=0.09, right=0.97, bottom=0.13):
    fig, ax = plt.subplots(figsize=SIZE)
    fig.subplots_adjust(left=left, right=right, top=0.83, bottom=bottom)
    fig.text(0.03, 0.945, title, fontsize=18, fontweight="bold", va="center")
    fig.text(0.03, 0.885, subtitle, fontsize=12.5, color=SUB, va="center")
    return fig, ax


def save(fig, name):
    fig.savefig(IMG / name, dpi=160, facecolor="white")
    plt.close(fig)


# ---- データの分割(学習・検証・テスト)とモデルの学習 ----
JP = {"air_temp": "気温", "process_temp": "加工中の温度", "rpm": "回転数",
      "torque": "トルク", "tool_wear": "工具摩耗", "temp_diff": "加工中の温度と気温の差"}
UNIT = {"air_temp": "K", "process_temp": "K", "rpm": "rpm",
        "torque": "Nm", "tool_wear": "分", "temp_diff": "K"}

df = pd.read_csv(HERE / "data" / "predictive_maintenance.csv")
X = df.drop(columns=["UDI", "Product ID", "Type", "Failure Type", "Target"])
X.columns = ["air_temp", "process_temp", "rpm", "torque", "tool_wear"]
X["temp_diff"] = X["process_temp"] - X["air_temp"]
y = df["Target"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=0, stratify=y)
X_tr, X_val, y_tr, y_val = train_test_split(
    X_train, y_train, test_size=0.2, random_state=0, stratify=y_train)
model = lgb.LGBMClassifier(n_estimators=1000, random_state=0, verbose=-1)
model.fit(X_tr, y_tr, eval_set=[(X_val, y_val)],
          callbacks=[lgb.early_stopping(stopping_rounds=50, verbose=False)])
p_val = model.predict_proba(X_val)[:, 1]
p_test = model.predict_proba(X_test)[:, 1]


def counts(y_true, p, t):
    tn, fp, fn, tp = confusion_matrix(y_true, p >= t).ravel()
    return fn, fp


# ---- 1. 散布図 ----
def fig_scatter():
    fig, ax = new_fig("工具摩耗とトルク(故障の種類別)",
                      "点1つが記録1件(1万件)。灰色は正常、色は故障の種類", right=0.76)
    ft = df["Failure Type"]
    ok = y == 0
    ax.scatter(X.tool_wear[ok], X.torque[ok], s=7, color="#d4d4d4", linewidths=0,
               label=f"正常({ok.sum():,}件)")
    kinds = [("Heat Dissipation Failure", "放熱不良", BLUE, "o"),
             ("Power Failure", "出力異常", YELLOW, "^"),
             ("Overstrain Failure", "過負荷", AQUA, "s"),
             ("Tool Wear Failure", "摩耗による故障", RED, "D")]
    for key, name, color, marker in kinds:
        m = (ft == key) & (y == 1)
        ax.scatter(X.tool_wear[m], X.torque[m], s=46 if marker != "D" else 38, color=color,
                   marker=marker, edgecolors="white", linewidths=0.8, label=f"{name}({m.sum()}件)")
    m = (ft == "No Failure") & (y == 1)
    ax.scatter(X.tool_wear[m], X.torque[m], s=42, color=INK, marker="x", linewidths=1.6,
               label=f"種類の記録なし({m.sum()}件)")
    ax.set(xlabel="工具摩耗(工具を使った時間、分)", ylabel="トルク(Nm)", xlim=(-4, 258), ylim=(0, 80))
    ax.grid(True)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=12,
              handletextpad=0.3, labelspacing=0.9, borderaxespad=0)
    save(fig, "01_scatter.png")


# ---- 2. しきい値(検証用データ) ----
def fig_threshold():
    ts = np.arange(0.02, 0.951, 0.005)
    miss, false_alarm = np.array([counts(y_val, p_val, t) for t in ts]).T
    fig, ax = new_fig("しきい値と、見逃し・誤報の件数",
                      f"検証用データ {len(y_val):,}件(うち故障 {y_val.sum()}件)で数えた件数", right=0.95)
    ax.plot(ts, false_alarm, color=ORANGE, lw=2.4, label="誤報(正常を故障と判定)")
    ax.plot(ts, miss, color=BLUE, lw=2.4, label="見逃し(故障を正常と判定)")
    ax.set(xlim=(0, 0.95), ylim=(0, 100), ylabel="件数",
           xlabel="しきい値(モデルが出した故障の確率が、この値以上なら「故障」と判定)")
    ax.set_xticks(np.arange(0, 0.91, 0.1))
    ax.grid(True, axis="y")
    ax.legend(loc="upper right", frameon=False, fontsize=13)
    save(fig, "02_threshold.png")


# ---- 3. SHAP 全体図 ----
explainer = shap.TreeExplainer(model)
sv = explainer(X_test)
CMAP = LinearSegmentedColormap.from_list("lowhigh", [BLUE, "#c9c9c9", RED])


def fig_beeswarm():
    fig, ax = new_fig("各項目が故障の判定に与えた影響",
                      f"点1つが記録1件(テスト用 {len(X_test):,}件)。右にあるほど「故障」側へ押した", left=0.27, right=0.99)
    e = shap.Explanation(values=sv.values, base_values=sv.base_values, data=sv.data,
                         feature_names=[JP[c] for c in X_test.columns])
    np.random.seed(0)
    shap.plots.beeswarm(e, ax=ax, show=False, plot_size=None, color=CMAP, s=14,
                        color_bar_label="項目の値")
    ax.set_xlabel("← 正常側　　SHAP値　　故障側 →", fontsize=13, color=SUB)
    ax.tick_params(axis="y", labelsize=13, labelcolor=INK, length=0)
    ax.tick_params(axis="x", labelsize=13, labelcolor=SUB)
    ax.spines["bottom"].set_color(AXIS)
    cb = fig.axes[-1]
    cb.set_yticklabels(["低い", "高い"])
    cb.tick_params(labelsize=12, labelcolor=SUB)
    cb.set_ylabel("項目の値", fontsize=12, color=SUB)
    save(fig, "03_shap_beeswarm.png")


# ---- 4. SHAP 1件分 ----
def fig_waterfall():
    i = X_test.index.get_loc(EXAMPLE)
    v, base, row = sv.values[i], float(np.ravel(sv.base_values)[i]), X_test.iloc[i]
    order = np.argsort(-np.abs(v))
    prob = p_test[i]
    assert np.isclose(1 / (1 + np.exp(-(base + v.sum()))), prob)
    fig, ax = new_fig("故障と判定した1件の内訳",
                      f"実際に過負荷で故障した記録。モデルが出した故障の確率は {prob:.0%}", left=0.35)
    labels = ["出発点(モデルの平均)"]
    ax.plot([base, base], [-0.36, 0.36], color=SUB, lw=2.4)
    ax.text(base + 0.15, 0, f"{base:.1f}", va="center", fontsize=13)
    x = base
    for k, j in enumerate(order, 1):
        c, d = X_test.columns[j], v[j]
        ax.barh(k, d, left=x, height=0.5, color=RED if d > 0 else BLUE)
        ax.plot([x, x], [k - 1 + 0.25, k - 0.25], color=AXIS, lw=1)
        ax.text(max(x, x + d) + 0.15, k, f"{d:+.1f}", va="center", fontsize=13)
        val = f"{row[c]:,.0f}" if c in ("rpm", "tool_wear") else f"{row[c]:.1f}"
        labels.append(f"{JP[c]} {val} {UNIT[c]}")
        x += d
    n = len(order) + 1
    ax.plot([x, x], [n - 0.36, n + 0.36], color=INK, lw=2.4)
    ax.text(x + 0.15, n, f"{x:.1f}(確率 {prob:.0%})", va="center", fontsize=13, fontweight="bold")
    labels.append("最終的な判定")
    ax.set_yticks(range(n + 1), labels)
    ax.tick_params(axis="y", labelcolor=INK, length=0)
    ax.invert_yaxis()
    lo = min(base, *(base + np.cumsum(v[order])))
    hi = max(x, *(base + np.cumsum(v[order])))
    ax.set_xlim(lo - 0.8, hi + 3.2)
    ax.set_xlabel("← 正常側　　SHAP値　　故障側 →")
    ax.grid(True, axis="x")
    ax.spines["left"].set_visible(False)
    save(fig, "04_shap_waterfall.png")


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    fig_scatter(); fig_threshold(); fig_beeswarm(); fig_waterfall()
    print("木の本数", model.best_iteration_)
    for name, yy, p in (("検証用", y_val, p_val), ("テスト", y_test, p_test)):
        print(name, "故障", yy.sum(), {t: counts(yy, p, t) for t in (0.5, 0.4, 0.3, 0.2, 0.1, 0.05)}, "(見逃し, 誤報)")
    # 見逃し1件の損を誤報 ratio 件分と仮定した時に、損の合計が最小になる線(検証用データ)
    grid = np.arange(0.005, 0.96, 0.005)
    for ratio in (5, 10, 20):
        cost = np.array([ratio * fn + fp for fn, fp in (counts(y_val, p_val, t) for t in grid)])
        best = grid[cost == cost.min()]
        print(f"見逃し1件 = 誤報{ratio}件分: 線 {best.min():.3f}〜{best.max():.3f}")
