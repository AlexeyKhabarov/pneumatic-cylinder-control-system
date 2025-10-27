import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


def read_sensor_data(filename):
    """Читает файл с данными датчика с заголовком"""
    try:
        # Читаем CSV файл с заголовком
        data = pd.read_csv(filename)
        print("Формат: CSV с заголовком")

        # Проверяем названия столбцов (могут быть с разным регистром или пробелами)
        data.columns = data.columns.str.strip().str.lower()

        # Если названия не стандартные, переименуем
        if 'time_ms' in data.columns and 'displacement_mm' in data.columns:
            data = data.rename(
                columns={'time_ms': 'time', 'displacement_mm': 'displacement'})
        elif 'time' in data.columns and 'displacement' in data.columns:
            pass  # Уже правильные названия
        else:
            # Если не нашли ожидаемые названия, используем первые два столбца
            data.columns = ['time', 'displacement']

    except Exception as e:
        print(f"Ошибка чтения файла: {e}")
        return None

    # Преобразуем в числа
    data['time'] = pd.to_numeric(data['time'], errors='coerce')
    data['displacement'] = pd.to_numeric(data['displacement'], errors='coerce')

    # Удаляем некорректные строки
    data = data.dropna()

    return data


def format_time(ms):
    """Преобразует миллисекунды в читаемый формат времени"""
    ms = float(ms)

    # Если время меньше 1 секунды
    if ms < 1000:
        return f"{ms:.0f} мс"

    # Если время от 1 секунды до 1 минуты
    elif ms < 60000:
        seconds = ms / 1000
        return f"{seconds:.1f} с"

    # Если время от 1 минуты до 1 часа
    elif ms < 3600000:
        minutes = ms / 60000
        seconds = (ms % 60000) / 1000
        return f"{minutes:.0f} мин {seconds:.0f} с"

    # Если время больше 1 часа
    else:
        hours = ms / 3600000
        minutes = (ms % 3600000) / 60000
        return f"{hours:.0f} ч {minutes:.0f} мин"


# Чтение данных
data = read_sensor_data('sensor_data.csv')

if data is not None and len(data) > 0:
    print(f"\nУспешно загружено {len(data)} измерений")

    # Нормализуем время: вычитаем время первого измерения
    start_time = data['time'].iloc[0]
    data['relative_time'] = data['time'] - start_time

    print(f"Первое измерение: {start_time} мс")
    print(f"Относительное время: от 0 до {data['relative_time'].max()} мс")

    # Простой график
    plt.figure(figsize=(12, 6))
    plt.plot(data.index, data['displacement'], 'b-', linewidth=1)

    # Настройка осей и заголовка
    plt.xlabel('Номер измерения (время от начала)')
    plt.ylabel('Перемещение (мм)')
    plt.title('Перемещение датчика')
    plt.grid(True)
    plt.ylim(-10, 220)

    # Определяем шаг для тиков в зависимости от количества данных
    if len(data) > 50:
        step = max(1, len(data) // 10)  # Показывать примерно 10 тиков
        xticks_positions = range(0, len(data), step)
    else:
        xticks_positions = range(len(data))

    # Создаем подписи для тиков: номер измерения (относительное время)
    new_labels = []
    for i in xticks_positions:
        if i < len(data):
            time_val = data['relative_time'].iloc[i]
            formatted_time = format_time(time_val)
            new_labels.append(f"{i}\n({formatted_time})")
        else:
            new_labels.append(f"{i}")

    plt.xticks(xticks_positions, new_labels)
    plt.tight_layout()
    plt.show()

    # Дополнительная информация о данных
    print("\nСтатистика времени:")
    print(
        f"Общая продолжительность: {format_time(data['relative_time'].max())}")
    print(f"Время первого измерения: 0 мс")
    print(
        f"Время последнего измерения: {format_time(data['relative_time'].max())}")
    print(f"Абсолютное время первого измерения: {format_time(start_time)}")

else:
    print("Не удалось загрузить данные")
