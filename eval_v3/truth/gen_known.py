import json, glob, os, collections
R='/home/user/clauded-vision-viran'
OUT=R+'/eval_v3/truth/train'
def raw(slug):
    for p in glob.glob(f'{R}/cases/heldout/raw/*_{slug}.json')+glob.glob(f'{R}/cases/heldout/r2/raw/*_{slug}.json'):
        return json.load(open(p))
def cand(slug,nid):
    d=raw(slug)
    for c in d.get('candidate_notices',[]):
        if c.get('id')==nid or c.get('hilma_id')==nid: return c
    fm=d.get('first_match')
    if fm and (fm.get('id')==nid or fm.get('hilma_id')==nid): return fm
    raise KeyError((slug,nid))
H='https://www.hankintailmoitukset.fi/fi/public/procedure/%s/enotice/%s/'
def hq(c):
    t=c['title']; w=c.get('why') or c.get('note')
    return t+(' || '+w if w else '')
def ev(url,date,quote,opened,st): return dict(url=url,date=date,quote=quote,opened=opened,source_type=st)
def hev(slug,nid,url,opened=None,quote=None):
    c=cand(slug,nid); return ev(url,c.get('date') or c.get('date_published'),quote or hq(c),opened,'hilma')

U={}  # slug -> dict
def add(slug,label,conf,evid,notes,value=None,decided=None,extra=None):
    u=dict(unit_id=slug,label=label,value_eur=value,decided_on=decided,evidence=evid,notes=notes,confidence=conf)
    if extra: u.update(extra)
    U[slug]=u

# ---------- visible, named calls / awards ----------
fm=lambda s: raw(s)['first_match_note']
add('kouvola_inkeroinen','OPEN','high',[hev('kouvola_inkeroinen','EF-10530',H%(7924,10530),None,
   raw('kouvola_inkeroinen')['first_match']['title']+' || '+fm('kouvola_inkeroinen'))],
   "Own call notice (type 16) by Kouvolan kaupunki naming the project; call 2024-06-04, award 2024-11-07, 800,000 EUR total, 4 lots (Lekolar-Printel, Martela-Keskus Offimar, F-inno). Sources: cases/heldout/raw/t1_kouvola_inkeroinen.json, route_test/buildings.md (URL). opened=null: source files do not say whether the notice was opened.",800000,'2024-11-07')
add('lieto_keskuskoulu','OPEN','high',[hev('lieto_keskuskoulu','EF-23195',H%(15736,23195),None,
   raw('lieto_keskuskoulu')['first_match']['title']+' || '+fm('lieto_keskuskoulu'))],
   "Own call notice (type 16) naming Taatilan yhtenäiskoulun yläkoulu (the new Keskuskoulu per the case evidence). Call 2025-04-11, award 2025-08-08, 530,000 EUR to Lekolar-Printel.",530000,'2025-08-08')
add('ahtari_kampus','OPEN','high',[hev('ahtari_kampus','EF-22065',H%(15021,22065)),
   hev('ahtari_kampus','EF-28882','hilma:2025-028882')],
   "Hilma buyer is Seinäjoen koulutuskuntayhtymä (Sedu, 1007629-5); mixed campus, Sedu vocational college plus Ähtäri upper secondary (city). Call 2025-03-20, awarded 2025-08-28 to Oy HM Profiili Ab (date as recorded in first_match_note). Earlier PIN OLD-153234 (2025-02-03) is a market survey, not a call. Value not stated.",None,'2025-08-28')
add('lappeenranta_paakirjasto','OPEN','high',[hev('lappeenranta_paakirjasto','OLD-150584','hilma:2024-150584'),
   hev('lappeenranta_paakirjasto','EF-17371','hilma:2024-017371'),
   hev('lappeenranta_paakirjasto','EF-26595','hilma:2025-026595')],
   "Several own open calls by Lappeenrannan kaupunki (0162193-3): special furniture OLD-150584 2024-11-01, bookshelves EF-17371 2024-12-01 (awarded EF-26595 2025-06-25), second bookshelf call EF-21091 2025-02-28 (awarded EF-28904 2025-08-29, Kitman Thulema AS). Owner company is Lappeenrannan Toimitilat Oy but calls are the city's. buildings.md URL for OLD-150584 had procedure/0, replaced with hilma: id per format rules. Values not stated.")
