import json
import requests
import pandas as pd
import time
import redis  # Новая библиотека
from pymongo import MongoClient

# --- НАСТРОЙКА REDIS ---
# Подключаемся к локальному Redis (по умолчанию порт 6379)
try:
    r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    r.ping()  # Проверка соединения
    print("Успешное подключение к Redis.")
except redis.ConnectionError:
    print("ОШИБКА: Не удалось подключиться к Redis. Убедитесь, что сервер запущен.")
    exit()


def download_and_clean_data():
    # ... (код из ЛБ3 без изменений) ...
    # (Я пропущу его здесь, чтобы не загромождать, он остается тем же)
    pass


def load_to_mongodb(data):
    # ... (код из ЛБ3 без изменений) ...
    pass


# --- НОВАЯ ФУНКЦИЯ ДЛЯ КЭШИРОВАНИЯ ---
def get_region_stats_cached(collection):
    cache_key = "region_stats_cache"  # Уникальный ключ для нашего запроса

    # 1. Проверяем, есть ли данные в кэше
    start_time = time.time()
    cached_result = r.get(cache_key)

    if cached_result:
        # Данные есть в кэше! Возвращаем их
        end_time = time.time()
        print(f"\n[КЭШ] Данные получены из Redis за {end_time - start_time:.6f} сек.")
        return json.loads(cached_result)

    # 2. Данных в кэше нет. Идем в MongoDB (Сложный запрос)
    print("\n[БД] Данных в кэше нет. Выполняем сложный запрос в MongoDB...")
    start_time = time.time()

    pipeline = [
        {"$group": {
            "_id": "$country",
            "total_parks": {"$sum": 1}
        }},
        {"$sort": {"total_parks": -1}},
        {"$limit": 10}
    ]
    result = list(collection.aggregate(pipeline))

    end_time = time.time()
    db_time = end_time - start_time
    print(f"[БД] Запрос в MongoDB выполнен за {db_time:.6f} сек.")

    # 3. Сохраняем результат в Redis (кэшируем) на 60 секунд
    # Используем setex (set with expiry), чтобы кэш не забивался навсегда
    r.setex(cache_key, 60, json.dumps(result))
    print("[КЭШ] Результат сохранен в Redis.")

    return result


if __name__ == "__main__":
    # (Предполагаем, что данные уже загружены в MongoDB из ЛБ3)
    client = MongoClient("mongodb://localhost:27017/")
    db = client["lab3_db"]
    collection = db["national_parks"]

    print("\n--- ПЕРВЫЙ ЗАПРОС (Кэш пустой) ---")
    stats1 = get_region_stats_cached(collection)
    # Выведем первые 3 строки для наглядности
    for item in stats1[:3]:
        print(f"   {item['_id']}: {item['total_parks']} парков")

    print("\n--- ВТОРОЙ ЗАПРОС (Должен взяться из кэша) ---")
    stats2 = get_region_stats_cached(collection)
    for item in stats2[:3]:
        print(f"   {item['_id']}: {item['total_parks']} парков")