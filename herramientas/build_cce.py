"""Arma conocimiento_cce.json, la base de la Asesoría de SIS*P*SEC.

Uso:
  python3 build_cce.py <carpeta_relatoria> <carpeta_guias> conocimiento_cce.json

<carpeta_relatoria>: páginas JSON de la API de la relatoría de la ANCP-CCE
  (conceptos_N.json y normativa_N.json, de
   https://relatoria.colombiacompra.gov.co/wp-json/wp/v2/conceptos?per_page=100&page=N
   y .../normativa?per_page=100&page=N).
<carpeta_guias>: lista.tsv (id, título, url) y el texto de cada guía en <id>.txt (pdftotext -layout).

Qué incluye (temas de selección y de ejecución):
  - Normas: Ley 80 de 1993, Ley 1150 de 2007, Ley 1474 de 2011, Ley 1882 de 2018, Ley 2195 de 2022
    y el Título 1 de la Parte 2 del Libro 2 del Decreto 1082 de 2015 (artículos 2.2.1.*), artículo por artículo.
  - Conceptos de CCE: temas de la etapa de selección (ofertas, cierre, subsanación, habilitantes, evaluación)
    y de la ejecución y supervisión del contrato.
  - Guías y manuales de CCE: por secciones.
"""
import glob, html, json, os, re, sys, unicodedata

NORMAS = ['Ley 80 de 1993', 'Ley 1150 de 2007', 'Ley 1474 de 2011', 'Ley 1882 de 2018', 'Ley 2195 de 2022', 'Decreto 1082 de 2015']
TEMAS = re.compile(r'supervis|interventor|pr[oó]rrog|suspensi|adici[oó]n|modificaci|otros[ií]|garant|p[oó]liza|amparo|'
                   r'liquidaci|multa|cl[aá]usula penal|incumpl|caducidad|terminaci[oó]n|cesi[oó]n|anticipo|pago anticipado|'
                   r'plazo|reajuste|ejecuci[oó]n|acta de inicio|recibo|mayores cantidades|obra adicional|desequilibrio|'
                   r'equilibrio econ|vigencia|potestades excepcionales|interpretaci[oó]n unilateral|cumplimiento|'
                   r'sanci[oó]n|contratista|forma de pago|pagos?\b|estabilidad|calidad|responsabilidad|'
                   r'oferta|propuesta|proponente|oferente|cierre|subsan|poder\b|apoderad|representa|habilitante|'
                   r'evaluaci|adjudica|desierta|adenda|observaci|pliego|invitaci[oó]n|selecci[oó]n|licitaci|'
                   r'm[ií]nima cuant|menor cuant|concurso de m[eé]ritos|contrataci[oó]n directa|rechazo|requisitos|'
                   r'experiencia|RUP|registro [uú]nico|consorcio|uni[oó]n temporal|audiencia|cronograma|'
                   r'SECOP|plazo para presentar|inhabilidad|incompatibilidad|conflicto de inter|precio artificial', re.I)
MAX = 1800


def texto_html(h):
    h = re.sub(r'(?i)<br\s*/?>|</p>|</li>|</h\d>|</tr>', '\n', h)
    t = html.unescape(re.sub(r'<[^>]+>', ' ', h))
    t = re.sub(r'[ \t\xa0]+', ' ', t)
    return re.sub(r'\n\s*\n+', '\n', t).strip()


def trozar(t, n=MAX):
    """Corta en pedazos de ~n caracteres respetando párrafos."""
    out, cur = [], ''
    for p in t.split('\n'):
        p = p.strip()
        if not p:
            continue
        while len(p) > n:
            corte = p.rfind('. ', 0, n)
            corte = corte + 1 if corte > n // 2 else n
            if cur:
                out.append(cur); cur = ''
            out.append(p[:corte].strip()); p = p[corte:].strip()
        if len(cur) + len(p) + 1 > n and cur:
            out.append(cur); cur = ''
        cur = (cur + '\n' + p).strip()
    if cur:
        out.append(cur)
    return out


def cargar(carpeta, tipo):
    xs = []
    for f in sorted(glob.glob(os.path.join(carpeta, tipo + '_*.json'))):
        xs += json.load(open(f, encoding='utf-8'))
    return xs


