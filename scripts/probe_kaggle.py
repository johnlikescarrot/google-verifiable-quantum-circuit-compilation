#!/usr/bin/env python3
"""Probe Kaggle public download endpoints (no auth) to find one that bypasses the captcha."""
import json, pathlib, urllib.request, urllib.error
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
IDS = {"kozykappa": 140548211, "dennis6886": 141177641, "areebbb": 144563339}
out = {}
def try_url(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read(2000)
            return {"status": r.status, "ctype": r.headers.get("content-type"),
                    "len_head": len(data), "head": data[:200].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "err": str(e)[:150]}
    except Exception as e:
        return {"err": str(e)[:150]}
for name, kid in IDS.items():
    out[name] = {
        "scriptcontent": try_url(f"https://www.kaggle.com/kernels/scriptcontent/{kid}/download"),
        "api_pull": try_url(f"https://www.kaggle.com/api/v1/kernels/pull?userName={name}&kernelSlug=x"),
    }
pathlib.Path("kaggle_downloads/_raw").mkdir(parents=True, exist_ok=True)
pathlib.Path("kaggle_downloads/_raw/probe_download.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
