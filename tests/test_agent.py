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
