import os
import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from apscheduler.schedulers.background import BackgroundScheduler

TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = int(os.environ.get("CHAT_ID"))

scheduler = BackgroundScheduler()
scheduler.start()

schedule = ["strength","interval","strength","tempo","strength","easy","ruck"]

user_data = {
"strength_index":0,
"interval_index":0,
"tempo_index":0,
"easy_index":0,
"ruck_index":0,
"workouts_completed":0,
"awaiting_snooze":False,
"1RM":{"squat":140,"bench":100,"deadlift":180}
}

strength_queue=[
{"squat":(5,5,70),"bench":(5,5,70),"deadlift":(4,5,65)},
{"squat":(4,6,67),"bench":(4,6,67),"deadlift":(3,5,65)},
{"squat":(5,5,72),"bench":(5,5,72),"deadlift":(4,5,67)},
{"squat":(5,5,73),"bench":(5,5,73),"deadlift":(4,5,70)},
{"squat":(4,6,70),"bench":(4,6,70),"deadlift":(3,5,67)},
{"squat":(5,5,75),"bench":(5,5,75),"deadlift":(4,5,72)},
{"squat":(5,4,77),"bench":(5,4,77),"deadlift":(4,4,75)},
{"squat":(4,5,75),"bench":(4,5,75),"deadlift":(3,4,72)},
{"squat":(5,4,80),"bench":(5,4,80),"deadlift":(4,4,77)},
{"squat":(5,3,82),"bench":(5,3,82),"deadlift":(4,3,80)},
{"squat":(4,4,80),"bench":(4,4,80),"deadlift":(3,3,77)},
{"squat":(5,3,85),"bench":(5,3,85),"deadlift":(4,3,82)},
{"squat":(5,2,87),"bench":(5,2,87),"deadlift":(4,2,85)},
{"squat":(4,3,85),"bench":(4,3,85),"deadlift":(3,2,82)},
{"squat":(5,2,90),"bench":(5,2,90),"deadlift":(4,2,87)},
{"squat":(3,2,85),"bench":(3,2,85),"deadlift":(3,2,85)},
{"squat":(3,1,90),"bench":(3,1,90),"deadlift":(3,1,90)},
{"squat":(1,1,100),"bench":(1,1,100),"deadlift":(1,1,100)}
]

interval_queue=[
{"sets":6,"distance":800},
{"sets":6,"distance":800},
{"sets":7,"distance":800},
{"sets":7,"distance":800},
{"sets":8,"distance":800},
{"sets":6,"distance":1000}
]

tempo_queue=[{"distance":6} for _ in range(6)]
easy_queue=[{"distance":13} for _ in range(6)]

ruck_queue=[
{"distance":10,"load":15},
{"distance":12,"load":15},
{"distance":12,"load":18},
{"distance":14,"load":18},
{"distance":15,"load":20},
{"distance":16,"load":20}
]

def calc_weight(one_rm,percent):
    return round(one_rm*percent/100)

def get_today_type():
    return schedule[datetime.datetime.today().weekday()]

def get_today_workout():
    t=get_today_type()

    if t=="strength":
        idx=user_data["strength_index"]
        w=strength_queue[idx]
        msg="🏋️ Strength Day\n\n"
        for lift,(s,r,p) in w.items():
            weight=calc_weight(user_data["1RM"][lift],p)
            msg+=f"{lift.capitalize()} {s}x{r} @ {p}% → {weight}kg\n"
        return msg

    if t=="interval":
        w=interval_queue[user_data["interval_index"]]
        return f"🏃 Interval Run\n\n{w['sets']} x {w['distance']}m"

    if t=="tempo":
        w=tempo_queue[user_data["tempo_index"]]
        return f"🏃 Tempo Run\n\n{w['distance']} km"

    if t=="easy":
        w=easy_queue[user_data["easy_index"]]
        return f"🏃 Easy Run\n\n{w['distance']} km"

    if t=="ruck":
        w=ruck_queue[user_data["ruck_index"]]
        return f"🎒 Ruck\n\n{w['distance']} km with {w['load']} kg"

async def today(update:Update,context:ContextTypes.DEFAULT_TYPE):
    msg=get_today_workout()

    keyboard=[
        [
        InlineKeyboardButton("Completed",callback_data="complete"),
        InlineKeyboardButton("Snooze",callback_data="snooze")
        ]
    ]

    await update.message.reply_text(msg,reply_markup=InlineKeyboardMarkup(keyboard))

async def button(update:Update,context:ContextTypes.DEFAULT_TYPE):
    query=update.callback_query
    await query.answer()

    t=get_today_type()

    if query.data=="complete":

        if t=="strength":
            user_data["strength_index"]+=1
            user_data["workouts_completed"]+=1

        if t=="interval":
            user_data["interval_index"]+=1

        if t=="tempo":
            user_data["tempo_index"]+=1

        if t=="easy":
            user_data["easy_index"]+=1

        if t=="ruck":
            user_data["ruck_index"]+=1

        await query.edit_message_text("Workout logged")

    if query.data=="snooze":
        user_data["awaiting_snooze"]=True
        await query.edit_message_text("Enter snooze minutes")

async def snooze_input(update:Update,context:ContextTypes.DEFAULT_TYPE):
    if user_data["awaiting_snooze"]:
        mins=int(update.message.text)

        scheduler.add_job(
            send_reminder,
            'date',
            run_date=datetime.datetime.now()+datetime.timedelta(minutes=mins)
        )

        user_data["awaiting_snooze"]=False
        await update.message.reply_text(f"Snoozed {mins} minutes")

async def set1rm(update:Update,context:ContextTypes.DEFAULT_TYPE):
    lift=context.args[0]
    val=float(context.args[1])
    user_data["1RM"][lift]=val
    await update.message.reply_text(f"{lift} 1RM set to {val}kg")

async def send_reminder():
    bot=context_bot
    msg=get_today_workout()
    await bot.send_message(chat_id=CHAT_ID,text=f"Reminder\n\n{msg}")

async def start(update:Update,context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Training Bot Ready\nUse /today")

app=ApplicationBuilder().token(TOKEN).build()

context_bot=app.bot

app.add_handler(CommandHandler("start",start))
app.add_handler(CommandHandler("today",today))
app.add_handler(CommandHandler("set1rm",set1rm))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,snooze_input))

scheduler.add_job(lambda:app.create_task(send_reminder()),"cron",hour=18,minute=0)

print("Bot running")

app.run_polling()
