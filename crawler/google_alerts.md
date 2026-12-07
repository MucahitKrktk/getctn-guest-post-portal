# Google Alerts for new sites and competitor moves

Set up once at https://www.google.com/alerts from the GetCTN Google account.
For each query: **Show options** → How often: *At most once a week* · Sources: *Automatic* · Language: *English* (French for the FR ones) · Region: *Any* · Deliver to: **RSS feed**.
Then copy each feed's RSS link into `private/crawler/feeds.txt`. The weekly crawler reads them every Monday.

## Find new sites that take articles

| # | Query | Why |
|---|---|---|
| 1 | `"write for us" logistics Africa` | Africa logistics blogs that take contributors |
| 2 | `"guest post" "freight forwarding"` | Forwarder blogs |
| 3 | `"submit an article" "trade compliance"` | Compliance publications like AAEI |
| 4 | `"contribute" "supply chain" Africa magazine` | Regional supply chain titles |
| 5 | `"sponsored content" freight shipping news` | Trade titles that sell labelled posts |
| 6 | `"press release" freight forwarders Africa` | Notice sections like The Loadstar's |
| 7 | `"proposer un article" logistique Afrique` | French-language titles (West and Central Africa) |

## Watch the topic (news hooks and sites that cover it)

| # | Query | Why |
|---|---|---|
| 8 | `"cargo tracking note"` | Anyone writing about the topic is a possible host |
| 9 | `ECTN OR BESC OR "FERI" Africa shipping` | New rules are news hooks for the next post |
| 10 | `ARCCLA Angola` | Angola rule changes |
| 11 | `OGEFREM FERI` | DR Congo rule changes |

## Watch competitors

| # | Query | Why |
|---|---|---|
| 12 | `africactn` | Where the competitor publishes (it used The Loadstar in Nov 2025) |
| 13 | `"ECTN" "press release"` | Other providers' announcements and the sites that carry them |

The crawler skips sites already in the tracker, sites with spam signals (casino, crypto, "any topic", link selling) and sites with weak topic fit. Everything it keeps shows up in the **New sites** section of the portal with a verdict: **Check** (offer page found, good fit), **Ask** (good fit, no offer page: email them) or **Skip**.
