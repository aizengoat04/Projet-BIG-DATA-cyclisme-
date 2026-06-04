import os
import sys
import json
import time
import requests

KIBANA_URL = os.environ.get("KIBANA_URL", "http://kibana:5601")
INDEX_NAME = "cycling-performances"
DV_ID = "cycling-data-view"
LIVE_INDEX = "cycling-live-weather"
LIVE_DV = "cycling-live-data-view"
HEADERS = {"kbn-xsrf": "true", "Content-Type": "application/json"}

# Formats d'affichage : 1 décimale au lieu de 41.47143606496105
NUM1 = {"id": "number", "params": {"pattern": "0.0"}}
FIELD_FORMATS = {
    "avg_speed_winner": NUM1, "temperature_c": NUM1, "temperature_max_c": NUM1,
    "wind_speed_kmh": NUM1, "precipitation_mm": NUM1, "distance_km": NUM1,
    "ml_predicted_speed_kmh": NUM1, "ml_delta_kmh": NUM1,
    "climb_ratio_m_per_km": NUM1, "speed_residual_kmh": NUM1,
}


# ============================ ATTENTE KIBANA ==================================
def wait_kibana(retries=30, delay=10):
    for i in range(retries):
        try:
            r = requests.get(f"{KIBANA_URL}/api/status", timeout=5)
            if r.status_code == 200:
                level = r.json().get("status", {}).get("overall", {}).get("level", "")
                if level in ("available", "degraded"):
                    print(f"Kibana disponible ({level})")
                    return True
        except Exception:
            pass
        print(f"Attente Kibana... ({i + 1}/{retries})")
        time.sleep(delay)
    return False


# ============================ DATA VIEW =======================================
def create_data_view():
    r = requests.post(
        f"{KIBANA_URL}/api/data_views/data_view",
        headers=HEADERS,
        json={"data_view": {"id": DV_ID, "title": INDEX_NAME,
                            "name": "Cycling Performances",
                            "timeFieldName": "start_date_utc",
                            "fieldFormats": FIELD_FORMATS},
              "override": True},
        timeout=15)
    print(f"Data view → HTTP {r.status_code}")

    # Data view météo LIVE : SANS champ temporel (toujours afficher l'instantané,
    # indépendamment du filtre de temps 2015-2025 du dashboard)
    r2 = requests.post(
        f"{KIBANA_URL}/api/data_views/data_view",
        headers=HEADERS,
        json={"data_view": {"id": LIVE_DV, "title": LIVE_INDEX,
                            "name": "Cycling Live Weather",
                            "fieldFormats": {"temperature_c": NUM1,
                                             "wind_speed_kmh": NUM1,
                                             "precipitation_mm": NUM1}},
              "override": True},
        timeout=15)
    print(f"Data view live → HTTP {r2.status_code}")
    return r.status_code in (200, 201, 409)


# ============================ SAVED OBJECTS ===================================
def save_object(obj_type, obj_id, attributes, references=None):
    r = requests.post(
        f"{KIBANA_URL}/api/saved_objects/{obj_type}/{obj_id}?overwrite=true",
        headers=HEADERS,
        json={"attributes": attributes, "references": references or []},
        timeout=20)
    ok = r.status_code in (200, 201, 409)
    if not ok:
        print(f"  ERREUR {obj_type}/{obj_id} : {r.status_code} — {r.text[:200]}")
    return ok


def _search_source():
    return json.dumps({"index": DV_ID,
                       "query": {"query": "", "language": "kuery"}, "filter": []})


def _ref():
    return [{"id": DV_ID,
             "name": "kibanaSavedObjectMeta.searchSourceJSON.index",
             "type": "index-pattern"}]


def _search_source_live():
    return json.dumps({"index": LIVE_DV,
                       "query": {"query": "", "language": "kuery"}, "filter": []})


def _ref_live():
    return [{"id": LIVE_DV,
             "name": "kibanaSavedObjectMeta.searchSourceJSON.index",
             "type": "index-pattern"}]


def _metric(viz_id, title, field, label, fmt="0.0"):
    return save_object("visualization", viz_id, {
        "title": title,
        "visState": json.dumps({
            "title": title, "type": "metric",
            "params": {"addTooltip": True, "addLegend": False, "type": "metric",
                       "metric": {"percentageMode": False, "useRanges": False,
                                  "colorSchema": "Green to Red",
                                  "metricColorMode": "None",
                                  "colorsRange": [{"from": 0, "to": 10000}],
                                  "labels": {"show": True}, "invertColors": False,
                                  "style": {"bgFill": "#000", "bgColor": False,
                                            "labelColor": False, "subText": "",
                                            "fontSize": 50}}},
            "aggs": [{"id": "1", "enabled": True, "type": "avg", "schema": "metric",
                      "params": {"field": field, "customLabel": label}}]}),
        "uiStateJSON": "{}", "description": "",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source()}}, _ref())


