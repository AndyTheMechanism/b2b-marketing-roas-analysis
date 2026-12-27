"""Recalculate the Power BI model in plain Python and compare it with the report.

    python3 check_model.py
    python3 check_model.py --margin 0.5 --retention 0.92 --enterprise-conversion 0.03

The report does the same arithmetic in DAX. This script is written separately and
reads the source files itself, so a mistake would have to be made twice to stay
hidden. It also lets you try the assumptions without Power BI. Standard library only.

At the end it compares itself with dashboards/report_answers.csv, the answers that
the report gave to the question in dashboards/check.dax: every audience and month,
with the sliders in two positions.
"""

import argparse
import csv
import math
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import NormalDist

DATA = Path(__file__).with_name("data")
REPORT = Path(__file__).with_name("dashboards") / "report_answers.csv"
SEGMENTS = ("micro", "small", "medium", "enterprise")


def audience(campaign):
    """bookkeeping_search_enterprise -> enterprise, everything else -> its channel."""
    if "_search_" in campaign:
        return campaign.rsplit("_", 1)[-1]
    return "network" if "_network_" in campaign else "display"


def read_sources():
    """Both sources in one shape: month as 2025-01-01, campaign, cost, leads by client size."""
    with (DATA / "yandex_direct_2025.csv").open(encoding="utf-8") as file:
        for _ in range(3):               # the title of the export and an empty line
            next(file)
        for row in csv.DictReader(file):
            number = lambda text: 0 if text == "-" else float(text)
            month = datetime.strptime(row["Month"], "%b %Y").date().isoformat()
            leads = [number(row[f"Leads {s}"]) for s in SEGMENTS]
            yield month, row["Campaign"], number(row["Cost (RUB)"]), leads
    with (DATA / "display_media_2025.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            leads = [float(row[f"leads_{s}"]) for s in SEGMENTS]
            yield row["month"], row["campaign_name"], float(row["cost_rub"]), leads


def paid_months(retention):
    """How many of the first twelve months an average client pays for.

    Everybody pays the first month, `retention` of them the second, retention
    squared the third. The sum of the twelve is below twelve unless nobody leaves.
    """
    return sum(retention ** month for month in range(12))


def roas_table(margin, retention, enterprise_conversion, only_month=None):
    with (DATA / "segments.csv").open(encoding="utf-8") as file:
        segments = {row["segment"]: row for row in csv.DictReader(file)}
    conversion = [float(segments[s]["sales_conversion"]) for s in SEGMENTS]
    if enterprise_conversion is not None:
        conversion[-1] = enterprise_conversion
    client_value = [float(segments[s]["monthly_fee_rub"]) * margin * paid_months(retention) for s in SEGMENTS]

    totals = defaultdict(lambda: [0.0, [0.0] * len(SEGMENTS)])
    for month, campaign, cost, leads in read_sources():
        if only_month and month != only_month:
            continue
        for key in (audience(campaign), "total"):
            totals[key][0] += cost
            totals[key][1] = [old + new for old, new in zip(totals[key][1], leads)]

    table = {}
    for key, (cost, leads) in totals.items():
        sales = sum(count * share for count, share in zip(leads, conversion))
        margin_of_all = sum(count * share * value for count, share, value in zip(leads, conversion, client_value))
        table[key] = {"cost": cost, "leads": sum(leads), "enterprise": leads[-1] / sum(leads),
                      "cost_per_lead": cost / sum(leads), "sales": sales, "cac": cost / sales,
                      "ltv": margin_of_all / sales, "roas": margin_of_all / cost}
    return table


def tipping_points(margin, retention):
    """The lowest shares of enterprise leads that must buy: to be the best size, to pay back."""
    best = pays_back = None
    for step in range(101):              # 0% to 10% by 0.1%, the same steps as in the report
        table = roas_table(margin, retention, step / 1000)
        enterprise, others = table["enterprise"]["roas"], max(table[s]["roas"] for s in SEGMENTS[:-1])
        if best is None and enterprise >= others:
            best = step / 1000
        if pays_back is None and enterprise >= 1:
            pays_back = step / 1000
    return best, pays_back


def display_test(table):
    """Display may feed the other channels: somebody sees a banner and comes back through search.

    Returns the drop in their leads that would make display worth its money, and the chance
    to notice such a drop when display is off in half of the regions for a few months.
    Leads come at random, so their number moves by about its square root even when nothing
    has changed. A difference counts as noticed when chance alone gives it once in twenty.
    """
    display, total = table["display"], table["total"]
    earned_by_others = total["roas"] * total["cost"] - display["roas"] * display["cost"]
    drop = (display["cost"] - display["roas"] * display["cost"]) / earned_by_others

    chances = {}
    for months in range(1, 7):
        half = (total["leads"] - display["leads"]) / 12 * months / 2      # leads in one half of the regions
        noise = math.sqrt(half + half * (1 - drop))
        chances[months] = NormalDist().cdf(half * drop / noise - NormalDist().inv_cdf(0.975))
    return drop, chances


def compare_with_report():
    """Compare every number the report gave with the same one counted here. Stop at the first difference.

    The answers belong to the segments.csv of the repository. After an edit of that file
    refresh the report and ask it again.
    """
    names = {"Cost": "cost", "Leads": "leads", "Cost per Lead": "cost_per_lead", "Expected Sales": "sales",
             "CAC": "cac", "LTV": "ltv", "ROAS": "roas"}
    compared = 0
    with REPORT.open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            sliders = [float(row[name]) for name in ("Margin", "Monthly Retention", "Enterprise Conversion")]
            table = roas_table(*sliders, only_month=row["Month Start"])
            for name, key in names.items():
                mine, theirs = table[row["Audience"]][key], float(row[name])
                if not math.isclose(mine, theirs, rel_tol=1e-6, abs_tol=1e-4):
                    where = f"{name} of {row['Audience']}, {row['Month Start']}"
                    sys.exit(f"\n{where}: {mine} here, {theirs} in the report")
                compared += 1
    print(f"\n{compared:,} numbers of the report compared by audience and month, all of them agree")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--margin", type=float, default=0.60)
    parser.add_argument("--retention", type=float, default=0.95, help="share of clients that stay every month")
    parser.add_argument("--enterprise-conversion", type=float,
                        help="share of enterprise leads that buy, taken from segments.csv if not given")
    args = parser.parse_args()

    table = roas_table(args.margin, args.retention, args.enterprise_conversion)
    print(f"{'audience':<11}{'cost':>15}{'leads':>8}{'enterprise':>12}{'per lead':>11}{'sales':>9}"
          f"{'CAC':>12}{'LTV':>12}{'ROAS':>7}")
    for key in (*SEGMENTS, "network", "display", "total"):
        r = table[key]
        print(f"{key:<11}{r['cost']:>15,.2f}{r['leads']:>8,.0f}{r['enterprise']:>12.1%}{r['cost_per_lead']:>11,.0f}"
              f"{r['sales']:>9,.2f}{r['cac']:>12,.0f}{r['ltv']:>12,.0f}{r['roas']:>7.2f}")

    print("\nROAS by the share of enterprise leads that buy")
    print(f"{'share':<11}" + "".join(f"{segment:>12}" for segment in SEGMENTS))
    for share in (0.05, 0.04, 0.03, 0.02, 0.01):
        table = roas_table(args.margin, args.retention, share)
        print(f"{share:<11.0%}" + "".join(f"{table[segment]['roas']:>12.2f}" for segment in SEGMENTS))

    print("\nHow many enterprise leads must buy")
    for goal, share in zip(("to be the best of the four", "to pay back within a year"),
                           tipping_points(args.margin, args.retention)):
        print(f"{goal:<28}{'more than 10%' if share is None else f'{share:.1%}'}")

    drop, chances = display_test(roas_table(args.margin, args.retention, args.enterprise_conversion))
    if drop > 0:                         # otherwise display pays back without any help
        print("\nDisplay is off in half of the regions")
        print(f"the other ads must lose {drop:.1%} of their leads to prove that display is worth its money")
        print("chance to notice it" + "".join(f"{months:>6} mo" for months in chances))
        print(" " * 19 + "".join(f"{chance:>9.0%}" for chance in chances.values()))

    compare_with_report()


if __name__ == "__main__":
    main()
