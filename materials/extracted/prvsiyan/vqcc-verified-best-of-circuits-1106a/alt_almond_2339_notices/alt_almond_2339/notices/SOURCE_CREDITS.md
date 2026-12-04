## 8. Credits, Lineage, and Open-Source Licences

This notebook and all Almond Labs circuit/compiler contributions in it are released under the **Apache License 2.0**.

### Direct Upstream Releases & Original Builder Lineage (Apache-2.0)
- **Syed Asad Ali** (original generator builder, Apache-2.0 Section 4(d)), Kaggle dataset `syed3000/vqcc-own-circuit-portfolio` (working with AI agents GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2, and Opus 5.5, with Claude Science supporting the research): original builder of the inverse-square-root generator, the DQI decoder generator (v12+), and the chemistry loader compiler (`NOTICE` carried in full in `/kaggle/working/NOTICE` and `/kaggle/working/NOTICE.txt`).
- **Danish Ali / team ThemBones**, Kaggle notebook `danishlynxthembones/gift-from-thembones-vqcc-31-67924` (v3) and companion datasets `danishlynxthembones/vqcc-thembones-milestone-set` and `danishlynxthembones/vqcc-thembones-milestone-generators` (*"Copyright 2026 team ThemBones. Licensed under the Apache License, Version 2.0."*).
- **`prvsiyan`**, Kaggle notebook `prvsiyan/verifier-guided-quantum-circuit-optimization` and Apache-2.0 tools/weights in `prvsiyan/vqcc-verified-best-of-circuits-1106a` (`code/v31/refit_grg.py`, `alt_v31/`, and `alt_almond/`).

### Per-Task Upstream Lineage (Apache-2.0)
- **`invsqrt`:**
  - **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0, working with AI agents GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2, Opus 5.5, and Claude Science): Family C in-place root, freed-wire quotient signs, and cyclic rotation routing.
  - **James Barlow (`manwithacat`)**, *VQCC Hedge Wizardry Notebook*: HW-26 (measure-out) and HW-27 (measure-first) rewrites.
  - Prior art credited upstream: **boristown** (`qccscope` duplicate-Toffoli deletion), **jeffemerson** (AND merge), **asteriospanoras** and **hayatohikawa** (LP rotation angle re-solve).
- **`dqi` (Syndrome Decoder):**
  - **Atakan Aldemir** and co-credited authors (**Syed Asad Ali**, **Lera / `marculera`**, **`qwertykeypadapple`**, **`manwithacat`**), `atakanaldemir/qcc-c44-five-helper-release-sources` (Apache-2.0), descending from **SomeJoint / Agniv Banerjee** (892-qubit decoder), **Ali Haydar Ozdag / `yoyobar`** (carry & cache reuse), **Craig Gidney** (temporary-AND uncompute), and **Busya PRIME / Ahmed Berat Ozer** (product caching).
  - **James Day (`jday96314`)**, `github.com/jday96314/QuantumAI-archive` (Apache-2.0).
  - **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0): projective finish and CRT closing.
  - Public mathematics: flip graphs (Kauers & Moosbauer, arXiv:2212.01175; Arai, Ichikawa & Hukushima, arXiv:2312.17094) and Toom-Cook interpolation.
- **`dfthcsos` (Chemistry):**
  - **Danish Ali / team ThemBones**, `(9, 127, 46)` 7-bit wired DF-THC table and loader compiler (`vqcc-thembones-milestone-generators`, Apache-2.0).
  - **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0): 68-AND high-cache loader form and sector closure.
  - **Lera (`marculera`)**, `marculera/dfthc-compact-pipeline` (Apache-2.0), and public loader notebooks of **Lera** and **maoxin**.
  - Channel-gauge & weight-refit prior art: **`prvsiyan`**, **Kirill Tymchishin**, **Alex Chilton**, **Agniv Banerjee (`SomeJoint`)**, **Isabe11aM00re**, **Heliosli**, **ertuu / `ozertuu`**, and **James Barlow (`manwithacat`)** (HW-03/HW-04).
  - Public mathematics: L. Lovasz's randomized algebraic matroid-parity test; Hellmann-Feynman & reduced-gradient manifold optimization.
- **Competition Platform & Verifiers:**
  - **Google Quantum AI**: **`kickmix`**, the official task verifiers, Starter Kit, and Khattar et al. (arXiv:2610.23832), read directly from the attached competition input and not redistributed.

---

> **Thank you for reading!** If you enjoyed the circuit walkthroughs or use any of these components, please support our open quantum research at **Almond Labs** (https://almond.org) and follow us on X at **[@almondquantum](https://x.com/almondquantum)** and **[@alt_v0rtex](https://x.com/alt_v0rtex)** as we launch **`Strata`** and grow the open quantum computing community across **APAC** and beyond.