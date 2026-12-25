from pathlib import Path
import json
r=json.loads(Path(__file__).with_name('measures.json').read_text())
s=r['qwen4_35b_a3b_real_shard1_zqfs']
assert not r['qwen4_57b_full_qlora']['attempted']
assert s['tensors_roundtrip_verified']==s['tensors_quantized']==6
t=r['telemetry']
u=r['track3_zq5_mtp_vs_linear']
b=s['zqfs_bytes']*8/s['total_params_quantized']
a=t['nvidia_smi_median_ms']/t['nvml_median_ms']
c=u['zq5_mtp_tokens_per_step']/u['linear_mtp_tokens_per_step']
assert abs(b-s['effective_bits_per_weight'])<.005 and abs(a-t['telemetry_speedup_x'])<.01
assert abs(c-u['token_acceptance_gain_x'])<.002
print(json.dumps({'sample_bpw':b,'telemetry_ratio':a,'accepted_tokens_ratio':c,
                  'three_quints_states':5**3,'byte_states':2**8},indent=2))
