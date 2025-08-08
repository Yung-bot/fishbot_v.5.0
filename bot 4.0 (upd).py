import cv2
import numpy as np
import time
from mss import mss
import pyautogui
import threading
import tkinter as tk
import telebot
import random
import string
import hashlib
import requests

# Токен вашего Telegram-бота
TELEGRAM_TOKEN = "7632067557:AAEPunFBTzv3wcE5wO75pYEhjm9zxAv5Q_M"

# Создаем бота
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# Глобальная переменная для хранения Telegram-ID пользователя
current_user_id = None

# Текущая версия приложения
CURRENT_VERSION = "4.0"

# Поле для ввода Telegram-userid или юзернейма
auth_window = tk.Tk()
auth_window.title("Введите Telegram-userid или юзернейм")
auth_window.geometry("400x250")  # Устанавливаем размер окна авторизации

# Поле для ввода Telegram-userid или юзернейма
auth_entry = tk.Entry(auth_window, width=30)
auth_entry.pack(pady=20)

# Флаги авторизации
authorized = False
verification_code = ""

# Функция для отправки кода авторизации
def generate_and_send_verification_code(identifier):
    global verification_code, current_user_id
    verification_code = ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    
    # Сохраняем Telegram-ID текущего пользователя
    current_user_id = identifier
    
    # Отправляем сообщение пользователю
    try:
        bot.send_message(current_user_id, f"Ваш код авторизации: {verification_code}. Пожалуйста, введите его в приложении.")
    except Exception as e:
        print(f"Ошибка при отправке кода: {e}")

# Поле для ввода полученного кода
code_entry = None

# Функция для создания окна ввода кода
def open_code_window():
    global code_entry
    code_window = tk.Toplevel(auth_window)
    code_window.title("Введите код авторизации")
    code_window.geometry("400x250")  # Устанавливаем размер окна ввода кода

    # Поле для ввода кода
    code_entry = tk.Entry(code_window, width=30)
    code_entry.pack(pady=20)

    # Функция для проверки введённого кода
    def verify_auth_code():
        global authorized
        input_code = code_entry.get().strip()
        hashed_input = hashlib.md5(input_code.encode()).hexdigest()
        expected_hashed_code = hashlib.md5(verification_code.encode()).hexdigest()
        
        if hashed_input == expected_hashed_code:
            authorized = True
            code_window.destroy()  # Закроем окно авторизации
            auth_window.destroy()  # Закроем окно ввода Telegram-ID
            create_main_app()      # Создаем главное окно приложения
            print("Авторизация прошла успешно.")
        else:
            print("Неверный код авторизации.")

    # Кнопка для проверки кода
    verify_button = tk.Button(code_window, text="Проверить код", command=verify_auth_code)
    verify_button.pack(pady=10)

# Кнопка для отправки кода авторизации
submit_button = tk.Button(auth_window, text="Отправить код", command=lambda: generate_and_send_verification_code(auth_entry.get()))
submit_button.pack(pady=10)

# Открытие окна ввода кода после отправки кода авторизации
def after_send_code():
    open_code_window()

# Связываем открытие окна ввода кода с отправкой кода
submit_button.config(command=lambda: [generate_and_send_verification_code(auth_entry.get()), after_send_code()])

# Запускаем Telegram-бота в отдельном потоке
def poll_messages():
    bot.polling(non_stop=True)

poll_thread = threading.Thread(target=poll_messages)
poll_thread.start()

# Определение координат области на экране
AREA_LEFT, AREA_TOP, AREA_WIDTH, AREA_HEIGHT = 531, 312, 193, 126

# Целевой цвет (RGB-код)
TARGET_COLOR = (10, 197, 0)  # Ярко-зеленый

# Погрешность (±20%)
COLOR_TOLERANCE_PERCENTAGE = 20

# Расчёт допусков по каналам RGB
tolerance_red = int(TARGET_COLOR[0] * COLOR_TOLERANCE_PERCENTAGE / 100)
tolerance_green = int(TARGET_COLOR[1] * COLOR_TOLERANCE_PERCENTAGE / 100)
tolerance_blue = int(TARGET_COLOR[2] * COLOR_TOLERANCE_PERCENTAGE / 100)

TOLERANCES = [
    (max(0, TARGET_COLOR[0] - tolerance_red), min(255, TARGET_COLOR[0] + tolerance_red)),
    (max(0, TARGET_COLOR[1] - tolerance_green), min(255, TARGET_COLOR[1] + tolerance_green)),
    (max(0, TARGET_COLOR[2] - tolerance_blue), min(255, TARGET_COLOR[2] + tolerance_blue))
]

