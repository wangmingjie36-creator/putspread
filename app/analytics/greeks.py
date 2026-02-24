from __future__ import annotations

import math
from dataclasses import dataclass


SQRT_2PI = math.sqrt(2 * math.pi)


def norm_pdf(x: float) -> float:
    return math.exp(-(x**2) / 2) / SQRT_2PI


def norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


@dataclass(frozen=True)
class Greeks:
    iv: float
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


def _d1_d2(s: float, k: float, t: float, r: float, sigma: float) -> tuple[float, float]:
    if s <= 0 or k <= 0 or t <= 0 or sigma <= 0:
        return 0.0, 0.0
    d1 = (math.log(s / k) + (r + 0.5 * sigma * sigma) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    return d1, d2


def bs_price(s: float, k: float, t: float, r: float, sigma: float, option_type: str) -> float:
    d1, d2 = _d1_d2(s, k, t, r, sigma)
    disc = math.exp(-r * t)
    if option_type.lower() == "call":
        return s * norm_cdf(d1) - k * disc * norm_cdf(d2)
    return k * disc * norm_cdf(-d2) - s * norm_cdf(-d1)


def implied_volatility(
    market_price: float,
    s: float,
    k: float,
    t: float,
    r: float,
    option_type: str,
    tol: float = 1e-4,
    max_iter: int = 100,
) -> float:
    if market_price <= 0 or s <= 0 or k <= 0 or t <= 0:
        return 0.0
    low, high = 1e-4, 5.0
    for _ in range(max_iter):
        mid = (low + high) / 2
        val = bs_price(s, k, t, r, mid, option_type)
        if abs(val - market_price) < tol:
            return mid
        if val > market_price:
            high = mid
        else:
            low = mid
    return (low + high) / 2


def compute_greeks(
    s: float,
    k: float,
    t: float,
    r: float,
    option_type: str,
    market_price: float,
) -> Greeks:
    sigma = implied_volatility(market_price=market_price, s=s, k=k, t=t, r=r, option_type=option_type)
    d1, d2 = _d1_d2(s=s, k=k, t=t, r=r, sigma=max(sigma, 1e-8))
    sign = 1 if option_type.lower() == "call" else -1

    delta = norm_cdf(d1) if sign == 1 else norm_cdf(d1) - 1
    gamma = norm_pdf(d1) / (s * max(sigma, 1e-8) * math.sqrt(max(t, 1e-8)))
    theta_common = -(s * norm_pdf(d1) * max(sigma, 1e-8)) / (2 * math.sqrt(max(t, 1e-8)))
    if sign == 1:
        theta = theta_common - r * k * math.exp(-r * t) * norm_cdf(d2)
        rho = k * t * math.exp(-r * t) * norm_cdf(d2)
    else:
        theta = theta_common + r * k * math.exp(-r * t) * norm_cdf(-d2)
        rho = -k * t * math.exp(-r * t) * norm_cdf(-d2)
    vega = s * norm_pdf(d1) * math.sqrt(max(t, 1e-8)) / 100

    return Greeks(iv=sigma, delta=delta, gamma=gamma, theta=theta / 365, vega=vega, rho=rho / 100)
