import requests
import re
import random
import feedparser
import pandas as pd
from urllib.parse import quote

THREAT_LEXICON = {
    "CRITICAL": {
        "score": 30,
        "color": "#e63946",
        "label": "🔴 Critical Threat",
        "keywords": [
            "cyber attack", "cyberattack", "ransomware", "data breach", "server hacked",
            "terror", "blast", "explosion", "militant", "gunfire", "attack",
            "hostage", "airstrike", "missile", "naxal", "killed"
        ]
    },
    "CYBER_WARNING": {
        "score": 20,
        "color": "#ff6b35",
        "label": "🟣 Cyber Threat",
        "keywords": [
            "phishing", "malware", "ddos", "scam", "fraud", "upi fraud",
            "cyber crime", "cybercrime", "hacker", "hacked", "leak", "trojan", "spyware"
        ]
    },
    "CIVIL_WARNING": {
        "score": 16,
        "color": "#f4a261",
        "label": "🟠 Civil Warning",
        "keywords": [
            "riot", "protest", "clash", "curfew", "unrest", "tear gas",
            "mob", "section 144", "blockade", "fire", "arson", "flood", "earthquake"
        ]
    },
    "CAUTION": {
        "score": 8,
        "color": "#e9c46a",
        "label": "🟡 Caution",
        "keywords": [
            "strike", "bandh", "rally", "traffic diversion", "alert",
            "investigation", "checkpoint", "heavy security", "patrol", "warning"
        ]
    }
}

MITIGATION_WORDS = [
    "prevented", "arrested", "busted", "foiled", "solved", "secured",
    "awareness", "workshop", "mock drill", "resolved", "safe"
]

HIGH_RISK_ZONES = ["kabul", "kyiv", "kharkiv", "gaza", "beirut", "baghdad", "srinagar", "aleppo"]