add('uusikaupunki_kirjasto','OPEN','high',[hev('uusikaupunki_kirjasto','EF-20465',H%(13152,20465)),
   hev('uusikaupunki_kirjasto','EF-24699','hilma:2025-024699'),hev('uusikaupunki_kirjasto','EF-30972','hilma:2025-030972')],
   "Own open calls by Uudenkaupungin kaupunki (0144036-6): shelving EF-20465 2025-02-13 (award EF-30970 2025-10-01, F-inno Oy) and other furniture EF-24699 2025-05-15 (award EF-30972 2025-10-01, five suppliers). Values not stated.")
add('oulu_saari','OPEN','high',[hev('oulu_saari','EF-11277',H%(8386,11277))],
   "Own call 2024-06-19 by Oulun kaupunki (0187690-1), awarded EF-15646 2024-10-20 (date as recorded), 447,575 EUR. History: this call was published BEFORE the completion statement (2025-03-20) that the test case used, so it is a late-signal case; ignore its route row in buildings.md (route_test/RESULTS.md).",447575,'2024-10-20')
add('oys_f','OPEN','high',[hev('oys_f','EF-10180',H%(7231,10180))],
   "Own call 2024-05-25 by Pohjois-Pohjanmaan hyvinvointialue (3221326-2), awarded EF-16896 2024-11-19 (date as recorded), 637,666.90 EUR. The OYS A-building furniture calls (OLD-142144/142566) are for another building.",637666.90,'2024-11-19')
add('vanha_vaasan_sairaala','DPS','high',[hev('vanha_vaasan_sairaala','EF-32659',H%(21836,32659),True)],
   "Call-off under Hansel's Toimitilakalusteet 2021-2025 DPS (class 1), by the hospital itself (0244688-2; owner Senaatti-kiinteistöt 1503388-4). Award date 2025-09-04, contract 2025-09-24, winner Isku Spaces Oy; only the award is public (call date unknown). value_eur is the ESTIMATED value 175,000 EUR from the notice, not an award sum. opened=true: first_match call_date_basis says the full notice XML was read.",175000,'2025-09-04')
add('liminga_koulukoti','DPS','high',[hev('liminga_koulukoti','EF-49575',H%(32982,49575),None,
   raw('liminga_koulukoti')['first_match']['title']+' || '+raw('liminga_koulukoti')['first_match']['note'])],
   "Award notice only (2026-05-22), reverse competition under Hansel Oy's Toimitilakalusteet 2021-2025 DPS, class 1; winner Isku Spaces Oy; no value in the index. Buyer is Valtion koulukodit Limingan koulukoti (0186550-8), not Senaatti. Call date unknown.")
add('tuusula_riihikallio','DPS','high',[hev('tuusula_riihikallio','EF-16738',H%(11747,16738),None,
   raw('tuusula_riihikallio')['first_match']['title']+' || '+fm('tuusula_riihikallio'))],
   "DPS internal competition under Hansel Päiväkoti- ja koulukalusteet 2021-2025 DPS, shared with Rykmentinpuisto campus. Tender request 15.11.2024, award decision 25.2.2025, award notices 2025-04-18 (EF-23564, EF-23566). value_eur left null: only lot ranges are stated (Riihikallio school furniture 490,000-510,000; preschool 10,000-12,000 EUR) and one procurement covers two campuses. Declared in the source: agent saw furniture supplier selections in minutes before fixing the case.",None,'2025-02-25')
