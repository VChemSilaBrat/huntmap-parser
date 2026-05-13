import requests
import json
import re
import urllib.parse
from pyproj import Transformer
from shapely.geometry import shape, mapping
import geopandas as gpd

def get_geojson_from_url(base_url, output_filename="huntmap_output.geojson"):
    print(f"[*] Обрабатываем ссылку: {base_url}")
    html = requests.get(base_url).text
    
    match = re.search(r'config=([A-Z0-9]+)', html)
    if not match:
        print("[!] Ошибка: Не найден ID конфигурации Geomixer.")
        return
        
    config_id = match.group(1)
    
    # 1. Получаем MapID и ключи
    tiny_url = f"https://winnie.kosmosnimki.ru/gis/TinyReference/Get.ashx?WrapStyle=None&id={config_id}"
    app_data = json.loads(requests.get(tiny_url).json()["Result"])["app"]["gmxMap"]
    map_id, api_key = app_data["mapID"], app_data["apiKey"]
    
    headers = {"Referer": f"https://winnie.kosmosnimki.ru/2.0/?config={config_id}"}
    
    # 2. Авторизация
    auth_url = f"https://winnie.kosmosnimki.ru/gis/ApiKey.ashx?WrapStyle=None&Key={api_key}"
    auth_data = requests.get(auth_url, headers=headers).json()
    access_token = auth_data["Result"]["Key"]
    
    # 3. Список слоев
    map_meta_url = (f"https://winnie.kosmosnimki.ru/gis/TileSender.ashx?WrapStyle=none"
                    f"&skipTiles=All&MapName={map_id}&srs=3857&ModeKey=map&access_token={access_token}")
    map_layers = requests.get(map_meta_url, headers=headers).json()["Result"]["children"]

    features = []
    transformer = Transformer.from_crs("EPSG:3395", "EPSG:4326", always_xy=True)

    def extract_layers(layer_nodes):
        excluded_layers = [
            "Охотничье-рыболовные базы России", 
            "Места платной рыбалки в России", 
            "Туристические базы России",
            "Леса Смоленской области", # Возможно леса тоже тяжелые
            "Квартальная сеть СмолО (zoom 11)"
        ]
        
        for node in layer_nodes:
            props = node.get("content", {}).get("properties", {})
            layer_title = props.get("title", "Unknown")
            
            if props.get("type") == "Vector" and "границы" not in str(layer_title).lower() and layer_title not in excluded_layers:
                layer_id = props.get("name")
                print(f"    - Качаем слой: {layer_title}")
                
                # Запрос на скачивание всей геометрии слоя
                search_url = (f"https://winnie.kosmosnimki.ru/gis/VectorLayer/Search.ashx?WrapStyle=none"
                              f"&layer={layer_id}&query=&srs=3857&access_token={access_token}&geometry=true")
                res = requests.get(search_url, headers=headers).json()
                
                if "Result" not in res or not res["Result"]:
                    continue
                    
                fields = res["Result"]["fields"]
                values = res["Result"]["values"]
                
                # Ищем где лежит геометрия (обычно последнее поле, но лучше перестраховаться)
                if "geomixergeojson" in fields:
                    geom_idx = fields.index("geomixergeojson")
                else:
                    continue

                for v in values:
                    geom_data = v[geom_idx]
                    if not geom_data: continue
                    
                    # Переводим координаты из 3857 (метры) в градусы WGS84 (EPSG:4326)
                    geom_shape = shape(geom_data)
                    new_shape = transform_geometry(geom_shape, transformer)
                    
                    # Собираем атрибуты (поля)
                    properties = {"layer_name": layer_title}
                    for i, field_name in enumerate(fields):
                        if i != geom_idx:
                            val = v[i]
                            # Очищаем HTML из некоторых полей HuntMap
                            if isinstance(val, str):
                                val = re.sub('<[^<]+>', '', val)
                            properties[field_name] = val
                            
                    features.append({
                        "type": "Feature",
                        "geometry": mapping(new_shape),
                        "properties": properties
                    })
                    
            # Если это папка (группа слоев), идем вглубь
            if "children" in node.get("content", {}):
                extract_layers(node["content"]["children"])

    # Функция перевода координат и округления
    def transform_geometry(geom, transformer):
        import shapely.ops
        transformed = shapely.ops.transform(transformer.transform, geom)
        from shapely import wkt
        # Округляем до 5 знаков после запятой (~1 метр), это сильно уменьшит размер файла
        return wkt.loads(wkt.dumps(transformed, rounding_precision=5))

    print("[*] Выгрузка геометрии...")
    extract_layers(map_layers)

    if not features:
        print("[!] Не удалось извлечь векторные объекты.")
        return

    # 4. Сохранение в GeoJSON
    geojson_data = {
        "type": "FeatureCollection",
        "features": features
    }
    
    with open(output_filename, "w", encoding="utf-8") as f:
        json.dump(geojson_data, f, ensure_ascii=False, indent=2)
        
    print(f"[+] Готово! Скачано объектов: {len(features)}. Файл сохранен как {output_filename}")

if __name__ == "__main__":
    test_url = "https://huntmap.ru/karta-oxotnichix-ugodij-smolenskoj-oblasti"
    # test_url = "https://huntmap.ru/karta-oxotnichix-ugodij-kaluzhskoj-oblasti"
    get_geojson_from_url(test_url, "smolensk_hunt.geojson")