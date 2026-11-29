"""Optional SiliconFlow production provider. Credentials are read only from env."""
from __future__ import annotations
import base64, os, time
from pathlib import Path
from urllib.parse import urlparse
import requests

BASE_URL = os.getenv('SILICONFLOW_BASE_URL', 'https://api.siliconflow.cn/v1').rstrip('/')
ANCHOR_PATH = Path(__file__).resolve().parents[2] / 'outputs' / 'portraits' / 'chen_ning_anchor.png'
API_KEY = os.getenv('SILICONFLOW_API_KEY', '')
IMAGE_MODEL = os.getenv('SILICONFLOW_IMAGE_MODEL', 'Kwai-Kolors/Kolors')
TTS_MODEL = os.getenv('SILICONFLOW_TTS_MODEL', 'FunAudioLLM/CosyVoice2-0.5B')
TTS_VOICE = os.getenv('SILICONFLOW_TTS_VOICE', 'FunAudioLLM/CosyVoice2-0.5B:anna')
TIMEOUT = int(os.getenv('SILICONFLOW_TIMEOUT', '180'))

class SiliconFlowError(RuntimeError):
    pass

def configured() -> bool:
    return bool(API_KEY.strip())

def _headers():
    if not configured():
        raise SiliconFlowError('SILICONFLOW_API_KEY is not set; configure it in your local environment.')
    return {'Authorization': f'Bearer {API_KEY}', 'Content-Type': 'application/json'}

def _image_prompt(plan: dict) -> str:
    tid = plan['trigger']
    base = ('Photorealistic candid smartphone photograph, fictional East Asian woman Chen Ning, '
            'about 25 years old, round face, monolid eyes, subtle aegyo-sal when smiling, tiny mole at the outer end of her LEFT eyebrow, '
            'chestnut brown hair, only a single silver crescent-moon earring in LEFT ear, natural skin texture, documentary realism. ')
    prompts = {
      'T1': base + 'Same character design: collarbone-length chestnut hair, uneven DIY chopped bangs with LEFT side shorter than right, pale yellow loose hoodie. Evening dinner at a casual Hangzhou Qiaojiao beef restaurant, table with Sichuan beef soup and dipping sauce, warm restaurant lighting, she holds phone for a slightly awkward happy selfie, candid and believable.',
      'T3': ('Photorealistic vintage 2008 family-album snapshot in Wutongqiao, Sichuan, under a huge Chinese banyan (Huangge) tree. A 7-8 year old fictional Chinese girl, clearly a child, with a round face and chestnut hair, wearing red dungarees, hugging an oversized yellow local mixed-breed dog. Dog has a distinct notch missing from its LEFT ear. Affectionate candid moment, slightly faded printed-photo texture, imperfect framing. No adult body or adult face proportions.'),
      'T4': ('Photorealistic documentary smartphone photo inside a crowded Korean pop fan-support cafe in Hangzhou at night. Decorated walls covered in generic fictional fan graphics and abstract star motifs, no real celebrity face, no real singer name, themed cup sleeves, three drinks, excited young fans seen from behind or out of focus, warm cafe lights, authentic busy event atmosphere.'),
      'T6': base + 'Same character design as prior adult photo: collarbone-length chestnut hair with uneven bangs, yellow casual hoodie, natural candid smartphone selfie at home in Hangzhou after dinner, holding a clean white sheet of paper toward camera. Paper must be blank and flat, front-facing, no writing, no logos; leave clear central space for exact text to be composited afterward.'
    }
    return prompts[tid]

