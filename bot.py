import os
import sqlite3
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand

# ВСТАВЬТЕ СЮДА НОВЫЙ ТОКЕН ПОСЛЕ REVOKE
TOKEN =os.environ["TELEGRAM_TOKEN"]

bot = telebot.TeleBot(TOKEN) 
import os
import threading
from flask import Flask

app = Flask(__name__)

@app.route("/")
@app.route("/health")
def health():
    return "OK", 200

bot.set_my_commands([
    BotCommand("start", "Запустить бота и открыть меню"),
    BotCommand("help", "Как работает бот"),
    BotCommand("menu", "Главное меню"),
])

conn = sqlite3.connect("bot_data.db", check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    user_id INTEGER,
    value INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

user_state = {}

QUESTIONS = [
    "Он кажется компетентным?",
    "Он кажется уверенным в себе?",
    "Он мягкий в общении?",
    "Он дружелюбный?"
]

TEXT_STUDENT_1 = (
    "Преподаватель спросил студента: «Чем вы занимались на практике?» Студент ответил:\n"
    "«На практике я занимался обработкой данных и подготовил отчёт. "
    "Основную часть задач выполнил сам».\n\n"
    "Оцените его от 1 до 5 (1 — совсем нет, 5 — полностью)."
)

TEXT_STUDENT_2 = (
    "Теперь второй студент:\n"
    "«Ну, на практике я как бы занимался обработкой данных, типа подготовил отчёт. "
    "Основную часть задач, ну, это, выполнил сам».\n\n"
    "Оцените его по тем же вопросам."
)

def kb_main():
    m = InlineKeyboardMarkup(row_width=2)
    m.add(
        InlineKeyboardButton("1. Проверь себя", callback_data="sec_1"),
        InlineKeyboardButton("2. Что пишут исследователи", callback_data="sec_2"),
        InlineKeyboardButton("3. Чем заменить", callback_data="sec_3"),
        InlineKeyboardButton("4. Как тренироваться", callback_data="sec_4"),
        InlineKeyboardButton("5. Результаты опроса", callback_data="sec_5"),
        InlineKeyboardButton("6. Источники и о боте", callback_data="sec_6"),
    )
    return m

def kb_back(extra=None):
    m = InlineKeyboardMarkup(row_width=1)
    if extra:
        m.add(InlineKeyboardButton(extra[0], callback_data=extra[1]))
    m.add(InlineKeyboardButton("Назад в меню", callback_data="main_menu"))
    return m

def kb_sec2():
    m = InlineKeyboardMarkup(row_width=1)
    m.add(
        InlineKeyboardButton("Что это за слова", callback_data="sec_2_1"),
        InlineKeyboardButton("Зачем они говорящему", callback_data="sec_2_2"),
        InlineKeyboardButton("Как их слышит слушающий", callback_data="sec_2_3"),
        InlineKeyboardButton("Про «как бы» и «типа»", callback_data="sec_2_4"),
        InlineKeyboardButton("Про «ну» и «это»", callback_data="sec_2_5"),
        InlineKeyboardButton("Назад в меню", callback_data="main_menu"),
    )
    return m

def kb_scale():
    m = InlineKeyboardMarkup(row_width=5)
    m.add(*[InlineKeyboardButton(str(i), callback_data=f"score_{i}") for i in range(1, 6)])
    return m

HELP_TEXT = (
    "Бот работает по кнопкам. Раздел 1 проверяет ваше впечатление от речи, "
    "2–4 показывают, что пишут исследователи и как тренироваться, "
    "5 содержит результаты опроса, 6 — источники."
)

SEC2_TEXTS = {
    "sec_2_1": (
        "Литвинова называет слова-паразиты словами, которые потеряли смысловое или "
        "эмоциональное наполнение. Паразитами их делает употребление не к месту и частые "
        "повторы [1, с. 55]. Косолапова и Назар называют их дискурсивными словами и пишут, "
        "что ими чаще всего заполняют неловкую паузу [3]. Единой классификации нет [1, с. 60]."
    ),
    "sec_2_2": (
        "Источники называют несколько причин: время обдумать следующую фразу [1, с. 61; 4, с. 34], "
        "выражение эмоций [1, с. 61; 2, с. 50], связывание частей речи [2, с. 49], "
        "привлечение внимания собеседника [2, с. 51]. Косолапова и Назар при этом считают, "
        "что полезной функции такие слова не выполняют [3]."
    ),
    "sec_2_3": (
        "Кронгауз пишет, что слушающим они приносят в основном неприятности: повторы раздражают "
        "и мешают воспринимать мысль. Он же отмечает, что слово «вот» может помочь слушателю, "
        "потому что показывает конец смыслового блока [4, с. 34]. Измерений того, как слушатели "
        "оценивают говорящего, в этих источниках нет."
    ),
    "sec_2_4": (
        "Кронгауз описывает «как бы» как своеобразный инструмент вежливости: говорящий отказывается "
        "от резких и окончательных утверждений [4, с. 35]. Федотова связывает «как бы» с "
        "неопределённостью и нежеланием отвечать за сказанное. У молодёжи, по её анкетированию, "
        "это слово используется при неточности знаний и неуверенности в них [2, с. 50–51]. "
        "«Типа» она связывает с неуверенностью и трудностью выбора слова, а в другой функции с "
        "уточнением [2, с. 51]. По Кронгаузу, «типа» — стилистический вариант «как бы» [4, с. 35]."
    ),
    "sec_2_5": (
        "Источники описывают их как паузы и маркеры планирования речи. «Ну» называют самой частотной "
        "частицей в телевизионной речи, но подробности подсчётов Литвинова не приводит [1, с. 59]. "
        "«Это самое» относят к паузам хезитации и к маркерам поиска слова [1, с. 60; 2, с. 49]. "
        "Смягчающая функция для этих двух слов в источниках не названа."
    ),
}

SEC3_TEXT = (
    "Косолапова и Назар предлагают такие замены [3]:\n\n"
    "• «типа» → «пожалуй», «видимо», «своего рода»;\n"
    "• «короче» в начале фразы → «исходя из этого», «получается».\n\n"
    "Для «ну» и «это» источники замен не называют. Авторы советуют записать слова, которые вы "
    "чаще всего используете, и подобрать к каждому литературный аналог.\n\n"
    "Это рекомендации авторов статьи. Бот их эффективность не проверял."
)

SEC4_TEXT = (
    "Способы из статьи Косолаповой и Назар [3]:\n\n"
    "1. Запишите себе голосовое сообщение на любую тему, потом послушайте и посчитайте "
    "слова-паразиты. Через несколько дней повторите и сравните. Хвалите себя даже за небольшой результат.\n"
    "2. Чаще выступайте публично: на семинаре, в презентации, в ответе у доски.\n"
    "3. Попросите близких делать замечание, когда вы используете такие слова.\n"
    "4. Читайте книги: авторы называют чтение главным средством пополнить словарный запас.\n\n"
    "Эффективность этих способов в проекте не проверялась."
)

SEC5_TEXT = (
    "Опрос ещё идёт. Здесь появятся средние оценки двух ответов студента по четырём качествам "
    "и ответы о том, зачем респонденты используют такие слова.\n\n"
    "Шаблон после опроса:\n"
    "«Опрос провели среди ⟦n⟧ человек в возрасте 17–25 лет. Средняя оценка компетентности: "
    "⟦X⟧ у ответа без слов-паразитов и ⟦Y⟧ у ответа со словами-паразитами. Уверенность: ⟦X⟧ и ⟦Y⟧. "
    "Мягкость: ⟦X⟧ и ⟦Y⟧. Дружелюбие: ⟦X⟧ и ⟦Y⟧. Чаще всего респонденты отмечали цель: ⟦цель⟧. "
    "Выборка небольшая, результаты нельзя переносить на всех носителей языка»."
)

SEC6_TEXT = (
    "Источники:\n\n"
    "1. Литвинова Г. М. К проблеме употребления слов-паразитов в современном русском языке // "
    "Вестник Московского университета. Серия 22: Теория перевода. 2012. № 2. С. 55–⟦последняя страница⟧.\n"
    "2. Федотова Т. В. К проблеме речевой избыточности: слова-паразиты // Вестник Воронежского "
    "государственного университета. Серия: Лингвистика и межкультурная коммуникация. 2020. № 3. С. 47–53.\n"
    "3. Косолапова Е. И., Назар Р. Н. Слова-паразиты в русском языке. Донбасская национальная "
    "академия строительства и архитектуры, ⟦год⟧.\n"
    "4. Кронгауз М. А. Русский язык на грани нервного срыва. Москва: ⟦издательство, год⟧. С. 34–35.\n\n"
    "О боте:\n"
    "Бот создан как учебный продукт проектно-исследовательской работы. Он не тест и не диагностика. "
    "Единой классификации слов-паразитов нет [1, с. 60]. Выводов о характере человека по его "
    "словам-паразитам бот не делает, потому что в источниках такие утверждения даны без доказательств."
)

def send_main_menu(chat_id):
    bot.send_message(
        chat_id,
        "Привет! Я бот «Без паразитов», учебный проект о словах «как бы», «типа», «ну», «это». "
        "Здесь можно проверить своё впечатление от речи, узнать, что о таких словах пишут исследователи, "
        "и попробовать говорить с ними реже. Выберите раздел.",
        reply_markup=kb_main()
    )

@bot.message_handler(commands=["start", "menu"])
def cmd_start(message):
    user_state.pop(message.from_user.id, None)
    send_main_menu(message.chat.id)

@bot.message_handler(commands=["help"])
def cmd_help(message):
    bot.send_message(message.chat.id, HELP_TEXT, reply_markup=kb_back())

def start_section_1(chat_id, user_id):
    user_state[user_id] = {"step": 0, "scores1": [], "scores2": [], "waiting_task": False}
    bot.send_message(chat_id, TEXT_STUDENT_1 + "\n\n" + QUESTIONS[0], reply_markup=kb_scale())

@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    uid = call.from_user.id
    cid = call.message.chat.id
    data = call.data
    bot.answer_callback_query(call.id)

    if data == "main_menu":
        user_state.pop(uid, None)
        send_main_menu(cid)
        return

    if data == "sec_1":
        start_section_1(cid, uid)
        return

    if data == "sec_2":
        bot.send_message(cid, "Выберите подраздел:", reply_markup=kb_sec2())
        return

    if data in SEC2_TEXTS:
        bot.send_message(cid, SEC2_TEXTS[data], reply_markup=kb_back())
        return

    if data == "sec_3":
        bot.send_message(cid, SEC3_TEXT, reply_markup=kb_back())
        return

    if data == "sec_4":
        bot.send_message(cid, SEC4_TEXT, reply_markup=kb_back(("Задание на сегодня", "task_today")))
        return

    if data == "task_today":
        st = user_state.setdefault(uid, {})
        st["waiting_task"] = True
        bot.send_message(
            cid,
            "Запишите голосовое на 1 минуту: расскажите, как прошёл ваш день. "
            "Прослушайте и посчитайте, сколько раз вы сказали «как бы», «типа», «ну», «это». "
            "Введите число.",
            reply_markup=kb_back()
        )
        return

    if data == "sec_5":
        bot.send_message(cid, SEC5_TEXT, reply_markup=kb_back())
        return

    if data == "sec_6":
        bot.send_message(cid, SEC6_TEXT, reply_markup=kb_back())
        return

    if data.startswith("score_"):
        score = int(data.split("_")[1])
        st = user_state.get(uid)
        if not st or "step" not in st:
            send_main_menu(cid)
            return

        step = st["step"]
        if step < 4:
            st["scores1"].append(score)
        else:
            st["scores2"].append(score)

        step += 1
        st["step"] = step

        if step < 4:
            bot.send_message(cid, QUESTIONS[step], reply_markup=kb_scale())
        elif step == 4:
            bot.send_message(cid, TEXT_STUDENT_2 + "\n\n" + QUESTIONS[0], reply_markup=kb_scale())
        elif step < 8:
            bot.send_message(cid, QUESTIONS[step - 4], reply_markup=kb_scale())
        else:
            s1 = st["scores1"]
            s2 = st["scores2"]
            if s2[0] < s1[0]:
                comment = (
                    "Федотова пишет, что чрезмерное увлечение такими словами ведёт к отрицательной "
                    "характеристике речевых возможностей говорящего [2, с. 52]. Это суждение автора, "
                    "измерений оценки слушателей в источниках нет."
                )
            else:
                comment = (
                    "Кронгауз отмечает, что отдельные слова могут быть слушающему полезны, "
                    "а «как бы» в ответе на экзамене выражает уважение и скромность [4, с. 34–35]. "
                    "Это наблюдение автора, не результат измерений."
                )

            result = (
                "Это ваше личное впечатление, правильных ответов здесь нет. Исследователи пишут об этом так.\n\n"
                f"Первый ответ (без слов-паразитов): компетентность {s1[0]}, уверенность {s1[1]}, "
                f"мягкость {s1[2]}, дружелюбие {s1[3]}.\n"
                f"Второй ответ (со словами-паразитами): компетентность {s2[0]}, уверенность {s2[1]}, "
                f"мягкость {s2[2]}, дружелюбие {s2[3]}.\n\n"
                + comment
            )
            bot.send_message(
                cid, result,
                reply_markup=kb_back(("Результаты опроса", "sec_5"))
            )

@bot.message_handler(content_types=["text"])
def on_text(message):
    uid = message.from_user.id
    st = user_state.get(uid, {})

    if st.get("waiting_task"):
        text = message.text.strip()
        if text.isdigit():
            num = int(text)
            st["waiting_task"] = False
            cur.execute("INSERT INTO tasks (user_id, value) VALUES (?, ?)", (uid, num))
            conn.commit()
            rows = cur.execute(
                "SELECT value FROM tasks WHERE user_id=? ORDER BY created_at DESC LIMIT 5", (uid,)
            ).fetchall()
            history = [r[0] for r in reversed(rows)]
            dynamics = f"\nВаша история: {', '.join(map(str, history))}" if len(history) > 1 else ""
            bot.send_message(
                message.chat.id,
                f"Записано: {num}. Повторите задание через несколько дней и сравните.{dynamics}",
                reply_markup=kb_back()
            )
        else:
            bot.send_message(message.chat.id, "Пожалуйста, введите число (например, 3).")
        return

    bot.send_message(
        message.chat.id,
        "Не понял сообщение. Выберите раздел в меню или отправьте /start",
        reply_markup=kb_main()
    )

def run_bot():
    bot.infinity_polling(timeout=10, long_polling_timeout=5)

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
