# Win before the tender drops: write-up, caveman draft

29 Nov 2026

## The idea

Before a buyer buys, it tells the world. Not in a tender. Somewhere else.

- A builder says: "The school is ready in April 2028."
- A university says: "Our grant will buy seven machines."

We read those pages. Then we say: this tender is coming, for this kind of seller, around this time.

## How

1. Find the page.
2. Use a written rule.
3. Check the words are really on the page.
4. Write the forecast down. Mark it right or wrong later.

## Proof

| The page said | On | The tender came | Days later |
| --- | --- | --- | --- |
| "Building ready in summer 2026" ([builder's news](https://www.srv.fi/srv-yrityksena/ajankohtaista/sijoittajauutinen/srv-toteuttaa-research-hubin-tampereen-sahko), Tampere) | 7 May 2024 | 21 Dec 2025: [lab furniture for that building](https://www.hankintailmoitukset.fi/fi/public/procedure/24827/enotice/37017/) | 593 |
| "Our grant will buy seven machines" ([University of Oulu](https://ouluhealth.fi/biocenter-oulu-launched-a-bioparts-eakr-project/)) | 10 Sep 2025 | Four tenders so far. Each one prints the grant's name. | 28 to 351 |
| "These 102 hospitals got money" (Poland's health ministry) | 10 Mar 2025 | 39 of them tendered. Each tender prints the grant's number. | about 4 months |

One rule had a fair test. The rule: furniture is bought in the year before the building opens. We wrote it down first. Then we tested it. It was right 22 times out of 32.

90 cases from 20 countries, each quote re-checked on its page today: [proof wall](https://claude.ai/artifact/U93sW4sJYN8PoNDLEZB1aj).

## What is new

A grant is a shopping list. The tender later prints the grant's name. So we can match the two exactly. And it is early: for the Tampere and Oulu cases above, the buyer published no advance notice at all. The first notice of any kind was the tender.

## No black box

Every rule is one card: when we see this, we say that, because of this, tested like this.

A machine reads the pages. Code does the counting. No words on the page, no forecast.

## For a seller

Green light means act now. Join the buyer's framework. Or talk to the buyer before the specification is written. The gain is time: for the Tampere building the light was green 296 days before the tender. The tender itself gave 43 days to bid. Ready to use today: ten funded projects in Finland have said what they will buy and have not tendered yet. The list is in the repository ([sources/fi_grants/WATCH.md](sources/fi_grants/WATCH.md)).

## What failed

- Our first timing rule was too early. Right 11 times out of 50.
- Poland: we wanted half. We got 39 of 102.
- Furniture is often bought with no public tender. Then we cannot check the forecast.

We show every miss.

## Limits

For about one tender in four, the reason was already on a public page. We say when. We do not say who wins. None of our 251 open forecasts is scored yet.

## Links

- [Pitch](https://claude.ai/artifact/53koZ95aa4g91URCcEoTwS): click-through, with a saved run of the live page (source: [demos/pitch/](demos/pitch/))
- [Results in dots](https://claude.ai/artifact/XGhrwcsWV7LL6NSwrVE5SE): one sentence and one picture each (source: [demos/dots/](demos/dots/))
- [Result sheets](https://claude.ai/artifact/BE3LHnefRAMqRtVVx5wXsj): eight pages, one traffic light each
- [Proof wall](https://claude.ai/artifact/U93sW4sJYN8PoNDLEZB1aj): 90 cases with quotes and links
- [Code and rules](https://github.com/RoopeS9/clauded-vision-viran)
