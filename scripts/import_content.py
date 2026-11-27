"""Import slide content and local reproduction assets. Pillow and python-pptx required."""
import sys,json,re,zipfile,io
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
from pptx import Presentation
root=Path(__file__).resolve().parents[1]; deck=Presentation(sys.argv[1]); archive=Path(sys.argv[2]); originals=zipfile.ZipFile(sys.argv[3]); entries=json.loads((root/'source/layout.json').read_text())
rooms=['Вестибюль','Послевоенный мир и холодная война','Общество потребления и массовая культура','Технологии и идеология','Историческая память и общество','Современное искусство']
contexts=['Великобритания','США','США','СССР','СССР','США','США','Великобритания / США','США','Великобритания','США','СССР','Германия','Германия','США','Великобритания','Япония','Эфиопия / США','США','Великобритания']
def shapes(i):
 return {s.name:s.text.strip() for s in deck.slides[i-1].shapes if s.has_text_frame and s.text.strip() and s.name.startswith(f'!!S{i:02}_')}
def pick(d,s):return next((v for k,v in d.items() if k.endswith(s)), '')
def notes(i):
 s=deck.slides[i-1].notes_slide.notes_text_frame.text.strip();return s.split('Источники:')[0].strip(),list(dict.fromkeys(re.findall(r'https?://[^\s]+',s)))
def title(v):
 a=re.match(r'(.+?),\s*(\d{4}(?:[–-]\d{4})?)$',v);return (a[1].strip('«»'),a[2]) if a else (v.strip('«»'),'')
items=[]
for e in entries:
 i=e['slide'];d=shapes(i);n,urls=notes(i)
 if i==22:continue
 if i==21:
  ti,yr=title(pick(d,'Text 3')); author='Дэвид Хокни';direction=pick(d,'spring_сравнение_направление');desc=pick(d,'Text 4');bio='Хокни исследует свет, цвет и повседневное наблюдение, в том числе с цифровыми инструментами.';idx=1
 else:
  author=e['name'];ti,yr=title(pick(d,'_название') or pick(d,'Text 3'));direction=pick(d,'_направление');bio=pick(d,'_об_авторе') or (pick(d,'Text 4') if i==6 else '');desc=pick(d,'_о_работе') or n.split('. ')[0]+'.';idx=0
  if i==11:bio='Бриджит Райли исследует зрительное восприятие с помощью геометрических форм.'
 aid=f'art-{i:02}-{idx}';img=e['images'][idx]['file'];
 items.append(dict(id=aid,slide=i,hall=e['hall'],author=author,title=ti,year=yr,direction=direction,context=contexts[i-2],bio=bio,description=desc,history=n,summary=f'{author} — «{ti}» ({yr}). {direction}. {desc}',sources=urls,image='artworks/'+Path(img).stem+'-detail.webp',sceneImage='artworks/'+Path(img).stem+'.jpg',rights='unverified',imageNote='В сцене — документальная фотография экспозиции; в карточке — репродукция.' if i==10 else ''))
roomdata=[]
for h in range(1,6):
 texts=[]
 for e in entries:
  if e['hall']==h:
   t=pick(shapes(e['slide']),'Основной текст')
   if t:texts.append(t)
 roomdata.append({'id':h,'title':rooms[h],'summary':' '.join(texts)})
content={'title':'Живопись второй половины XX — начала XXI века','subtitle':'От послевоенного мира до цифровой современности','author':'Багавеев Амир','rooms':roomdata,'items':items,'aliases':{'art-21-0':'art-09-0'},'conclusion':notes(22)[0]}
(root/'public/data/content.json').write_text(json.dumps(content,ensure_ascii=False,indent=2))
fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def placeholder(size,text,dest):
 im=Image.new('RGB',size,'#e9e2d4');dr=ImageDraw.Draw(im);f=ImageFont.truetype(fontpath,max(12,min(size)//17));dr.rectangle((8,8,size[0]-8,size[1]-8),outline='#958777',width=2);dr.multiline_text((size[0]/2,size[1]/2),text,font=f,fill='#334941',anchor='mm',align='center',spacing=8);im.save(dest,quality=83)
for e in entries:
 for k,img in enumerate(e['images']):
  name=Path(img['file']).stem;im=ImageOps.exif_transpose(Image.open(archive/'assets'/img['file'])).convert('RGB');sc=im.copy();sc.thumbnail((1024,1024));sc.save(root/'local-assets/artworks'/f'{name}.jpg',quality=83,optimize=True)
  if e['slide']==10:im=Image.open(io.BytesIO(originals.read(next(n for n in originals.namelist() if 'chuck-close-big-self' in n)))).convert('RGB')
  im.thumbnail((2200,2200));im.save(root/'local-assets/artworks'/f'{name}-detail.webp',quality=89,method=4)
  placeholder(sc.size,'Репродукция\nне опубликована',root/'public/artworks'/f'{name}.jpg');placeholder(im.size,'Репродукция\nне опубликована',root/'public/artworks'/f'{name}-detail.webp')
for p in (archive/'assets').glob('*.png'):
 if p.name=='facade_banner.png':continue
 im=Image.open(p).convert('RGB');im.thumbnail((1024,1024));im.save(root/'local-assets/textures'/f'{p.stem}.jpg',quality=87,optimize=True)
 # Original panels may include third-party images: default public build uses neutral labels.
 if p.stem=='title_final': text='Живопись XX–XXI века\nБагавеев Амир'
 else:
  e=next(x for x in entries if x['panel']==p.name);text=e['name']+'\n\nИнформация в каталоге'
 placeholder(im.size,text,root/'public/textures'/f'{p.stem}.jpg')
print(len(items),'unique artworks',len(entries),'stops')
