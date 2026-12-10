import os
import re
import subprocess
import time
import requests

TOKEN = "9035813973:AAGdEiLULA1lHkYZKHE08AXOMmKtFsnMqus"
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


def subir_a_github(mensaje_commit: str) -> None:
    subprocess.run(["git", "add", "."], check=True)
    commit = subprocess.run(
        ["git", "commit", "-m", mensaje_commit],
        capture_output=True,
        text=True,
    )
    if commit.returncode != 0 and "nothing to commit" not in (commit.stdout + commit.stderr).lower():
        raise RuntimeError(commit.stderr.strip() or commit.stdout.strip())
    subprocess.run(["git", "push", "origin", "main"], check=True)


def main() -> None:
    offset = None
    print("Bot escuchando mensajes en Telegram...", flush=True)
    while True:
        params = {"timeout": 30}
        if offset is not None:
            params["offset"] = offset
        try:
            r = requests.get(
                f"https://api.telegram.org/bot{TOKEN}/getUpdates",
                params=params,
                timeout=45,
            )
            r.raise_for_status()
            data = r.json()
        except requests.exceptions.RequestException as e:
            print(f"Reintentando conexión con Telegram en 5s ({e})...", flush=True)
            time.sleep(5)
            continue

        for item in data.get("result", []):
            offset = item["update_id"] + 1
            msg = item.get("message") or {}
            chat_id = msg.get("chat", {}).get("id")
            texto = msg.get("text")
            if not chat_id or not texto:
                continue

            print(f"Procesando mensaje: {texto}", flush=True)
            responder_telegram(chat_id, "Generando tu página con Ollama...")
            try:
                html = generar_html_con_ollama(texto)
                ruta_archivo = os.path.join(CARPETA_WEB, "index.html")
                with open(ruta_archivo, "w", encoding="utf-8") as f:
                    f.write(html)
                subir_a_github(f"Actualizar web: {texto[:50]}")
                responder_telegram(
                    chat_id,
                    f"Listo. Guardé la página en {ruta_archivo} y la subí a GitHub.",
                )
                print(f"Guardado y subido a GitHub: {ruta_archivo}", flush=True)
            except Exception as e:
                responder_telegram(chat_id, f"Ocurrió un error: {e}")
                print(f"Error al generar/subir: {e}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main()
