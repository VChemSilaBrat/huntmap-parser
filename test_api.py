import requests
import json
import re
import urllib.parse

def test_api():
    base_url = "https://huntmap.ru/karta-oxotnichix-ugodij-smolenskoj-oblasti"
    print(f"1. Загружаем: {base_url}")
    html = requests.get(base_url).text
    
    # Ищем iframe или config
    match = re.search(r'config=([A-Z0-9]+)', html)
    if not match:
        print("Не найден ID конфига в HTML")
        return
    config_id = match.group(1)
    print(f"2. Найден Config ID: {config_id}")
    
    # Получаем Map ID и API Key
    tiny_url = f"https://winnie.kosmosnimki.ru/gis/TinyReference/Get.ashx?WrapStyle=None&id={config_id}"
    tiny_res = requests.get(tiny_url).json()
    
    app_data = json.loads(tiny_res["Result"])["app"]["gmxMap"]
    map_id = app_data["mapID"]
    api_key = app_data["apiKey"]
    print(f"3. Найден Map ID: {map_id}, API Key: {api_key}")
    
    # Получаем access_token
    auth_url = f"https://winnie.kosmosnimki.ru/gis/ApiKey.ashx?WrapStyle=None&Key={api_key}"
    headers = {"Referer": f"https://winnie.kosmosnimki.ru/2.0/?config={config_id}"}
    auth_res = requests.get(auth_url, headers=headers).json()
    
    if not auth_res["Result"]["Status"]:
        print("Ошибка получения токена")
        return
    access_token = auth_res["Result"]["Key"]
    print(f"4. Токен успешно получен: {access_token[:10]}...")
    
    # Получаем список слоев карты
    map_meta_url = (f"https://winnie.kosmosnimki.ru/gis/TileSender.ashx?WrapStyle=none"
                    f"&skipTiles=All&MapName={map_id}&srs=3857&ModeKey=map&access_token={access_token}")
    layers_res = requests.get(map_meta_url, headers=headers).json()
    
    layers = layers_res["Result"]["children"]
    print(f"5. Найдено слоев в дереве карты: {len(layers)}")
    
    # Печатаем первые несколько слоев для примера
    for l in layers[:5]:
        content = l.get("content", {}).get("properties", {})
        if content:
            print(f"   - {content.get('title', 'Без названия')} (ID: {content.get('name')})")

if __name__ == "__main__":
    test_api()
