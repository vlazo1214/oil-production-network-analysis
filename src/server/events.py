"""Historical catalogue of Russia–Ukraine-war events that changed crude-oil trade.

Pure data. Each event follows the schema consumed by ``app.py``:

* ``cuts``     – route reductions the event caused (``to=None`` means every
                 destination of the exporter); ``[]`` marks a context-only event.
* ``offline``  – importers whose crude demand disappeared entirely.
* ``redirect`` – True when the exporter keeps the capacity freed by banned
                 routes and may sell it elsewhere.

Country names use the dataset (BACI) spellings; each entry lists accepted
alternatives, first match wins. Events are ordered by ``date``.
"""

RUSSIA = ["Russian Federation", "Russia"]

# EU member states, dataset spellings.
EU27 = [
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark",
    "Estonia", "Finland", "France", "Germany", "Greece", "Hungary", "Ireland",
    "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands",
    "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden",
]

# Members still allowed Russian crude after 5 Dec 2022: pipeline imports
# (southern Druzhba) and Bulgaria's seaborne derogation.
_EMBARGO_EXEMPT = {"Hungary", "Slovakia", "Czechia", "Bulgaria"}

EVENTS = [
    {
        "id": "invasion",
        "date": "2022-02-24",
        "announced": None,
        "title": "Russia invades Ukraine; Ukraine's refining is knocked out",
        "kind": "war",
        "summary": "The full-scale invasion and Russian strikes on Ukrainian oil "
                   "facilities ended Ukraine's own imports of crude for refining.",
        "details": [
            "Russia launched its full-scale invasion of Ukraine on 24 February 2022.",
            "Before the war Ukraine imported crude for its Kremenchuk refinery, the country's largest; "
            "pipeline operator Ukrtransnafta carried cargoes such as Algerian Saharan Blend there in 2021.",
            "On 2 April 2022 Russian strikes destroyed the Kremenchuk refinery's infrastructure, according to "
            "the regional governor; oil facilities near Odesa were hit the same weekend.",
            "The refinery was attacked again in April and May 2022, so Ukraine switched to importing finished "
            "fuels instead of crude.",
        ],
        "sources": [
            {"label": "Reuters, 3 Apr 2022",
             "url": "https://www.reuters.com/world/europe/ukraine-kremenchug-refiner-destroyed-after-attack-governor-2022-04-03"},
            {"label": "CEOBS, joint investigation into attacks on Kremenchuk refinery",
             "url": "https://ceobs.org/joint-investigation-into-the-attacks-on-kremenchuk-oil-refinery-ukraine"},
            {"label": "Interfax-Ukraine, 15 Jun 2021",
             "url": "https://en.interfax.com.ua/news/economic/750295.html"},
        ],
        "cuts": [],
        "offline": [["Ukraine"]],
        "redirect": False,
    },
    {
        "id": "canada_ban",
        "date": "2022-02-28",
        "announced": "2022-02-28",
        "title": "Canada bans Russian crude",
        "kind": "sanction",
        "summary": "Canada was the first G7 country to ban imports of Russian crude oil.",
        "details": [
            "Natural Resources Minister Jonathan Wilkinson announced the ban on 28 February 2022, four days "
            "after the invasion.",
            "The step was largely symbolic: Canada had not imported Russian crude since 2019, though it still "
            "bought some Russian refined products.",
            "Canada's own crude exports go almost entirely to the USA, so the ban did not change its role as a supplier.",
        ],
        "sources": [
            {"label": "Natural Resources Canada, 28 Feb 2022",
             "url": "https://www.canada.ca/en/natural-resources-canada/news/2022/02/government-of-canada-moves-to-prohibit-import-of-russian-oil.html"},
            {"label": "Financial Post, Mar 2022",
             "url": "https://financialpost.com/commodities/energy/oil-gas/finish-the-symbolic-move-go-all-the-way-canadas-ban-on-russian-crude-oil-could-be-expanded"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Canada"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "self_sanctioning",
        "date": "2022-03-08",
        "announced": None,
        "title": "Western oil majors and traders shun Russian crude",
        "kind": "market",
        "summary": "Before most legal bans took effect, many Western buyers stopped buying Russian crude "
                   "on their own.",
        "details": [
            "On 4 March 2022 Shell bought a cargo of Russian Urals crude from Trafigura at a record discount "
            "to Dated Brent.",
            "After public criticism Shell apologised on 8 March 2022 and said it would stop all spot purchases "
            "of Russian crude.",
            "TotalEnergies and other European refiners also stopped buying, although some landlocked "
            "refineries kept receiving Russian crude by pipeline.",
            "Traders also avoided Kazakh crude shipped through Russia's CPC terminal, fearing it would be "
            "confused with Russian oil.",
        ],
        "sources": [
            {"label": "Reuters, 8 Mar 2022",
             "url": "https://www.reuters.com/business/energy/shell-withdraw-russian-oil-gas-2022-03-08"},
            {"label": "Reuters, 16 Mar 2022",
             "url": "https://www.reuters.com/business/energy/countries-companies-shun-russian-crude-over-ukraine-invasion-2022-03-16"},
            {"label": "Reuters, 1 Mar 2022",
             "url": "https://www.reuters.com/business/energy/russian-oil-trade-disarray-over-sanctions-ships-turned-back-2022-03-01"},
        ],
        "cuts": [],
        "offline": [],
        "redirect": False,
    },
    {
        "id": "australia_ban",
        "date": "2022-03-11",
        "announced": "2022-03-11",
        "title": "Australia bans Russian oil",
        "kind": "sanction",
        "summary": "Australia banned imports of Russian oil and other energy products, following the US and UK.",
        "details": [
            "The Morrison government announced the ban on 11 March 2022 as an extension of its Russia sanctions.",
            "The ban did not apply to shipments already on their way to Australia.",
            "The government said the ban would not put Australia's fuel security at risk.",
        ],
        "sources": [
            {"label": "Australian Government DFAT, 11 Mar 2022",
             "url": "https://www.dfat.gov.au/news/news/russia-extension-sanctions-russia-prohibit-import-australia-russian-oil-and-other-energy-products"},
            {"label": "The Guardian, 11 Mar 2022",
             "url": "https://www.theguardian.com/world/2022/mar/11/australia-to-join-us-and-uk-in-banning-russian-oil-imports"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Australia"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "cpc_disruptions",
        "date": "2022-03-23",
        "announced": None,
        "title": "CPC pipeline outages hit Kazakh exports",
        "kind": "disruption",
        "summary": "Repeated stoppages at the Caspian Pipeline Consortium terminal near Novorossiysk "
                   "threatened most of Kazakhstan's crude exports.",
        "details": [
            "CPC carries Kazakh crude across Russia to the Black Sea; in 2024 it handled about 80% of "
            "Kazakhstan's crude exports (54.9 of 68.6 million tons).",
            "In March 2022 storm damage to two of the terminal's three single-point moorings suspended loadings; "
            "Russia warned exports could fall by up to 1 million barrels per day. Full loadings resumed in late May.",
            "On 6 July 2022 a Russian court ordered CPC to suspend operations for 30 days over an oil-spill "
            "case; exports kept flowing and the order was overturned on 11 July.",
            "In August 2022 divers found cracks in two moorings, again leaving one loading point in use until "
            "repairs finished in November 2022.",
            "The simulation removes CPC's 80% share of Kazakh exports for the year, a worst case for the "
            "stoppages; Kazakhstan cannot re-route these barrels elsewhere.",
        ],
        "sources": [
            {"label": "Reuters, 23 Mar 2022",
             "url": "https://www.reuters.com/business/energy/kazakh-cpc-oil-exports-suspended-due-storm-damage-ongoing-bad-weather-2022-03-23"},
            {"label": "Reuters, 6 Jul 2022",
             "url": "https://www.reuters.com/business/energy/caspian-pipeline-consortium-says-court-orders-suspension-operations-30-days-2022-07-06"},
            {"label": "Astana Times, Oct 2025 (2024 export routes)",
             "url": "https://astanatimes.com/2025/10/diversification-of-kazakhstans-oil-export-routes-new-opportunities-and-challenges"},
        ],
        "cuts": [{"from": ["Kazakhstan"], "to": None, "reduction": 0.8}],
        "offline": [],
        "redirect": False,
    },
    {
        "id": "us_ban",
        "date": "2022-04-22",
        "announced": "2022-03-08",
        "title": "United States bans Russian oil imports",
        "kind": "sanction",
        "summary": "Executive Order 14066 banned imports of Russian crude, with a wind-down for contracts "
                   "already signed.",
        "details": [
            "President Biden signed Executive Order 14066 on 8 March 2022, banning imports of Russian crude oil, "
            "LNG and coal.",
            "Treasury's General License 16 allowed deliveries under existing contracts until 22 April 2022.",
            "Treasury said Kazakh crude shipped through the CPC terminal in Russia was not covered by the ban.",
        ],
        "sources": [
            {"label": "US Treasury, 8 Mar 2022",
             "url": "https://home.treasury.gov/news/press-releases/jy0641"},
            {"label": "OFAC FAQ 1015 (wind-down)",
             "url": "https://ofac.treasury.gov/faqs/1015"},
            {"label": "Reuters, 8 Mar 2022",
             "url": "https://www.reuters.com/business/energy/biden-bans-russia-oil-imports-us-warns-gasoline-prices-will-rise-further-2022-03-08"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["USA", "United States"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "japan_phaseout",
        "date": "2022-05-09",
        "announced": "2022-05-09",
        "title": "Japan pledges to phase out Russian oil (Sakhalin exempt)",
        "kind": "sanction",
        "summary": "After a G7 call Japan agreed to phase out Russian oil but kept its stakes in the "
                   "Sakhalin projects.",
        "details": [
            "Prime Minister Fumio Kishida said on 9 May 2022 that Japan would phase out Russian oil imports "
            "but would take time to do so.",
            "Japan kept its stakes in the Sakhalin-1 and Sakhalin-2 oil and gas projects in Russia's Far East.",
            "When the G7 price cap started on 5 December 2022, Japan excluded crude from Sakhalin-2 from it.",
            "Japan imported Sakhalin Blend crude in January 2023 for the first time in eight months, so the "
            "simulated full cut is an upper bound.",
        ],
        "sources": [
            {"label": "The Japan Times, 9 May 2022",
             "url": "https://www.japantimes.co.jp/news/2022/05/09/national/japan-russisan-oil-sakhalin/"},
            {"label": "Reuters, 5 Dec 2022",
             "url": "https://www.reuters.com/business/energy/japan-sets-price-cap-russian-crude-oil-excluding-sakhalin-2-2022-12-05"},
            {"label": "S&P Global, 28 Feb 2023",
             "url": "https://www.spglobal.com/energy/en/news-research/latest-news/crude-oil/022823-japan-data-imports-russian-sakhalin-blend-crude-for-first-time-in-8-months-in-jan"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Japan"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "lithuania_stop",
        "date": "2022-05-22",
        "announced": None,
        "title": "Lithuania stops all Russian oil imports",
        "kind": "sanction",
        "summary": "Lithuania ended imports of Russian oil, gas and electricity in May 2022.",
        "details": [
            "Orlen Lietuva's Mažeikiai refinery, the only refinery in the Baltic states, said in March 2022 it "
            "would switch to Saudi crude.",
            "By early April 2022 the refinery was receiving no Russian crude.",
            "Lithuania's energy ministry announced that from Sunday 22 May 2022 the country would import no "
            "Russian oil, gas or electricity.",
        ],
        "sources": [
            {"label": "Lithuanian Ministry of Energy, 20 May 2022",
             "url": "https://enmin.lrv.lt/en/news/no-more-russian-oil-gas-and-electricity-imports-in-lithuania-from-sunday"},
            {"label": "The Baltic Times, 25 Mar 2022",
             "url": "https://www.baltictimes.com/orlen_lithuania_plans_to_refine_saudi_oil_only___minister/"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Lithuania"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "druzhba_transit_halt_2022",
        "date": "2022-08-04",
        "announced": None,
        "title": "Druzhba southern leg halted over transit fees",
        "kind": "disruption",
        "summary": "Russian crude through Ukraine to Hungary, Slovakia and Czechia stopped for about a week "
                   "because the transit fee could not be paid.",
        "details": [
            "Transneft said deliveries through Ukraine stopped on 4 August 2022 after its transit fee payment "
            "was returned because of EU sanctions rules for banks.",
            "Hungary's MOL and its Slovak unit Slovnaft offered to pay the transit fee themselves.",
            "Flows to Hungary and Slovakia resumed on 10–11 August, and to Czechia on 12 August 2022.",
            "The simulation treats the halt as if it had lasted a whole year.",
        ],
        "sources": [
            {"label": "Reuters, 9 Aug 2022",
             "url": "https://www.reuters.com/business/energy/russia-suspends-oil-exports-via-southern-leg-druzhba-pipeline-due-transit-2022-08-09"},
            {"label": "Reuters, 10 Aug 2022",
             "url": "https://www.reuters.com/business/energy/russian-oil-pipeline-flows-set-resume-after-hungary-settles-transit-bill-2022-08-10"},
            {"label": "Al Jazeera, 9 Aug 2022",
             "url": "https://www.aljazeera.com/news/2022/8/9/russian-oil-transit-via-ukraine-halted-due-to-western-sanctions"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Hungary"], ["Slovakia"], ["Czechia", "Czech Republic"]],
                  "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "eu_embargo",
        "date": "2022-12-05",
        "announced": "2022-06-03",
        "title": "EU embargo on Russian seaborne crude",
        "kind": "sanction",
        "summary": "The EU's sixth sanctions package banned Russian crude delivered by sea, exempting "
                   "pipeline crude and Bulgaria.",
        "details": [
            "The Council adopted the sixth package on 3 June 2022. Seaborne crude was banned after six months "
            "(5 December 2022), and refined products after eight months (5 February 2023).",
            "Pipeline imports were allowed 'for the time being', so Hungary, Slovakia and Czechia kept "
            "receiving Russian crude through the southern Druzhba leg.",
            "Bulgaria got a time-limited derogation for seaborne crude for Lukoil's Burgas refinery.",
            "Germany and Poland said they would also stop northern Druzhba imports. Germany stopped on "
            "1 January 2023, and Russia halted Druzhba supply to Poland on 25 February 2023.",
            "In the simulation, Russian crude to every EU member except Hungary, Slovakia, Czechia and Bulgaria is cut.",
        ],
        "sources": [
            {"label": "Council of the EU, 3 Jun 2022",
             "url": "https://www.consilium.europa.eu/en/press/press-releases/2022/06/03/russia-s-aggression-against-ukraine-eu-adopts-sixth-package-of-sanctions"},
            {"label": "European Commission Q&A on the 6th package",
             "url": "https://ec.europa.eu/commission/presscorner/detail/en/qanda_22_2823"},
            {"label": "Reuters, 25 Feb 2023",
             "url": "https://www.reuters.com/markets/commodities/russia-halts-pipeline-oil-supplies-poland-pkn-orlen-ceo-says-2023-02-25"},
        ],
        "cuts": [{"from": RUSSIA,
                  "to": [[name] for name in EU27 if name not in _EMBARGO_EXEMPT],
                  "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "uk_ban",
        "date": "2022-12-05",
        "announced": "2022-03-08",
        "title": "United Kingdom ban on Russian oil takes effect",
        "kind": "sanction",
        "summary": "The UK phased out Russian oil during 2022 and made imports illegal from 5 December 2022.",
        "details": [
            "Business Secretary Kwasi Kwarteng announced on 8 March 2022 that the UK would phase out Russian "
            "oil and oil products by the end of 2022.",
            "The government gave businesses the rest of the year to find other supplies.",
            "A later amendment moved the legal import ban from 31 December to 5 December 2022, the same day "
            "as the EU embargo.",
        ],
        "sources": [
            {"label": "GOV.UK, 8 Mar 2022",
             "url": "https://www.gov.uk/government/news/uk-to-phase-out-russian-oil-imports"},
            {"label": "GOV.UK, amendments to the Russia sanctions regulations",
             "url": "https://www.gov.uk/guidance/look-up-amendments-to-the-russia-sanctions-regulations"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["United Kingdom"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "price_cap",
        "date": "2022-12-05",
        "announced": "2022-12-02",
        "title": "G7 $60 price cap and the shadow fleet",
        "kind": "sanction",
        "summary": "Western shipping, insurance and finance could carry Russian crude to other countries only "
                   "if it was sold at or below $60 per barrel.",
        "details": [
            "The G7, the EU and Australia (the Price Cap Coalition) agreed on 2–3 December 2022 on a $60/bbl "
            "cap on Russian seaborne crude.",
            "The cap was meant to keep Russian oil on the world market while cutting Moscow's revenue; buyers "
            "outside the coalition could still use Western services if they paid no more than the cap.",
            "Russia built up a 'shadow fleet' of older tankers without Western insurance. In October 2023 the "
            "coalition issued a shipping advisory, and Treasury began sanctioning tankers that broke the cap.",
            "A June 2024 Kyiv School of Economics study counted 185 shadow-fleet tankers carrying crude without "
            "International Group P&I insurance.",
        ],
        "sources": [
            {"label": "US Treasury fact sheet, 2 Dec 2022",
             "url": "https://home.treasury.gov/news/press-releases/jy1141"},
            {"label": "US Treasury, Price Cap Coalition advisory, 12 Oct 2023",
             "url": "https://home.treasury.gov/news/press-releases/jy1797"},
            {"label": "KSE Institute, Global Shadow Fleet, Jun 2024",
             "url": "https://kse.ua/wp-content/uploads/2024/06/Global-Shadow-Fleet-June-2024.pdf"},
        ],
        "cuts": [],
        "offline": [],
        "redirect": False,
    },
    {
        "id": "russia_response",
        "date": "2023-02-01",
        "announced": "2022-12-27",
        "title": "Russia bans sales under the price cap and cuts output",
        "kind": "sanction",
        "summary": "Moscow banned crude sales to buyers who applied the price cap and then announced a "
                   "production cut.",
        "details": [
            "Putin's decree of 27 December 2022 banned supplies of crude to countries and companies that "
            "applied the price cap in their contracts, starting 1 February 2023, for five months.",
            "On 10 February 2023 Deputy Prime Minister Alexander Novak announced that Russia would cut oil "
            "output by 500,000 barrels per day, about 5%, in March.",
            "Reuters reported that Russia did not consult OPEC+ before announcing the cut.",
        ],
        "sources": [
            {"label": "Reuters, 27 Dec 2022",
             "url": "https://www.reuters.com/business/energy/putin-bans-russian-oil-exports-countries-that-imposed-price-cap-decree-2022-12-27"},
            {"label": "President of Russia, decree of 27 Dec 2022",
             "url": "http://en.kremlin.ru/acts/news/70196"},
            {"label": "Reuters, 10 Feb 2023",
             "url": "https://www.reuters.com/business/energy/russia-cut-oil-output-by-500000-bpd-march-2023-02-10"},
        ],
        "cuts": [],
        "offline": [],
        "redirect": False,
    },
    {
        "id": "asia_pivot",
        "date": "2023-06-14",
        "announced": None,
        "title": "India, China and Türkiye become Russia's main buyers",
        "kind": "market",
        "summary": "Crude that Europe stopped buying went mostly to Asia and Türkiye at a discount.",
        "details": [
            "The IEA reported that in May 2023 India and China took about 80% of Russia's crude exports.",
            "Russian seaborne crude exports averaged 3.87 million barrels per day in May 2023, the highest "
            "since the invasion.",
            "Shipments of Russian Urals to Türkiye reached a record of about 400,000 barrels per day in "
            "November 2023, some 14% of Russia's seaborne exports that month.",
            "The simulation does not model this shift, because it only re-routes oil to importers that are "
            "short. The 'observed' flows show it instead.",
        ],
        "sources": [
            {"label": "The Hindu (IEA Oil Market Report), Jun 2023",
             "url": "https://www.thehindu.com/business/india-china-bought-80-of-russias-oil-in-may-international-energy-agency/article66975192.ece"},
            {"label": "IEA Oil Market Report, June 2023",
             "url": "https://www.iea.org/reports/oil-market-report-june-2023"},
            {"label": "Reuters, 18 Dec 2023",
             "url": "https://www.reuters.com/business/energy/turkey-saves-2-bln-russian-oil-imports-soar-despite-sanctions-2023-12-18"},
        ],
        "cuts": [],
        "offline": [],
        "redirect": False,
    },
    {
        "id": "ukraine_strikes",
        "date": "2023-08-04",
        "announced": None,
        "title": "Ukraine strikes Russian oil ports and refineries",
        "kind": "war",
        "summary": "Ukrainian sea and air drones began hitting Russian export ports and refineries, causing "
                   "short stoppages rather than lasting cuts to crude exports.",
        "details": [
            "On 4 August 2023 a Ukrainian sea-drone attack on Novorossiysk was the first on a Russian commercial "
            "port; ship traffic stopped for a few hours.",
            "On 21 January 2024 a suspected drone attack started a fire at Novatek's Ust-Luga fuel terminal on "
            "the Baltic, which partly suspended operations.",
            "Drone strikes in early 2024 shut about 14% of Russia's refining capacity, by Reuters' estimate.",
            "Because its refineries were damaged, Russia raised its planned crude exports from western ports in "
            "March 2024 by almost 200,000 barrels per day.",
        ],
        "sources": [
            {"label": "AP, 4 Aug 2023",
             "url": "https://apnews.com/article/russia-ukraine-drones-black-sea-407a02ccfb2b1951c5afe9ec2269eed8"},
            {"label": "Reuters, 4 Apr 2024",
             "url": "https://www.reuters.com/world/europe/ukraine-strikes-may-have-hit-15-russian-refinery-capacity-nato-official-2024-04-04"},
            {"label": "Reuters, 18 Mar 2024",
             "url": "https://www.reuters.com/markets/commodities/russian-oil-exports-its-western-ports-revised-up-10-march-amid-refinery-outage-2024-03-18"},
        ],
        "cuts": [],
        "offline": [],
        "redirect": False,
    },
    {
        "id": "bulgaria_stop",
        "date": "2024-03-01",
        "announced": "2023-12-19",
        "title": "Bulgaria ends Russian crude imports early",
        "kind": "sanction",
        "summary": "Bulgaria gave up its EU derogation ten months early and stopped importing Russian crude.",
        "details": [
            "Bulgaria's only refinery, at Burgas, is owned by Lukoil and had kept processing Russian crude "
            "under an EU derogation that ran until the end of 2024.",
            "In December 2023 parliament voted to ban processing Russian crude from 1 March 2024.",
            "Bulgaria had also put a 60% tax on the Burgas refinery's revenue.",
            "Imports stopped on 1 March 2024.",
        ],
        "sources": [
            {"label": "Interfax-Ukraine, 1 Mar 2024",
             "url": "http://en.interfax.com.ua/news/economic/970991.html"},
            {"label": "Anadolu Agency, 19 Dec 2023",
             "url": "https://www.aa.com.tr/en/energy/oil/bulgaria-bans-processing-of-russian-oil-from-march-1-2024/39837"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Bulgaria"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "lukoil_transit_ban",
        "date": "2024-07-18",
        "announced": "2024-06-24",
        "title": "Ukraine's sanctions stop Lukoil crude to Hungary and Slovakia",
        "kind": "sanction",
        "summary": "Kyiv banned Lukoil from transiting oil through Ukraine, which removed the largest Russian "
                   "supplier from the southern Druzhba leg.",
        "details": [
            "On 24 June 2024 Ukraine expanded its sanctions on Lukoil to include a ban on transiting oil "
            "through Ukrainian territory.",
            "Hungary disclosed on 16 July 2024 that Lukoil's deliveries had stopped. Hungary and Slovakia "
            "asked the European Commission to mediate on 22 July.",
            "Lukoil had supplied about 40% of the Russian crude sent to Hungary and Slovakia, roughly 30% of "
            "their demand. Czechia, which bought from other Russian suppliers, was not affected.",
            "On 9 September 2024 MOL announced it would take ownership of the crude at the Belarus–Ukraine "
            "border, so it was no longer Lukoil's oil in transit.",
        ],
        "sources": [
            {"label": "Reuters, 18 Jul 2024",
             "url": "https://www.reuters.com/business/energy/slovakia-hungary-say-ukraine-has-halted-lukoils-russian-oil-transit-2024-07-18"},
            {"label": "OSW Centre for Eastern Studies, 26 Jul 2024",
             "url": "https://www.osw.waw.pl/en/publikacje/analyses/2024-07-26/hungarian-slovak-dispute-ukraine-suspension-lukoil-oil-supplies"},
            {"label": "MOL Group, 9 Sep 2024",
             "url": "https://molgroup.info/en/investor-relations/investor-news/mol-reached-agreements-on-securing-the-transportation-of-crude-oil-on-the-druzhba-pipeline"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Hungary"], ["Slovakia"]], "reduction": 0.4}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "czechia_stop",
        "date": "2025-04-17",
        "announced": "2025-01-14",
        "title": "Czechia stops using Russian crude",
        "kind": "market",
        "summary": "An enlarged TAL pipeline from Italy let Czechia replace all Druzhba crude.",
        "details": [
            "The upgrade that raised the TAL pipeline's capacity for deliveries to Czechia was completed in "
            "January 2025.",
            "Pipeline operator MERO began larger TAL shipments in April 2025.",
            "On 17 April 2025 Prime Minister Petr Fiala announced that Czechia was supplied only with "
            "non-Russian oil for the first time.",
        ],
        "sources": [
            {"label": "Government of the Czech Republic, 17 Apr 2025",
             "url": "https://vlada.gov.cz/en/media-centrum/aktualne/prime-minister-fiala-the-czech-republic-has-definitively-freed-itself-from-dependence-on-russian-oil-219417"},
            {"label": "Reuters, 17 Apr 2025",
             "url": "https://www.reuters.com/world/europe/czech-republic-becomes-fully-independent-russian-oil-government-says-2025-04-17"},
            {"label": "Reuters, 14 Jan 2025",
             "url": "https://www.reuters.com/business/energy/czech-repulics-need-russian-oil-ended-by-pipeline-upgrade-2025-01-14"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Czechia", "Czech Republic"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "druzhba_strikes_2025",
        "date": "2025-08-18",
        "announced": None,
        "title": "Ukrainian strikes halt Druzhba flows to Hungary and Slovakia",
        "kind": "disruption",
        "summary": "Attacks on Druzhba facilities inside Russia twice stopped Russian crude to Hungary and "
                   "Slovakia in August 2025.",
        "details": [
            "On 18 August 2025 flows to Hungary and Slovakia stopped after a suspected Ukrainian attack on "
            "Druzhba infrastructure in Russia; they resumed around 20 August.",
            "On 22 August a strike set fire to the Unecha pumping station in Russia's Bryansk region and "
            "stopped flows again.",
            "MOL said supplies restarted on 28 August 2025.",
            "Germany's imports of Kazakh crude through the northern leg were only briefly disrupted.",
            "The simulation treats the halt as if it had lasted a whole year.",
        ],
        "sources": [
            {"label": "Reuters, 18 Aug 2025",
             "url": "https://www.reuters.com/business/energy/russian-oil-flows-hungary-slovakia-halted-after-ukrainian-attack-2025-08-18"},
            {"label": "Reuters, 22 Aug 2025",
             "url": "https://www.reuters.com/business/energy/ukrainian-attack-suspends-russian-oil-flows-hungary-slovakia-2025-08-22"},
            {"label": "Reuters, 28 Aug 2025",
             "url": "https://www.reuters.com/business/energy/russian-oil-supplies-through-druzhba-pipeline-restart-after-attack-2025-08-28"},
        ],
        "cuts": [{"from": RUSSIA, "to": [["Hungary"], ["Slovakia"]], "reduction": 1.0}],
        "offline": [],
        "redirect": True,
    },
    {
        "id": "us_sanctions_rosneft_lukoil",
        "date": "2025-10-22",
        "announced": None,
        "title": "US sanctions Rosneft and Lukoil",
        "kind": "sanction",
        "summary": "The US Treasury blocked Russia's two largest oil companies, raising the risk of secondary "
                   "sanctions for their foreign buyers.",
        "details": [
            "On 22 October 2025 OFAC designated Rosneft and Lukoil and dozens of their Russian subsidiaries, "
            "citing Russia's 'lack of serious commitment' to a peace process.",
            "Companies 50% or more owned by either firm are blocked automatically, and foreign banks that "
            "handle significant transactions with them risk US sanctions.",
            "These were the first Ukraine-related US sanctions on Russia in President Trump's second term. "
            "The UK had sanctioned the same two companies earlier that month.",
        ],
        "sources": [
            {"label": "US Treasury, 22 Oct 2025",
             "url": "https://home.treasury.gov/news/press-releases/sb0290"},
            {"label": "Reuters, 22 Oct 2025",
             "url": "https://www.reuters.com/business/energy/us-announces-sanctions-russian-oil-companies-rosneft-lukoil-2025-10-22"},
            {"label": "Covington, 24 Oct 2025",
             "url": "https://www.cov.com/en/news-and-insights/insights/2025/10/us-and-uk-sanctions-target-russias-two-largest-oil-companies-eu-issues-significant-new-russia-and-belarus-sanctions-package"},
        ],
        "cuts": [],
        "offline": [],
        "redirect": False,
    },
]