def create_visualizations():
    # 1. Vitesse moyenne du vainqueur
    print("Viz 1 — Vitesse moy :",
          "OK" if _metric("viz-avg-speed",
                          "Vitesse Moyenne Vainqueur (km/h)",
                          "avg_speed_winner", "Vitesse moy (km/h)") else "ERREUR")

    # 2. Température moyenne
    print("Viz 2 — Température moy :",
          "OK" if _metric("viz-avg-temp",
                          "Température Moyenne (°C)",
                          "temperature_c", "Température moy (°C)") else "ERREUR")

    # 3. HEATMAP : Température × Vent -> RÉSIDU de vitesse (effet météo pur,
    #    à parcours équivalent). Vert = plus rapide qu'attendu, Rouge = plus lent.
    ok = save_object("visualization", "viz-heatmap-weather", {
        "title": "Effet Météo Pur (résidu) — Température × Vent",
        "visState": json.dumps({
            "title": "Effet Météo Pur (résidu) — Température × Vent",
            "type": "heatmap",
            "params": {
                "type": "heatmap", "addTooltip": True, "addLegend": True,
                "enableHover": True, "legendPosition": "right", "times": [],
                "colorsNumber": 6, "colorSchema": "Green to Red",
                "setColorRange": False, "colorsRange": [], "invertColors": True,
                "percentageMode": False,
                "valueAxes": [{"show": False, "id": "ValueAxis-1", "type": "value",
                               "scale": {"type": "linear", "defaultYExtents": False},
                               "labels": {"show": False, "rotate": 0,
                                          "overwriteColor": False, "color": "black"}}],
            },
            "aggs": [
                {"id": "1", "enabled": True, "type": "avg", "schema": "metric",
                 "params": {"field": "speed_residual_kmh",
                            "customLabel": "Écart de vitesse (km/h)"}},
                {"id": "2", "enabled": True, "type": "histogram", "schema": "segment",
                 "params": {"field": "temperature_c", "interval": 3,
                            "customLabel": "Température (°C)"}},
                {"id": "3", "enabled": True, "type": "range", "schema": "group",
                 "params": {"field": "wind_speed_kmh",
                            "ranges": [{"from": 0, "to": 10},
                                       {"from": 10, "to": 20},
                                       {"from": 20, "to": 30},
                                       {"from": 30, "to": 100}],
                            "customLabel": "Vent (km/h)"}},
            ]}),
        "uiStateJSON": "{}",
        "description": "Vitesse moyenne du vainqueur selon température et vent",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source()}}, _ref())
    print("Viz 3 — Heatmap météo :", "OK" if ok else "ERREUR")

    # 4. Barres : Vitesse moyenne par course
    ok = save_object("visualization", "viz-speed-by-race", {
        "title": "Vitesse Moyenne par Course",
        "visState": json.dumps({
            "title": "Vitesse Moyenne par Course", "type": "histogram",
            "params": {"type": "histogram", "grid": {"categoryLines": False},
                       "categoryAxes": [{"id": "CategoryAxis-1", "type": "category",
                                         "position": "bottom", "show": True,
                                         "scale": {"type": "linear"},
                                         "labels": {"show": True, "filter": True,
                                                    "truncate": 100, "rotate": 0},
                                         "title": {}}],
                       "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1",
                                      "type": "value", "position": "left", "show": True,
                                      "scale": {"type": "linear", "mode": "normal"},
                                      "labels": {"show": True, "rotate": 0,
                                                 "filter": False, "truncate": 100},
                                      "title": {"text": "Vitesse moy (km/h)"}}],
                       "seriesParams": [{"show": True, "type": "histogram",
                                         "mode": "normal",
                                         "data": {"id": "1", "label": "Vitesse moy (km/h)"},
                                         "valueAxis": "ValueAxis-1",
                                         "drawLinesBetweenPoints": True,
                                         "lineWidth": 2, "showCircles": True}],
                       "addTooltip": True, "addLegend": True, "legendPosition": "right",
                       "times": [], "addTimeMarker": False},
            "aggs": [
                {"id": "1", "enabled": True, "type": "avg", "schema": "metric",
                 "params": {"field": "avg_speed_winner",
                            "customLabel": "Vitesse moy (km/h)"}},
                {"id": "2", "enabled": True, "type": "terms", "schema": "segment",
                 "params": {"field": "race", "orderBy": "1", "order": "desc",
                            "size": 10, "customLabel": "Course"}},
            ]}),
        "uiStateJSON": "{}", "description": "",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source()}}, _ref())
    print("Viz 4 — Vitesse/course :", "OK" if ok else "ERREUR")

    # 5. Nuage de points (ligne) : Vitesse vs Température
    ok = save_object("visualization", "viz-speed-vs-temp", {
        "title": "Vitesse vs Température",
        "visState": json.dumps({
            "title": "Vitesse vs Température", "type": "line",
            "params": {"type": "line", "grid": {"categoryLines": False},
                       "categoryAxes": [{"id": "CategoryAxis-1", "type": "category",
                                         "position": "bottom", "show": True,
                                         "scale": {"type": "linear"},
                                         "labels": {"show": True, "filter": True,
                                                    "truncate": 100}, "title": {}}],
                       "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1",
                                      "type": "value", "position": "left", "show": True,
                                      "scale": {"type": "linear", "mode": "normal"},
                                      "labels": {"show": True, "filter": False,
                                                 "truncate": 100},
                                      "title": {"text": "Vitesse moy (km/h)"}}],
                       "seriesParams": [{"show": True, "type": "line", "mode": "normal",
                                         "data": {"id": "1", "label": "Vitesse moy"},
                                         "valueAxis": "ValueAxis-1",
                                         "drawLinesBetweenPoints": True,
                                         "interpolate": "linear",
                                         "lineWidth": 2, "showCircles": True}],
                       "addTooltip": True, "addLegend": True, "legendPosition": "right",
                       "times": [], "addTimeMarker": False},
            "aggs": [
                {"id": "1", "enabled": True, "type": "avg", "schema": "metric",
                 "params": {"field": "avg_speed_winner",
                            "customLabel": "Vitesse moy (km/h)"}},
                {"id": "2", "enabled": True, "type": "histogram", "schema": "segment",
                 "params": {"field": "temperature_c", "interval": 2,
                            "customLabel": "Température (°C)"}},
            ]}),
        "uiStateJSON": "{}", "description": "",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source()}}, _ref())
    print("Viz 5 — Vitesse/température :", "OK" if ok else "ERREUR")

    # 6. Filtre interactif : type d'étape (sprint / CLM / montagne...)
    ok = save_object("visualization", "viz-filter-stagetype", {
        "title": "Filtre — Type d'étape",
        "visState": json.dumps({
            "title": "Filtre — Type d'étape", "type": "input_control_vis",
            "params": {
                "controls": [{
                    "id": "1", "indexPattern": DV_ID, "fieldName": "won_how",
                    "parent": "", "label": "Type d'étape", "type": "list",
                    "options": {"type": "terms", "multiselect": True,
                                "dynamicOptions": True, "size": 20, "order": "desc"},
                }],
                "updateFiltersOnChange": True, "useTimeFilter": False,
                "pinFilters": False,
            },
            "aggs": []}),
        "uiStateJSON": "{}", "description": "Filtrer le dashboard par type d'étape",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source()}},
        [{"id": DV_ID, "name": "control_0_index_pattern", "type": "index-pattern"}])
    print("Viz 6 — Filtre type d'étape :", "OK" if ok else "ERREUR")

    # 6bis. Effet de la PLUIE sur la performance (le signal météo le plus net)
    ok = save_object("visualization", "viz-rain-effect", {
        "title": "Effet de la Pluie sur la Performance (résidu)",
        "visState": json.dumps({
            "title": "Effet de la Pluie sur la Performance (résidu)",
            "type": "histogram",
            "params": {"type": "histogram", "grid": {"categoryLines": False},
                       "categoryAxes": [{"id": "CategoryAxis-1", "type": "category",
                                         "position": "bottom", "show": True,
                                         "scale": {"type": "linear"},
                                         "labels": {"show": True, "filter": True,
                                                    "truncate": 100, "rotate": 0},
                                         "title": {}}],
                       "valueAxes": [{"id": "ValueAxis-1", "name": "LeftAxis-1",
                                      "type": "value", "position": "left", "show": True,
                                      "scale": {"type": "linear", "mode": "normal"},
                                      "labels": {"show": True, "rotate": 0,
                                                 "filter": False, "truncate": 100},
                                      "title": {"text": "Écart de vitesse (km/h)"}}],
                       "seriesParams": [{"show": True, "type": "histogram",
                                         "mode": "normal",
                                         "data": {"id": "1", "label": "Écart moyen (km/h)"},
                                         "valueAxis": "ValueAxis-1",
                                         "drawLinesBetweenPoints": True,
                                         "lineWidth": 2, "showCircles": True}],
                       "addTooltip": True, "addLegend": False, "times": [],
                       "addTimeMarker": False},
            "aggs": [
                {"id": "1", "enabled": True, "type": "avg", "schema": "metric",
                 "params": {"field": "speed_residual_kmh",
                            "customLabel": "Écart moyen (km/h)"}},
                {"id": "2", "enabled": True, "type": "terms", "schema": "segment",
                 "params": {"field": "is_rainy", "orderBy": "_key", "order": "asc",
                            "size": 5, "customLabel": "0 = Sec   |   1 = Pluie"}},
            ]}),
        "uiStateJSON": "{}", "description": "Écart de vitesse selon la pluie",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source()}}, _ref())
    print("Viz 6bis — Effet pluie :", "OK" if ok else "ERREUR")

    # 7. Table météo LIVE (source rafraîchie en continu)
    ok = save_object("visualization", "viz-live-weather", {
        "title": "Conditions Météo du Jour (Grands Tours)",
        "visState": json.dumps({
            "title": "Conditions Météo du Jour (Grands Tours)", "type": "table",
            "params": {"perPage": 10, "showPartialRows": False,
                       "showMetricsAtAllLevels": False, "showTotal": False,
                       "totalFunc": "sum", "percentageCol": ""},
            "aggs": [
                {"id": "1", "enabled": True, "type": "max", "schema": "metric",
                 "params": {"field": "temperature_c", "customLabel": "Temp (°C)"}},
                {"id": "2", "enabled": True, "type": "max", "schema": "metric",
                 "params": {"field": "wind_speed_kmh", "customLabel": "Vent (km/h)"}},
                {"id": "3", "enabled": True, "type": "max", "schema": "metric",
                 "params": {"field": "precipitation_mm", "customLabel": "Pluie (mm)"}},
                {"id": "4", "enabled": True, "type": "terms", "schema": "bucket",
                 "params": {"field": "city", "orderBy": "_key", "order": "asc",
                            "size": 20, "customLabel": "Ville"}},
            ]}),
        "uiStateJSON": "{}", "description": "Météo temps réel des villes des Grands Tours",
        "kibanaSavedObjectMeta": {"searchSourceJSON": _search_source_live()}}, _ref_live())
    print("Viz 7 — Météo live :", "OK" if ok else "ERREUR")


