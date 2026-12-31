"""
Proxy de voz para Bobby (Supernatural Wiki)
--------------------------------------------
No necesitas entender este archivo ni tocarlo. Solo se sube tal cual.
Recibe texto desde WordPress y devuelve audio con una voz española real,
usando Edge TTS (el motor de voz de Microsoft, gratuito).
"""

from flask import Flask, request, jsonify
import edge_tts, asyncio, base64, io, os

app = Flask(__name__)

# Voces disponibles. "onyx" es la que el plugin usa por defecto.
VOCES = {
    "onyx":  "es-ES-AlvaroNeural",   # voz masculina española, grave
    "grave": "es-MX-JorgeNeural",    # alternativa, acento mexicano
    "bobbyspen": "es-US-AlonsoNeural",    # alternativa, acento hispanoamericano
}

@app.route("/", methods=["GET"])
def home():
    return "Proxy de voz de Bobby funcionando correctamente."

@app.route("/tts", methods=["POST"])
def tts():
    data = request.get_json(force=True, silent=True) or {}
    text = (data.get("text") or "")[:900]
    voice = VOCES.get(data.get("voice"), "es-ES-AlvaroNeural")

    # Velocidad opcional (1.0 = la habitual de Bobby, que es un -10%).
    try:
        speed = min(2.0, max(0.5, float(data.get("speed", 1.0))))
    except (TypeError, ValueError):
        speed = 1.0
    rate = f"{round((0.9 * speed - 1) * 100):+d}%"

    if not text:
        return jsonify({"error": "sin texto"}), 400

    async def generar():
        buf = io.BytesIO()
        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch="-20Hz")
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                buf.write(chunk["data"])
        return buf.getvalue()

    try:
        audio_bytes = asyncio.run(generar())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "audio_base64": base64.b64encode(audio_bytes).decode(),
        "mime": "audio/mpeg"
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