def main(rel, guias, salida):
    F, T = [], []          # fuentes y trozos

    def fuente(tipo, titulo, url, fecha):
        F.append([tipo, titulo, url, fecha]); return len(F) - 1

    # ---------- normas, por artículo ----------
    normativa = {html.unescape(x['title']['rendered']).strip(): x for x in cargar(rel, 'normativa')}
    for nombre in NORMAS:
        x = normativa.get(nombre)
        if not x:
            print('FALTA', nombre); continue
        fi = fuente('norma', nombre, x['link'], '')
        h = x['content']['rendered']
        # cada artículo empieza con <span class="referencia-norma" data-tipo="articulo" data-id="N">
        partes = re.split(r'(?=<span class="referencia-norma" data-tipo="articulo")', h)
        n = 0
        for p in partes:
            m = re.match(r'<span class="referencia-norma" data-tipo="articulo" data-id="([^"]+)"', p)
            if not m:
                continue
            art = m.group(1).strip().rstrip('.')
            if nombre.startswith('Decreto 1082') and not art.startswith('2.2.1.'):
                continue
            t = texto_html(p)
            # fuera las listas de conceptos y sentencias que la relatoría enlaza bajo cada artículo
            t = '\n'.join(l for l in t.split('\n') if not re.search(r'C-\d+ del \d|^\(?\s*(Conceptos?|Concordancias?|Jurisprudencia|Notas?)\b', l))
            for i, c in enumerate(trozar(t)):
                T.append([fi, 'art. ' + art + (' (cont.)' if i else ''), c]); n += 1
        print(nombre, n, 'trozos')

    # ---------- conceptos, solo temas de ejecución y supervisión ----------
    vistos, nc, nt = set(), 0, 0
    for x in cargar(rel, 'conceptos'):
        tit = html.unescape(x['title']['rendered']).strip()
        if x['id'] in vistos:
            continue
        vistos.add(x['id'])
        h = x['content']['rendered']
        # cada tema empieza con un párrafo en negrilla: "TEMA – Subtema – ..."
        bloques = re.split(r'(?=<p[^>]*>\s*<strong>)', h)
        fi = None
        for b in bloques:
            m = re.match(r'<p[^>]*>\s*<strong>(.*?)</strong>', b, re.S)
            if not m:
                continue
            tema = texto_html(m.group(1)).replace('\n', ' ').strip()
            if len(tema) > 400 or not TEMAS.search(tema):
                continue
            cuerpo = texto_html(b[m.end():])
            if len(cuerpo) < 120:
                continue
            if fi is None:
                fi = fuente('concepto', 'Concepto ' + tit, x['link'], x['date'][:10]); nc += 1
            for i, c in enumerate(trozar(cuerpo, 2200)):
                T.append([fi, tema[:180] + (' (cont.)' if i else ''), c]); nt += 1
    print('conceptos', nc, 'con', nt, 'trozos')

    # ---------- guías y manuales ----------
    for linea in open(os.path.join(guias, 'lista.tsv'), encoding='utf-8'):
        gid, titulo, url = linea.rstrip('\n').split('\t')
        ruta = os.path.join(guias, gid + '.txt')
        if not os.path.exists(ruta):
            print('FALTA', ruta); continue
        crudo = open(ruta, encoding='utf-8').read().replace('\f', '\n')
        lineas = [re.sub(r'\s{2,}', ' ', l).strip() for l in crudo.split('\n')]
        # quita encabezados y pies que se repiten y los índices con puntos
        from collections import Counter
        rep = Counter(l for l in lineas if l)
        lineas = [l for l in lineas if l and not (rep[l] >= 4 and len(l) < 90) and not re.search(r'\.{5,}', l)
                  and not re.fullmatch(r'\d{1,3}', l)]
        # une líneas cortadas en párrafos
        parr, cur = [], ''
        for l in lineas:
            nuevo = re.match(r'^([IVX]+\.|[A-Z]\.|\d+(\.\d+)*\.?\s|[•▪◦\-–])', l) or (cur.endswith(('.', ':', ';')) and l[:1].isupper())
            if nuevo and cur:
                parr.append(cur); cur = l
            else:
                cur = (cur + ' ' + l).strip()
        if cur:
            parr.append(cur)
        fi = fuente('guia', titulo, url, '')
        seccion, n = 'Presentación', 0
        for c in trozar('\n'.join(parr)):
            m = re.match(r'^((?:[IVX]+|\d+(?:\.\d+)*)\.?\s+[A-ZÁÉÍÓÚÑ¿][^\n.]{3,90})', c)
            if m:
                seccion = m.group(1).strip()
            T.append([fi, seccion, c]); n += 1
        print(titulo[:60], n, 'trozos')

    kb = {'version': 1, 'corte': max((f[3] for f in F if f[3]), default=''), 'fuentes': F, 'trozos': T}
    json.dump(kb, open(salida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('fuentes', len(F), 'trozos', len(T), 'MB', round(os.path.getsize(salida) / 1e6, 2))


if __name__ == '__main__':
    main(*sys.argv[1:4])
