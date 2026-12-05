"""Comprobaciones de publicación y contenido. No ejecuta pruebas hospitalarias."""
from pathlib import Path
import argparse, hashlib, json, re, urllib.request, xml.etree.ElementTree as ET

root=Path(__file__).resolve().parents[1]
site=root/'docs'
parser=argparse.ArgumentParser();parser.add_argument('--url');args=parser.parse_args()
text=(site/'assets/data.js').read_text('utf-8')
data=json.loads(text.removeprefix('window.PLAN_DATA = ').rstrip().removesuffix(';'))
assert len(data['steps'])==12
assert [s['status'] for s in data['steps']]==['Documentado']*12
assert len(data['documents'])==38
assert len(data['requirements'])==65
assert sum(len(r['aceptacion']) for r in data['requirements'])==130
assert sum(r['estado']=='Propuesto' for r in data['requirements'])==57
assert len({d['id'] for d in data['documents']})==38
assert all(r['resultado_prueba']=='No ejecutado' for r in data['requirements'])
ids={d['id'] for d in data['documents']}
piloto=next(d for d in data['documents'] if d['id']=='piloto-medicina-general')
assert len(re.findall(r'^\| MG-\d{2}', piloto['markdown'], re.M))==8
assert 'Último cupo y pérdida de respuesta' in piloto['markdown']
plan=next(d for d in data['documents'] if d['id']=='plan-general')
assert re.findall(r'^## C(\d+)\.', plan['markdown'],re.M)==[str(i) for i in range(1,14)]

assert all(i in ids for s in data['steps'] for i in s['documents'])
assert data['steps'][9]['documents']==['p10-diseno-de-interfaz']
assert data['steps'][11]['documents']==['p12-conciliacion-y-pendientes']
assert all(not s['diagrams'] for s in (data['steps'][9],data['steps'][11]))
prototype=data['steps'][9]['prototype']
assert prototype['url'].startswith('https://www.figma.com/design/')
assert len(prototype['flows'])==3 and all(f['url'].startswith('https://www.figma.com/proto/') for f in prototype['flows'])
assert len(prototype['captures'])==6
for capture in prototype['captures']:
    path=capture['path']
    assert re.fullmatch(r'capturas/p10/[a-z-]+\.webp',path),path
    image=(site/path).read_bytes()
    assert capture['title'] and image[:4]==b'RIFF' and image[8:12]==b'WEBP'
assert len(data['steps'][8]['diagrams'])==6
views=[d for s in data['steps'] for d in s['diagrams']]
assert len(views)==56
assert len(data['steps'][10]['diagrams'])==10
assert len(data['steps'][10]['documents'])==5
for d in views:
    p=site/d['path'];assert p.is_file() and p.stat().st_size>500
    svg=ET.parse(p).getroot();assert svg.tag.endswith('svg')
    assert not any(e.tag.endswith('script') for e in svg.iter())
assert len([v for k,v in data['sourceMap'].items() if '/_auxiliares/figuras/' in k])==10
html=(site/'index.html').read_text('utf-8')
assert not re.search(r'<(?:iframe|object|embed)\b|\bdownload\s*=',html)
assert not list(site.rglob('*.docx')) and not list(site.rglob('*.drawio')) and not list(site.rglob('*.pdf')) and not list(site.rglob('*.zip'))
assert not list(site.rglob('*.xlsx'))
assert f"{data['stats']['documented']} de 12 pasos documentados" in html
assert data['date'] in html
for target in re.findall(r'data-doc="([^"]+)"',html): assert target in ids, target
for href in re.findall(r'(?:src|href)="([^"]+)"',html):
    if not href.startswith(('#','https:')): assert (site/href).is_file(),href
manifest=json.loads((root/'PortalPlanificacion/manifest.json').read_text('utf-8'))
available=[m for m in manifest if (root/m['source']).exists()]
for m in available: assert hashlib.sha256((root/m['source']).read_bytes()).hexdigest()==m['sha256'],m['source']
local=root/'PortalPlanificacion/_qa/planificacion-preservada.json'
preserved=0
updated_indices=[]
if local.exists():
    before=json.loads(local.read_text('utf-8'))
    for name,sha in before.items():
        if name.replace('\\','/')=='Planificación/README.md':
            backup=root/'Planificación/09_Arquitectura_y_capas/_auxiliares/respaldo_indices_previos/README_planificacion.md'
            assert backup.exists() and hashlib.sha256(backup.read_bytes()).hexdigest()==sha,'Respaldo del índice anterior'
            updated_indices.append(name)
            continue
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
        preserved+=1
if args.url:
    for f in site.rglob('*'):
        if f.is_file():
            request=urllib.request.Request(args.url.rstrip('/')+'/'+f.relative_to(site).as_posix(),method='GET')
            with urllib.request.urlopen(request,timeout=30) as response:
                assert response.status==200
                published=response.read(); expected=f.read_bytes()
                # Git normaliza los saltos de línea de Windows al publicar texto.
                if f.suffix in {'.js','.css','.html','.svg','.md','.json'}:
                    published=published.replace(b'\r\n',b'\n');expected=expected.replace(b'\r\n',b'\n')
                assert hashlib.sha256(published).digest()==hashlib.sha256(expected).digest(),str(f)
result={'documents':len(data['documents']),'diagrams':len(views),'figma_captures':len(prototype['captures']),'requirements':65,'criteria':130,'originals_preserved':preserved,'original_binary_files_published':0,'file_download_buttons':0,'resources_http_verified':bool(args.url),'hospital_software_tests':0,'status':'conforme'}
result['indices_actualizados_con_respaldo']=updated_indices
print(json.dumps(result,ensure_ascii=False))
if local.exists():(local.parent/'verificacion.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