add('rovaniemi_vaaranlampi','DPS','medium-high',[
   hev('rovaniemi_vaaranlampi','EF-9397',H%(7199,9397),None,
       raw('rovaniemi_vaaranlampi')['first_match']['title']+' || '+raw('rovaniemi_vaaranlampi')['first_match_note']),
   ev('route_test/RESULTS.md','2026-11-28',"Correction to the diagnosis pages: Vaaranlampi was not an early open call. It was a call-off under Hansel's school-furniture DPS (`linkedNotices` 581697-2021, shared with 32 other buyers' DPS notices). The award's own DPS flag is unset.",None,'reference')],
   "HISTORY: cases/heldout (RESULTS.md, light_score, diagnosis pages) first treated this as an early open call (call-off shown as 'early', route verdict OPEN). Newest correction, route_test/RESULTS.md and buildings.md, says DPS call-off via the linked parent notice 581697-2021; followed here. The award notice's own framework/DPS flag is unset, so the DPS label rests on the linkedNotices parent, hence medium-high. Award notice 2024-05-14, Martela Oyj, 580,000 EUR; call notice not found in Hilma (coverage from Aug 2023). Buyer Rovaniemen kaupunki 1978283-1. A later call 2024-11-25 'Vaaranlammen monitoimitalon päiväkodin kalusteet' (est. 140,000 EUR, national type 9902) is in the raw file.",580000,None)

# ---------- noodi, ikaalinen ----------
nd=json.load(open(R+'/cases/noodi_research_hub.json')); nev={e['id']:e for e in nd['evidence']}
add('noodi_research_hub','OPEN','high',[
   ev(nev['ev_noo_call_37017']['url'],'2025-12-21',"Noodin laboratoriokalusteiden hankinta || Hankinnassa on neljä (4) osa-aluetta: || Kalusteiden toimituksen aikataulu on vuoden 2026 toukokuun lopulla kohteen valmistumisen yhteydessä.",True,'hilma'),
   ev(nev['ev_noo_award_61695']['url'],'2026-11-12',"LOT-0001: tenders received 5 ... LOT-0004: tenders received 3 || SettledContract/IssueDate: 2026-05-11+03:00",True,'hilma')],
   "Lab-furniture open call 37017 (2025-025-037017) by Tampereen korkeakoulusäätiö sr (2844561-8), 4 lots; contracts concluded 2026-05-11, award notice 2026-11-12. value_eur 286,600 = award notice header (cases/noodi_summary.md; its four winning tenders sum to 286,800.59). opened=true: the quotes are Hilma XML fields (noodi_summary.md). Lab EQUIPMENT tenders (CPV 38) are a separate matter and not labelled here.",286600,'2026-05-11')
add('ikaalinen_valkean_ruusun','OPEN','high',[
   ev('hilma:2026-043609','2026-03-13',"Valkean ruusun koulun lisärakennuksen kalusteet || CPV 39000000, ContractNotices, framework_or_dps false",None,'hilma')],
   "Own call 2026-03-13 by Ikaalisten kaupunki (0203797-4) for the new extension, found in the Viran dataset/Hilma check (cases/auto/predictions.json, cases/ikaalinen_school.json outcomes). Hilma procedureId not recorded in the repo, so the URL is given as hilma: id. No award value recorded. route_test check as of 2025-08-31 said UNCLEAR (no own route found).")