def generate_image(plan: dict, path: Path) -> dict:
    start = time.time(); path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'model': IMAGE_MODEL, 'prompt': _image_prompt(plan), 'image_size': '1024x1024', 'num_inference_steps': 28, 'seed': 20261014}
    # The anchor is synthetic and text-generated, never a real person's photo.
    # SiliconFlow image-generation API accepts an image input for models that support image variants.
    if plan['trigger'] in {'T1', 'T3', 'T6'} and ANCHOR_PATH.exists():
        mime = 'image/png'
        payload['image'] = f'data:{mime};base64,' + base64.b64encode(ANCHOR_PATH.read_bytes()).decode('ascii')
    response = requests.post(f'{BASE_URL}/images/generations', headers=_headers(), json=payload, timeout=TIMEOUT)
    if not response.ok:
        raise SiliconFlowError(f'Image API {response.status_code}: {response.text[:800]}')
    body = response.json(); item = (body.get('images') or body.get('data') or [{}])[0]
    if item.get('url'):
        img = requests.get(item['url'], timeout=TIMEOUT); img.raise_for_status(); path.write_bytes(img.content)
    elif item.get('b64_json'):
        path.write_bytes(base64.b64decode(item['b64_json']))
    else:
        raise SiliconFlowError(f'Image API response has no image URL or b64_json: {str(body)[:500]}')
    # T6 exact typography is composited locally; the model is instructed to leave the paper blank.
    if plan['trigger'] == 'T6':
        from PIL import Image, ImageDraw, ImageFont
        im = Image.open(path).convert('RGB'); draw = ImageDraw.Draw(im)
        try: f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 46)
        except Exception: f = ImageFont.load_default()
        # Robust, visible exact-note overlay in the lower central area; flagged for visual QA.
        x, y = im.width * .32, im.height * .64
        draw.text((x, y), '阿杰 10.16', font=f, fill=(18, 18, 18), stroke_width=1, stroke_fill=(18,18,18))
        im.save(path)
    return {'provider':'siliconflow','model':IMAGE_MODEL,'elapsed_ms':round((time.time()-start)*1000),'cost_usd':None,'seed':payload['seed'],'parameters':{k:v for k,v in payload.items() if k not in {'prompt','image'}},'prompt':payload['prompt'],'reference_image_used': 'image' in payload,'status':'api-generated-needs-human-visual-qa','request_id':response.headers.get('x-siliconcloud-trace-id')}

def generate_voice(plan: dict, path: Path) -> dict:
    start=time.time(); path.parent.mkdir(parents=True,exist_ok=True)
    script=plan.get('say') or ''
    if not script: raise ValueError('Voice trigger has no say text')
    if plan['trigger']=='T2':
        direction='请用年轻女生的自然聊天语气，普通话带明显但不过度的四川口音，语速偏快，着急赶地铁、略微气喘但开心。<|endofprompt|>'
    else:
        direction='请用同一位年轻女生的自然聊天语气，普通话带轻微四川口音，唱K后明显沙哑、开心又疲惫，语气放松并带笑意。<|endofprompt|>'
    payload={'model':TTS_MODEL,'input':direction+script,'voice':TTS_VOICE,'response_format':'wav','sample_rate':24000,'speed':1.08 if plan['trigger']=='T2' else 0.96,'gain':0}
    response=requests.post(f'{BASE_URL}/audio/speech',headers=_headers(),json=payload,timeout=TIMEOUT)
    if not response.ok: raise SiliconFlowError(f'TTS API {response.status_code}: {response.text[:800]}')
    path.write_bytes(response.content)
    return {'provider':'siliconflow','model':TTS_MODEL,'voice':TTS_VOICE,'elapsed_ms':round((time.time()-start)*1000),'cost_usd':None,'seed':None,'parameters':{k:v for k,v in payload.items() if k != 'input'},'instruction_and_script':payload['input'],'status':'api-generated-needs-listening-qa','request_id':response.headers.get('x-siliconcloud-trace-id'),'script':script,'bytes':len(response.content)}

def generate_voice_anchor(path: Path) -> dict:
    """Generate a short neutral reference clip with the same preset voice as T2/T5."""
    start=time.time(); path.parent.mkdir(parents=True,exist_ok=True)
    script='嗨，我是柠柠。今天天气不错，等下下班去吃点好吃的。'
    instruction='请用年轻女生自然聊天的声音，普通话带轻微四川口音，语气亲切、放松、清晰。<|endofprompt|>'
    payload={'model':TTS_MODEL,'input':instruction+script,'voice':TTS_VOICE,'response_format':'wav','sample_rate':24000,'speed':1.0,'gain':0}
    response=requests.post(f'{BASE_URL}/audio/speech',headers=_headers(),json=payload,timeout=TIMEOUT)
    if not response.ok: raise SiliconFlowError(f'Voice-anchor API {response.status_code}: {response.text[:800]}')
    path.write_bytes(response.content)
    return {'provider':'siliconflow','model':TTS_MODEL,'voice':TTS_VOICE,'elapsed_ms':round((time.time()-start)*1000),'cost_usd':None,'seed':None,'parameters':{k:v for k,v in payload.items() if k!='input'},'instruction_and_script':payload['input'],'status':'api-generated-needs-duration-and-listening-qa','request_id':response.headers.get('x-siliconcloud-trace-id'),'bytes':len(response.content)}
