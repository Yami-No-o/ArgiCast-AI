# IS3531A AIML Lab Report & Viva Preparation Notes — Model_Price

## 1. Problem Formulation & Architecture B
- **System:** Integrated Climate and Agricultural Prediction System (Architecture B — independent models).
- **Target Variable:** AGMARKNET wholesale modal price ($P_{t+1}$) in **₹ per quintal** (never retail price).
- **Forecasting Setup:** Monthly commodity-market forecasting (`h = 1` month ahead). Daily mandi data is irregular across APMCs (~0.29 records/market/commodity/day), making monthly aggregation reliable.
- **Forecast Origin & Zero-Leakage Rule:** At origin $t$ (end of month $t$), only prices, arrivals, IMD weather, ENSO/IOD indices, and post-harvest realised crop yields available on or before month $t$ are used to predict $P_{t+1}$.

---

## 2. Mathematical Foundations of the Three Algorithms

### 2.1 Algorithm 1 — SARIMAX $(p, d, q) \times (P, D, Q)_s$
**Formula:**
$$\Phi_P(B^s)\phi_p(B)\nabla^d \nabla_s^D y_t = c + \mathbf{x}_t^\top \boldsymbol{\beta} + \Theta_Q(B^s)\theta_q(B)\varepsilon_t, \quad \varepsilon_t \sim \mathcal{N}(0, \sigma^2)$$
- **$B$:** Backshift operator ($B y_t = y_{t-1}$).
- **$\phi_p(B) = 1 - \sum_{i=1}^p \phi_i B^i$:** Non-seasonal AutoRegressive (AR) polynomial of order $p$.
- **$\nabla^d = (1 - B)^d$:** Non-seasonal differencing ($d=1$ removes random-walk trend to achieve stationarity, verified via ADF test).
- **$\theta_q(B) = 1 + \sum_{j=1}^q \theta_j B^j$:** Moving Average (MA) polynomial of order $q$ (corrects past forecast shocks $\varepsilon_{t-j}$).
- **$(P, D, Q)_s$:** Seasonal AR, differencing, and MA terms with period $s = 12$ months.
- **$\mathbf{x}_t^\top \boldsymbol{\beta}$:** Exogenous regressors at origin $t$ (`imd_rain_total_mm`, `imd_tmax_mean_c`, `oni`, `arrivals_t`).
- **Model Selection:** $\text{AIC} = 2k - 2\ln(\hat{L})$ and $\text{BIC} = k\ln(n) - 2\ln(\hat{L})$ penalize complexity $k$ to avoid overfitting short (~50-month) series.

**Numerical Example (SARIMAX $(1,1,0)(0,0,0)_{12}$):**
Suppose $P_t = 2100$, $P_{t-1} = 2050$, $\phi_1 = 0.3$, $\beta_{\text{rain}}\cdot x_{\text{rain},t} = -10$.
$$\widehat{\Delta P}_{t+1} = \phi_1 (P_t - P_{t-1}) + \beta_{\text{rain}} x_{\text{rain},t} = 0.3(50) - 10 = +5 \implies \hat{P}_{t+1} = 2100 + 5 = ₹2105/\text{quintal}.$$

- **How it processes our data:** Fitted **separately per `(commodity, market)` series** on the 7 representative continuous markets (never pooling unrelated markets into one univariate series), evaluated via expanding-window 1-step-ahead forecasting.
- **Limitations:** Short training history (~50 months) limits seasonal parameter estimation ($s=12$), and linear exogenous assumptions miss non-linear regime shifts.

---

### 2.2 Algorithm 2 — Random Forest Regressor
**Formula:**
$$\hat{f}_{\text{RF}}(\mathbf{x}) = \frac{1}{B} \sum_{b=1}^{B} T_b(\mathbf{x}; \Theta_b)$$
- **Bootstrap Sampling (Bagging):** Each tree $T_b$ is trained on a bootstrap sample of size $N$ drawn with replacement from the training data (~63.2% unique rows per tree).
- **Feature Subsampling (`max_features`):** At each split, only $m$ features (here `sqrt(p)`) are considered, decorrelating trees and reducing ensemble variance $\text{Var}(\bar{T}) = \rho\sigma^2 + \frac{1-\rho}{B}\sigma^2$.
- **Splitting Criterion:** Minimizes MSE impurity $\sum_{i \in L}(y_i - \bar{y}_L)^2 + \sum_{i \in R}(y_i - \bar{y}_R)^2$.
- **Target Formulation ($\Delta P_{t+1}$):** Trees predict the 1-month price change $\Delta P_{t+1} = P_{t+1} - P_t$, reconstructed as $\hat{P}_{t+1} = P_t + \hat{f}_{\text{RF}}(\mathbf{x}_t)$. Why? Direct tree regression on raw prices averages across commodities (₹2,000–₹8,500/q) and clips extremes; predicting $\Delta P_{t+1}$ centers the target near 0 and reduces Validation RMSE from ₹590.33 to ₹482.82/q.

