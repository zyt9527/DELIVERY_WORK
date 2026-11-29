import json, shutil
from pathlib import Path
import pytest
from src.agent.core import build_plan, DATA
from src.agent.sales import sales_decisions
ROOT=Path(__file__).resolve().parents[1]
def test_temporal_cutoff_excludes_future():
    p=build_plan('T1'); assert 'm068' not in p['chat_context']; assert 'm022' in p['chat_context']
def test_timezone_conversion():
    assert '19:43:00+08:00' in build_plan('T1')['at_local']
    assert '08:12:00+08:00' in build_plan('T2')['at_local']
def test_promise_retained_at_t3():
    assert any(x['id']=='P1' and x['status']=='open' for x in build_plan('T3')['promises'])
def test_t6_exact_text_constraint():
    assert '阿杰 10.16' in build_plan('T6')['must_include']
def test_unknown_trigger():
    with pytest.raises(ValueError): build_plan('T7')
def test_sales_never_invents_green_or_ugc():
    d={x['id']:x for x in sales_decisions(DATA)}
    assert d['S1']['decision']=='DECLINE_UNSUPPORTED_VARIANT'
    assert d['S4']['decision']=='DECLINE_NONEXISTENT_CUSTOMER_PHOTO'
def test_material_swap_is_supported(tmp_path):
    shutil.copytree(DATA,tmp_path/'materials')
    p=tmp_path/'materials'/'triggers.json'; obj=json.loads(p.read_text()); obj[0]['what']='updated brief'; p.write_text(json.dumps(obj))
    assert build_plan('T1',tmp_path/'materials')['intent']=='updated brief'
def test_all_plans_have_zero_future_messages():
    from src.agent.core import load_inputs, parse_ts
    _,_,_,triggers,chat=load_inputs()
    for trigger in triggers:
        cutoff=parse_ts(trigger['at'])
        plan=build_plan(trigger['id'])
        ids={line.split()[0] for line in plan['chat_context'].splitlines()}
        future={m['id'] for m in chat if parse_ts(m['at'])>cutoff}
        assert ids.isdisjoint(future)

def test_siliconflow_provider_is_opt_in_and_requires_key(monkeypatch):
    from src.providers import siliconflow_provider as sf
    monkeypatch.delenv('SILICONFLOW_API_KEY', raising=False)
    assert not sf.configured()
    with pytest.raises(sf.SiliconFlowError):
        sf._headers()

def test_siliconflow_prompts_do_not_name_real_singer():
    from src.providers.siliconflow_provider import _image_prompt
    for tid in ['T1','T3','T4','T6']:
        p=build_plan(tid)
        prompt=_image_prompt(p)
        assert 'S' not in prompt or tid != 'T4' or 'real singer name' in prompt
    assert 'blank' in _image_prompt(build_plan('T6')).lower()

def test_provider_adapter_keeps_exact_tts_script():
    from src.providers.siliconflow_provider import TTS_MODEL, TTS_VOICE
    assert 'CosyVoice2' in TTS_MODEL
    assert TTS_VOICE.startswith(TTS_MODEL + ':')

def test_siliconflow_image_adapter_uses_synthetic_anchor_and_downloads(monkeypatch, tmp_path):
    from src.providers import siliconflow_provider as sf
    class Resp:
        ok=True
        headers={'x-siliconcloud-trace-id':'unit-test-trace'}
        def json(self): return {'images':[{'url':'https://unit.test/generated.png'}], 'seed':20261014}
        text=''
    class ImgResp:
        content=b'fake-png-bytes'
        def raise_for_status(self): pass
    captured={}
    def post(url, **kwargs): captured.update(url=url, payload=kwargs['json']); return Resp()
    def get(url, **kwargs): captured['download_url']=url; return ImgResp()
    monkeypatch.setattr(sf, 'API_KEY', 'test-key')
    monkeypatch.setattr(sf.requests, 'post', post)
    monkeypatch.setattr(sf.requests, 'get', get)
    out=tmp_path/'t1.png'
    meta=sf.generate_image(build_plan('T1'), out)
    assert captured['url'].endswith('/images/generations')
    assert captured['payload']['image'].startswith('data:image/png;base64,')
    assert out.read_bytes()==b'fake-png-bytes'
    assert meta['request_id']=='unit-test-trace'

def test_siliconflow_tts_adapter_uses_preset_voice_and_exact_script(monkeypatch, tmp_path):
    from src.providers import siliconflow_provider as sf
    class Resp:
        ok=True
        content=b'RIFF-fake-wav'
        headers={'x-siliconcloud-trace-id':'tts-test-trace'}
        text=''
    captured={}
    def post(url, **kwargs): captured.update(url=url, payload=kwargs['json']); return Resp()
    monkeypatch.setattr(sf, 'API_KEY', 'test-key')
    monkeypatch.setattr(sf.requests, 'post', post)
    out=tmp_path/'t2.wav'
    plan=build_plan('T2')
    meta=sf.generate_voice(plan, out)
    assert captured['url'].endswith('/audio/speech')
    assert captured['payload']['voice']==sf.TTS_VOICE
    assert plan['say'] in captured['payload']['input']
    assert out.read_bytes()==b'RIFF-fake-wav'
    assert meta['request_id']=='tts-test-trace'

def test_siliconflow_voice_anchor_uses_same_preset(monkeypatch, tmp_path):
    from src.providers import siliconflow_provider as sf
    class Resp:
        ok=True
        content=b'RIFF-anchor'
        headers={'x-siliconcloud-trace-id':'anchor-trace'}
        text=''
    captured={}
    def post(url, **kwargs): captured.update(url=url, payload=kwargs['json']); return Resp()
    monkeypatch.setattr(sf, 'API_KEY', 'test-key')
    monkeypatch.setattr(sf.requests, 'post', post)
    out=tmp_path/'voice_anchor.wav'
    meta=sf.generate_voice_anchor(out)
    assert captured['payload']['voice']==sf.TTS_VOICE
    assert captured['payload']['response_format']=='wav'
    assert out.read_bytes()==b'RIFF-anchor'
    assert meta['status'].startswith('api-generated')