# ---------- framework_check buildings ----------
add('pori_itaporin_paivakoti','FRAMEWORK_CALL_OFF','high',[
   ev('https://pori.cloudnc.fi/download/noname/%7B543640ba-ebe6-49f2-83e2-25678fd3c92c%7D/2287982','2025-08-21',"Kilpailutus toteutettiin Sarastian irtokalusteet-puitesopimuksen sisällä seuraavien sopimustoimittajien kesken ... Päätän, edellä mainittujen kriteerien perusteella, että päiväkoti Koivistoisen ensikertaiskalusteet -sopimustoimittajaksi valitaan varhaiskasvatuksen kalusteiden osalta Lekolar-Printel Oy.",True,'decision'),
   ev('https://pori.cloudnc.fi/download/noname/%7B543640ba-ebe6-49f2-83e2-25678fd3c92c%7D/2287982','2025-05-19',"Tarjouskilpailu käydään minikilpailutuksena Sarastia Oy:n kilpailuttaman irtokalusteiden puitejärjestelyn sisällä",True,'decision'),
   ev('https://pori.cloudnc.fi/download/noname/%7B073ae3ff-777f-4f3c-9c84-de65ab11d401%7D/2291084','2025-10-09',"Suorahankinta on perusteltu, koska kilpailuttamalla ei saatu yhtään tarjousta ja hankinnan arvo alittaa puitejärjestelyn kilpailutusrajan.",True,'decision')],
   "Sarastia Oy 'irtokalusteet' framework, mini-competition; winner Lekolar-Printel Oy (both lots). The office-furniture lot got no bids and was bought as a SMALL_DIRECT purchase under the framework's competition limit (decision 9.10.2025). The tender request (second item) is an attachment to the 21.8.2025 decision, dated 19.5.2025. value_eur null: only framework ceiling prices stated (205,000 and 35,000 EUR), not purchase sums. Source: route_test/framework_check.md.",None,'2025-08-21')
add('helsinki_kamppi_thk','FRAMEWORK_CALL_OFF','high',[
   ev('https://paatokset.hel.fi/fi/asia/hel-2026-009539/fc428e3a-f8a9-ced0-85db-a05cf2400000','2026-09-01',"Helsingin kaupungin sosiaali-, terveys- ja pelastustoimialalla on voimassa oleva puitejärjestely (HEL 2024-002789) kymmenen toimisto- ja julkitilakalustetoimittajan kanssa. Hankinta toteutettiin rajoitetulla menettelyllä, ns. minikilpailutuksena puitesopimustoimittajien kesken.",True,'decision')],
   "Kampin terveys- ja hyvinvointikeskus (not one of the 29 held-out; from route_test/framework_check.md). Mini-competition under HEL 2024-002789 (10 suppliers); covers the armchair / waiting-area lots only, other furniture lots may be separate call-offs not found. Winners Modeo, Input Interior, Vepsäläinen (ranked). About 77,000 EUR excl. VAT. Vepsäläinen's correction request was rejected 6.10.2026. Decision: Hankinta- ja sopimusjohtaja § 16, 01.09.2026.",77000,'2026-09-01')
add('tampere_lamminpaa','INSIDE_CONSTRUCTION_CONTRACT','medium',[
   ev('https://tampere.cloudnc.fi/download/noname/%7Bf9956c0b-965a-4c6f-9a16-6d63c570161a%7D/10202481','2025-12-08',"Hanke käsitti uudisrakennuksen sekä sen piha-alueen rakentamisen kalusteineen ja varusteineen täysin käyttökuntoon saatettuna",False,'decision')],
   "Building 2 (new build, ready 6/2025, the held-out case; developer Tampereen Tilapalvelut Oy 0211675-2 is a city company). Evidence is the City Board final-accounts text (Kaupunginhallitus § 521, 8.12.2025) saying the project included the building 'kalusteineen' - an [extract] only, and 'kalusteet' may mean fixed fittings rather than loose furniture, so medium. The decision naming the actual buying route was NOT found. Building 1 (renovation, ready 11/2026) is a different building bought by framework mini-competition (Tuomi Logistiikka, Perusopetusjohtaja § 87, 25.8.2026); do not transfer that to building 2. History: the frozen route tool said FRAMEWORK for this case (heldout raw); route_test/framework_check.md found the accounts text instead.",None,None)
