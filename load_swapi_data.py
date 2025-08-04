import aiohttp
import asyncio
import sqlite3
from datetime import datetime


DB_NAME = 'starwars.db'
TABLE_NAME = 'characters'


BASE_URL = 'https://www.swapi.tech/api/people/'
CONCURRENT_REQUESTS = 10


async def fetch_character(session, character_id):
    url = f"{BASE_URL}{character_id}"
    try:
        async with session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                return data.get('result', {}).get('properties')
            elif response.status == 404:
                print(f"Персонаж {character_id} не найден")
                return None
            else:
                print(f"Ошибка при получении персонажа {character_id}: HTTP {response.status}")
                return None
    except Exception as e:
        print(f"Исключение при получении персонажа {character_id}: {str(e)}")
        return None


async def process_character(session, db_conn, character_id):
    character_data = await fetch_character(session, character_id)
    if not character_data:
        return


    character = {
        'id': character_id,
        'name': character_data.get('name'),
        'birth_year': character_data.get('birth_year'),
        'eye_color': character_data.get('eye_color'),
        'gender': character_data.get('gender'),
        'hair_color': character_data.get('hair_color'),
        'homeworld': character_data.get('homeworld'),
        'mass': character_data.get('mass'),
        'skin_color': character_data.get('skin_color')
    }


    cursor = db_conn.cursor()
    try:
        cursor.execute(f"""
            INSERT OR REPLACE INTO {TABLE_NAME} 
            (id, name, birth_year, eye_color, gender, hair_color, homeworld, mass, skin_color)
            VALUES (:id, :name, :birth_year, :eye_color, :gender, :hair_color, :homeworld, :mass, :skin_color)
        """, character)
        db_conn.commit()
        print(f"Обработан персонаж {character_id}: {character['name']}")
    except Exception as e:
        print(f"Ошибка при вставке персонажа {character_id}: {str(e)}")
        db_conn.rollback()


async def get_total_characters(session):
    try:
        async with session.get(BASE_URL) as response:
            if response.status == 200:
                data = await response.json()
                return data.get('total', 0)
    except Exception as e:
        print(f"Ошибка при получении общего количества персонажей: {str(e)}")
    return 0


async def main():
    #
    conn = sqlite3.connect(DB_NAME)


    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            birth_year TEXT,
            eye_color TEXT,
            gender TEXT,
            hair_color TEXT,
            homeworld TEXT,
            mass TEXT,
            skin_color TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


    async with aiohttp.ClientSession() as session:
        total_characters = await get_total_characters(session)
        if not total_characters:
            print("Не удалось определить общее количество персонажей. Используется стандартное максимальное ID.")
            total_characters = 100

        print(f"Начало обработки {total_characters} персонажей...")


        for batch_start in range(1, total_characters + 1, CONCURRENT_REQUESTS):
            batch_end = min(batch_start + CONCURRENT_REQUESTS, total_characters + 1)
            tasks = [
                process_character(session, conn, character_id)
                for character_id in range(batch_start, batch_end)
            ]
            await asyncio.gather(*tasks)

    conn.close()
    print("Загрузка данных завершена!")


if __name__ == '__main__':
    asyncio.run(main())