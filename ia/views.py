# ia/views.py

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from google.cloud import speech_v1p1beta1 as speech

from productos.models import Producto
from ia.models import PrediccionDemandaIA, PrediccionDemandaDetalleIA
from ia.services import generar_prediccion_dummy


@login_required
def ia_dashboard(request):
    productos = Producto.objects.filter(activo=True)

    if request.method == "POST":
        prod_id = request.POST.get("producto_id")
        prod = Producto.objects.get(pk=prod_id)

        pred = generar_prediccion_dummy(prod, dias=7)

        messages.success(request, "Predicción generada correctamente.")
        return redirect("ver_prediccion", prediccion_id=pred.id)

    return render(request, "ia/dashboard.html", {"productos": productos})


@login_required
def ver_prediccion(request, prediccion_id):
    pred = PrediccionDemandaIA.objects.get(pk=prediccion_id)
    detalles = PrediccionDemandaDetalleIA.objects.filter(id_prediccion=pred)

    return render(request, "ia/ver_prediccion.html", {
        "pred": pred,
        "detalles": detalles,
    })


@csrf_exempt  # para simplificar el fetch desde JS; luego si querés lo cambiamos a CSRF seguro
@login_required
def transcribir_audio(request):
    """
    Recibe audio (audio/webm, grabado con MediaRecorder) y devuelve JSON con el texto transcripto.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    audio_file = request.FILES.get("audio")
    if not audio_file:
        return JsonResponse({"error": "No se envió archivo de audio"}, status=400)

    try:
        client = speech.SpeechClient()

        # Leemos el contenido binario del archivo
        content = audio_file.read()
        audio = speech.RecognitionAudio(content=content)

        # Config para audio/webm (MediaRecorder → normalmente WEBM_OPUS, 48kHz)
        config = speech.RecognitionConfig(
            language_code="es-AR",
            enable_automatic_punctuation=True,
            encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,
            sample_rate_hertz=48000,
        )

        response = client.recognize(config=config, audio=audio)

        texto = ""
        for result in response.results:
            texto += result.alternatives[0].transcript + " "

        texto = texto.strip()

        if not texto:
            return JsonResponse({"error": "No se reconoció ningún texto"}, status=200)

        return JsonResponse({"texto": texto})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