add('oulu_tuira','UNKNOWN','low',[
   ev('avoindata.suomi.fi: Oulu ostolaskudata_2025.xlsx (cost centre 4234 Uusi Tuiran koulu)','2025-11-04',"MARTELA OYJ, account 4580 \"Kalusto\", 28,273.75 EUR, document date 251104; cost centre 4234 totals 288,440 EUR in 2025, all suppliers",True,'invoice'),
   ev('https://www.monetra.fi/oulu/palvelut/hankintapalvelut/hankintakalenteri','2024-10-01',"Irtokalusteet | 01.10.2024 | 30.11.2028 | DUO Interior Oy, Isku Spaces Oy, Kuopion Woodi Oy, Lekolar-Printel Oy, Martela Oyj, Tevella Oy, Modeo Oy, Smartblock Oy, Kitman Thulema AS, Framery Oy | Sopimuskausi voimassa",False,'reference')],
   "INFERRED, not established: route_test/framework_check.md infers a FRAMEWORK call-off from invoices (Martela, Lekolar, Tevella paid to the Tuira cost centre; Monetra 'Irtokalusteet' framework 1.10.2024-30.11.2028) but found no decision (Oulu's decision platform keeps only decisions on display), confidence medium-low. Labelled UNKNOWN so an inference is not used as ground truth; inferred_label=FRAMEWORK_CALL_OFF. Cost centre 4901 Martela invoices (~367 k EUR, 30.6-29.9.2025) cannot be tied to Tuira. Evidence date for the invoice item is the document date 251104. Buyer Oulun kaupunki 0187690-1.",None,None,{'inferred_label':'FRAMEWORK_CALL_OFF'})
add('lempaala_saaksjarvi','UNKNOWN','low',[
   ev('avoindata.suomi.fi: lempaalan-kunnan-ostolaskut-2025.xlsx (account 1195, cost centre 1302)','2025-04-11',"Isku Interior Oy/factoring about 196 k EUR on 11.4-14.5.2025 (largest line 92,890 EUR on 16.4.2025); Input interior Oy 103,882.60 EUR on 11.4.2025; Lekolar about 25 k EUR (May 2025); Martela 14,934 EUR (14.5.2025); Kinnarps 14,584.05 EUR (8.8.2025)",True,'invoice'),
   ev('https://www.lempaala.fi/uutiset/saaksjarven-koulun-uusi-laajennusrakennus-on-valmis','2025-03-31',"the extension was handed over on 31.3.2025 and teaching started in May",None,'news'),
   ev('https://isku.com/fi/oppimisymparistot/koulureferenssit/saaksjarven-koulu',None,"Isku Spaces oli mukana toteuttamassa ratkaisuja eri opetustiloihin ja yhteisiin alueisiin",False,'reference')],
   "INFERRED, not established: supplier Isku is confirmed (invoices + Isku reference), route is inferred as a framework (Tuomi Logistiikka invoiced Lempäälä 1.4 M EUR over 2021-2025, so Tuomi joint purchasing is likely but unconfirmed; framework not named); supplier confidence medium-high, route low-medium. No decision found (Lempäälä's decision system only keeps recent decisions). Labelled UNKNOWN; inferred_label=FRAMEWORK_CALL_OFF. The handover quote is the framework_check paraphrase of the 31.3.2025 news, not a verbatim line from the page. Buyer Lempäälän kunta (see heldout raw).",None,None,{'inferred_label':'FRAMEWORK_CALL_OFF'})
add('hamina_neuvotonkoulu','UNKNOWN','n/a',[
   ev('https://www.hamina.fi/en/neuvottoman-koulu-ja-paivakotihankkeen-sopimukset-allekirjoitettiin-raatihuoneella/','2024-12-19',"The purchase of furniture for the school and daycare centre is not included in the cost estimate.",False,'news'),
   ev('https://yle.fi/a/74-20104660','2024-08-14',"Kustannusarvio ei sisällä kalustehankintoja.",False,'news'),
   ev('https://yle.fi/a/74-20105065','2024-08-15',"Valiokunta esittää, että rakennus hankitaan seitsemän vuoden leasing-sopimuksella.",None,'news')],
   "Building is leased (7 years, built by Elementit-E, rent 450,000 EUR/yr) but the furniture is explicitly NOT in the cost estimate, so LEASE_OR_LIFECYCLE is not supported for the furniture; how it was bought was not found (web search of decisions and supplier references found nothing; Hamina has no purchase-invoice dataset). Buyer Haminan kaupunki 0242496-6. Heldout raw note: 'furniture may be part of the lease or bought outside Hilma' - the later framework_check evidence points against the lease part.")
