import os
import re
import time
import requests

TOKEN = "9035813973:AAFLOOO16RdEFTrBOFt3lGXVwxZ7_W89Jbw"
MODELO = "qwen2.5-coder:3b"
OLLAMA_URL = "http://localhost:11434/api/generate"
CARPETA_WEB = "webgenerada"

os.makedirs(CARPETA_WEB, exist_ok=True)


def generar_html_con_ollama(instruccion: str) -> str:
    prompt = (
        "Genera únicamente código HTML completo, limpio y funcional (con CSS incluido si hace falta) "
        "para esta solicitud. No expliques nada fuera del código.\n"
        f"Solicitud: {instruccion}"
    )
    resp = requests.post(
        OLLAMA_URL,
        json={"model": MODELO, "prompt": prompt, "stream": False},
        timeout=180,
    )
    resp.raise_for_status()
    texto = resp.json().get("response", "").strip()
    texto = re.sub(r"^```[a-zA-Z]*\s*", "", texto)
    texto = re.sub(r"\s*```$", "", texto)
    return texto.strip()


def responder_telegram(chat_id: int, texto: str) -> None:
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={"chat_id": chat_id, "text": texto},
        timeout=30,
    )


def main() -> None:
    offset = None
    print("Bot escuchando mensajes en Telegram...")
    while True:
        params = {"timeout": 30}
        if offset is not None:
            params["offset"] = offset
        r = requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates", params=params, timeout=40)
        data = r.json()
        for item in data.get("result", []):
            offset = item["update_id"] + 1
            msg = item.get("message") or {}
            chat_id = msg.get("chat", {}).get("id")
            texto = msg.get("text")
            if not chat_id or not texto:
                continue

            responder_telegram(chat_id, "Generando tu página con Ollama...")
            try:
                html = generar_html_con_ollama(texto)
                ruta_archivo = os.path.join(CARPETA_WEB, "index.html")
                with open(ruta_archivo, "w", encoding="utf-8") as f:
                    f.write(html)
                responder_telegram(chat_id, f"Listo. Guardé la página en {ruta_archivo}.")
            except Exception as e:
                responder_telegram(chat_id, f"Ocurrió un error: {e}")
        time.sleep(1)


if __name__ == "__main__":
    main()