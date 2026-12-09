# Publicador gratis de Alker's travels: guía de instalación

Esto publica solo en **Facebook e Instagram** con la API oficial de Meta. Corre en GitHub Actions, gratis y sin límite de publicaciones (Meta permite hasta 50 al día en Instagram).
Tu parte se hace **una sola vez** y toma unos 30 minutos.

> 🔒 **Seguridad:** el token que vas a sacar en el Paso 2 controla tu página. Pégalo **solo** en GitHub (Paso 4).
> No lo mandes por chat, correo ni WhatsApp, ni a mí. Si algún día se filtra, lo cancelas en Meta y sacas uno nuevo.

---

## Paso 1 · Revisa tu Instagram (2 min)
1. En la app de Instagram: **Configuración → Tipo de cuenta**. Debe decir **Empresa** (o Creador).
2. En la página de Facebook **Alkerstravel → Configuración → Cuentas vinculadas**: Instagram @alkers_travel debe aparecer vinculado.
   (Como Metricool ya publica en tu Instagram, casi seguro ya está así.)

## Paso 2 · Crea la app en Meta y saca el token (15 min)
1. Entra a **developers.facebook.com** con tu Facebook. Si te lo pide, regístrate como desarrollador (es gratis).
2. **Mis apps → Crear app**. Nombre: `Alkers Publicador`. Cuando te pregunte el caso de uso o el tipo, elige **Otro** y luego **Negocios / Business**.
   La app se queda en "modo desarrollo". Así está bien: sirve para tus propias cuentas, sin revisión de Meta.
3. Abre el **Explorador de la API Graph**: developers.facebook.com/tools/explorer
   - Arriba a la derecha, en **App de Meta**, elige `Alkers Publicador`.
   - En **Usuario o página**, elige **Obtener token de acceso de usuario**.
   - En **Permisos**, agrega estos 6:
     `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `business_management`
   - Clic en **Generate Access Token**. Acepta y elige la página Alkerstravel y la cuenta @alkers_travel.
4. Haz que el token dure:
   - Copia el token. Ábrelo en el **Depurador de tokens**: developers.facebook.com/tools/debug/accesstoken
   - Clic en **Depurar** y después, abajo, en **Ampliar token de acceso**. Copia el token nuevo (dura 60 días).
   - Regresa al Explorador, pega ese token largo en el campo "Token de acceso" y consulta: `me/accounts`
   - En la respuesta busca **Alkerstravel**. Ahí vienen:
     - `access_token` → este es tu **META_TOKEN**. Como sale de un token largo, **no caduca**.
     - `id` → este es tu **FB_PAGE_ID**.
5. Saca el id de Instagram: en el Explorador consulta `TU_FB_PAGE_ID?fields=instagram_business_account`.
   El número que aparece en `id` es tu **IG_USER_ID**.

## Paso 3 · Sube el repositorio a GitHub (10 min)
1. Crea una cuenta gratis en **github.com** (si no tienes).
2. Clic en **+ → New repository**. Nombre: `alkers-publicador`. Elige **Public**: Instagram necesita leer las imágenes desde una dirección pública, y de todos modos son flyers que se publican. **No** marques "Add a README". Clic en **Create repository**.
3. Avísame "ya creé el repo" y dame **la dirección** que te muestra GitHub (algo como `https://github.com/TU_USUARIO/alkers-publicador.git`).
   Yo lo subo desde esta computadora. La primera vez se abre una ventana de GitHub para que **tú** inicies sesión.

## Paso 4 · Pon los 3 datos secretos en GitHub (3 min)
En tu repo: **Settings → Secrets and variables → Actions → New repository secret**. Crea estos 3:

| Name | Secret |
|---|---|
| `META_TOKEN` | el `access_token` de la página (Paso 2.4) |
| `FB_PAGE_ID` | el `id` de la página (Paso 2.4) |
| `IG_USER_ID` | el id de Instagram (Paso 2.5) |

## Paso 5 · Prueba
1. En tu repo: pestaña **Actions**. Si te pregunta, clic en **I understand my workflows, go ahead and enable them**.
2. A la izquierda elige **Probar conexion con Meta → Run workflow**.
   Si sale ✅ y en el detalle dice "Todo bien: el token sirve", ya quedó. Si sale ❌, mándame el mensaje de error **sin el token**.

---

## Cómo funciona después
- `calendario.json` tiene las publicaciones: fecha y hora (de la Ciudad de México), post o story, imágenes y texto.
- `media/` tiene las imágenes.
- Cada 15 minutos GitHub revisa y publica lo que ya toca. Lo publicado se anota en `estado.json` para no repetirlo.
- `"pausado": true` = no se publica. Las 13 de diciembre están pausadas porque siguen en Metricool; cuando el publicador funcione, las pasamos para acá y las borramos de Metricool, sin duplicar.
- Para publicaciones nuevas no tienes que hacer nada: yo agrego las imágenes y el texto, te los muestro, y ya aprobados los subo.