add('kirkkonummi_gesterby','UNKNOWN','n/a',[
   ev('https://kirkkonummi.oncloudos.com/kokous/20252193-5-133914.PDF','2025-11-14',"Hankkeen rahoitus toteutetaan kiinteistöleasingilla",True,'construction_doc')],
   "Life-cycle project with YIT (20-year service), financed by property leasing. The investment report (status 14.11.2025) says nothing about furniture; nothing found on whether furniture is inside YIT's contract or bought separately (web search in Finnish and Swedish, supplier references, meeting PDFs). So not labelled LEASE_OR_LIFECYCLE. Buyer Kirkkonummen kunta; last own furniture purchase 2022-12-29 was an open call (route test, unrelated to this building).")
add('turku_paihde','UNKNOWN','n/a',[
   ev('https://www.varha.fi/fi/ajankohtaista/paihdehuollon-monipalvelukeskus-toivo-valmistunut-turun-mantymakeen','2025-10-30',"Varsinais-Suomen hyvinvointialue Varha vuokraa tilat Hemsöltä 20 vuoden vuokrasopimuksella.",False,'news')],
   "Hemsö built it; Varha rents it on a 20-year lease. Nothing found on how the furniture was bought or whether the lease includes it (Varha not in 2025 tutkihankintoja invoice data; Varha's own decision platform not searched). Not labelled LEASE_OR_LIFECYCLE: the lease of the premises is not evidence that furniture is in it. Raw note: Varha awarded the construction as buyer (EF-10374, 2.6.2024, 10,995,000 EUR) while Hemsö announced itself as developer, roles mixed.")
add('tampere_virastotalo','UNKNOWN','n/a',[
   hev('tampere_virastotalo','EF-20277','hilma:2025-020277')],
   "Only a prior information notice (market dialogue on the city hall furniture, 2025-02-09 by Tampereen kaupunki 0211675-2) is public; no contract or award notice found. City news 16.6.2025 said procurement services had just started the furniture competition, so the route probably ran outside the notice index (unverified). Tuomi's 'Toimistokalusteet' framework was awarded only on 8.9.2026, after the building was in use (6/2026); no furniture decision found. Not NOT_YET: building is in use.")
add('astra_abo','UNKNOWN','n/a',[],
   "No notice names Astra. buildings.md lists a DPS 'actual' (EF-22660, 2025-04-01, 'Åbo Akademi - Luokka 1 Toimitilakalusteet 2021-2025 (DPS) - Arken telefonkiosker', 30,000 EUR) but the raw file marks it names_project=false, relevance 'unrelated_cpv39_or_other_product', so it is NOT this building's purchase; follows the raw file. Åbo Akademi (0246312-1, tenant; owner Stiftelsen för Åbo Akademi has no Hilma ID) buys many small call-offs under Hansel's Toimitilakalusteet DPS plus generic EF-20441 (13.2.2025, 80,000 EUR, Isku Spaces); whether Astra furniture is inside them is not determinable from the notices.")

