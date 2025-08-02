import telebot
from telebot import types
import re
import operator
import ast
import math
from decimal import Decimal, getcontext
import logging
import random
import subprocess
import os
import time
import requests
import json
import base64
import execjs
import queue
import threading
from enum import Enum
from typing import Dict, NewType, Union, Optional, List, get_type_hints

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Настройка точности для Decimal (Не меняйте!!!)
getcontext().prec = 50

BOT_TOKEN = 'ТУТ_ВАШ_ТОКЕН'  
bot = telebot.TeleBot(BOT_TOKEN)

print("—————")
print("|Создано: VellyTe")
print("|Версия: v1")
print("|Режим: Математика")
print("—————")

# --- Математические функции ---
def replace_colons(expr):
    """Заменяет символы ':' на '/'."""
    return expr.replace(':', '/')

def is_repeating_decimal(num):
    """Определяет, является ли десятичное число периодическим, и возвращает шаблон (если есть)."""
    num_str = str(num)
    if 'e' in num_str:  
        return False, None
    parts = num_str.split('.')
    if len(parts) == 1:
        return False, None
    decimal_part = parts[1]
    for i in range(1, len(decimal_part) // 2 + 1):
        if len(decimal_part) % i == 0:
            pattern = decimal_part[:i]
            if pattern * (len(decimal_part) // i) == decimal_part:
                return True, pattern
    return False, None

def format_result(num):
    """Форматирует результат, отображая периодические дроби в удобном виде."""
    is_periodic, pattern = is_repeating_decimal(num)
    if is_periodic:
        return f"{num:.5f} или {num:.1f}({pattern})"
    return str(num)

def safe_eval(expr):
    """Безопасное вычисление математического выражения."""
    try:
        expr = replace_colons(expr)
        node = ast.parse(expr, mode='eval').body
        result = eval_node(node)
        formatted_result = format_result(result)
        is_periodic, pattern = is_repeating_decimal(result)
        if is_periodic:
            return f"Порядок действий:\n1. Выполняются действия умножения и деления слева направо.\n2. Затем сложение и вычитание слева направо.\n\nОтвет: {formatted_result}\nЧисло является периодическим, так как содержит бесконечную последовательность \"{pattern}\""
        return f"Порядок действий:\n1. Выполняются действия умножения и деления слева направо.\n2. Затем сложение и вычитание слева направо.\n\nОтвет: {formatted_result}"
    except Exception as e:
        logging.error(f"Ошибка вычисления: {e}")
        return "Ошибка при вычислении"

def eval_node(node):
    """Рекурсивная обработка узлов AST для вычисления выражения."""
    if isinstance(node, ast.Constant):
        return Decimal(node.value)
    elif isinstance(node, ast.BinOp):
        left = eval_node(node.left)
        right = eval_node(node.right)
        op = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.Pow: operator.pow,
        }.get(type(node.op))
        if op is None:
            raise ValueError(f"Неподдерживаемая операция: {type(node.op)}")
        return op(left, right)
    elif isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.USub):
            return -eval_node(node.operand)
        else:
            raise ValueError(f"Неподдерживаемая унарная операция: {type(node.op)}")
    else:
        raise TypeError(f"Неподдерживаемый тип узла: {type(node)}")

# ---[База знаний]---
KNOWLEDGE_BASE = {
    "привет": "Здравствуйте! Как я могу вам помочь?",
    "как дела": "У меня всё хорошо, спасибо, что спросили!",
    "что такое математика": "Математика - это наука о структурах, порядке и отношениях, которая исторически сложилась на основе операций подсчёта, измерения и описания форм объектов.",
    "основные операции в математике": {
        "message": "К основным операциям в математике относятся сложение, вычитание, умножение и деление. Что вас интересует?",
        "keyboard": {
            "Сложение": "operation_addition",
            "Вычитание": "operation_subtraction",
            "Умножение": "operation_multiplication",
            "Деление": "operation_division"
        }
    },
    "operation_addition": {
        "message": "Вы выбрали: Сложение\n\nЧто вы хотите узнать?\n**Сложение:**\n* Слагаемое + Слагаемое = Сумма\n* Пример: 2 + 3 = 5 (2 и 3 - слагаемые, 5 - сумма)"
    },
    "operation_subtraction": {
        "message": "Вы выбрали: Вычитание\n\nЧто вы хотите узнать?\n**Вычитание:**\n* Уменьшаемое - Вычитаемое = Разность\n* Пример: 7 - 4 = 3 (7 - уменьшаемое, 4 - вычитаемое, 3 - разность)"
    },
    "operation_multiplication": {
        "message": "Вы выбрали: Умножение\n\nЧто вы хотите узнать?\n**Умножение:**\n* Множитель * Множитель = Произведение\n* Пример: 6 * 8 = 48 (6 и 8 - множители, 48 - произведение)"
    },
    "operation_division": {
        "message": "Вы выбрали: Деление\n\nЧто вы хотите узнать?\n**Деление:**\n* Делимое / Делитель = Частное\n* Пример: 10 / 2 = 5 (10 - делимое, 2 - делитель, 5 - частное)"
    },
    "кто ты": "Я VellyTe, ваш умный помощник!",
    "помощь": "Я могу помочь с:\n- Ответами на вопросы\n- Решением математических задач\n- И многим другим!"
}

