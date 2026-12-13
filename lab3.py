import json
import requests
import pandas as pd
from pymongo import MongoClient


def download_and_clean_data():
    print("1. Скачивание данных...")
    url = "https://raw.githubusercontent.com/RohanNagar/parksoftheworld/master/data/parks.json"

    try:
        response = requests.get(url)
        response.raise_for_status()
        raw_data = response.json()
        print(f"   Успешно скачано {len(raw_data)} записей.")
    except Exception as e:
        print(f"   Ошибка при скачивании: {e}")
        return None

    print("2. Очистка данных...")
    df = pd.DataFrame(raw_data)

    # --- ПРОЦЕДУРЫ ОЧИСТКИ ---
    df = df.dropna(subset=['name', 'country'])
    df = df.drop_duplicates(subset=['name', 'country'])

    if 'established' in df.columns:
        df['established'] = pd.to_numeric(df['established'], errors='coerce').fillna(0).astype(int)
    else:
        df['established'] = 0

    cleaned_data = df.to_dict(orient="records")

    with open("parks_cleaned.json", "w", encoding="utf-8") as f:
        json.dump(cleaned_data, f, ensure_ascii=False, indent=2)

    print(f"   После очистки осталось {len(cleaned_data)} записей.")
    return cleaned_data


def load_to_mongodb(data):
    if not data:
        print("Нет данных для загрузки.")
        return None

    print("3. Подключение к MongoDB и загрузка...")
    try:
        client = MongoClient("mongodb://localhost:27017/")
        db = client["lab3_db"]
        collection = db["national_parks"]

        collection.delete_many({})
        result = collection.insert_many(data)
        print(f"   Успешно загружено {len(result.inserted_ids)} документов.")
        return collection  # Возвращаем коллекцию для запросов
    except Exception as e:
        print(f"   Ошибка при работе с MongoDB: {e}")
        return None


def run_queries(collection):
    print("\n" + "=" * 50)
    print("4. ВЫПОЛНЕНИЕ ЗАПРОСОВ (MQL)")
    print("=" * 50)

    # --- ПРОСТЫЕ ЗАПРОСЫ ---

    print("\n[1] Выборка парков по стране (США):")
    # Ищем по полю country. Проекция (второй аргумент) оставляет только name и country.
    query1 = collection.find({"country": "United States"}, {"name": 1, "country": 1, "_id": 0}).limit(5)
    for doc in query1:
        print(f"   - {doc.get('name')} ({doc.get('country')})")

    print("\n[2] Фильтрация по году (основанные до 1950):")
    query2 = collection.find({"established": {"$lt": 1950}}, {"name": 1, "established": 1, "_id": 0}).limit(5)
    for doc in query2:
        print(f"   - {doc.get('name')} (Год: {doc.get('established')})")

    print("\n[3] Поиск по названию (парки со словом 'Lake'):")
    # $regex - регулярное выражение, $options: 'i' - игнорировать регистр
    query3 = collection.find({"name": {"$regex": "Lake", "$options": "i"}}, {"name": 1, "country": 1, "_id": 0}).limit(
        5)
    for doc in query3:
        print(f"   - {doc.get('name')} ({doc.get('country')})")

    # --- РАСШИРЕННЫЕ ЗАПРОСЫ ---

    print("\n[4] Статистика по регионам (Странам):")
    # В этом датасете роль региона выполняет страна (country).
    # Агрегация: группируем по country, считаем количество.
    pipeline = [
        {"$group": {
            "_id": "$country",
            "total_parks": {"$sum": 1}
        }},
        {"$sort": {"total_parks": -1}},  # Сортировка по убыванию
        {"$limit": 5}  # Берем топ-5 стран для наглядности
    ]
    query4 = collection.aggregate(pipeline)
    for doc in query4:
        print(f"   - {doc['_id']}: {doc['total_parks']} парков")

    print("\n[5] Топ-5 самых старых парков (основанных после 1800):")
    # (Так как поля площади area в этом датасете может не быть, берем топ по году)
    # Сортируем по году основания по возрастанию (самые старые)
    query5 = collection.find(
        {"established": {"$gt": 1800}},
        {"name": 1, "country": 1, "established": 1, "_id": 0}
    ).sort("established", 1).limit(5)

    for doc in query5:
        print(f"   - {doc.get('name')} ({doc.get('country')}), год: {doc.get('established')}")


if __name__ == "__main__":
    cleaned_data = download_and_clean_data()
    if cleaned_data:
        collection = load_to_mongodb(cleaned_data)
        if collection is not None:
            run_queries(collection)