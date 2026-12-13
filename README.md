# GeoShield - Cyber Threat Intelligence Dashboard

An interactive geospatial security dashboard built with **Python, Streamlit, Pandas, and Folium** that monitors, categorizes, and visualizes real-time cyber threats across severity levels and geographic regions.

## Key Features
- **Geospatial Threat Mapping:** Interactive Folium maps plotting live security threats across two key dimensions: **severity** and **region**.
- **Automated Threat Engine (`threat_engine.py`):** Automated Pandas + REST API ingestion pipeline that cleans, filters, and categorizes live threat feeds in a single run, replacing repetitive manual analysis.
- **Alert Dispatching (`alert_dispatcher.py`):** Handles real-time threat alert routing and prioritization for high-severity incidents.
- **Interactive Analytics (`app.py`):** Filterable Streamlit charts and map overlays enabling security analysts to isolate critical threats rapidly.
- **Mobile Packaging:** Also packaged as an Android application (**GeoShield AI v1.0**).

## Tech Stack
- **Language:** Python 3.13
- **Frontend / Dashboard:** Streamlit
- **Data Processing:** Pandas, REST APIs
- **Geospatial Visualization:** Folium

## How to Run Locally
1. Clone the repository:
   ```bash
   git clone [https://github.com/DivyanshB18/geoshield-threat-intel.git](https://github.com/DivyanshB18/geoshield-threat-intel.git)
   cd geoshield-threat-intel