# ============================ DASHBOARD =======================================
def create_dashboard():
    panels = [
        ("viz-filter-stagetype", "Filtre — Type d'étape",          0,  0, 16, 6),
        ("viz-avg-speed",        "Vitesse Moyenne Vainqueur",      16, 0, 16, 6),
        ("viz-avg-temp",         "Température Moyenne",             32, 0, 16, 6),
        ("viz-heatmap-weather",  "Effet Météo Pur (résidu)",       0,  6, 28, 18),
        ("viz-rain-effect",      "Effet de la Pluie",              28, 6, 20, 18),
        ("viz-speed-vs-temp",    "Vitesse vs Température",          0,  24, 24, 12),
        ("viz-speed-by-race",    "Vitesse Moyenne par Course",     24, 24, 24, 12),
        ("viz-live-weather",     "Conditions Météo du Jour",       0,  36, 28, 12),
    ]
    panels_json, references = [], []
    for i, (viz_id, title, x, y, w, h) in enumerate(panels):
        panels_json.append({"embeddableConfig": {"enhancements": {}},
                            "gridData": {"x": x, "y": y, "w": w, "h": h, "i": str(i)},
                            "panelIndex": str(i), "title": title,
                            "type": "visualization", "panelRefName": f"panel_{i}"})
        references.append({"id": viz_id, "name": f"panel_{i}",
                           "type": "visualization"})

    ok = save_object("dashboard", "cycling-dashboard", {
        "title": "Cyclisme Pro — Impact de la Météo sur la Performance",
        "description": "Vitesse du vainqueur des Grands Tours croisée avec la météo "
                       "réelle du jour (Pipeline Big Data).",
        "panelsJSON": json.dumps(panels_json),
        "optionsJSON": json.dumps({"useMargins": True, "syncColors": False,
                                   "hidePanelTitles": False}),
        # Ouvre le dashboard directement sur 2015-2025 (dates réelles des étapes)
        "timeRestore": True,
        "timeFrom": "2015-01-01T00:00:00.000Z",
        "timeTo": "2025-01-01T00:00:00.000Z",
        "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps(
            {"query": {"query": "", "language": "kuery"}, "filter": []})}},
        references)
    print("Dashboard :", "OK" if ok else "ERREUR")
    return ok


def setup_kibana():
    print("=== Configuration Kibana Dashboard ===")
    if not wait_kibana():
        print("ERREUR : Kibana inaccessible — abandon.")
        sys.exit(1)
    create_data_view()
    create_visualizations()
    create_dashboard()
    print(f"\nDashboard : {KIBANA_URL}/app/dashboards")
    print("Rechercher : 'Cyclisme Pro — Impact de la Météo sur la Performance'")


if __name__ == "__main__":
    setup_kibana()
