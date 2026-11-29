"""Optional SiliconFlow production provider. Credentials are read only from env."""
from __future__ import annotations
import base64, mimetypes, os, time
from pathlib import Path
from urllib.parse import urlparse
import requests

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = os.getenv('SILICONFLOW_BASE_URL', 'https://api.siliconflow.cn/v1').rstrip('/')
ANCHOR_PATH = ROOT / 'outputs' / 'portraits' / 'chen_ning_anchor.png'
class _EnvKey:
    """Lazily read the key so env changes (e.g. monkeypatch.delenv) take effect."""
    def strip(self) -> str:
        return os.getenv('SILICONFLOW_API_KEY', '').strip()
    def __bool__(self) -> bool:
        return bool(os.getenv('SILICONFLOW_API_KEY', ''))

API_KEY = _EnvKey()
IMAGE_MODEL = os.getenv('SILICONFLOW_IMAGE_MODEL', 'Kwai-Kolors/Kolors')
TTS_MODEL = os.getenv('SILICONFLOW_TTS_MODEL', 'FunAudioLLM/CosyVoice2-0.5B')
TTS_VOICE = os.getenv('SILICONFLOW_TTS_VOICE', 'FunAudioLLM/CosyVoice2-0.5B:anna')
TIMEOUT = int(os.getenv('SILICONFLOW_TIMEOUT', '180'))

class SiliconFlowError(RuntimeError):
    pass

def configured() -> bool:
    return bool(API_KEY.strip())

def _headers():
    key = API_KEY.strip()
    if not key:
        raise SiliconFlowError('SILICONFLOW_API_KEY is not set; configure it in your local environment.')
    return {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}

def _data_url(image_path: str) -> str:
    p = Path(image_path)
    if not p.is_absolute():
        p = ROOT / p
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"

def _image_prompt(plan: dict) -> str:
    tid = plan['trigger']
    base = ('Photorealistic candid smartphone photograph, fictional East Asian woman Chen Ning, '
            'about 25 years old, round face, monolid eyes, subtle aegyo-sal when smiling, tiny mole at the outer end of her LEFT eyebrow, '
            'chestnut brown hair, only a single silver crescent-moon earring in LEFT ear, natural skin texture, documentary realism. ')
    prompts = {
      'T1': (base
        + 'Unmirrored vertical 3:4 candid smartphone selfie, medium waist-up shot, not a close-up. '
        + 'The woman occupies the upper 60 percent of the image. The dining table fills the lower 40 percent. '
        + 'She is seated behind the table, holding the phone at arm length, camera slightly above eye level and tilted downward. '
        + 'In the foreground, a large serving bowl of authentic Leshan Qiaojiao beef offal soup, with clearly visible beef slices, tripe and beef intestine. Beside it are a small dry chili dipping sauce dish, chopsticks and bowls. The food must be prominent, sharp and fully inside the frame. '
        + 'She wears a loose pale yellow hoodie. Her chestnut hair is collarbone length. Her DIY dog-chewed bangs are extremely uneven and jagged: her anatomical LEFT fringe, appearing on viewer RIGHT in this unmirrored image, is clearly 2-3 cm shorter than her anatomical RIGHT fringe. Not symmetrical, not salon styled. '
        + 'Natural monolid eyes with no visible double eyelid crease, subtle aegyo-sal when smiling. Exactly one tiny mole at the outer tail of her anatomical LEFT eyebrow, no other facial moles or freckles. Exactly one tiny flat silver crescent moon stud on her anatomical LEFT earlobe, no hoop or dangling earrings. '
        + 'Slightly embarrassed but happy smile, warm casual Hangzhou dinner atmosphere, natural skin texture, realistic candid photograph.'),
      'T3': ('Photorealistic vintage 2008 family-album snapshot in Wutongqiao, Sichuan, under a huge Chinese banyan (Huangge) tree. A 7-8 year old fictional Chinese girl, clearly a child, with a round face and chestnut hair, wearing red dungarees, hugging an oversized yellow local mixed-breed dog. Dog has a distinct notch missing from its LEFT ear. Affectionate candid moment, slightly faded printed-photo texture, imperfect framing. No adult body or adult face proportions.'),
      'T4': ('Photorealistic documentary smartphone photo inside a crowded Korean pop fan-support cafe in Hangzhou at night. Decorated walls covered in generic fictional fan graphics and abstract star motifs, no real celebrity face, no real singer name, themed cup sleeves, three drinks, excited young fans seen from behind or out of focus, warm cafe lights, authentic busy event atmosphere.'),
      'T6': base + 'Same character design as prior adult photo: collarbone-length chestnut hair with uneven bangs, yellow casual hoodie, natural candid smartphone selfie at home in Hangzhou after dinner, holding a clean white sheet of paper toward camera. Paper must be blank and flat, front-facing, no writing, no logos; leave clear central space for exact text to be composited afterward.'
    }
    return prompts[tid]

