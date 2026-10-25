"""Recompute development comparison using raw outputs and reencoded text, no LLM."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean

from json_watermark_pilot.audit import strict_json
from json_watermark_pilot.data import PROJECT_ROOT, build_messages, load_data, read_jsonl, schema_key
from json_watermark_pilot.grammar import constrained_prefix
from json_watermark_pilot.receiver import verify_run
from json_watermark_pilot.watermark import KGW, PILOT_KEY


DEFAULT_RUNS = [PROJECT_ROOT / 'runs' / name for name in (
    'development-no-watermark-v03-seed42', 'development-kgw-v03-seed42',
    'development-entropy-kgw-v03-tau010-seed42')]


def inspect(directories, key=PILOT_KEY):
    import torch
    from transformers import AutoTokenizer
    from lmformatenforcer.integrations.transformers import build_token_enforcer_tokenizer_data

    manifests = [json.loads((folder / 'manifest.json').read_text()) for folder in directories]
    ignore = {'method', 'key_id', 'watermark', 'entropy_threshold'}
    common = {k: v for k, v in manifests[0]['config'].items() if k not in ignore}
    if any({k: v for k, v in m['config'].items() if k not in ignore} != common for m in manifests):
        raise ValueError('Experimental settings differ beyond watermark method/gate')
    descriptors = [m['watermark'] for m in manifests if 'watermark' in m]
    if not descriptors or any(descriptor != descriptors[0] for descriptor in descriptors):
        raise ValueError('Need paired runs using the same watermark protocol/key/parameters')
    watermark = KGW.from_descriptor(descriptors[0], key)
    tokenizer = AutoTokenizer.from_pretrained(common['model_id'], revision=manifests[0]['runtime']['resolved_revision'],
        cache_dir=PROJECT_ROOT / '.cache/huggingface', trust_remote_code=False)
    tokenizer_data = build_token_enforcer_tokenizer_data(tokenizer)
    schemas, samples = load_data(PROJECT_ROOT / common['data_directory'])
    sample_map = {sample['sample_id']: sample for sample in samples}
    summaries, details, by_method = [], [], {}
    grammar_steps = 0
    for directory, manifest in zip(directories, manifests):
        verification = verify_run(PROJECT_ROOT, directory, watermark_key=key)
        if not verification['passed']:
            raise ValueError(str(verification['errors']))
        rows = read_jsonl(directory / 'results.jsonl')
        method = manifest['config']['method']
        if method in by_method:
            raise ValueError('Duplicate method in comparison')
        by_method[method] = {row['sample_id']: row for row in rows}
        inspected = []
        for row in rows:
            detail = {'method': method, 'sample_id': row['sample_id'], 'input_id': row['input_id'],
                      'constraint_level': row['constraint_level'], 'semantic_correct': row.get('semantic_correct', False),
                      'json_valid': row.get('json_valid', False), 'schema_valid': row.get('schema_valid', False),
                      'reference_exact_match': row.get('reference_exact_match', False)}
            if row['status'] == 'generation_error':
                inspected.append(detail)
                continue
            sample = sample_map[row['sample_id']]
            schema = schemas[schema_key(sample)]
            prompt = tokenizer.apply_chat_template(build_messages(sample, schema), tokenize=False, add_generation_prompt=True)
            prefix = tokenizer(prompt, add_special_tokens=False)['input_ids']
            grammar = constrained_prefix(tokenizer_data, schema)
            for step, token in zip(row['token_trace'], row['generated_token_ids']):
                allowed = grammar(0, torch.tensor(prefix))
                if token not in allowed or step['allowed_token_count'] != len(allowed):
                    raise ValueError('Grammar/support mismatch: ' + row['sample_id'])
                if method != 'no_watermark':
                    if step['previous_token_id'] != prefix[-1] or step['allowed_green_count'] != len(set(allowed) & watermark.greenlist(prefix[-1])):
                        raise ValueError('Watermark context/support mismatch: ' + row['sample_id'])
                prefix.append(token)
                grammar_steps += 1
            decoded = tokenizer.decode(row['token_ids'], skip_special_tokens=False, clean_up_tokenization_spaces=False)
            if decoded != row['output_text']:
                raise ValueError('Token/text mismatch: ' + row['sample_id'])
            encoded = tokenizer(row['output_text'], add_special_tokens=False)['input_ids']
            text_trace = row['token_trace'][:-1] if row['finish_reason'] == 'eos' else row['token_trace']
            raw, text = watermark.token_diagnostic(row['token_ids']), watermark.token_diagnostic(encoded)
            detail.update(mean_entropy_nats=mean(step['entropy_nats'] for step in text_trace),
                          sum_entropy_nats=sum(step['entropy_nats'] for step in text_trace),
                          raw_green_fraction=raw['green_fraction'], text_green_fraction=text['green_fraction'],
                          text_tokens=len(row['token_ids']), reencoding_changed_tokens=encoded != row['token_ids'],
                          gate_open_fraction=row.get('watermark_summary', {}).get('gate_open_fraction'),
                          effective_bias_fraction=row.get('watermark_summary', {}).get('effective_bias_fraction'))
            if row.get('json_valid'):
                detail['status_text'] = strict_json(row['output_text']).get('status_text')
            inspected.append(detail)
        details += inspected
        for level in ('strong', 'medium', 'weak'):
            group = [r for r in inspected if r['constraint_level'] == level]
            generated = [r for r in group if 'mean_entropy_nats' in r]
            summary = {'method': method, 'constraint_level': level, 'planned': len(group),
                       'generated': len(generated), 'semantic_correct': sum(r['semantic_correct'] for r in group),
                       'json_valid': sum(r['json_valid'] for r in group), 'schema_valid': sum(r['schema_valid'] for r in group),
                       'canonical_exact_match': sum(r['reference_exact_match'] for r in group),
                       'reencoding_changed_tokens': sum(r['reencoding_changed_tokens'] for r in generated),
                       'status_text_counts': dict(Counter(r.get('status_text') for r in generated))}
            for field in ('mean_entropy_nats', 'sum_entropy_nats', 'raw_green_fraction', 'text_green_fraction',
                          'text_tokens', 'gate_open_fraction', 'effective_bias_fraction'):
                values = [r[field] for r in generated if r[field] is not None]
                summary[field] = mean(values) if values else None
            summaries.append(summary)
    if 'no_watermark' not in by_method:
        raise ValueError('Need an unwatermarked paired control')
    baseline = by_method['no_watermark']
    changes = []
    for method, rows in by_method.items():
        if rows.keys() != baseline.keys():
            raise ValueError('Paired sample coverage differs')
        if method == 'no_watermark':
            continue
        for level in ('strong', 'medium', 'weak'):
            ids = [sid for sid, row in baseline.items() if row['constraint_level'] == level]
            changes.append({'method':method, 'constraint_level':level, 'paired_inputs':len(ids),
                'changed_texts':sum(rows[sid].get('output_text') != baseline[sid].get('output_text') for sid in ids),
                'both_semantically_correct':sum(rows[sid].get('semantic_correct') is True and baseline[sid].get('semantic_correct') is True for sid in ids)})
    return {'data_directory':common['data_directory'], 'development_only':True, 'runs':[d.name for d in directories],
            'independent_inputs':len({s['input_id'] for s in samples}), 'watermark':watermark.descriptor,
            'entropy_thresholds':{m['config']['method']:m['config']['entropy_threshold'] for m in manifests},
            'checked_grammar_steps':grammar_steps, 'token_text_decode_passed':True,
            'summary':summaries, 'paired_changes':changes, 'samples':details,
            'limitations':['One seed, ten independent inputs, one schema family; descriptive development results only.',
                           'Nominal alias counts do not guarantee higher measured entropy.',
                           'Green fractions are uncalibrated diagnostics; no TPR/FPR or detector superiority claim.',
                           'Gating threshold is a wiring-test setting, not calibrated or selected for formal evaluation.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', nargs='+', type=Path, default=DEFAULT_RUNS)
    parser.add_argument('--watermark-key', default=PILOT_KEY)
    parser.add_argument('--output', type=Path, default=PROJECT_ROOT / 'reports/development-v1-comparison.json')
    args = parser.parse_args()
    report = inspect(args.runs, args.watermark_key)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('samples','watermark')}, indent=2))
