# Publicador automático de Alker's travels: Facebook + Instagram con la API oficial de Meta (gratis).
# Lo corre GitHub Actions cada 15 minutos. Publica lo que en calendario.json ya tenga hora cumplida
# y anota en estado.json lo publicado, para no repetir.
#
# Uso local:
#   python publicar.py --probar       revisa que el token y las cuentas estén bien (no publica nada)
#   python publicar.py --simular      dice qué publicaría ahora, sin publicar
#   python publicar.py                publica lo pendiente (esto es lo que corre GitHub)
#
# Variables de entorno (en GitHub van en Settings > Secrets and variables > Actions):
#   META_TOKEN     token de página (largo plazo). NUNCA lo pegues en el código ni en un chat.
#   FB_PAGE_ID     id de la página de Facebook
#   IG_USER_ID     id de la cuenta de Instagram Business ligada a la página
#   MEDIA_BASE     URL base pública de las imágenes, p. ej. https://raw.githubusercontent.com/USUARIO/REPO/main/media
import json, os, sys, time, pathlib, urllib.request, urllib.parse, urllib.error
from datetime import datetime, timedelta, timezone

API = "https://graph.facebook.com/" + os.environ.get("META_API_VERSION", "v27.0")
ZONA = timezone(timedelta(hours=-6))   # Ciudad de México (sin horario de verano desde 2022)
AQUI = pathlib.Path(__file__).resolve().parent
CALENDARIO = AQUI / "calendario.json"
ESTADO = AQUI / "estado.json"
VENTANA_HORAS = 6   # si GitHub se atrasa más de esto, no publica (evita sacar algo viejo)


def env(nombre):
    v = os.environ.get(nombre, "").strip()
    if not v:
        sys.exit(f"Falta la variable {nombre}. Revisa los Secrets de GitHub.")
    return v


def llamar(metodo, ruta, **params):
    params["access_token"] = env("META_TOKEN")
    datos = urllib.parse.urlencode(params).encode()
    url = f"{API}/{ruta}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + datos.decode())
    else:
        req = urllib.request.Request(url, data=datos, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode(errors="replace")
        try:
            msg = json.loads(cuerpo)["error"]["message"]
        except Exception:
            msg = cuerpo[:400]
        raise RuntimeError(f"Meta respondió {e.code} en {ruta}: {msg}") from None


def url_media(nombre):
    if nombre.startswith("http"):
        return nombre
    return env("MEDIA_BASE").rstrip("/") + "/" + urllib.parse.quote(nombre)


# ---------------- Instagram ----------------
def ig_esperar(contenedor, vueltas=30):
    for _ in range(vueltas):
        st = llamar("GET", contenedor, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram no pudo procesar la imagen (estado {st}).")
        time.sleep(5)
    raise RuntimeError("Instagram tardó demasiado en procesar la imagen.")


def ig_publicar(post):
    ig = env("IG_USER_ID")
    imgs = [url_media(m) for m in post["media"]]
    if post["tipo"] == "reel":   # video vertical .mp4; también sale en el feed
        c = llamar("POST", f"{ig}/media", media_type="REELS", video_url=imgs[0],
                   caption=post.get("texto", ""), share_to_feed="true")["id"]
        ig_esperar(c, vueltas=60)   # los videos tardan más en procesarse (hasta 5 min)
        return llamar("POST", f"{ig}/media_publish", creation_id=c)["id"]
    if post["tipo"] == "story":
        c = llamar("POST", f"{ig}/media", image_url=imgs[0], media_type="STORIES")["id"]
    elif len(imgs) == 1:
        c = llamar("POST", f"{ig}/media", image_url=imgs[0], caption=post.get("texto", ""))["id"]
    else:
        hijos = []
        for u in imgs:
            h = llamar("POST", f"{ig}/media", image_url=u, is_carousel_item="true")["id"]
            ig_esperar(h)
            hijos.append(h)
        c = llamar("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(hijos),
                   caption=post.get("texto", ""))["id"]
    ig_esperar(c)
    return llamar("POST", f"{ig}/media_publish", creation_id=c)["id"]


# ---------------- Facebook ----------------
def fb_publicar(post):
    pg = env("FB_PAGE_ID")
    imgs = [url_media(m) for m in post["media"]]
    if post["tipo"] == "reel":   # en Facebook sube como video de la página
        return llamar("POST", f"{pg}/videos", file_url=imgs[0], description=post.get("texto", ""))["id"]
    if post["tipo"] == "story":
        foto = llamar("POST", f"{pg}/photos", url=imgs[0], published="false")["id"]
        return llamar("POST", f"{pg}/photo_stories", photo_id=foto).get("post_id", foto)
    if len(imgs) == 1:
        return llamar("POST", f"{pg}/photos", url=imgs[0], caption=post.get("texto", ""))["id"]
    ids = [llamar("POST", f"{pg}/photos", url=u, published="false")["id"] for u in imgs]
    params = {f"attached_media[{i}]": json.dumps({"media_fbid": x}) for i, x in enumerate(ids)}
    return llamar("POST", f"{pg}/feed", message=post.get("texto", ""), **params)["id"]


# ---------------- Programa ----------------
def cargar(ruta, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def probar():
    pg, ig = env("FB_PAGE_ID"), env("IG_USER_ID")
    p = llamar("GET", pg, fields="name,instagram_business_account")
    print("Página de Facebook:", p.get("name"))
    ligada = (p.get("instagram_business_account") or {}).get("id")
    print("Instagram ligado a la página:", ligada, "(coincide)" if ligada == ig else "(NO coincide con IG_USER_ID)")
    u = llamar("GET", ig, fields="username")
    print("Cuenta de Instagram:", "@" + u.get("username", "?"))
    print("Todo bien: el token sirve.")


def main():
    if "--probar" in sys.argv:
        return probar()
    simular = "--simular" in sys.argv
    posts = cargar(CALENDARIO, [])
    estado = cargar(ESTADO, {})
    ahora = datetime.now(ZONA)
    errores = 0
    for post in posts:
        if post.get("pausado"):   # "pausado": true = no se publica (p. ej. mientras siga en Metricool)
            continue
        cuando =datetime.fromisoformat(post["fecha"]).replace(tzinfo=ZONA)
        if cuando > ahora:
            continue
        hechas = estado.setdefault(post["id"], {})
        for red in post.get("redes", ["facebook", "instagram"]):
            if red in hechas:
                continue
            if ahora - cuando > timedelta(hours=VENTANA_HORAS):
                print(f"[saltado] {post['id']} en {red}: ya pasaron más de {VENTANA_HORAS} h de su hora.")
                hechas[red] = "saltado-tarde"
                continue
            if simular:
                print(f"[simular] publicaría {post['id']} ({post['tipo']}, {len(post['media'])} imagen/es) en {red}")
                continue
            try:
                rid = (fb_publicar if red == "facebook" else ig_publicar)(post)
                hechas[red] = rid
                print(f"[ok] {post['id']} publicado en {red}: {rid}")
            except Exception as e:
                errores += 1
                print(f"[error] {post['id']} en {red}: {e}")
            if not simular:
                ESTADO.write_text(json.dumps(estado, indent=2, ensure_ascii=False), encoding="utf-8")
    if simular:
        print("Simulación terminada; no se publicó nada.")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