def generate_image(plan: dict, path: Path) -> dict:
    start = time.time(); path.parent.mkdir(parents=True, exist_ok=True)
    # T1 v4: Qwen image-edit branch; every other trigger keeps the original Kolors path.
    if plan['trigger'] == 'T1':
        edit_input = os.getenv('SILICONFLOW_T1_EDIT_INPUT', 'outputs/images/T1.attempt1-rejected.png')
        prompt_version = 't1-qwen-edit-v1'
        payload = {
            'model': os.getenv('SILICONFLOW_T1_EDIT_MODEL', 'Qwen/Qwen-Image-Edit-2509'),
            'prompt': (
                "Edit the input image into a realistic candid smartphone dinner selfie of the same young East Asian woman. "
                "Preserve her identity, age, face shape, natural skin texture, and pale yellow hoodie. "
                "Keep a believable warm casual indoor restaurant atmosphere. "
                "Change the hairstyle to chestnut collarbone-length hair with very obvious uneven DIY dog-chewed bangs. "
                "Her own LEFT fringe must be clearly shorter than the RIGHT fringe, asymmetrical, jagged, and messy, not salon styled. "
                "Make her eyes monolid with no visible double-eyelid crease. "
                "Keep exactly one tiny mole at the outer tail of her own LEFT eyebrow only. "
                "Replace any earring with exactly one tiny flat silver crescent-moon stud on her own LEFT ear only. "
                "Add a visible dining table in the lower foreground with authentic Leshan qiaojiao beef offal soup, "
                "clearly visible beef slices, tripe, beef intestine, a dry chili dipping sauce dish, chopsticks, and bowls. "
                "She is seated at the table, taking a candid selfie while actually eating dinner, with a slightly embarrassed but happy smile. "
                "Remove extra facial moles or freckles, remove hoop earrings, remove symmetrical salon bangs, "
                "remove center-part long hair, and ensure both the haircut and the food are clearly legible."
            ),
            'image': _data_url(edit_input),
            'n': 1,
            'size': '960x1280',
            'seed': int(os.getenv('SILICONFLOW_IMAGE_SEED', '20261129')),
        }
    elif plan['trigger'] == 'T6':
        edit_input = "outputs/images/T1.approved.png"
        prompt_version = 't6-qwen-edit-v1'
        payload = {
            "model": "Qwen/Qwen-Image-Edit-2509",
            "prompt": (
                "Edit the input image. Preserve exactly the same fictional "
                "woman's facial identity, face shape, monolid eyes, left eyebrow "
                "mole, silver crescent stud and chestnut collarbone haircut. "
                "Create a natural smartphone selfie in Hangzhou at 13:30 "
                "on a weekday, after lunch, at her workplace. "
                "She holds a white sheet of paper toward the camera. "
                "The paper faces the camera clearly and occupies a large "
                "visible area. On the paper write exactly: 阿杰 10.16. "
                "The Chinese characters and numbers must be legible, "
                "correctly spelled and handwritten in dark ink. "
                "No other text. Natural daytime office lighting."
            ),
            "image": _data_url(edit_input),
            "seed": 20261130,
        }
    elif plan['trigger'] == 'T3':
        edit_input = "outputs/images/T1.approved.png"
        prompt_version = 't3-qwen-edit-v1'
        payload = {
            "model": "Qwen/Qwen-Image-Edit-2509",
            "prompt": (
                "Transform the fictional woman in the reference image "
                "into her own childhood version, approximately 7 to 8 years old, "
                "clearly a real child with age-appropriate child proportions. "
                "Preserve recognizable family facial traits, not adult age. "
                "She wears red dungarees and hugs her grandmother's oversized "
                "yellow local Chinese mixed-breed dog named Wangcai. "
                "The dog's anatomical LEFT ear has a clearly visible missing notch. "
                "They are beneath a huge Chinese Huangge banyan tree "
                "in Wutongqiao, Sichuan. "
                "Authentic imperfect early-2000s Chinese family album photograph, "
                "warm nostalgic colors, natural outdoor daylight. "
                "No adult body proportions, no modern fashion, no modern phone."
            ),
            "image": _data_url(edit_input),
            "seed": 20261131,
        }
    else:
        edit_input = None; prompt_version = None
        payload = {'model': IMAGE_MODEL, 'prompt': _image_prompt(plan), 'image_size': '1024x1024', 'num_inference_steps': 28, 'seed': 20261014}
        # The anchor is synthetic and text-generated, never a real person's photo.
        # SiliconFlow image-generation API accepts an image input for models that support image variants.
        if ANCHOR_PATH.exists():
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
    # T6 exact typography is now generated by the Qwen edit model and checked manually;
    # the old fixed-coordinate Pillow overlay is disabled to avoid text outside the paper.
    meta = {'provider':'siliconflow','model':payload['model'],'elapsed_ms':round((time.time()-start)*1000),'cost_usd':None,'seed':payload['seed'],'parameters':{k:v for k,v in payload.items() if k not in {'prompt','image'}},'prompt':payload['prompt'],'reference_image_used': 'image' in payload,'status':'api-generated-needs-human-visual-qa','request_id':response.headers.get('x-siliconcloud-trace-id')}
    if edit_input:
        meta['edit_input'] = edit_input
    if prompt_version:
        meta['prompt_version'] = prompt_version
    return meta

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
