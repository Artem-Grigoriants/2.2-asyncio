import sys
import os
import aiohttp
import asyncio
import requests

from dotenv import load_dotenv # Импорт функции загрузки
load_dotenv() # Загружаем переменные из .env файла
from datetime import datetime
from typing import AsyncGenerator, Union
from aiohttp import ClientSession
from models import Session, SwapiPeople, init_db
from more_itertools import chunked
from sqlalchemy import String, Text

MAX_CHUNK = 5
PEOPLE_CNT = requests.get("https://www.swapi.tech/api/people/").json()["total_records"]

"""Получение информации о конкретном персонаже"""
async def get_person(people_id: int, session: ClientSession):
    # Обратите внимание на URL, лучше использовать swapi.dev
    url = f"https://https://swapi.tech/api/people/{people_id}/"
    async with session.get(url) as response:
        # Если статус не 200 (ОК), значит ошибка или персонажа нет
        if response.status != 200:
            print(f"Ошибка запроса для ID {people_id}: статус {response.status}")
            return None
        # Пытаемся получить JSON
        try:
            json_data = await response.json()
            return json_data
        except Exception as e:
            print(f"Ошибка чтения JSON для ID {people_id}: {e}")
            return None

"""Функция для отправки запроса по конкретному url"""
async def get_url(url: str, key: str, session: ClientSession) -> str:
    try:
        async with session.get(f"{url}") as response:
            data = await response.json()
            return data[key]
    except Exception:
        return "error"

"""Функция создания задачи по отправки запроса"""
async def tasks_urls(
    urls: Union[list | str], key: str, session: ClientSession
) -> AsyncGenerator:
    if isinstance(urls, list):
        tasks = (asyncio.create_task(get_url(url, key, session)) for url in urls)
        for task in tasks:
            yield await task
    elif isinstance(urls, str):
        yield await asyncio.create_task(get_url(urls, key, session))

"""Функция для объединения данных после отправки запросов по urls"""
import asyncio
from aiohttp import ClientSession
# 1. Вспомогательная функция: делает запрос по одной ссылке и достает нужное поле (key)
async def get_item_data(session: ClientSession, url: str, key: str) -> str:
    async with session.get(url) as response:
        data = await response.json()
        return data.get(key, "")  # Возвращаем значение поля или пустую строку
# 2. Основная функция: запускает задачи параллельно
async def urls_data(urls: list | str, key: str, session: ClientSession) -> str:
    # Проверка на пустоту
    if not urls:
        return ""

async def urls_data(urls: Union[list | str], key: str, session: ClientSession) -> str:
    result = []
    if urls:
        async for item in tasks_urls(urls, key, session):
            result.append(item)
        return ", ".join(result)
    return ""

"""Функция для вставки данных в БД"""
async def insert_to_db(people: list[dict]) -> None:
    async with Session() as db_session:
        # Лучше передавать сессию аргументом, но оставим так для совместимости
        async with ClientSession() as http_session:
            for data in people:
                # 1. Проверка на неудачный запрос
                # swapi.tech обычно возвращает message="not found" или просто пустой result
                if not data or data.get("message") == "not found":
                    continue

                # 2. "Ныряем" вглубь JSON структуры (result -> properties)
                result_data = data.get("result")
                if not result_data:
                    continue

                properties = result_data.get("properties")
                if not properties:
                    continue

                # 3. Теперь берем данные из properties, а не из корня data
                person = SwapiPeople(
                    birth_year=properties.get("birth_year"),
                    eye_color=properties.get("eye_color"),
                    # ВАЖНО: urls_data тоже нужно передавать http_session, чтобы не создавать тысячи сессий
                    films=await urls_data(properties.get("films"), "title", http_session),
                    gender=properties.get("gender"),
                    hair_color=properties.get("hair_color"),
                    height=properties.get("height"),
                    homeworld=await urls_data(properties.get("homeworld"), "name", http_session),
                    mass=properties.get("mass"),
                    name=properties.get("name"),
                    skin_color=properties.get("skin_color"),
                    species=await urls_data(properties.get("species"), "name", http_session),
                    starships=await urls_data(properties.get("starships"), "name", http_session),
                    vehicles=await urls_data(properties.get("vehicles"), "name", http_session),
                )
                db_session.add(person)

            # 4. Коммит делаем ОДИН РАЗ после цикла (так намного быстрее)
            await db_session.commit()

async def main():
    await init_db()
    # 1. Используем контекстный менеджер (сам откроет и сам закроет сессию)
    async with aiohttp.ClientSession() as session:
        insert_tasks = []  # Список, куда будем складывать задачи на вставку в БД
        for people_id_chunk in chunked(range(1, PEOPLE_CNT), MAX_CHUNK):
            # Генерируем список корутин для запросов
            coros = [get_person(person_id, session) for person_id in people_id_chunk]
            # Ждем выполнения пачки запросов
            result = await asyncio.gather(*coros)
            # 2. Создаем задачу на вставку, но не ждем её тут (fire-and-forget для цикла)
            # Добавляем задачу в наш список, чтобы не потерять
            task = asyncio.create_task(insert_to_db(result))
            insert_tasks.append(task)
        # 3. В конце ждем завершения только НАШИХ задач по вставке в БД
        await asyncio.gather(*insert_tasks)

if __name__ == "__main__":
    start = datetime.now()
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    print(f"Все данные помещены в БД. Время выполнения: {datetime.now() - start}")
