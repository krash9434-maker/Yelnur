import logging
import os
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
from groq import Groq
import json
from datetime import datetime

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize Groq client
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
client = Groq(api_key=GROQ_API_KEY)

# Telegram Bot Token
TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Store conversation history
conversation_history = {}

# Russian messages
MESSAGES = {
    'start': '👋 Привет! Я умный чат-бот на базе Groq AI. Я отвечу на любые твои вопросы на русском языке! 🤖\n\nДоступные команды:\n/start - начать\n/help - справка\n/clear - очистить историю чата',
    'help': '📚 Справка:\n- Просто пиши любой вопрос, и я помогу\n- /clear - очистить историю разговора\n- /start - главное меню',
    'error': '❌ Произошла ошибка. Попробуй ещё раз.',
    'thinking': '🤔 Думаю...',
    'cleared': '✅ История чата очищена!'
}

def start(update: Update, context: CallbackContext) -> None:
    """Start command handler"""
    user_id = update.effective_user.id
    conversation_history[user_id] = []
    update.message.reply_text(MESSAGES['start'])
    logger.info(f"User {user_id} started the bot")

def help_command(update: Update, context: CallbackContext) -> None:
    """Help command handler"""
    update.message.reply_text(MESSAGES['help'])

def clear_command(update: Update, context: CallbackContext) -> None:
    """Clear conversation history"""
    user_id = update.effective_user.id
    conversation_history[user_id] = []
    update.message.reply_text(MESSAGES['cleared'])
    logger.info(f"User {user_id} cleared history")

def handle_message(update: Update, context: CallbackContext) -> None:
    """Handle incoming messages"""
    user_id = update.effective_user.id
    user_message = update.message.text
    
    # Initialize history for new users
    if user_id not in conversation_history:
        conversation_history[user_id] = []
    
    # Send thinking indicator
    thinking_msg = update.message.reply_text(MESSAGES['thinking'])
    
    try:
        # Add user message to history
        conversation_history[user_id].append({
            "role": "user",
            "content": user_message
        })
        
        # Get response from Groq
        response_text = get_groq_response(user_id, user_message)
        
        # Delete thinking message and send response
        thinking_msg.delete()
        update.message.reply_text(response_text)
        
        # Add assistant response to history
        conversation_history[user_id].append({
            "role": "assistant",
            "content": response_text
        })
        
        # Keep only last 10 messages to save memory
        if len(conversation_history[user_id]) > 20:
            conversation_history[user_id] = conversation_history[user_id][-20:]
            
    except Exception as err:
        thinking_msg.delete()
        logger.error(f'Error occurred: {err}')
        update.message.reply_text(MESSAGES['error'])

def get_groq_response(user_id: int, user_message: str) -> str:
    """Get response from Groq API"""
    try:
        # Prepare messages for Groq
        messages = conversation_history.get(user_id, [])
        
        # Add current message if not already added
        if not messages or messages[-1]["content"] != user_message:
            messages = messages + [{"role": "user", "content": user_message}]
        
        # Call Groq API
        chat_completion = client.chat.completions.create(
            messages=messages,
            model="mixtral-8x7b-32768",
            max_tokens=1024,
            system="Ты полезный и дружелюбный ассистент. Отвечай на русском языке. Будь кратким и информативным."
        )
        
        response_text = chat_completion.choices[0].message.content
        return response_text
        
    except Exception as err:
        logger.error(f'Groq API error: {err}')
        return "Извини, я не смог обработать твой запрос. Попробуй ещё раз."

def error(update: Update, context: CallbackContext) -> None:
    """Error handler"""
    logger.warning(f'Update {update} caused error {context.error}')

def main() -> None:
    """Main function to start the bot"""
    updater = Updater(TELEGRAM_TOKEN)
    dispatcher = updater.dispatcher
    
    # Add handlers
    dispatcher.add_handler(CommandHandler('start', start))
    dispatcher.add_handler(CommandHandler('help', help_command))
    dispatcher.add_handler(CommandHandler('clear', clear_command))
    dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))
    dispatcher.add_error_handler(error)
    
    # Start polling
    logger.info('Bot started polling...')
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()