**Numerical Example:**
If $P_t = ₹2100$ and 3 trees predict $\widehat{\Delta P} \in \{+20, +35, +5\}$, then $\hat{f}_{\text{RF}} = (20+35+5)/3 = +20 \implies \hat{P}_{t+1} = ₹2120/\text{quintal}$.

---

### 2.3 Algorithm 3 — XGBoost Regressor
**Formula:**
$$\hat{y}_i^{(M)} = \sum_{m=1}^{M} \eta \, f_m(\mathbf{x}_i), \quad \mathcal{L}^{(m)} = \sum_{i=1}^n \left[ g_i f_m(\mathbf{x}_i) + \frac{1}{2} h_i f_m^2(\mathbf{x}_i) \right] + \gamma T + \frac{1}{2}\lambda \sum_{j=1}^T w_j^2 + \alpha \sum_{j=1}^T |w_j|$$
- **Sequential Residual Correction:** Tree $m$ fits the second-order Taylor approximation of the loss using gradients $g_i = \partial_{\hat{y}} l(y_i, \hat{y}_i^{(m-1)}) = \hat{y}_i^{(m-1)} - y_i$ and Hessians $h_i = 1$ (for squared error).
- **Optimal Leaf Weight:** $w_j^* = -\frac{\sum_{i \in I_j} g_i}{\sum_{i \in I_j} h_i + \lambda}$.
- **Regularization:** `learning_rate` ($\eta=0.03$), L1 (`reg_alpha=1.0`), L2 (`reg_lambda=5.0`), `subsample=0.8`, `colsample_bytree=0.7`, `max_depth=3`.

**Numerical Example:**
With $y = +30$, initial $\hat{y}^{(0)} = 0 \implies g = -30, h = 1$. For a single-sample leaf with $\lambda = 5, \eta = 0.03$: $w^* = -(-30)/(1+5) = +5$, update $\hat{y}^{(1)} = 0 + 0.03(5) = +0.15$.

---

## 3. Evaluation Metrics & Results Summary
- **MAE** $= \frac{1}{n}\sum |y_i - \hat{y}_i|$ (₹/quintal, robust to outliers)
- **RMSE** $= \sqrt{\frac{1}{n}\sum (y_i - \hat{y}_i)^2}$ (₹/quintal, penalizes large price spikes)
- **$R^2$** $= 1 - \frac{\sum (y_i - \hat{y}_i)^2}{\sum (y_i - \bar{y})^2}$ (Note: $R^2$ across pooled commodities is naturally high ~0.96 due to inter-commodity price spread; therefore **MAE and RMSE against the Persistence Baseline** are the decisive metrics).

### Key Findings:
1. **Selected Model:** **Random Forest (Tuned, $\Delta P_{t+1}$ formulation)** achieved the best out-of-sample RMSE on both Full Test (`RMSE = ₹387.99/q`, `MAE = ₹239.87/q`, `R² = 0.9635`) and Rep-7 Test (`RMSE = ₹504.42/q`, `MAE = ₹354.49/q`, `R² = 0.9462`), beating Persistence Baseline (`RMSE = ₹390.83/q` Full, `₹510.16/q` Rep-7), XGBoost (`₹388.04/q` Full, `₹512.00/q` Rep-7), and SARIMAX (`₹579.66/q` Rep-7).
2. **Why Persistence is Strong at $h=1$ Month:** Agricultural wholesale prices exhibit near-random-walk behaviour over 1-month intervals; short-term shocks from policy/MSP/local arrivals dominate.

---

## 4. Viva Q&A Quick Reference
- **Q: Why didn't you use predicted weather from Model_Weather?**
  - *A:* Under Architecture B, all three models are trained independently on historical data to prevent error propagation during training and evaluation.
- **Q: Why did you switch Random Forest and XGBoost from predicting $P_{t+1}$ directly to $\Delta P_{t+1} = P_{t+1} - P_t$?**
  - *A:* Direct-target trees suffered from mean-reversion across commodities spanning ₹2,000–₹8,500/q (`Val RMSE = 590.33`). Predicting $\Delta P_{t+1}$ and adding $P_t$ eliminated cross-commodity scale bias and dropped `Val RMSE` to `482.82`.
- **Q: How did you prevent future data leakage?**
  - *A:* Chronological Train/Val/Test split (`<=2024-06`, `2024-07..2025-03`, `>=2025-04`), target-encoding fitted strictly on training data, and post-harvest availability dates enforced on agricultural yield (`Kharif -> Nov`, `Rabi -> Apr`).
- **Q: Why is `R² = 0.96` not enough by itself?**
  - *A:* Pooled $R^2$ is inflated by the variance between ₹2,100 Maize and ₹7,700 Mustard. Comparing **RMSE and MAE against the Persistence Baseline** is the true test of forecasting skill.
