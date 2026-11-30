# ia/views.py

import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from google.cloud import speech_v1p1beta1 as speech

from core.models import Sucursal
from productos.models import Producto
from ia.models import PrediccionDemandaIA, PrediccionDemandaDetalleIA, DemandaHistoricaIA
from ia.services import generar_prediccion
from utils.voice_llm import interpret_voice_command

logger = logging.getLogger(__name__)


@login_required
def ia_dashboard(request):
    productos = Producto.objects.filter(activo=True).order_by("nombre")

    if request.method == "POST":
        producto_id = request.POST.get("producto_id")
        horizonte = request.POST.get("horizonte")

        try:
            horizonte_dias = int(horizonte) if horizonte else 7
        except ValueError:
            horizonte_dias = 7

        producto = get_object_or_404(Producto, pk=producto_id, activo=True)

        pred = generar_prediccion(
            producto=producto,
            horizonte_dias=horizonte_dias,
            sucursal=None,  # por ahora global
        )

        messages.success(
            request,
            f"Predicción generada para {producto.nombre} (horizonte {pred.horizonte_dias} días).",
        )
        return redirect("ver_prediccion", prediccion_id=pred.id)

    return render(request, "ia/dashboard.html", {"productos": productos})


@login_required
def ver_prediccion(request, prediccion_id: int):
    import json as _json

    pred = get_object_or_404(PrediccionDemandaIA, pk=prediccion_id)
    detalles = list(
        PrediccionDemandaDetalleIA.objects.filter(id_prediccion=pred).order_by("fecha")
    )

    # Historia reciente (ultimas 3 semanas) para superponer en el grafico
    historia = list(
        DemandaHistoricaIA.objects
        .filter(id_producto=pred.id_producto)
        .order_by("-fecha")[:21]
    )
    historia.reverse()  # orden cronologico

    labels = (
        [h.fecha.strftime("%d/%m") for h in historia]
        + [d.fecha.strftime("%d/%m") for d in detalles]
    )
    # Serie historica: valores reales y luego null en el tramo de pronostico
    serie_hist = [float(h.cantidad) for h in historia] + [None] * len(detalles)
    # Serie de pronostico: arranca desde el ultimo punto real para que la linea conecte
    if historia:
        serie_pred = (
            [None] * (len(historia) - 1)
            + [float(historia[-1].cantidad)]
            + [float(d.cantidad_predicha) for d in detalles]
        )
    else:
        serie_pred = [float(d.cantidad_predicha) for d in detalles]

    datos = [float(d.cantidad_predicha) for d in detalles]

    return render(
        request,
        "ia/ver_prediccion.html",
        {
            "pred": pred,
            "detalles": detalles,
            "labels_json": _json.dumps(labels),
            "hist_json": _json.dumps(serie_hist),
            "pred_json": _json.dumps(serie_pred),
            "minimo": round(min(datos)) if datos else 0,
            "maximo": round(max(datos)) if datos else 0,
            "promedio": round(sum(datos) / len(datos)) if datos else 0,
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

        parsed = interpret_voice_command(texto, _voice_catalog())

        return JsonResponse(
            {
                "texto": texto,
                "accion": parsed.get("accion"),
                "cantidad": parsed.get("cantidad"),
                "unidad": parsed.get("unidad"),
                "producto": parsed.get("producto"),
                "fuente": parsed.get("fuente"),
            }
        )

    except Exception:
        logger.exception("Speech-to-Text transcription failed")
        return JsonResponse({"error": "No se pudo transcribir el audio."}, status=500)


@login_required
def parsear_voz(request):
    """
    Recibe el texto que transcribe la Web Speech API del navegador y lo
    interpreta (cantidad / unidad / producto) con utils.voice_parser.
    No usa servicios externos: el reconocimiento ocurre en el navegador.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    texto = (request.POST.get("texto") or "").strip()
    if not texto:
        return JsonResponse({"error": "No se recibió texto"}, status=400)

    parsed = interpret_voice_command(texto, _voice_catalog())
    return JsonResponse({
        "texto": texto,
        "accion": parsed.get("accion"),
        "cantidad": parsed.get("cantidad"),
        "unidad": parsed.get("unidad"),
        "producto": parsed.get("producto"),
        "fuente": parsed.get("fuente"),
    })


def _voice_catalog():
    """Names the voice extractor may map a spoken product to."""
    from materias_primas.models import MateriaPrima

    return list(Producto.objects.filter(activo=True).values_list("nombre", flat=True)) + list(
        MateriaPrima.objects.filter(activo=True).values_list("nombre", flat=True)
    )
