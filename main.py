#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Virtual Number bot for Telegram
# Sends random virtual numbers to user
# Service: OnlineSim.io
# SourceCode (https://github.com/yakuwait/OnlineSimBot-main.git)

# Standard library imports
import json
import random
import time
from typing import ClassVar, NoReturn, Any, Union, List, Dict

# Related third party module imports
import telebot
import phonenumbers
import countryflag

# Local application module imports
from src import utils
from src.utils import User
from src.vneng import VNEngine

# Initialize the bot token
bot: ClassVar[Any] = telebot.TeleBot(utils.get_token())
print(f"\33[1;36m::\33[m Bot is running with ID: {bot.get_me().id}")


@bot.message_handler(commands=["start", "restart"])
def start_command_handler(message: ClassVar[Any]) -> NoReturn:
    """
    Function to handle start commands in bot
    Shows welcome messages to users
    """
    user: ClassVar[Union[str, int]] = User(message.from_user)
    bot.send_chat_action(chat_id=message.chat.id, action="typing")
    bot.reply_to(
        message=message,
        text=(
            f"⁀➴ Hello {user.pn}\n"
            "Welcome to Virtual Number Bot\n\n"
            "Send /help to get help message\n"
            "Send /number to get a virtual number"
        )
    )


@bot.message_handler(commands=["help", "usage"])
def help_command_handler(message: ClassVar[Any]) -> NoReturn:
    """
    Function to handle help commands in bot
    Shows help messages to users
    """
    user: ClassVar[Union[str, int]] = User(message.from_user)
    bot.send_chat_action(chat_id=message.chat.id, action="typing")
    bot.reply_to(
        message=message,
        text=(
           "·ᴥ· Virtual Number Bot\n\n"
           "This bot is using api from onlinesim.io and fetches "
           "online and active number.\n"
           "All you need is sending few commands to bot and it will "
           "find a random number for you.\n\n══════════════\n"
           "★ To get new number you can simply send /number command "
           "or you can use inline button (Renew) to re-new your number.\n\n"
           "★ To get inbox messages use (inbox) inline button. this will show you "
           "last 5 messages.\n\n"
           "★ You can also check number's telegram profile using inline button "
           "(check phone number's profile)\n══════════════\n\n"
           "This is all you need to know about this bot!"
        )
    )