HISTORICAL_INCIDENTS = {
    "mumbai": [
        {
            "date": "26 Nov – 29 Nov 2008",
            "title": "26/11 Mumbai Coordinated Terror Attacks",
            "category": "Fidayeen / Multi-Site Terror Attack",
            "perpetrators": "10 Lashkar-e-Taiba (LeT) operatives (incl. Ajmal Kasab)",
            "targets": "CST Railway Terminus, Taj Mahal Palace Hotel, Oberoi Trident, Leopold Cafe, Nariman House, Cama Hospital",
            "impact": "166+ killed, 300+ injured; 60-hour NSG counter-terror siege (Operation Black Tornado)",
            "summary": "10 heavily armed terrorists infiltrated Mumbai via sea route from Karachi using a hijacked fishing trawler (MV Kuber) and carried out 12 coordinated shooting and bombing attacks across South Mumbai.",
            "hotspots": [
                {"name": "Taj Mahal Palace Hotel (26/11 Site)", "lat": 18.9217, "lon": 72.8332},
                {"name": "Chhatrapati Shivaji Terminus - CST (26/11 Site)", "lat": 18.9398, "lon": 72.8355},
                {"name": "Nariman House / Chabad House (26/11 Site)", "lat": 18.9165, "lon": 72.8282},
                {"name": "Oberoi Trident Hotel (26/11 Site)", "lat": 18.9270, "lon": 72.8206}
            ]
        },
        {
            "date": "13 July 2011",
            "title": "13/7 Mumbai Triple Serial Bombings",
            "category": "IED Serial Blasts",
            "perpetrators": "Indian Mujahideen (IM)",
            "targets": "Zaveri Bazaar, Opera House, Dadar West (Kabutarkhana)",
            "impact": "26 killed, 130+ injured in rush-hour evening explosions",
            "summary": "Three synchronized Improvised Explosive Devices (IEDs) detonated within 11 minutes during peak evening commute in crowded commercial hubs.",
            "hotspots": [
                {"name": "Zaveri Bazaar Blast Site (2011)", "lat": 18.9511, "lon": 72.8315},
                {"name": "Dadar West Blast Site (2011)", "lat": 19.0178, "lon": 72.8428}
            ]
        },
        {
            "date": "12 October 2020",
            "title": "Mumbai Power Grid Cyber Intrusion Incident",
            "category": "Critical Infrastructure Cyber Attack",
            "perpetrators": "State-Sponsored APT Threat Actors",
            "targets": "Maharashtra State Electricity Transmission (MSETCL) SCADA Systems",
            "impact": "Massive city-wide grid outage affecting trains, hospitals, and stock exchange operations",
            "summary": "Malware and trojan intrusions were detected inside state load dispatch servers, highlighting critical infrastructure vulnerability to cyber warfare.",
            "hotspots": [
                {"name": "Kalwa / Mumbai Grid Control Zone", "lat": 19.1963, "lon": 72.9968}
            ]
        }
    ],
    "delhi": [
        {
            "date": "13 September 2008",
            "title": "2008 Delhi Serial Bombings",
            "category": "Synchronized Market Blasts",
            "perpetrators": "Indian Mujahideen (IM)",
            "targets": "Connaught Place, Karol Bagh (Gaffar Market), Greater Kailash M-Block",
            "impact": "30 killed, 130+ injured",
            "summary": "Five coordinated dustbin-planted IED explosions struck high-footfall shopping districts within a span of 30 minutes.",
            "hotspots": [
                {"name": "Connaught Place Blast Site (2008)", "lat": 28.6315, "lon": 77.2167},
                {"name": "Gaffar Market Karol Bagh (2008)", "lat": 28.6512, "lon": 77.1905}
            ]
        },
        {
            "date": "23 November 2022",
            "title": "AIIMS Delhi Ransomware & Server Breach",
            "category": "Healthcare Cyber Attack",
            "perpetrators": "Foreign Ransomware Threat Group",
            "targets": "AIIMS New Delhi e-Hospital Servers & Patient Database",
            "impact": "5 primary servers compromised; OPD and lab systems forced onto manual mode for 2 weeks",
            "summary": "One of India's largest public healthcare cyber incidents requiring CERT-In and NIA forensic recovery.",
            "hotspots": [
                {"name": "AIIMS New Delhi Cyber Incident Zone", "lat": 28.5672, "lon": 77.2100}
            ]
        }
    ],
    "pune": [
        {
            "date": "13 February 2010",
            "title": "German Bakery Bombing (Koregaon Park)",
            "category": "IED Terror Blast",
            "perpetrators": "Lashkar-e-Taiba / Indian Mujahideen",
            "targets": "German Bakery, Koregaon Park, Pune",
            "impact": "17 killed, 60+ injured",
            "summary": "An unattended backpack containing RDX-based explosives detonated inside a popular cafe near Osho Ashram and Chabad House.",
            "hotspots": [
                {"name": "Koregaon Park German Bakery Site (2010)", "lat": 18.5362, "lon": 73.8940}
            ]
        }
    ],
    "bengaluru": [
        {
            "date": "01 March 2024",
            "title": "Rameshwaram Cafe IED Blast",
            "category": "Low-Intensity Timer IED",
            "perpetrators": "ISIS-Inspired Module (NIA Investigation)",
            "targets": "The Rameshwaram Cafe, Brookefield, Bengaluru",
            "impact": "10 injured; suspect tracked across multiple states via CCTV & digital forensics",
            "summary": "A timer-triggered IED placed inside a bag detonated during lunch hours; suspects were later apprehended in a multi-state operation.",
            "hotspots": [
                {"name": "Brookefield Cafe Blast Site (2024)", "lat": 12.9698, "lon": 77.7145}
            ]
        }
    ],
    "hyderabad": [
        {
            "date": "21 February 2013",
            "title": "Dilsukhnagar Twin Bomb Blasts",
            "category": "Synchronized Bicycle IEDs",
            "perpetrators": "Indian Mujahideen",
            "targets": "Dilsukhnagar Bus Stop & Konark Theatre Area",
            "impact": "18 killed, 130+ injured",
            "summary": "Two bicycle-mounted IEDs exploded within 150 meters of each other in a crowded evening market hub.",
            "hotspots": [
                {"name": "Dilsukhnagar Blast Zone (2013)", "lat": 17.3688, "lon": 78.5247}
            ]
        }
    ],
    "chandrapur": [
        {
            "date": "2019 – 2024",
            "title": "Gadchiroli–Chandrapur Border LWE / Maoist Security Advisories",
            "category": "Left-Wing Extremism (LWE) & Forest Corridor Alerts",
            "perpetrators": "CPI (Maoist) Guerilla Squads",
            "targets": "Eastern Forest Border Roads & Infrastructure Projects",
            "impact": "Heightened C-60 commando patrolling and highway night-movement advisories",
            "summary": "While Chandrapur urban center remains stable, eastern border corridors adjoining Gadchiroli fall under periodic LWE intelligence monitoring.",
            "hotspots": [
                {"name": "Eastern Forest Corridor Monitoring Zone", "lat": 19.9700, "lon": 79.4500}
            ]
        }
    ],
    "nagpur": [
        {
            "date": "01 June 2006",
            "title": "RSS Headquarters Foiled Fidayeen Attack",
            "category": "Counter-Terror Operation",
            "perpetrators": "3 Lashkar-e-Taiba Militants",
            "targets": "Mahal Area, Nagpur",
            "impact": "Zero civilian casualties; all 3 attackers neutralized by Nagpur Police",
            "summary": "Armed militants disguised in police uniforms attempted to breach the perimeter in Mahal and were swiftly neutralized before causing civilian harm.",
            "hotspots": [
                {"name": "Mahal Security Incident Zone (2006)", "lat": 21.1425, "lon": 79.1065}
            ]
        }
    ]
}

