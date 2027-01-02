# Asesoría de SIS*P*SEC: cómo activarla

La app ya trae el módulo **Asesoría** y la biblioteca `conocimiento_cce.json`, con unos 10.000 apartes de:
- guías y manuales de CCE,
- unos 3.300 conceptos de la relatoría sobre selección (cierre, ofertas, subsanación, poderes, RUP, evaluación), ejecución, supervisión y liquidación,
- Ley 80, Ley 1150, Ley 1474, Ley 1882, Ley 2195 y Decreto 1082 de 2015.

Falta crear el servidor que habla con Claude. Se hace una sola vez y toma unos 10 minutos.

## 1. Crear el Worker
1. En Cloudflare, entre a la misma cuenta de `sispsec-activaciones` y abra **Workers & Pages > Create > Worker**.
2. Use el nombre **`sispsec-asesor`**. Así la dirección queda `https://sispsec-asesor.consultoresyproyectosintegral.workers.dev`, que es la que usa la app.
3. Toque **Edit code**, borre lo que trae, pegue todo `worker/asesor.js` y toque **Deploy**.

## 2. Contador de preguntas (KV)
1. Abra **Storage & Databases > KV > Create** y póngale de nombre `sispsec-asesor-kv`.
2. En el Worker, vaya a **Settings > Bindings > Add > KV namespace**.
   - Variable name: **`ASESOR_KV`**
   - Namespace: `sispsec-asesor-kv`

## 3. La llave de Claude (secreta)
1. Cree la llave en https://platform.claude.com, en **API Keys**.
2. En el Worker, vaya a **Settings > Variables and Secrets > Add**.
   - Type: **Secret**
   - Name: **`ANTHROPIC_API_KEY`**
   - Value: la llave

La llave solo vive en Cloudflare. No la pegue en el código, en GitHub, en un chat ni en un correo.

## 4. Variables (texto)
| Nombre | Valor | Para qué |
|---|---|---|
| `ORIGEN` | `https://fapeva17-cyber.github.io` | solo la app puede usar el asesor |
| `LIMITE_LICENCIA` | `15` | preguntas al día por licencia |
| `LIMITE_PRUEBA` | `3` | preguntas al día por equipo en prueba gratis (0 = sin asesoría en prueba) |
| `LIMITE_TOTAL` | `500` | tope diario de todo SISPSEC (freno de gastos) |
| `MODELO` | (vacío = `claude-opus-5-6`) | modelo de Claude |
| `ESFUERZO` | (vacío = `medium`) | `low` es más barato y rápido; `high` piensa más |

## 5. Tope de gasto
En la consola de Claude, en **Settings > Limits**, ponga un límite mensual de gasto. Así nunca paga más de lo que decidió.
Con `claude-opus-5-6` cada pregunta envía unos 4.000 a 6.000 tokens y recibe unos 500 a 1.500, así que cuesta aproximadamente entre 0,03 y 0,06 USD.

## 6. Probar
Abra `https://sispsec-asesor.consultoresyproyectosintegral.workers.dev` en el navegador. Debe decir `"asesor":"en línea","llave":true,"contador":true`.

## Actualizar la biblioteca
Descargue de nuevo las páginas de la relatoría (`conceptos` y `normativa`) y ejecute:
```
python3 herramientas/build_cce.py <carpeta_relatoria> <carpeta_guias> conocimiento_cce.json
```
Después cambie `VERSION` en `sw.js` y suba los cambios.

## Escritos a la entidad

El mismo Worker atiende `/redactar`: arma reclamaciones, observaciones al informe de evaluación, derechos de petición, solicitudes para subsanar y de reconsideración, con asunto, hechos, fundamentos y peticiones. Cada escrito cuenta como una pregunta del cupo diario. El nombre, la identificación y el correo de quien firma se ponen en el equipo del usuario y nunca llegan al Worker ni a Claude.

## Avisos por correo (desde la versión 3 del worker)

1. Cree una cuenta gratuita en brevo.com (300 correos al día) y verifique su correo como remitente en Senders.
2. En Brevo › SMTP & API › API Keys, cree una llave.
3. En Cloudflare › sispsec-asesor › Settings › Variables and Secrets agregue:
   - `BREVO_API_KEY` (tipo Secret): la llave de Brevo.
   - `CORREO_REMITENTE` (tipo Text): el correo verificado en Brevo.
4. En Settings › Trigger Events agregue un Cron Trigger: `0 12 * * *` (7 a. m. de Colombia).
5. Revise en el navegador la dirección del worker: debe decir `"correo": true`.


## Leer pliegos (versión 4)

La ruta `/pliego/leer` lee las páginas de requisitos habilitantes que la app saca del PDF y devuelve los indicadores y la experiencia exigidos. Solo licencias Pro, 30 lecturas al mes por licencia.

- Modelo: `claude-sonnet-5-6` (cámbielo con la variable `MODELO_PLIEGO`).
- Tope: variable `LIMITE_PLIEGOS` (por defecto 30).
- No hay que configurar nada más: usa la misma `ANTHROPIC_API_KEY` y el mismo `ASESOR_KV`.
- Para comprobarlo, abra la dirección del Worker: debe decir `"pliego": true` y `"v": 4`.
