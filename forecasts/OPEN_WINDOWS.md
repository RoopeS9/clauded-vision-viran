# Automatic forecasts: buildings whose furniture window is open now

Made 29 Nov 2026 by `python -m forecasts.open_windows` with no hand steps; rules in its docstring, committed before the run. Units: population buildings whose opening date was stated in a public source (quote found word for word on the fetched page) and that are not open yet; buildings used to fit or test window v2 are left out.

- Candidates: 8; left out (used for v2): 3; already published: 1; **open forecasts: 4**.

| Building | Buyer | Opens (stated) | Window v2 | Light | Door (frozen v3) | Status | Evidence |
|---|---|---|---|---|---|---|---|
| Päiväkoti kannelmäki | Helsingin kaupunki, kaupunkiympäristön toimiala | 15 May 2027 | 15 May 2026 – 15 May 2027 | green | FRAMEWORK_CALL_OFF | open forecast | "Päiväkoti Kannelmäen perusparannus on arvioitu valmistuvan 5/2027." ([source](https://paatokset.hel.fi/fi/asia/hel-2026-013767)) |
| Jokilaaksojen koulutuskuntayhtymän | Jokilaaksojen koulutuskuntayhtymä | 15 Dec 2026 | 15 Dec 2025 – 15 Dec 2026 | green | OPEN | already published 12 Jan 2026 (inside v2): [Jokilaaksojen koulutuskuntayhtymä, Ylivieskan kamp](https://www.hankintailmoitukset.fi/fi/public/procedure/25306/enotice/37889/) | "Aikataulutavoite projektissa on saada uusi päärakennus valmiiksi vuoden 2026 loppuun mennessä." ([source](https://jedu.fi/jedun-kalajoen-yksikon-uusi-paarakennus-valmistuu-kovaa-vauhtia)) |
| Kalevanniemen kampus | Naantalin kaupunki | 15 Dec 2026 | 15 Dec 2025 – 15 Dec 2026 | green | OPEN | open forecast | "Rakennuskannan arvioidaan olevan valmiina ja käytössä 12/2026." ([source](https://www.naantali.fi/sites/default/files/media/file/Osavuosikatsaus%201-6_2026%20Naantalin%20kaupunki.pdf)) |
| Kauhajoen lukion | Suupohjan koulutuskuntayhtymä | 15 Sep 2027 | 15 Sep 2026 – 15 Sep 2027 | green | DPS | open forecast | "Tällä hetkellä eletään vielä työmaan keskellä, mutta jo syksyllä 2027 lukiolaiset pääsevät aloittamaan upeissa, uusissa tiloissa!" ([source](https://www.facebook.com/vuoksi.fi/videos/t%C3%A4n%C3%A4%C3%A4n-oli-t%C3%A4ydellinen-syksyinen-p%C3%A4iv%C3%A4-tallentaa-droneotoksia-kauhajoen-kehittyv/2653073211857964/)) |
| Kivimäen koulu | Vantaan kaupunki | 15 Jan 2027 | 15 Jan 2026 – 15 Jan 2027 | green | OPEN | open forecast | "Korjatut tilat on tarkoitus ottaa käyttöön vuoden 2027 alkaessa." ([source](https://www.vantaa.fi/fi/ajankohtaista/uutinen/vantaa-investoi-kouluihin-hyvat-tilat-oppilaille)) |

Club lines (frozen check, then the club's own notice):

- **Päiväkoti kannelmäki:** Covered by Helsingin kaupungin sosiaali-, terveys- ja pelastustoimiala's framework "Erityisasumisen kalusteet", expires 2028-05-31; holders Isku Spaces Oy, Modeo Oy, Junet Oy, Kuopion Woodi Oy. Club notice: awarded; "Sopimuskauden aikana Tilaaja kilpailuttaa hankinnat kevennetyllä kilpailutuksella (minikilpailutus) puitejärjestelyyn kyseiselle osa-alueelle valittujen toimittajien kesken, mikäli hankittavan kokonaisuuden arvioitu arvo on vähintään 60 000 euroa/osa-alue." "Perussopimuskauden jälkeen on mahdollista tilaajan niin päättäessä jatkaa sopimusta enintään kahden vuoden mittaisella optiokaudella."
- **Kalevanniemen kampus:** Covered by Naantalin kaupunki's framework "Varhaiskasvatuksen kalusteet ja tekstiilit", expires 2027-12-14; holders not published. Club notice: old notices only (no eForms XML); 
- **Kauhajoen lukion:** Covered by Suupohjan koulutuskuntayhtymä's dynamic purchasing system "Kalustetarjouspyyntö Suupohjan koulutus- ja työllisyyskuntayhtymä maatalousoppil", expires 2029-06-13; holders not published.
- **Kivimäen koulu:** Covered by Vantaan kaupunki's framework "Vantaan kaupungin kirjastokalusteiden hankinta", expires 2027-04-14; holders F-inno Oy, Espoon Kaluste ja Rakennus Oy  Studiokaluste. Club notice: awarded; "Sopimuskausi on kaksi (2) vuotta, jonka jälkeen Tilaajalla on mahdollisuus kahteen (2) optiovuoteen, yksi (1) vuosi kerrallaan." "Hankintayksikkö ei sitoudu tarjouspyyntöasiakirjoissa esitettyihin euromääräisiin arvioihin tai tiettyihin hankintamääriin sopimuskaudella."

## Read by hand after the run (29 Nov; the rule's result above is unchanged)
- **Jokilaaksojen koulutuskuntayhtymän: the rule's match is wrong.** The unit's name is the buyer's name, so the name stem ("jokila") matched the
  buyer, and the notice it found (EF-37889, 12 Jan 2026) furnishes another building (Ylivieska campus, Vierimaantie 7). The building in the
  source is JEDU's new main building in Kalajoki. Its first named fit-out call is **kitchen equipment and furniture, 18 Nov 2026**
  ([EF-62330](https://www.hankintailmoitukset.fi/fi/public/procedure/40387/enotice/62330/), CPV 39314000), inside v2. No loose-furniture call
  names it yet, so by hand it stays an open forecast for loose furniture.
- **Both results:** by the rule, 4 open forecasts and 1 already published; by hand, **5 open forecasts for loose furniture** (one building
  already has its kitchen call, inside v2). The fix for later rules: don't fall back to the first word of a name that is the buyer's name.
- **Doors:** Kannelmäki (Helsinki) goes through Helsinki's own framework "Toimisto- ja julkitilakalusteet" (to 18 Sep 2028) by the frozen route;
  Helsinki's club orders aren't published, so the visible event is an order decision. For Kalevanniemi and Kivimäki the coverage line names a
  framework for another kind of building (early-childhood; library); the route rule ignores it and says own open call.
- **Kauhajoki:** the opening quote is from a video caption on a social-media page (found word for word on the fetched page); the weakest source here.