def get_historical_archive(city_name):
    c_key = city_name.lower().strip()
    for key, records in HISTORICAL_INCIDENTS.items():
        if key in c_key or c_key in key:
            return records
    return []

def analyze_headline_ai(headline):
    text_lower = headline.lower()
    is_mitigated = any(re.search(r'\b' + re.escape(w) + r'\b', text_lower) for w in MITIGATION_WORDS)

    for category, meta in THREAT_LEXICON.items():
        for kw in meta["keywords"]:
            if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                if is_mitigated:
                    return "🟢 Resolved / Mitigated", "#2a9d8f", 3, f"{kw.upper()} (CONTROLLED)"
                return meta["label"], meta["color"], meta["score"], kw.upper()

    return "🟢 Informational", "#2a9d8f", 2, "GENERAL"

def fetch_weather_alert(lat, lon):
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            cw = res.json().get("current_weather", {})
            temp = cw.get("temperature", "N/A")
            wind = cw.get("windspeed", 0)
            wcode = cw.get("weathercode", 0)
            if wcode >= 95 or wind > 45:
                return f"⛈️ Severe Storm/High Wind Alert ({temp}°C, Wind {wind} km/h)", 18
            elif wcode >= 61:
                return f"🌧️ Rain / Wet Road Advisory ({temp}°C, Wind {wind} km/h)", 6
            return f"☀️ Clear / Normal Weather ({temp}°C, Wind {wind} km/h)", 0
    except Exception:
        pass
    return "Weather Telemetry Unavailable", 0

def fetch_live_threats(city_name, lat, lon, radius_km):
    raw_items = []
    base_score = 10
    c_lower = city_name.lower().strip()

    if any(zone in c_lower for zone in HIGH_RISK_ZONES):
        base_score = 65

    try:
        rss_query = quote(f"{city_name} (cyber attack OR cybercrime OR fraud OR police OR alert OR protest)")
        rss_url = f"https://news.google.com/rss/search?q={rss_query}&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(rss_url)
        for entry in feed.entries[:8]:
            title = entry.get("title", "Regional Security Update")
            source = entry.get("source", {}).get("title", "Google News India") if isinstance(entry.get("source"), dict) else "India OSINT"
            raw_items.append({"title": title, "source": source, "url": entry.get("link", "#")})
    except Exception:
        pass

    try:
        gdelt_url = (
            f"https://api.gdeltproject.org/api/v2/doc/doc?"
            f"query={quote(city_name)}%20(cyber%20OR%20attack%20OR%20security%20OR%20protest)"
            f"&mode=artlist&maxrecords=6&format=json"
        )
        res = requests.get(gdelt_url, timeout=5)
        if res.status_code == 200:
            for art in res.json().get("articles", []):
                raw_items.append({
                    "title": art.get("title", "Global Security Wire"),
                    "source": art.get("domain", "GDELT Wire"),
                    "url": art.get("url", "#")
                })
    except Exception:
        pass

    threats = []
    if raw_items:
        df = pd.DataFrame(raw_items).drop_duplicates(subset=["title"]).head(12)
        for _, row in df.iterrows():
            label, color, score, kw = analyze_headline_ai(row["title"])
            offset_lat = lat + random.uniform(-0.02, 0.02) * (radius_km / 25)
            offset_lon = lon + random.uniform(-0.02, 0.02) * (radius_km / 25)
            threats.append({
                "title": row["title"],
                "severity": label,
                "color": color,
                "score": score,
                "keyword": kw,
                "source": row["source"],
                "url": row["url"],
                "lat": offset_lat,
                "lon": offset_lon
            })
            base_score += score

    weather_status, weather_score = fetch_weather_alert(lat, lon)
    base_score += weather_score

    if len(threats) == 0:
        threats.append({
            "title": f"No active cyber or physical threat alerts detected within {radius_km} km of {city_name.title()}.",
            "severity": "🟢 Safe",
            "color": "#2a9d8f",
            "score": 0,
            "keyword": "CLEAR",
            "source": "GeoShield Automated Grid",
            "url": "#",
            "lat": lat,
            "lon": lon
        })

    historical_records = get_historical_archive(city_name)
    normalized_score = min(100, max(base_score, 12))
    return threats, normalized_score, weather_status, historical_records