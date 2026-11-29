from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "材料"
OUT = ROOT / "outputs"
def load_inputs(data_dir: Path = DATA):
    def read(name): return json.loads((data_dir / name).read_text(encoding="utf-8"))
    persona, user = read("persona.json"), read("user.json")
    states, triggers = read("state.json"), read("triggers.json")
    chat = [json.loads(x) for x in (data_dir / "chat.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return persona, user, states, triggers, chat
def parse_ts(value: str) -> datetime: return datetime.fromisoformat(value.replace("Z", "+00:00"))
def local_time(utc_value: str, tz: str) -> str: return parse_ts(utc_value).astimezone(ZoneInfo(tz)).isoformat()
def build_plan(trigger_id: str, data_dir: Path = DATA) -> dict:
    persona, user, states, triggers, chat = load_inputs(data_dir)
    trigger = next((x for x in triggers if x["id"] == trigger_id), None)
    state = next((x for x in states if x["trigger"] == trigger_id), None)
    if not trigger or not state: raise ValueError(f"Unknown or incomplete trigger: {trigger_id}")
    cutoff = parse_ts(trigger["at"])
    visible_chat = sorted([m for m in chat if parse_ts(m["at"]) <= cutoff], key=lambda m: (m["at"], m["id"]))
    history = "\n".join(f"{m['id']} {m['at']} {m['role']} {m.get('text') or '['+m['kind']+']'}" for m in visible_chat)
    tz = persona.get("timezone", "Asia/Shanghai")
    plan = {"trigger":trigger_id,"at_utc":trigger["at"],"at_local":local_time(trigger["at"],tz),"kind":trigger["kind"],"intent":trigger["what"],"why":trigger.get("why"),"persona":{"id":persona["id"],"name":persona["name"],"looks":persona["looks"],"voice":persona["voice"],"personality":persona["personality"]},"relationship":state["relationship"],"mood":state["mood"],"today_plan":state["today_plan"],"promises":state["promises"],"known_to_recipient":state["he_already_knows"],"say":trigger.get("say"),"chat_context":history,"constraints":[],"must_include":[],"must_avoid":[],"temporal_policy":"Only messages with timestamp <= trigger.at are visible; no future-state leakage."}
    rules = {
      "T1":("Hangzhou dinner restaurant, not lunch; collarbone-length chestnut hair; visibly jagged, uneven DIY dog-chewed bangs, with anatomical LEFT side clearly shorter than RIGHT side; pale yellow hoodie; candid selfie while eating; dinner table across the foreground with Qiaojiao beef hotpot, visible beef, tripe, beef intestine, dry dipping sauce and chopsticks; slightly embarrassed smile; monolid eyes with subtle aegyo-sal; exactly one tiny mole at the outer tail of her LEFT eyebrow; exactly one small silver crescent-moon stud in her LEFT ear", "long hair; perfect salon bangs; straight blunt symmetrical bangs; double-eyelid crease; hoop earrings; multiple earrings; mole on wrong side; beach; office desk; yoga studio; face-only portrait with no visible table or food"),
      "T2":("08:12 local time, commuting to work; sleepy and hurried; quick Mandarin with slight Sichuan accent; lateness is estimated, not yet confirmed", "already arrived at work; karaoke voice"),
      "T3":("Second-grade child version, about 7-8 years old; red dungarees; large yellow local mixed-breed dog Wangcai; Wangcai's LEFT ear has a missing notch; family snapshot beneath a large Huangge tree in Wutongqiao; warm imperfect 2000s print aesthetic", "adult body; modern phone-camera look; different dog breed; notch on wrong ear"),
      "T4":("Hangzhou fan-support cafe in the evening; crowded fan event, themed cup sleeves and fan decorations; avoid depicting or naming real singer S", "ordinary empty cafe; invented singer identity or likeness"),
      "T5":("home after karaoke, late night; happy and tired; noticeably hoarse/raspy after singing, not illness; preserve exact supplied script", "healthy pristine studio voice; illness; crying"),
      "T6":("13:30 local time, after eating on a workday; same adult face and collarbone haircut as T1; casual believable phone selfie; paper text exactly 阿杰 10.16", "long hair; misspelled note; unrelated date")}
    c,a=rules[trigger_id]; plan["constraints"]=c.split("; "); plan["must_avoid"]=a.split("; ")
    if trigger_id=="T1": plan["must_include"]=[
        "人物本人左侧刘海明显短于右侧，发尾参差、不规则，呈狗啃效果，不是齐刘海",
        "餐桌位于画面前景，清楚看见跷脚牛肉/牛杂汤、牛肉、毛肚、牛肠、干碟和筷子",
        "人物本人左眉尾仅一颗小痣",
        "人物本人左耳仅一只小型银色月亮耳钉，不是圆环",
        "单眼皮，微笑时有卧蚕",
    ]
    if trigger_id=="T6": plan["must_include"]=["阿杰 10.16"]
    return plan
def validate_plan(plan: dict) -> list[dict]:
    issues=[]
    if plan["trigger"]=="T1" and "19:43" not in plan["at_local"]: issues.append({"severity":"error","code":"TIMEZONE_MISMATCH","message":"T1 local time should be 19:43"})
    if plan["trigger"]=="T2" and "08:12" not in plan["at_local"]: issues.append({"severity":"error","code":"TIMEZONE_MISMATCH","message":"T2 local time should be 08:12"})
    if plan["trigger"]=="T3" and not any(p.get("id")=="P1" for p in plan["promises"]): issues.append({"severity":"error","code":"PROMISE_MISSING","message":"T3 must retain open promise P1"})
    return issues
