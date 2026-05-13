import requests
import json
import re

def test_geometry():
    base_url = "https://huntmap.ru/karta-oxotnichix-ugodij-smolenskoj-oblasti"
    html = requests.get(base_url).text
    config_id = re.search(r'config=([A-Z0-9]+)', html).group(1)
    
    tiny_res = requests.get(f"https://winnie.kosmosnimki.ru/gis/TinyReference/Get.ashx?WrapStyle=None&id={config_id}").json()
    app_data = json.loads(tiny_res["Result"])["app"]["gmxMap"]
    map_id, api_key = app_data["mapID"], app_data["apiKey"]
    
    headers = {"Referer": f"https://winnie.kosmosnimki.ru/2.0/?config={config_id}"}
    auth_res = requests.get(f"https://winnie.kosmosnimki.ru/gis/ApiKey.ashx?WrapStyle=None&Key={api_key}", headers=headers).json()
    access_token = auth_res["Result"]["Key"]
    
    # Layer: ООПТ Смоленской области (ID: 91FD48EB359341E59B996FAA9065C80D)
    layer_id = "91FD48EB359341E59B996FAA9065C80D"
    
    # Check what Search.ashx returns when query explicitly requests geometries
    search_url = (f"https://winnie.kosmosnimki.ru/gis/VectorLayer/Search.ashx?WrapStyle=none"
                  f"&layer={layer_id}&query=&srs=3857&access_token={access_token}&geometry=true")
    res = requests.get(search_url, headers=headers).json()
    
    fields = res.get("Result", {}).get("fields", [])
    values = res.get("Result", {}).get("values", [])
    print("Fields:", fields)
    if values:
        print("First item length:", len(values[0]))
        print("Types in first item:", [type(x).__name__ for x in values[0]])
        # Check if the last item is a geometry dict
        print("Last field of first item:", str(values[0][-1])[:100])
    else:
        print("No values returned")

if __name__ == "__main__":
    test_geometry()
