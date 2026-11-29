from __future__ import annotations
import argparse,json,time,sys
from pathlib import Path
from .core import build_plan,validate_plan,DATA,OUT
from .sales import sales_decisions
from src.providers.mock_provider import generate_image as mock_image,generate_voice as mock_voice
from src.providers import siliconflow_provider as sf
ROOT=Path(__file__).resolve().parents[2]
def write_json(path,obj): path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    ap=argparse.ArgumentParser(description='Temporal multimodal persona continuity agent')
    ap.add_argument('--trigger',choices=[f'T{i}' for i in range(1,7)])
    ap.add_argument('--dry-run',action='store_true',help='plan and validate only; no generation calls')
    ap.add_argument('--all',action='store_true',help='process T1-T6 (default)')
    ap.add_argument('--data-dir',type=Path,default=DATA)
    ap.add_argument('--sales',action='store_true',help='emit additional sales scenario decisions')
    ap.add_argument('--provider',choices=['mock','siliconflow'],default='mock',help='mock is zero-cost default; siliconflow explicitly calls paid APIs')
    ap.add_argument('--voice-anchor',action='store_true',help='generate a short voice anchor using the selected provider')
    args=ap.parse_args(); ids=[args.trigger] if args.trigger else ([] if args.voice_anchor else [f'T{i}' for i in range(1,7)])
    log=ROOT/'logs/generation.jsonl'; log.parent.mkdir(parents=True,exist_ok=True)
    if args.voice_anchor:
        if args.dry_run: print('VOICE_ANCHOR: dry-run (no provider call)')
        else:
            if args.provider == 'siliconflow': meta=sf.generate_voice_anchor(OUT/'audio'/'voice_anchor_siliconflow.wav')
            else:
                from src.providers.mock_provider import generate_voice
                meta=generate_voice({'trigger':'T2','say':'嗨，我是柠柠。今天天气不错，等下下班去吃点好吃的。'},OUT/'audio'/'voice_anchor_mock.wav')
            row={'trigger':'VOICE_ANCHOR','kind':'voice_reference','mode':'generate','output':str((OUT/'audio'/('voice_anchor_siliconflow.wav' if args.provider=='siliconflow' else 'voice_anchor_mock.wav')).relative_to(ROOT)),**meta}
            with log.open('a',encoding='utf-8') as f: f.write(json.dumps(row,ensure_ascii=False)+'\n')
            print('VOICE_ANCHOR:', row.get('output','outputs/audio/voice_anchor_siliconflow.wav' if args.provider=='siliconflow' else 'outputs/audio/voice_anchor_mock.wav'))
    for tid in ids:
        plan=build_plan(tid,args.data_dir); issues=validate_plan(plan); plan['validation']=issues
        write_json(OUT/'plans'/f'{tid}.json',plan)
        row={'trigger':tid,'at_utc':plan['at_utc'],'kind':plan['kind'],'validation':issues,'mode':'dry-run' if args.dry_run else 'generate'}
        if not args.dry_run:
            t0=time.time()
            use_sf = args.provider == 'siliconflow'
            if args.provider == 'siliconflow' and not sf.configured():
                raise RuntimeError('SiliconFlow provider selected but SILICONFLOW_API_KEY is missing. See .env.example.')
            image_fn = sf.generate_image if use_sf else mock_image
            voice_fn = sf.generate_voice if use_sf else mock_voice
            if plan['kind']=='image':
                path=OUT/'images'/f'{tid}.png'; meta=image_fn(plan,path)
            else:
                path=OUT/'audio'/f'{tid}.wav'; meta=voice_fn(plan,path)
            row['provider_mode'] = 'siliconflow' if use_sf else 'mock'
            row.update(meta); row['output']=str(path.relative_to(ROOT)); row['pipeline_elapsed_ms']=round((time.time()-t0)*1000)
        with log.open('a',encoding='utf-8') as f: f.write(json.dumps(row,ensure_ascii=False)+'\n')
        print(f"{tid}: {plan['kind']} @ {plan['at_local']} | {'DRY-RUN' if args.dry_run else row.get('output')} | issues={len(issues)}")
    if args.sales: write_json(OUT/'plans'/'sales-decisions.json',sales_decisions(args.data_dir)); print('sales decisions written')
if __name__=='__main__': main()
