# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""VM: server config for edge0-strata serve/server.py = the vendor's edge0-infer launch template
(edge0-strata/edge0/models/edge0-145b.json at commit 2843f8a: q3k, du=q8, ple-io direct, max-context 131072, int8 KV,
--spec 4 --mtp) with absolute paths, plus "parallel": N (opt-in batch slots) when N >= 2."""
import json, sys
M = '/content/models/e145'; S = '/content/edge0/edge0-strata'; par = int(sys.argv[1]); out = sys.argv[2]
cfg = {
    "exe": f"{S}/build/strata",
    "args": ["--pack", M, "--native", f"{M}/model-skeleton.gguf", "--native-dense-gguf", f"{M}/model-skeleton.gguf",
             "--ple-gguf", f"{M}/ple-fp8.gguf", "--ple-io", "direct", "--expert-profile", f"{M}/profile.bin",
             "--expert-cache", "auto", "--prefill", "auto", "--spec", "4", "--spec-min-p", "0.5", "--mtp", f"{M}/mtp",
             "--max-context", "131072", "--kv", "int8"],
    "cwd": S, "tokenizer": f"{M}/tokenizer", "model_name": "edge0-145b-q3k", "log": "/content/serve_engine.log",
    "port": 8094, "gpu": 0, "gpus_asked": True,
    "env": {"STRATA_LATENT_A": f"{M}/experts.bin", "STRATA_LATENT_LABELS": f"{M}/labels.bin",
            "STRATA_LATENT_DENSE": f"{M}/latent_dense_q8.bin", "STRATA_LATENT_DENSE_FMT": "8", "STRATA_EMBED_VRAM": "1",
            "STRATA_LATENT_FUSED": "1", "STRATA_LATENT_FUSED_DU": "1", "STRATA_LATENT_U_GPU": "1",
            "STRATA_LAT_FUSED_Q3K": "1"},
}
if par >= 2:
    cfg["parallel"] = par
json.dump(cfg, open(out, 'w'), indent=1)
print('config', out, 'parallel', par)