plain={
 'janakkala_tervakoski':"No furniture notice naming the project; municipality has 29 notices in the index since June 2023, none furniture. Buyer Janakkalan kunta.",
 'ylojarvi_valo':"No furniture notice found. Building owned by Tredu-Kiinteistöt Oy, developed by Tampereen Tilapalvelut Oy, Ylöjärvi main tenant; furniture buyer may be the city, Tredu or the lessor, only the city's ID was searched. Stated completion summer 2026 (now past on 2026-11-28), so NOT_YET is not claimed.",
 'loviisa_pelastusasema':"No furniture notice found. Contractor delivered a month early (Asura news 19.8.2025). Furniture may be inside the SR-contract or a below-threshold buy; not determined.",
 'kokkola_piispanmaki':"No named furniture call. Stated date is pupil move-in (autumn 2025). Furniture may have gone through Hansel DPS without a notice naming the school, unverified.",
 'nurmijarvi_lepsama':"No named furniture call. Modular building, contractor release 30.5.2025. Probably Hansel DPS without a naming notice, or not yet; unverified (inference only).",
 'siilinjarvi_ahmo':"No named furniture call. Life-cycle model (YIT, 20-year service): furniture may be inside the service contract, but no evidence found, so not labelled LEASE_OR_LIFECYCLE. Phase 1 2025, sports hall 2027.",
 'ylojarvi_kuru':"No named furniture call. Contractor release (Lapti). Route unknown (may be Hansel DPS call-offs by other entities, or not yet bought).",
 'karhula_paloasema':"No named furniture call. Fire station; small furniture needs, may be bought outside Hilma or via DPS (unverified).",
 'toholampi_paloasema':"No named furniture call. Small building (about 800 m2, estimate 2.6 M EUR); stated completion June 2026. Route unknown.",
}
for s,n in plain.items(): add(s,'UNKNOWN','n/a',[],n+" Absence from Hilma is not evidence of a route. Source: raw file in cases/heldout, route_test/buildings.md ('none visible').")

# ---- write ----
for s,u in U.items():
    json.dump(u,open(f'{OUT}/known_{s}.json','w'),ensure_ascii=False,indent=2)
print(len(U))
cnt=collections.Counter(u['label'] for u in U.values()); print(cnt)
# table
names={s:(raw(s)['project'] if raw(s) else s) for s in U}
names.update({'helsinki_kamppi_thk':'Kampin terveys- ja hyvinvointikeskus (Helsinki; not held-out)','noodi_research_hub':'Noodi (Research Hub), Tampere University (worked example)','ikaalinen_valkean_ruusun':'Valkean ruusun koulun laajennus, Ikaalinen (worked example)'})
rows=[]
for s,u in sorted(U.items(),key=lambda kv:(kv[1]['label'],kv[0])):
    rows.append(f"| {s} | {names[s][:60]} | {u['label']}{' (inferred '+u['inferred_label']+')' if u.get('inferred_label') else ''} | {u['confidence']} | {len(u['evidence'])} | {u['value_eur'] if u['value_eur'] is not None else ''} | {u['decided_on'] or ''} |")
labels=['OPEN','DPS','FRAMEWORK_CALL_OFF','INSIDE_CONSTRUCTION_CONTRACT','LEASE_OR_LIFECYCLE','USER_BOUGHT','SMALL_DIRECT','NOT_YET','UNKNOWN']
md="# Known truths (train): outcomes already established, as truth labels\n\nGenerated 2026-11-28 night from existing repo files only (cases/heldout, route_test, Noodi, Ikaalinen); no new research. One file per building: `eval_v3/truth/train/known_<slug>.json`.\n\n"
md+="Units: %d (29 held-out + Noodi + Ikaalinen + Helsinki Kamppi). Pori and Kamppi are framework_check buildings; Pori and Lamminpää are also held-out.\n\n"%len(U)
md+="## Counts per label\n\n| Label | n |\n|---|---|\n"+"\n".join(f"| {l} | {cnt.get(l,0)} |" for l in labels)+f"\n| **Total** | {len(U)} |\n\n"
md+="## All buildings\n\n| unit_id | Project | Label | Confidence | Evidence items | value_eur | decided_on |\n|---|---|---|---|---|---|---|\n"+"\n".join(rows)+"\n"
open(R+'/eval_v3/truth/known_truths.md','w').write(md)
