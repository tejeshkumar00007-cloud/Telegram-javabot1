import os
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
BOT_TOKEN = os.getenv("BOT_TOKEN")
HF_TOKEN = os.getenv("HF_TOKEN")

# Initialize Flask App
app = Flask(__name__)

# Initialize Telegram Bot
bot = telebot.TeleBot(BOT_TOKEN)

# 2. Initialize OpenAI Client (Connected to Hugging Face Router)
client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# Start command handler
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Hello! Send me a message and I'll reply using the Hugging Face model.")

# Handle all other incoming messages
@bot.message_handler(func=lambda message: True)
def handle_message(message):
    try:
        # Show 'typing...' status to the user
        bot.send_chat_action(message.chat.id, 'typing')
        
        # 3. Call the Hugging Face API via OpenAI SDK
        chat_completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-R1-Distill-Qwen-32B:featherless-ai",
            messages=[
                {"role": "user", "content": message.text}
            ]
        )
        
        # Extract the reply and send it back to the user
        reply = chat_completion.choices[0].message.content
        bot.reply_to(message, reply)

    except Exception as e:
        bot.reply_to(message, f"An error occurred: {str(e)}")

# Webhook endpoint that Telegram will hit
@app.route(f'/{BOT_TOKEN}', methods=['POST'])
def webhook():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

# Simple health check endpoint for Render
@app.route('/')
def index():
    return "Telegram Bot is running smoothly!", 200

if __name__ == "__main__":
    bot.remove_webhook()
    
    # Render automatically provides the "RENDER_EXTERNAL_URL" variable.
    # We use it to dynamically set our Telegram webhook.
    app_url = os.getenv("RENDER_EXTERNAL_URL")
    if app_url:
        bot.set_webhook(url=f"{app_url}/{BOT_TOKEN}")
        
    # Render assigns a dynamic port using the PORT environment variable
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