@bot.message_handler(commands=["number"])
def number_command_handler(message: ClassVar[Any]) -> NoReturn:
    """
    Function to handle number commands in bot
    Shows available countries to user to select from
    """
    bot.send_chat_action(chat_id=message.chat.id, action="typing")
    prompt: ClassVar[Any] = bot.reply_to(
        message=message,
        text="جاري جلب قائمة الدول المتاحة، يرجى الانتظار... ⏳"
    )

    engine: ClassVar[Any] = VNEngine()
    countries: List[Dict[str, str]] = engine.get_online_countries()

    if not countries:
        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=prompt.message_id,
            text="عذراً، لا توجد دول متاحة حالياً. ❌"
        )
        return

    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for country in countries:
        country_name: str = country["name"].replace("_", " ").title()
        buttons.append(telebot.types.InlineKeyboardButton(
            text=country_name, 
            callback_data=f"c_{country['name']}"
        ))
    
    markup.add(*buttons)

    bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=prompt.message_id,
        text="🌍 الرجاء اختيار الدولة التي تريد رقماً منها:",
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("c_") or call.data.startswith("renew_"))
def select_country_handler(call: ClassVar[Any]) -> NoReturn:
    """
    Callback query handler to fetch a number for a specific country
    """
    action, country_raw = call.data.split("_", 1)
    country_name = country_raw.replace("_", " ").title()

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"جاري البحث عن رقم متاح لدولة {country_name}... ⏳\n\n⁀➴ جاري فحص الأرقام:"
    )

    engine: ClassVar[Any] = VNEngine()
    numbers: List[Dict[str, str]] = engine.get_country_numbers(country=country_raw)

    back_markup = telebot.types.InlineKeyboardMarkup()
    back_markup.add(telebot.types.InlineKeyboardButton("🔙 العودة لقائمة الدول", callback_data="back_to_countries"))

    if not numbers:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"❌ عذراً، لا توجد أرقام متاحة لدولة {country_name} في الوقت الحالي.",
            reply_markup=back_markup
        )
        return

    for number in numbers:
        parsed_number: ClassVar[Union[str, int]] = phonenumbers.parse(number=f"+{number[1]}")
        formatted_number: str = phonenumbers.format_number(
            numobj=parsed_number,
            num_format=phonenumbers.PhoneNumberFormat.NATIONAL
        )
        flag: str = countryflag.getflag(
            [phonenumbers.region_code_for_country_code(country_code=parsed_number.country_code)]
        )

        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=(
                f"جاري البحث عن رقم لدولة {country_name}...\n\n"
                "⁀➴ جاري فحص الأرقام:\n"
                f"نجرب الرقم {formatted_number} 🔄"
            )
        )

        if engine.get_number_inbox(country_raw, number[1]):
            markup = telebot.types.InlineKeyboardMarkup(row_width=2)
            markup.add(
                telebot.types.InlineKeyboardButton("𖥸 صندوق الرسائل", callback_data=f"msg&{country_raw}&{number[1]}"),
                telebot.types.InlineKeyboardButton("꩜ تغيير الرقم", callback_data=f"renew_{country_raw}")
            )
            markup.add(
                telebot.types.InlineKeyboardButton("فحص حساب الرقم", url=f"tg://resolve?phone=+{number[1]}"),
                telebot.types.InlineKeyboardButton("🔙 رجوع للدول", callback_data="back_to_countries")
            )

            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=(
                    f"✅ تم العثور على رقم لدولة {country_name}!\n\n"
                    f"{flag} الرقم هو: +{number[1]}\n\n"
                    f"آخر تحديث: {number[0]}"
                ),
                reply_markup=markup
            )
            return

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=f"❌ جميع الأرقام الحالية لدولة {country_name} غير متاحة للاستقبال.",
        reply_markup=back_markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "back_to_countries")
def back_to_countries_handler(call: ClassVar[Any]) -> NoReturn:
    """
    Handler to go back to the country selection menu
    """
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text="جاري جلب قائمة الدول المتاحة، يرجى الانتظار... ⏳"
    )

    engine: ClassVar[Any] = VNEngine()
    countries: List[Dict[str, str]] = engine.get_online_countries()

    if not countries:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="عذراً، لا توجد دول متاحة حالياً. ❌"
        )
        return

    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for country in countries:
        country_name = country["name"].replace("_", " ").title()
        buttons.append(telebot.types.InlineKeyboardButton(
            text=country_name, 
            callback_data=f"c_{country['name']}"
        ))
    markup.add(*buttons)

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text="🌍 الرجاء اختيار الدولة التي تريد رقماً منها:",
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda x:x.data.startswith("msg"))
def number_inbox_handler(call: ClassVar[Any]) -> NoReturn:
    """
    Callback query handler to handle inbox messages
    Sends last 5 messages in number's inbox
    """
    engine: ClassVar[Any] = VNEngine()

    _, country, number = call.data.split("&")

    messages: List[Dict[str, str]] = engine.get_number_inbox(
        country=country, 
        number=number
    )[:5]

    for message in messages:
        for key, value in message.items():
            bot.send_message(
                chat_id=call.message.chat.id,
                reply_to_message_id=call.message.message_id,
                text=(
                    f"⚯͛ Time: {key}\n\n"
                    f"{value.split('received from OnlineSIM.io')[0]}"
                )
            )

    bot.answer_callback_query(
        callback_query_id=call.id,
        text=(
            "⁀➴ Here is your last 5 messages\n\n"
            "If you didn't get your message, try again after 1 minute!"
        ),
        show_alert=True
    )


if __name__ == '__main__':
    try:
        bot.infinity_polling(
            skip_pending=True
        )
    except KeyboardInterrupt:
        raise SystemExit("\n\33[1;31m::\33[m Terminated by user")
