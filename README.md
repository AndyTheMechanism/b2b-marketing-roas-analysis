[![English](https://img.shields.io/badge/lang-English-2563eb?style=for-the-badge)](README.md) [![Русский](https://img.shields.io/badge/%D1%8F%D0%B7%D1%8B%D0%BA-%D0%A0%D1%83%D1%81%D1%81%D0%BA%D0%B8%D0%B9-64748b?style=for-the-badge)](README.ru.md)

# Expensive leads from large companies pay back better than cheap ones

A lead from ads aimed at large companies costs 11,749 roubles, from ads aimed at micro
businesses 1,130. Judged on that alone, the ads for large companies should be switched off. I
worked out how much the clients bring in their first year, and the order turned round: for every
rouble of advertising large companies return 1.56 roubles, micro businesses 0.75. But that rests
on my assumption that 5% of the leads from large companies end in a sale, and only the sales
team knows the real share. So I'm not adding money there yet. I would start by testing display
advertising (banners and videos), which returns only 0.31.

<a href="images/dashboard.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/dashboard_dark.png">
    <img alt="The Power BI report" src="images/dashboard.png">
  </picture>
</a>

*The Power BI report. On the left is the cost of a lead, in the middle the return on a rouble of
advertising. The chart on the right shows what share of the leads from large companies must end
in a sale for them to stay first.*

The company is made up. It is an online bookkeeping service, and a script in this repository
creates a year of its advertising. The report is made in Power BI, and the second calculation
that checks it is in Python.

## The problem

The cost of a lead is known at once, so that is what ads are judged by. The money from a client
comes in over months, and a large company pays many times more than a small one. If you only look
at the cost of a lead, ads aimed at large companies will always lose, even when they are the most
profitable.

## How I worked it out

### From leads to clients

Only some of the people who enquire go on to buy. I assume that 12% of the leads from micro
businesses end in a sale and only 5% of those from large companies, and divide the spend by the
clients we can expect. Smaller companies respond to the ads for large ones too. Large companies
themselves are half of the leads there, 98 of 195, and the others buy more often. One client from
the ads for micro businesses costs 9,576 roubles, from the ads for large companies 164,227.

### What a client brings in over a year

I multiply the monthly fee, from 700 roubles for a micro business to 110,000 for a large company,
by a margin of 60% and by the number of months paid for. Every month 5% of the clients leave, so
the average client pays 9.2 times in the first year. Multiply by twelve out of habit, and all the
ads look 31% more profitable than they are.

### Spend against income

| Ads aimed at | Lead | Client | Brings in a year | Returns per rouble |
|---|---:|---:|---:|---:|
| micro businesses | 1,130 ₽ | 9,576 ₽ | 7,161 ₽ | 0.75 |
| small | 2,368 ₽ | 21,723 ₽ | 26,427 ₽ | 1.22 |
| medium | 5,194 ₽ | 55,107 ₽ | 79,288 ₽ | 1.44 |
| large | 11,749 ₽ | 164,227 ₽ | 256,120 ₽ | 1.56 |
| anyone, partner sites | 2,271 ₽ | 19,931 ₽ | 16,202 ₽ | 0.81 |
| anyone, display | 9,718 ₽ | 87,831 ₽ | 27,386 ₽ | 0.31 |

Less than one in the last column means that the ads didn't pay back in the first year. The
larger the client, the more expensive the lead and the higher the return.

### Where the conclusion breaks

The weak spot is the share of leads from large companies that end in a sale. It is my assumption,
so I put it on a slider. At 5% large companies are ahead of medium ones, 1.56 against 1.44. Below
4.1% medium ones are ahead, and below 2.9% large ones don't pay back within the year. But they
beat micro businesses even at 2%.

Besides, 5% of 98 leads is five clients. One deal more or less moves the return by 0.26, and first
place is easy to lose.

## What I concluded

An expensive lead from a large company is worth its price, but so far only on paper. I would
increase that budget after the sales team gives us the real share of leads that buy. If it is
above 4.1%, large companies stay first.

Display advertising is a clearer case. It takes 19% of the spend and returns 0.31 within the year.
Without it the advertising as a whole would return 1.14 instead of 0.98. But people may have seen
a banner and enquired later through search, and this data can't show that. So I suggest switching
display off in half of the regions for four months and comparing how many leads the other ads
bring in each half. If there are at least 14.5% fewer without the banners, display should come
back.

Ads for micro businesses and on partner sites don't pay back in the first year either. If clients
keep leaving at 5% a month, they return the money in months 19 and 17. Whether that is too long
to wait is up to the company.

The table leaves out the second year, discounts and the salaries of the sales team. The margin
and the rate of leaving are the same for all sizes, and in real life they surely differ.

## Where AI helped and how I kept it in check

An AI assistant wrote the code, and it also suggested switching display off for a month to see
what happens. That sounds sensible, but a month is too short. By my calculation a drop of 14.5%
would be noticed within a month only one time out of three. The other times it would be lost in
ordinary ups and downs, and we would decide that nobody needs the banners. Over four months it
shows 87 times out of 100, so I suggest four.

The numbers are easier to keep an eye on. The whole model is calculated twice, in Power BI and
separately in Python, and `check_model.py` compares 1,008 numbers: every type of ad and every
month, with the sliders in two positions. It can't check the assumptions, and those are my
responsibility.

## See it for yourself

The report is `dashboards/ROAS.pbix`. It opens in Power BI Desktop straight away with the data
already inside. Without Power BI, Python runs the same model, and there is nothing to install:

```bash
python3 check_model.py                                   # second calculation, comparison
python3 check_model.py --enterprise-conversion 0.03      # what if 3% of the large companies buy
python3 generate_data.py                                 # creates the data again
```

<details>
<summary>Details for people who will read the code</summary>

```
LTV  = monthly fee × margin × paid months
CAC  = spend / expected clients
ROAS = LTV / CAC
```

LTV here is the margin from one client in the first twelve months, CAC is the cost of winning one
client, ROAS is the return on a rouble of advertising. That is stricter than the usual revenue
divided by spend, which would give large companies 2.60.

Everything is calculated for each client size separately and only then added up. An average fee
across all sizes would hide the difference this whole calculation is about.

The statistics live in two places and look different. The export from Yandex Direct, the Russian
counterpart of Google Ads, has an extra title above the table, months written as words and dashes
instead of zeros. The display table has other column names. Power Query puts both into the same
layout.

The paid months are the sum 1 + 0.95 + 0.95² and so on up to the twelfth month, which is 9.2.
The fee and the share that buys are in `data/segments.csv` for each size. The margin, the
retention and the share of leads from large companies that buy are on sliders, and the report
takes them from there.

If large clients stay longer than the others, 98% a month against 95%, they come first from
3.5%. If they leave sooner, 92%, they need 4.8%. At 95% display would never pay back.

The threshold of 14.5% and the chance to notice such a drop over different numbers of months are
printed by `check_model.py`. It takes the ordinary ups and downs as the square root of the number
of leads.

To refresh the report, point the `DataFolder` parameter to your copy of `data`.

The report opens in its light theme. For the dark one press Import theme on the Design tab
and choose `dashboards/dark_theme.json`.

<a href="images/model_view.png">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/model_view_dark.png">
    <img alt="Data model" src="images/model_view.png">
  </picture>
</a>

</details>

| Where | What |
|---|---|
| `generate_data.py` | invents the company and its advertising |
| `data/` | two exports and the table of assumptions |
| `check_model.py` | second calculation, compared with the report |
| `dashboards/` | the report, its dark theme, the query `check.dax` with its saved result, and the same report as text in `source` |

The first version of this project appeared in February 2026. In December I rebuilt it from
scratch and committed it part by part.

MIT licence, see [LICENSE](LICENSE).
