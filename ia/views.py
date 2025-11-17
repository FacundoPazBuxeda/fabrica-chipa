# ia/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from google.cloud import speech_v1p1beta1 as speech

from core.models import Sucursal
from productos.models import Producto
from ia.models import PrediccionDemandaIA, PrediccionDemandaDetalleIA
from ia.services import generar_prediccion_dummy
from utils.voice_parser import parse_voice_command


@login_required
def ia_dashboard(request):
    """
    Muestra el dashboard del módulo IA y permite lanzar
    una predicción dummy para un producto seleccionado.
    """
    productos = Producto.objects.filter(activo=True).order_by("nombre")

    if request.method == "POST":
        producto_id = request.POST.get("producto_id")
        horizonte = request.POST.get("horizonte")

        try:
            horizonte_dias = int(horizonte) if horizonte else 7
        except ValueError:
            horizonte_dias = 7

        producto = get_object_or_404(Producto, pk=producto_id, activo=True)

        # (Opcional) podrías soportar sucursal_id también
        pred = generar_prediccion_dummy(
            producto=producto,
            horizonte_dias=horizonte_dias,
            sucursal=None,  # por ahora global
        )

        messages.success(
            request,
            f"Predicción generada para {producto.nombre} (horizonte {pred.horizonte_dias} días).",
        )
        return redirect("ver_prediccion", prediccion_id=pred.id_prediccion)

    return render(request, "ia/dashboard.html", {"productos": productos})


@login_required
def ver_prediccion(request, prediccion_id: int):
    """
    Muestra el detalle de una predicción específica.
    """
    pred = get_object_or_404(PrediccionDemandaIA, pk=prediccion_id)
    detalles = PrediccionDemandaDetalleIA.objects.filter(
        id_prediccion=pred
    ).order_by("fecha")

    return render(
        request,
        "ia/ver_prediccion.html",
        {
            "pred": pred,
            "detalles": detalles,
        },
    )


@csrf_exempt
@login_required
def transcribir_audio(request):
    """
    Recibe audio (audio/webm, grabado con MediaRecorder)
    Llama a Google STT y devuelve:
      - texto crudo transcripto
      - cantidad / unidad / producto (parseados por utils.voice_parser)
    """
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    audio_file = request.FILES.get("audio")
    if not audio_file:
        return JsonResponse({"error": "No se envió archivo de audio"}, status=400)

    try:
        client = speech.SpeechClient()

        content = audio_file.read()
        audio = speech.RecognitionAudio(content=content)

        # Hints dinámicos con nombres de productos y materias primas
        from materias_primas.models import MateriaPrima

        frases_hints = list(
            Producto.objects.filter(activo=True).values_list("nombre", flat=True)
        ) + list(
            MateriaPrima.objects.filter(activo=True).values_list("nombre", flat=True)
        )

        frases_hints += [
            "ingresar",
            "ingreso",
            "registrar",
            "sumar",
            "agregar",
            "producir",
            "producción",
            "kilos",
            "bolsas",
            "paquetes",
            "litros",
            "unidades",
        ]

        speech_context = speech.SpeechContext(
            phrases=list(set(frases_hints)),
            boost=20.0,
        )

        config = speech.RecognitionConfig(
            language_code="es-AR",
            enable_automatic_punctuation=True,
            encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,
            sample_rate_hertz=48000,
            speech_contexts=[speech_context],
        )

        response = client.recognize(config=config, audio=audio)

        texto = ""
        for result in response.results:
            texto += result.alternatives[0].transcript + " "

        texto = texto.strip()

        if not texto:
            return JsonResponse({"error": "No se reconoció ningún texto"}, status=200)

        # Parseo de comando de voz
        parsed = parse_voice_command(texto)

        return JsonResponse(
            {
                "texto": texto,
                "cantidad": parsed.get("cantidad"),
                "unidad": parsed.get("unidad"),
                "producto": parsed.get("producto"),
            }
        )

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
