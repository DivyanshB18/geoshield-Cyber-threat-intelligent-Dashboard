from datetime import datetime
import requests

try:
    import pywhatkit
    WHATSAPP_AVAILABLE = True
except (KeyError, ImportError, Exception):
    pywhatkit = None
    WHATSAPP_AVAILABLE = False


def send_whatsapp_auto(phone, city, risk_score, top_threat):
    """Automatically sends a WhatsApp message via logged-in WhatsApp Web without any API key."""
    if not WHATSAPP_AVAILABLE:
        return (
            False,
            "WhatsApp auto-send (pywhatkit) is not supported on cloud servers. Run locally or use Telegram alerts.",
        )

    if not phone or len(phone.strip()) < 10:
        return (
            False,
            "Please enter a valid WhatsApp number with country code (e.g., +919876543210).",
        )

    clean_phone = phone.strip()
    if not clean_phone.startswith("+"):
        clean_phone = "+91" + clean_phone

    message = (
        f"🚨 *GEOSHIELD CRITICAL ALERT* 🚨\n"
        f"📍 *Location:* {city.upper()}\n"
        f"⚠️ *Threat Index:* {risk_score}/100\n"
        f"🔴 *Primary Alert:* {top_threat}\n"
        f"⏱️ *Time:* {datetime.now().strftime('%d-%b %H:%M IST')}\n"
        f"Stay safe & avoid flagged zones."
    )

    try:
        pywhatkit.sendwhatmsg_instantly(
            phone_no=clean_phone,
            message=message,
            wait_time=12,
            tab_close=True,
            close_time=3,
        )
        return True, f"Alert automatically dispatched to {clean_phone} via WhatsApp Web!"
    except Exception as e:
        return (
            False,
            f"Auto-send failed (Ensure WhatsApp Web is logged in on your browser): {str(e)}",
        )


def send_telegram_alert(bot_token, chat_id, city, risk_score, top_threat):
    """Sends real-time high-threat advisory to Telegram."""
    if not bot_token or not chat_id:
        return False, "Bot token or Chat ID is missing."

    message = (
        f"🚨 *GEOSHIELD CRITICAL THREAT BROADCAST* 🚨\n\n"
        f"📍 *Target Region:* {city.upper()}\n"
        f"⚠️ *Threat Index:* {risk_score}/100\n"
        f"⏱️ *Timestamp:* {datetime.now().strftime('%Y-%m-%d %H:%M IST')}\n\n"
        f"🔴 *Primary Warning:* {top_threat}\n\n"
        f"🛡️ *Action:* Avoid flagged zones & follow local advisories."
    )

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}

    try:
        response = requests.post(url, json=payload, timeout=6)
        if response.status_code == 200:
            return True, "Live alert dispatched to Telegram!"
        return False, f"Telegram Error: {response.text}"
    except Exception as e:
        return False, f"Telegram dispatch failed: {str(e)}"
