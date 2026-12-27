"""Build a year of synthetic advertising data for a company that does not exist.

The company sells online bookkeeping by subscription to businesses of four sizes.
It is invented, and so is every number below. This script reads no input.

    python3 generate_data.py

Standard library only. The same seed gives the same files, byte for byte.

Two sources are written the way they come in real life, in two different shapes:

    data/yandex_direct_2025.csv   a report wizard export: a title above the header,
                                  months as text, dashes instead of zeros
    data/display_media_2025.csv   a tidy table of the team that buys display advertising
    data/segments.csv             what a client of each size is worth, the assumptions
"""

import csv
import hashlib
import math
import random
from datetime import date
from pathlib import Path

SEED = 20250101
YEAR = 2025
OUT = Path(__file__).with_name("data")

# Client sizes and what the model assumes about them. A fee is what one client pays
# per month, a conversion is the share of leads that become clients.
SEGMENTS = ("micro", "small", "medium", "enterprise")
MONTHLY_FEE = {"micro": 700, "small": 3_500, "medium": 14_000, "enterprise": 110_000}
SALES_CONVERSION = {"micro": 0.12, "small": 0.11, "medium": 0.09, "enterprise": 0.05}

# Whom a campaign is written for: clicks per ad group a month, cost per click in
# roubles, leads per click, and who really answers.
#
# The point of the project is planted here. An enterprise lead costs about ten times
# more than a micro one. Judged by cost per lead those campaigns are the worst in the
# account, judged by what the clients bring in a year they are the best.
AUDIENCES = {
    "micro":      (260, 45, 0.040, (0.85, 0.12, 0.03, 0.00)),
    "small":      (160, 80, 0.035, (0.30, 0.55, 0.13, 0.02)),
    "medium":     (90, 140, 0.027, (0.10, 0.30, 0.50, 0.10)),
    "enterprise": (45, 260, 0.022, (0.03, 0.10, 0.37, 0.50)),
}
# The advertising network does not choose the size of the company it is shown to.
NETWORK = (900, 18, 0.008, (0.62, 0.28, 0.08, 0.02))
# Display campaigns buy attention, not leads.
DISPLAY = (2_400, 26, 0.0025, (0.55, 0.30, 0.12, 0.03))

SEARCH_CTR, NETWORK_CTR, DISPLAY_CTR = 0.065, 0.005, 0.002

PRODUCTS = {"bookkeeping": 1.3, "payroll": 1.0, "tax_reports": 0.9, "e_signature": 0.8}
AD_GROUPS = {"price": 1.2, "trial": 1.4, "how_to_choose": 0.8, "switch_from_paper": 0.6}
DEVICES = {"desktop": (0.66, 1.10), "mobile": (0.31, 0.80), "tablet": (0.03, 0.70)}
DISPLAY_FORMATS = ("video", "banner", "sponsored_article")

# January to December. Bookkeeping is bought before the tax season and after summer.
SEASON = (1.15, 1.20, 1.30, 1.10, 0.90, 0.80, 0.70, 0.75, 1.00, 1.05, 1.05, 1.00)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# Only random() is used: it is the one method Python promises to keep identical
# between versions. Everything else is built on top of it.
rng = random.Random(SEED)


def gauss():
    """One standard normal number, Box-Muller."""
    return math.sqrt(-2 * math.log(1 - rng.random())) * math.cos(2 * math.pi * rng.random())


def poisson(mean):
    """How many times something happens when it happens `mean` times on average."""
    if mean > 30:                        # large means: the normal curve is close enough
        return max(0, round(mean + math.sqrt(mean) * gauss()))
    limit, count, product = math.exp(-mean), 0, rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


def spread(leads, mix):
    """Split the leads between client sizes, one lead at a time."""
    counts = [0] * len(SEGMENTS)
    for _ in range(leads):
        point, index = rng.random(), 0
        while index < len(mix) - 1 and point >= mix[index]:
            point -= mix[index]
            index += 1
        counts[index] += 1
    return counts


def measure(clicks_expected, price, lead_rate, mix, ctr):
    """One row of any export: impressions, clicks, cost, leads by client size."""
    clicks = poisson(clicks_expected)
    impressions = max(clicks, poisson(clicks_expected / ctr))
    cost = round(clicks * price * math.exp(0.08 * gauss()), 2)
    return [impressions, clicks, f"{cost:.2f}"] + spread(min(clicks, poisson(clicks * lead_rate)), mix)


def yandex_direct():
    """Search and network campaigns by month, ad group and device."""
    campaigns = [(f"{product}_search_{audience}", size, SEARCH_CTR, AUDIENCES[audience])
                 for product, size in PRODUCTS.items() for audience in AUDIENCES]
    campaigns += [(f"{product}_network_all", size, NETWORK_CTR, NETWORK) for product, size in PRODUCTS.items()]

    rows = []
    for month, season in enumerate(SEASON):
        for number, (name, size, ctr, (clicks, price, lead_rate, mix)) in enumerate(campaigns, start=1):
            for group, group_leads in AD_GROUPS.items():
                for device, (share, device_leads) in DEVICES.items():
                    values = measure(clicks * size * season * share, price, lead_rate * group_leads * device_leads,
                                     mix, ctr)
                    # The export prints a dash where nothing was counted.
                    rows.append([f"{MONTHS[month]} {YEAR}", name, 2000 + number, group, device,
                                 *("-" if value == 0 else value for value in values)])
    return rows


def display_media():
    """Display campaigns by month. The team that buys them keeps its own table."""
    return [[date(YEAR, month + 1, 1).isoformat(), f"{product}_display_{form}",
             *measure(DISPLAY[0] * size * season / len(DISPLAY_FORMATS), DISPLAY[1], DISPLAY[2], DISPLAY[3], DISPLAY_CTR)]
            for month, season in enumerate(SEASON)
            for product, size in PRODUCTS.items()
            for form in DISPLAY_FORMATS]


def write(name, rows):
    path = OUT / name
    with path.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows(rows)
    print(f"{name:26} {len(rows):>6,} lines  sha256 {hashlib.sha256(path.read_bytes()).hexdigest()[:16]}")


def main():
    OUT.mkdir(exist_ok=True)
    write("yandex_direct_2025.csv", [
        ["Campaign statistics by month"],
        [f"Period {YEAR}-01-01 to {YEAR}-12-31"],
        [],
        ["Month", "Campaign", "Campaign ID", "Ad group", "Device", "Impressions", "Clicks", "Cost (RUB)",
         *(f"Leads {segment}" for segment in SEGMENTS)],
        *yandex_direct(),
    ])
    write("display_media_2025.csv", [
        ["month", "campaign_name", "impressions", "clicks", "cost_rub", *(f"leads_{segment}" for segment in SEGMENTS)],
        *display_media(),
    ])
    write("segments.csv", [
        ["segment", "segment_order", "monthly_fee_rub", "sales_conversion"],
        *([segment, order, MONTHLY_FEE[segment], SALES_CONVERSION[segment]]
          for order, segment in enumerate(SEGMENTS, start=1)),
    ])


if __name__ == "__main__":
    main()