# Позиция клика (центральная точка области)
CLICK_POSITION = (
    AREA_LEFT + AREA_WIDTH // 2,  # Горизонтальное смещение
    AREA_TOP + AREA_HEIGHT // 2   # Вертикальное смещение
)

# Мониторинг состояния экрана с использованием mss
monitor = {"top": AREA_TOP, "left": AREA_LEFT, "width": AREA_WIDTH, "height": AREA_HEIGHT}

# Функция для обнаружения цвета в указанной области
def find_color_in_area(sct):
    """
    Быстро проверяет наличие заданного цвета в заданной области экрана с учётом погрешности.
    """
    img = sct.grab(monitor)
    frame = np.array(img)
    bgr_frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
    
    # Проверяем каждый пиксель на соответствие целевому цвету с учётом погрешности
    for row in bgr_frame:
        for pixel in row:
            r, g, b = pixel[:3]
            lower_r, upper_r = TOLERANCES[0]
            lower_g, upper_g = TOLERANCES[1]
            lower_b, upper_b = TOLERANCES[2]
            
            if (lower_r <= r <= upper_r) and (lower_g <= g <= upper_g) and (lower_b <= b <= upper_b):
                return True
    return False

# Автоматическая проверка обновлений
def check_for_updates():
    try:
        response = requests.get('https://github.com/Yung-bot/fishbot_v.5.0/')
        latest_version = response.text.strip()
        if latest_version != CURRENT_VERSION:
            notify_new_release(latest_version)
    except Exception as e:
        print(f"Ошибка при проверке обновлений: {e}")

# Оповещаем пользователя о новом релизе
def notify_new_release(new_version):
    bot.send_message(current_user_id, f"🚀 Доступна новая версия бота v{new_version}. Скачайте обновление!")

# Класс для главной части приложения
class MainApp(tk.Frame):
    def __init__(self, master=None):
        super().__init__(master)
        self.master = master
        self.pack()
        self.create_widgets()
    
    def create_widgets(self):
        # Надпись для отображения статуса бота
        self.status_label = tk.Label(self, text="Ожидание...", fg="black", font=("Arial", 12))
        self.status_label.pack(pady=10)
        
        # Кнопка для запуска и остановки поиска
        self.btn = tk.Button(self, text="Старт", font=("Arial", 14), command=self.toggle_search)
        self.btn.pack(pady=10)
        
        # Переменная для хранения статуса работы бота
        self.is_running = False
        self.search_thread = None
    
    def update_status(self, new_status):
        """Обновляет текст статуса и отправляет уведомление в Telegram пользователю."""
        self.status_label.config(text=new_status)
        if current_user_id:
            bot.send_message(current_user_id, new_status)
    
    def toggle_search(self):
        """Меняет статус бота и запускает/останавливает процесс."""
        if not self.is_running:
            self.is_running = True
            self.btn.config(text="Стоп")
            self.update_status("Поиск запущен...")
            self.search_thread = threading.Thread(target=self.run_search_loop)
            self.search_thread.start()
        else:
            self.is_running = False
            self.btn.config(text="Старт")
            self.update_status("Поиск остановлен.")
    
    def run_search_loop(self):
        """Главная логика поиска цвета."""
        with mss() as sct:  # Локально создаем mss в потоке
            while self.is_running:
                if find_color_in_area(sct):
                    self.update_status("Цвет обнаружен! Идет серия кликов...")
                    # Производим серию кликов, пока цвет присутствует
                    while find_color_in_area(sct) и self.is_running:
                        pyautogui.click(CLICK_POSITION)
                        time.sleep(0.05)  # ~20 кликов в секунду
                    self.update_status("Цвет пропал. Остановка кликов.")
                time.sleep(0.1)  # Небольшая пауза между проверками

# Функция для создания главного окна приложения
def create_main_app():
    # Создаем главное окно приложения
    root = tk.Tk()
    root.title("Главное окно приложения")
    root.geometry("500x300")  # Устанавливаем размер окна

    app = MainApp(master=root)
    root.mainloop()

# Периодически проверяем обновления
def periodic_check_updates():
    while True:
        check_for_updates()
        time.sleep(3600)  # Проверять каждые 60 минут

update_thread = threading.Thread(target=periodic_check_updates)
update_thread.daemon = True
update_thread.start()

# Основной цикл программы
if __name__ == "__main__":
    # Начинаем ждать авторизации
    auth_window.mainloop()
