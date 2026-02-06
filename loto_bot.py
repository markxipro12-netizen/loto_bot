import os
import random
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8555734719:AAHoun0faLePevEU3Ygbi-44HbLVEyzdZ-A")

class LotoBot:
    def __init__(self):
        self.stop_events = {}
        self.called_numbers = {}
        self.is_running = {}
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        welcome_text = (
            "🎰 *Chào mừng đến với Bot Hô Loto!*\n\n"
            "Các lệnh có sẵn:\n"
            "/holoto hoặc /loto - Bắt đầu hô loto (01-60)\n"
            "/kinh - Dừng và ra số kết quả\n"
            "/stop - Dừng hô loto\n"
            "/help - Xem hướng dẫn"
        )
        await update.message.reply_text(welcome_text, parse_mode='Markdown')
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = (
            "📖 *Hướng dẫn sử dụng:*\n\n"
            "1️⃣ Gửi /holoto hoặc /loto để bắt đầu\n"
            "2️⃣ Bot sẽ hô các số từ 01-60 ngẫu nhiên\n"
            "3️⃣ Mỗi số cách nhau 7 giây\n"
            "4️⃣ Gửi /kinh hoặc /stop để dừng\n"
            "5️⃣ Bot sẽ hiển thị tất cả số đã kêu\n\n"
            "Bot sẽ tự động dừng nếu hô hết 60 số."
        )
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def ho_loto(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        
        if self.is_running.get(chat_id, False):
            await update.message.reply_text("⚠️ Loto đang chạy! Dùng /stop hoặc /kinh để dừng.")
            return
        
        self.stop_events[chat_id] = asyncio.Event()
        self.is_running[chat_id] = True
        self.called_numbers[chat_id] = []
        
        await update.message.reply_text(
            "🎰 *Bắt đầu hô loto!*\n━━━━━━━━━━━━━━━\n"
            "Hô từ 01-60, mỗi số cách 7 giây\n"
            "Gửi /kinh hoặc /stop để dừng",
            parse_mode='Markdown'
        )
        
        # Chạy vòng hô số trong task riêng
        asyncio.create_task(self._run_loto(chat_id, context))
    
    async def _run_loto(self, chat_id, context):
        numbers = list(range(1, 61))
        random.shuffle(numbers)
        
        try:
            for i, num in enumerate(numbers):
                if self.stop_events[chat_id].is_set():
                    break
                
                num_str = f"{num:02d}"
                self.called_numbers[chat_id].append(num_str)
                
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=f"🎲 Số thứ {i+1}: *{num_str}*",
                    parse_mode='Markdown'
                )
                
                try:
                    await asyncio.wait_for(self.stop_events[chat_id].wait(), timeout=7.0)
                    break
                except asyncio.TimeoutError:
                    pass
        finally:
            await self.show_result(chat_id, context)
    
    async def show_result(self, chat_id, context):
        self.is_running[chat_id] = False
        called = self.called_numbers.get(chat_id, [])
        
        if len(called) == 0:
            summary = "ℹ️ Chưa hô số nào!"
        elif len(called) < 60:
            summary = (
                f"━━━━━━━━━━━━━━━\n"
                f"⏹ *ĐÃ DỪNG sau {len(called)} số!*\n\n"
                f"📋 *Các số đã kêu:*\n{', '.join(called)}"
            )
        else:
            summary = (
                f"━━━━━━━━━━━━━━━\n"
                f"✅ *Đã hô xong 60 số!*\n\n"
                f"📋 *Các số đã kêu:*\n{', '.join(called)}"
            )
        
        await context.bot.send_message(chat_id=chat_id, text=summary, parse_mode='Markdown')
        
        # Dọn dữ liệu
        self.stop_events.pop(chat_id, None)
        self.called_numbers.pop(chat_id, None)
        self.is_running.pop(chat_id, None)
    
    async def stop(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        if self.is_running.get(chat_id, False):
            if chat_id in self.stop_events:
                self.stop_events[chat_id].set()
            await update.message.reply_text("⏹ Đang dừng hô loto...")
        else:
            await update.message.reply_text("ℹ️ Không có loto nào đang chạy!")
    
    async def kinh(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        if self.is_running.get(chat_id, False):
            if chat_id in self.stop_events:
                self.stop_events[chat_id].set()
            await update.message.reply_text("🛑 *KINH!* - Đang dừng và tổng kết...", parse_mode='Markdown')
        else:
            await update.message.reply_text("ℹ️ Không có loto nào đang chạy! Gửi /holoto để bắt đầu.")

def main():
    loto_bot = LotoBot()
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", loto_bot.start))
    application.add_handler(CommandHandler("help", loto_bot.help_command))
    application.add_handler(CommandHandler("holoto", loto_bot.ho_loto))
    application.add_handler(CommandHandler("loto", loto_bot.ho_loto))
    application.add_handler(CommandHandler("kinh", loto_bot.kinh))
    application.add_handler(CommandHandler("stop", loto_bot.stop))
    
    print("🤖 Bot đang chạy...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
