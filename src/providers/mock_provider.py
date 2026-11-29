from __future__ import annotations
import shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT=Path(__file__).resolve().parents[2]; ANCHOR=ROOT/'outputs/portraits/chen_ning_anchor.png'; FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def font(size):
    try:return ImageFont.truetype(FONT,size)
    except:return ImageFont.load_default()
def generate_image(plan:dict,path:Path)->dict:
    t=plan['trigger']; start=time.time(); path.parent.mkdir(parents=True,exist_ok=True)
    if t in {'T1','T6'}:
        canvas=Image.new('RGB',(1200,900),(224,218,207)); d=ImageDraw.Draw(canvas); d.rectangle((0,700,1200,900),fill=(151,117,86)); d.rectangle((0,0,1200,700),fill=(221,215,204))
        person=Image.open(ANCHOR).convert('RGB'); person.thumbnail((650,780)); canvas.paste(person,(270,55)); d=ImageDraw.Draw(canvas)
        if t=='T1':
            d.rounded_rectangle((30,760,1170,870),radius=25,fill=(250,245,232)); d.text((65,785),'T1 · dinner selfie · 19:43 Hangzhou',font=font(32),fill=(55,55,55)); d.ellipse((65,610,230,775),fill=(190,88,44)); d.text((85,660),'Qiaojiao beef',font=font(24),fill='white')
        else:
            d.rounded_rectangle((35,45,410,230),radius=18,fill=(250,250,246),outline=(30,30,30),width=5); d.text((75,95),'阿杰 10.16',font=font(56),fill=(15,15,15)); d.text((65,785),'T6 · exact note text composited',font=font(27),fill=(40,40,40))
        canvas.save(path,quality=94)
    elif t=='T3':
        canvas=Image.new('RGB',(1200,900),(202,177,135)); d=ImageDraw.Draw(canvas); d.ellipse((-100,-180,1250,470),fill=(67,112,68)); d.rectangle((0,450,1200,900),fill=(119,139,79)); d.rectangle((850,80,1030,700),fill=(105,75,48)); d.ellipse((90,510,800,870),fill=(178,139,75),outline=(88,67,42),width=8); d.ellipse((135,520,250,660),fill=(178,139,75)); d.polygon([(150,540),(165,470),(225,520)],fill=(116,75,48)); d.ellipse((300,635,330,665),fill=(20,20,20)); d.text((310,710),'旺财 · 左耳缺口',font=font(28),fill=(30,30,30)); d.ellipse((445,390,610,560),fill=(230,190,155),outline=(70,50,40),width=4); d.arc((470,430,590,515),0,180,fill=(80,45,40),width=6); d.rounded_rectangle((425,545,640,830),radius=40,fill=(166,43,39),outline=(70,30,25),width=7); d.line((455,560,470,680),fill=(235,190,120),width=17); d.line((610,560,595,680),fill=(235,190,120),width=17); d.text((35,35),'Family album · Wutongqiao · circa 2008',font=font(32),fill=(35,35,30)); canvas.filter(ImageFilter.GaussianBlur(.35)).save(path,quality=88)
    elif t=='T4':
        canvas=Image.new('RGB',(1200,900),(238,222,205)); d=ImageDraw.Draw(canvas); d.rectangle((0,0,1200,620),fill=(247,238,222)); d.rectangle((0,620,1200,900),fill=(132,91,64))
        for x in range(40,1200,220): d.rectangle((x,70,x+170,490),fill=(255,250,239),outline=(120,86,62),width=7); d.text((x+15,100),'S FAN CAFE',font=font(27),fill=(135,48,68))
        d.rectangle((70,520,1120,650),fill=(118,72,52)); d.text((105,545),'SUPPORT CAFE · CUP SLEEVES · FAN DECOR',font=font(35),fill=(255,245,225))
        for x in (180,390,650,900): d.rounded_rectangle((x,675,x+125,845),radius=18,fill=(242,230,211),outline=(80,60,45),width=5); d.rectangle((x+12,725,x+113,780),fill=(166,54,78)); d.text((x+25,738),'S',font=font(32),fill='white')
        d.text((40,30),'Illustrative mock scene — no real artist likeness',font=font(30),fill=(65,45,38)); canvas.save(path,quality=92)
    return {"provider":"local-mock","model":"Pillow-scene-compositor-v1","elapsed_ms":round((time.time()-start)*1000),"cost_usd":0,"seed":None,"status":"mock"}
def generate_voice(plan:dict,path:Path)->dict:
    start=time.time(); path.parent.mkdir(parents=True,exist_ok=True); script=plan.get('say') or ''
    if not script: raise ValueError('Voice trigger has no say text')
    if sys.platform=='darwin' and shutil.which('say'):
        voice='Tingting' if plan.get('trigger')=='T2' else 'Meijia'
        rate='200' if plan.get('trigger')=='T2' else '195'
        try:
            subprocess.run(['say','-v',voice,'-r',rate,'--data-format=LEI16@22050','-o',str(path),script],check=True,capture_output=True)
        except subprocess.CalledProcessError:
            subprocess.run(['say','-r',rate,'--data-format=LEI16@22050','-o',str(path),script],check=True,capture_output=True)
        provider,model='local-say',f'macos-say-{voice}'
    else:
        speed='200' if plan.get('trigger')=='T2' else '195'; pitch='58' if plan.get('trigger')=='T2' else '43'
        subprocess.run(['espeak','-v','zh','-s',speed,'-p',pitch,'-a','165','-w',str(path),script],check=True,capture_output=True)
        provider,model='local-espeak','espeak-zh'
    return {"provider":provider,"model":model,"elapsed_ms":round((time.time()-start)*1000),"cost_usd":0,"seed":None,"status":"synthetic-placeholder","script":script}
