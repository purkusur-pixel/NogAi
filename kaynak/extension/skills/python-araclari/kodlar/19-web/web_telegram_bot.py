"""Yazılanı yanıtlayan Telegram botu

Kullanım: python kodlar/19-web/web_telegram_bot.py
Kurulum: pip install python-telegram-bot
Gerekir: internet, TELEGRAM_TOKEN
"""
import os, sys


from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters
async def basla(u: Update, c: ContextTypes.DEFAULT_TYPE): await u.message.reply_text("Merhaba! Bana bir şey yaz.")
async def yanit(u: Update, c: ContextTypes.DEFAULT_TYPE): await u.message.reply_text("Şunu yazdın: " + u.message.text)
a = ApplicationBuilder().token(os.environ["TELEGRAM_TOKEN"]).build(); a.add_handler(CommandHandler("start", basla)); a.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, yanit)); a.run_polling()