# ---[Клавиатуры]---
def create_keyboard(button_data):
    """Создает inline-клавиатуру на основе переданных данных."""
    keyboard = types.InlineKeyboardMarkup()
    for button_text, callback_data in button_data.items():
        keyboard.add(types.InlineKeyboardButton(text=button_text, callback_data=callback_data))
    return keyboard

# /start
INLINE_KEYBOARD = types.InlineKeyboardMarkup()
INLINE_KEYBOARD.add(types.InlineKeyboardButton(text="Помощь", callback_data="help"))
INLINE_KEYBOARD.add(types.InlineKeyboardButton(text="О боте", callback_data="about"))
INLINE_KEYBOARD.add(types.InlineKeyboardButton(text="Правила математики", callback_data="rules"))
INLINE_KEYBOARD.add(types.InlineKeyboardButton(text="Решить пример", callback_data="solve"))

# /start » Правила математики
RULES_KEYBOARD = create_keyboard({
    "Сложение": "operation_addition",
    "Вычитание": "operation_subtraction",
    "Умножение": "operation_multiplication",
    "Деление": "operation_division"
})

# /start » Решить пример
SOLVE_KEYBOARD = types.InlineKeyboardMarkup()
SOLVE_KEYBOARD.add(types.InlineKeyboardButton(text="Скиньте пример(ы)", callback_data="solve_expression"))


@bot.message_handler(commands=['start'])
def start(message):
    """Обработчик команды /start."""
    bot.send_message(
        message.chat.id,
        f"Здравствуйте! Я VellyTe, ваш умный помощник.\nСоздатель VellyTe - Версия v1 Решает математику, мини-помощник. Выберите действие:",
        reply_markup=INLINE_KEYBOARD
    )

@bot.callback_query_handler(func=lambda call: True)
def handle_inline_callback(call):
    """Обработчик inline-кнопок."""
    query = call.data
    if query in KNOWLEDGE_BASE:
        answer = KNOWLEDGE_BASE[query]
        if isinstance(answer, dict):
            # Если ответ - словарь, значит есть сообщение и клавиатура
            bot.answer_callback_query(call.id)
            if "keyboard" in answer:
                keyboard = create_keyboard(answer["keyboard"])
                bot.send_message(call.message.chat.id, answer["message"], reply_markup=keyboard, parse_mode="Markdown")
            else:
                bot.send_message(call.message.chat.id, answer["message"], parse_mode="Markdown")

        else:
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, answer, parse_mode="Markdown")
    elif query == "rules":
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "Выберите, что вы хотите узнать:",
            reply_markup=RULES_KEYBOARD
        )
    elif query == "solve":
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "Скиньте пример(ы):"
        )
    elif query == "solve_expression":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "Отправьте математическое выражение для вычисления (например: 2:3-1*5)")
    elif query == "help":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "Я могу помочь с:\n"
                                             "- Ответами на вопросы\n"
                                             "- Решением математических задач\n"
                                             "- И многим другим!")

    elif query == "about":
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "Я — VellyTe, ваш умный помощник. Готов помочь вам с различными задачами!")
    else:
        bot.answer_callback_query(call.id, text="Не знаю, что ответить...")

@bot.message_handler(content_types=['text'])
def handle_message(message):
    """Обработчик входящих текстовых сообщений."""
    text = message.text.lower()

    if re.search(r'\d+', text):
        cleaned_expr = re.sub(r'\s+', '', text)
        result = safe_eval(cleaned_expr)
        bot.reply_to(message, result)
    else:
        # Поиск ответа в базе знаний
        if text in KNOWLEDGE_BASE:
            answer = KNOWLEDGE_BASE[text]
            if isinstance(answer, dict):
                # Если ответ - словарь, значит есть сообщение и клавиатура
                if "keyboard" in answer:
                    keyboard = create_keyboard(answer["keyboard"])
                    bot.send_message(message.chat.id, answer["message"], reply_markup=keyboard, parse_mode="Markdown")
                else:
                    bot.send_message(message.chat.id, answer["message"], parse_mode="Markdown")

            else:
                bot.reply_to(message, answer, parse_mode="Markdown")
        else:
            # Если это не математическое выражение и нет в базе знаний, говорим, что не знаем
            bot.reply_to(message, "Извините, я не знаю, как на это ответить. Попробуйте задать математический вопрос или выберите опцию из меню.")

if __name__ == '__main__':
    bot.infinity_polling()
