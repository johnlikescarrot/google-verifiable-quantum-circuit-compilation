
# %% [markdown] (cell 0)
# <div style="background:#EAF4F5;border:1px solid #B9D3DC;border-radius:18px;padding:30px 29px 32px;font:14px/1.66 Arial,sans-serif;color:#173C4B;box-sizing:border-box"><div style="font-size:11px;letter-spacing:2px;font-weight:800;color:#267B75">DVORKIN RESEARCH &nbsp;/&nbsp; GOOGLE QUANTUM AI &nbsp;/&nbsp; ONE QUANTUM FACTORY · THREE COMPUTATIONAL TASKS</div><h1 style="font:850 37px/1.15 Arial,sans-serif;color:#173C4B;margin:14px 0 12px">⚛ The Price of a Qubit</h1><p style="font-size:17px;line-height:1.58;color:#365766;margin:6px 0 22px">One quantum factory, three very different resource bills. Why can using <b>fewer qubits</b> matter more than saving gates? Explore Google's reference circuits, three resource formulas and the measured trade-offs.</p><div style="display:flex;gap:11px;flex-wrap:wrap"><div style="flex:1;min-width:125px;background:white;border:1px solid #D0D6E3;border-radius:12px;padding:15px 17px"><div style="font-size:28px;font-weight:850;color:#505E9F">37 Q</div><div style="font-size:10px;color:#42626E;letter-spacing:1px;font-weight:800">INVSQRT</div></div><div style="flex:1;min-width:125px;background:white;border:1px solid #E1D8C9;border-radius:12px;padding:15px 17px"><div style="font-size:28px;font-weight:850;color:#906420">03</div><div style="font-size:10px;color:#42626E;letter-spacing:1px;font-weight:800">QUANTUM BENCHMARKS</div></div></div></div>

# %% [markdown] (cell 1)
# <a id="research-map"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">Research Map</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452;margin:0 0 15px">Follow the research from scientific sources to measured circuits, the scoring equations and the open frontier.</p><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px"><a href="#reading-room" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">READING ROOM</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Six foundational publications</span></a><a href="#score-evolution" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">EVOLUTION</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Twelve measured architectural milestones</span></a><a href="#factory" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">ONE STORY</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">A quantum factory and the price of work</span></a><a href="#act-one" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">PART I</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Measure real reference circuits</span></a><a href="#act-two" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">PART II</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Understand the verifier’s price</span></a><a href="#act-three" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">PART III</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Shorter Chemistry loaders</span></a><a href="#beyond-reproduction" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">ORIGINAL RESEARCH</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Beyond reproduction · constrained weight refinement</span></a><a href="#credits" style="display:block;min-width:0;box-sizing:border-box;padding:14px 15px;text-decoration:none;border-radius:10px;background:#FFFFFF;border:1px solid #BCD4DC;color:#244452"><span style="display:block;font:800 10px/1.4 Arial;letter-spacing:1.1px;color:#157C74">CREDITS</span><span style="display:block;margin-top:6px;font:700 13px/1.45 Arial">Datasets · Notebooks · Contributors</span></a></div>
# </div>

# %% [markdown] (cell 2)
# <a id="reading-room"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">The Reading Room · Six Scientific Sources</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;"><em style="color:inherit!important;">The papers explain the algorithms. The competition’s reference circuits and official verifiers provide the measurements.</em></p>
# <div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:12px;padding:12px;margin:16px 0 10px;font-family:Arial,sans-serif;box-sizing:border-box"><div style="color:#356071;font-size:11px;letter-spacing:1.3px;font-weight:800;padding:4px 5px 11px">SIX SOURCES / ONE RESEARCH QUESTION</div><div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-left:4px solid #75E6D2;border-radius:9px;padding:14px 16px;margin:8px 2px;box-sizing:border-box">
# <div style="font-size:10px;letter-spacing:1.2px;color:#197C75;font-weight:800">SOURCE 01</div>
# <div style="font-size:14px;line-height:1.55;color:#244452;font-weight:750;margin:5px 0 6px;overflow-wrap:anywhere"><a href="https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview" style="color:#0F7C79;text-decoration:underline;color:#137B77;text-decoration:underline;font-weight:700;overflow-wrap:anywhere">Google Quantum AI — Competition &amp; evaluation</a></div>
# <div style="font-size:12px;line-height:1.6;color:#244452">Official challenge rules, benchmarks and submission instructions</div>
# </div><div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-left:4px solid #E7C98B;border-radius:9px;padding:14px 16px;margin:8px 2px;box-sizing:border-box">
# <div style="font-size:10px;letter-spacing:1.2px;color:#197C75;font-weight:800">SOURCE 02</div>
# <div style="font-size:14px;line-height:1.55;color:#244452;font-weight:750;margin:5px 0 6px;overflow-wrap:anywhere"><a href="https://arxiv.org/abs/2610.23832" style="color:#0F7C79;text-decoration:underline;color:#137B77;text-decoration:underline;font-weight:700;overflow-wrap:anywhere">Khattar et al. (2026) — <em style="color:inherit!important;">Leveraging verifiable structure in quantum circuits to find more efficient compilations with agentic AI</em></a></div>
# <div style="font-size:12px;line-height:1.6;color:#244452">Main research paper connecting all three tasks to classically verifiable circuit structure</div>
# </div><div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-left:4px solid #75E6D2;border-radius:9px;padding:14px 16px;margin:8px 2px;box-sizing:border-box">
# <div style="font-size:10px;letter-spacing:1.2px;color:#197C75;font-weight:800">SOURCE 03</div>
# <div style="font-size:14px;line-height:1.55;color:#244452;font-weight:750;margin:5px 0 6px;overflow-wrap:anywhere"><a href="https://github.com/quantumlib/Qualtran/tree/main/kickmix" style="color:#0F7C79;text-decoration:underline;color:#137B77;text-decoration:underline;font-weight:700;overflow-wrap:anywhere">Qualtran / kickmix — Official open-source implementation</a></div>
# <div style="font-size:12px;line-height:1.6;color:#244452">Library behind <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">.kmb</code> circuit generation and resource inspection</div>
# </div><div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-left:4px solid #E7C98B;border-radius:9px;padding:14px 16px;margin:8px 2px;box-sizing:border-box">
# <div style="font-size:10px;letter-spacing:1.2px;color:#197C75;font-weight:800">SOURCE 04</div>
# <div style="font-size:14px;line-height:1.55;color:#244452;font-weight:750;margin:5px 0 6px;overflow-wrap:anywhere"><a href="https://arxiv.org/abs/2308.12352" style="color:#0F7C79;text-decoration:underline;color:#137B77;text-decoration:underline;font-weight:700;overflow-wrap:anywhere">Rubin et al. (2023) — <em style="color:inherit!important;">Quantum computation of stopping power for inertial fusion target design</em></a></div>
# <div style="font-size:12px;line-height:1.6;color:#244452">Why inverse-square-root phase arithmetic matters for fusion-related simulation</div>
# </div><div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-left:4px solid #75E6D2;border-radius:9px;padding:14px 16px;margin:8px 2px;box-sizing:border-box">
# <div style="font-size:10px;letter-spacing:1.2px;color:#197C75;font-weight:800">SOURCE 05</div>
# <div style="font-size:14px;line-height:1.55;color:#244452;font-weight:750;margin:5px 0 6px;overflow-wrap:anywhere"><a href="https://arxiv.org/abs/2408.08292" style="color:#0F7C79;text-decoration:underline;color:#137B77;text-decoration:underline;font-weight:700;overflow-wrap:anywhere">Jordan et al. (2024) — <em style="color:inherit!important;">Optimization by Decoded Quantum Interferometry</em></a></div>
# <div style="font-size:12px;line-height:1.6;color:#244452">Where the DQI benchmark comes from and how decoding connects to optimization</div>
# </div><div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-left:4px solid #E7C98B;border-radius:9px;padding:14px 16px;margin:8px 2px;box-sizing:border-box">
# <div style="font-size:10px;letter-spacing:1.2px;color:#197C75;font-weight:800">SOURCE 06</div>
# <div style="font-size:14px;line-height:1.55;color:#244452;font-weight:750;margin:5px 0 6px;overflow-wrap:anywhere"><a href="https://arxiv.org/abs/2510.10967" style="color:#0F7C79;text-decoration:underline;color:#137B77;text-decoration:underline;font-weight:700;overflow-wrap:anywhere">Khattar et al. (2025) — <em style="color:inherit!important;">Verifiable Quantum Advantage via Optimized DQI Circuits</em></a></div>
# <div style="font-size:12px;line-height:1.6;color:#244452">Technical background for reversible Reed–Solomon decoding and efficient circuits</div>
# </div></div>
# <hr />
# 
# 
# </div>

# %% [markdown] (cell 3)
# <a id="score-evolution"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">Evolution · What Actually Reduced the Cost</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">A quantum circuit does not become cheaper simply by using fewer gates. In some designs, <b>recomputing</b> a temporary value allows qubits to be released earlier. These <b>12 traced milestones</b> track both width and costly work across all three tasks.</p><div style="overflow-x:auto;margin-top:17px;border-radius:10px;border:1px solid #BCD4DC"><table style="width:100%;border-collapse:collapse;min-width:840px;font:12px/1.4 Arial,sans-serif;background:#FFFFFF;color:#244452"><thead><tr><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">Score</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">InVSQRT Q</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">InVSQRT Toffoli-equiv.</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">DQI Q</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">DQI mean Toffoli</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">Chemistry Q</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800">Chemistry Toffoli</th></tr></thead><tbody><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#FFFFFF">22.009× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">63</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">1,644</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">883</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">467,790</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">431</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">17,330</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#F6FAFB">22.7003× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">63</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">1,629.6</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">889</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">440,564</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">430</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">16,306</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#FFFFFF">23.0308× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">62</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">1,629.1</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">889</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">433,785</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">430</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">16,266</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#F6FAFB">24.4325× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">62</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">1,594.3</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">891</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">396,921</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">428</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">15,629</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#FFFFFF">24.7978× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">62</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">1,579.4</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">891</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">396,905</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">427</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">15,181</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#F6FAFB">25.44954× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">62</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">1,509.0</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">892</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">392,016</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">427</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">14,840</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#FFFFFF">27.00209× <span style="font-size:10px;color:#647A84">Public</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">46</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">1,742.7</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">889</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">383,156</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">427</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">14,810</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#F6FAFB">28.24396× <span style="font-size:10px;color:#647A84">Public</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">44</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">1,689.5</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">890</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">365,739</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">427</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">14,706</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#FFFFFF">31.69052× <span style="font-size:10px;color:#647A84">Public</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">39</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">1,616.3</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">901</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">343,965</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">405</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#FFFFFF">13,430</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#F6FAFB">32.30740× <span style="font-size:10px;color:#647A84">Public</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">39</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">1,616.3</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">889</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">333,238</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">405</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#F6FAFB">13,436</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:800;background:#E8F7F2">33.14394× <span style="font-size:10px;color:#647A84">Public</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#E8F7F2">37</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#E8F7F2">1,646.7</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#E8F7F2">900</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#E8F7F2">316,131</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#E8F7F2">405</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:right;font-weight:500;background:#E8F7F2">13,244</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:800">33.17033× <span style="font-size:10px;color:#647A84">GM</span></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:500">37</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:500">1,646.7</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:500">900</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:500">316,131</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:500">405</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#E8F7F2;text-align:right;font-weight:500">13,214</td></tr></tbody></table></div><div style="margin:14px 0 0"><b>What changed after that?</b><ul style="padding-left:20px;margin:6px 0 0"><li><b>DQI:</b> reorganized finite-field arithmetic reduced expensive operations; some wider layouts were still cheaper.</li><li><b>Chemistry:</b> more efficient ANGLE loaders and factorization reduced Toffoli counts while the physical normalization also mattered.</li><li><b>InVSQRT:</b> the move from 39 to 37 qubits highlighted the importance of reversible workspace scheduling.</li></ul></div>
# </div>

# %% [markdown] (cell 4)
# <a id="factory"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">One Quantum Factory · Three Ways to Pay for Computation</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">Imagine <b>one quantum factory with three workshops</b>. One computes a precise inverse-square-root phase. Another decodes a difficult message. A third prepares the operations needed to simulate a molecule.</p><p style="color:#244452!important">All three workshops must deliver the right answer. But their costs differ: some need more working space, some perform more expensive operations, and even an apparently harmless shortcut can change the output.</p><p style="color:#244452!important">You are the efficiency engineer. <b>Make the production line cheaper without changing what it computes.</b></p><div style="background:#FFFFFF;border:1px solid #BCD4DC;border-radius:12px;padding:10px 13px;margin-top:16px"><table style="width:100%;border-collapse:collapse;font:13px/1.55 Arial,sans-serif;color:#244452"><thead><tr><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left">Inside the factory</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left">In quantum compilation</th></tr></thead><tbody><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">The quantum factory</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">A quantum circuit or subroutine</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">Machines and production-floor space</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Logical qubits</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">Steps on the production line</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Quantum gates and instructions</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">Expensive production steps</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Toffoli-like and other costly non-Clifford operations</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">Temporary workstations</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Ancilla and temporary qubits</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">Independent quality inspector</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Official verifier</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;width:44%">The bill for a production run</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">The task-specific cost function</td></tr></tbody></table></div><div style="margin:10px 0;color:#42606B;font-size:13px;line-height:1.6"><b>The central lesson:</b> a large circuit file, a long instruction list and the official computation cost are three different quantities. I will measure them rather than confuse them.</div>
# </div>

# %% [markdown] (cell 5)
# <a id="act-one"></a>
# 
# # <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 24px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">PART I · Exploring the Reference Quantum Circuits</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-24px 0 18px;overflow-wrap:anywhere">
# <div style="font-weight:750;font-size:20px;color:#244452">From instruments to evidence</div><div style="margin-top:8px;color:#244452;font-size:13px">Inspect the supplied files, measure reference circuits, and follow the structure of their resource costs.</div>
# 
# </div>

# %% [markdown] (cell 6)
# <a id="eda-factory"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">01 · Open the Factory: Reference Circuits and Tools</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">My starting point is Google's <strong style="color:inherit!important;">reference circuit package</strong> and the <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">kickmix</code> resource inspector. I explore the reference files first, then assemble the optimized portfolio in Part III.</p>
# <p style="color:#244452!important;">Figures use static PNG exports so they stay readable in the published Kaggle notebook.</p>
# 
# 
# </div>

# %% [code] (cell 7)

from pathlib import Path
from collections import deque
import ast, math, sys
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from IPython.display import display, Markdown
import matplotlib.pyplot as plt


INK = '#EEF8FF'
MUTED = '#B0C6DD'
NAVY = '#7AA9FF'
TEAL = '#35E1D2'
GOLD = '#FFCF79'
CORAL = '#FF7899'
PURPLE = '#A69AFF'
BG = '#0C1C33'
PANEL = '#10243F'


def finish(fig, height=450, legend=False):
    
    fig.update_layout(
        template='plotly_dark', height=height,
        paper_bgcolor=BG, plot_bgcolor=PANEL,
        font=dict(family='Arial, sans-serif', color=INK, size=13),
        title_font=dict(size=20, color='#F5FCFF'),
        margin=dict(l=55, r=38, t=83, b=60),
        showlegend=legend,
        legend=dict(bgcolor='rgba(12,28,51,.85)',bordercolor='#355570',borderwidth=1),
        hoverlabel=dict(bgcolor='#203956', font=dict(size=12,color=INK)),
        coloraxis_colorbar=dict(tickfont=dict(color=INK),title_font=dict(color=INK)),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor='#456783',
                     tickfont=dict(color=MUTED),title_font=dict(color=INK))
    fig.update_yaxes(gridcolor='#29415B', zeroline=False, linecolor='#456783',
                     tickfont=dict(color=MUTED),title_font=dict(color=INK))
    return fig

matches = list(Path('/kaggle/input').rglob('invsqrt.kmb'))
if not matches:
    raise FileNotFoundError(
        'Competition input not found. Use Add Input → competition data: '
        'google-verifiable-quantum-circuit-compilation.'
    )

root = next((p.parent.parent for p in matches
             if (p.parent.parent / 'kickmix' / 'kickmix.so').is_file()), None)
if root is None:
    raise FileNotFoundError('Found invsqrt.kmb, but not kickmix/kickmix.so in its dataset root.')

sys.path.insert(0, str(root / 'kickmix'))
import kickmix as km

print('✅ Competition root:', root)
print('✅ kickmix loaded:', getattr(km, '__file__', '(module loaded)'))
print('✅ Offline PNG charts enabled · original reference EDA · no full verifier')



import numpy as _dv_np
import matplotlib.pyplot as _dv_plt
from matplotlib.ticker import MaxNLocator as _dv_MaxNLocator

def _dv_plotly_png(fig):
    traces = list(fig.data)
    layout = fig.layout
    title = getattr(getattr(layout, 'title', None), 'text', '') or 'Quantum circuit evidence'
    title = str(title).replace('<br>',' · ').replace('<b>','').replace('</b>','')
    xname = getattr(getattr(layout,'xaxis',None),'title',None)
    xname = getattr(xname,'text', '') or ''
    yname = getattr(getattr(layout,'yaxis',None),'title',None)
    yname = getattr(yname,'text', '') or ''
    types = {str(getattr(tr,'type','scatter')) for tr in traces}
    height = min(7.6,max(4.5,float(getattr(layout,'height',450) or 450)/100))
    def color(tr, j):
        palette=('#4ED8CD','#F8C678','#99ADFF','#EC90AE','#91E0AC')
        marker=getattr(tr,'marker',None)
        line=getattr(tr,'line',None)
        v=getattr(marker,'color',None) if marker is not None else None
        if isinstance(v,str) and v.startswith(('#','rgb','hsl')):return v
        v=getattr(line,'color',None) if line is not None else None
        if isinstance(v,str) and v.startswith(('#','rgb','hsl')):return v
        return palette[j%len(palette)]
    def to_num(values):
        if values is None:return _dv_np.array([])
        return _dv_np.asarray(values)
    with _dv_plt.rc_context({'font.family':'DejaVu Sans','font.size':11,'axes.unicode_minus':False}):
        fig2,ax=_dv_plt.subplots(figsize=(11.8,height),facecolor='#0C1C33')
        ax.set_facecolor('#10243F')
        for spine in ax.spines.values():spine.set_color('#3E607A')
        ax.tick_params(colors='#C1D5E4',labelsize=10)
        ax.set_title(title,loc='left',color='#F5FCFF',fontweight='bold',pad=20,fontsize=15)
        if xname:ax.set_xlabel(str(xname),color='#DDEEF8',labelpad=10)
        if yname:ax.set_ylabel(str(yname),color='#DDEEF8',labelpad=10)
        ax.grid(color='#426079',alpha=.21,zorder=0)
        if 'heatmap' in types:
            tr=next(t for t in traces if str(t.type)=='heatmap')
            z=_dv_np.asarray(tr.z,dtype=float)
            im=ax.imshow(z,origin='lower',aspect='auto',cmap='YlGnBu',interpolation='nearest',zorder=2)
            xx=list(tr.x) if tr.x is not None else list(range(z.shape[1]))
            yy=list(tr.y) if tr.y is not None else list(range(z.shape[0]))
            ax.set_xticks(range(len(xx)));ax.set_xticklabels([str(x) for x in xx],rotation=0)
            ax.set_yticks(range(len(yy)));ax.set_yticklabels([str(x) for x in yy])
            cb=fig2.colorbar(im,ax=ax,pad=.02,shrink=.82);cb.ax.tick_params(colors='#DDEEF8')
        elif 'histogram' in types:
            for j,tr in enumerate(traces):
                vals=_dv_np.asarray(tr.x if tr.x is not None else tr.y,dtype=float)
                vals=vals[_dv_np.isfinite(vals)]
                if len(vals): ax.hist(vals,bins=min(70,max(12,int(_dv_np.sqrt(len(vals))/2))),color=color(tr,j),alpha=.56,label=str(tr.name or f'Series {j+1}'),zorder=3)
        else:
            for j,tr in enumerate(traces):
                typ=str(tr.type)
                xs=to_num(tr.x); ys=to_num(tr.y)
                if typ=='bar':
                    ori=getattr(tr,'orientation','v') or 'v'
                    if ori=='h':
                        ax.barh([str(y) for y in ys],xs.astype(float),height=.65,color=color(tr,j),alpha=.9,label=str(tr.name or ''),zorder=3)
                    else:
                        if len(xs)==len(ys):
                            if len(traces)>1:
                                
                                numx=_dv_np.asarray(xs)
                                if _dv_np.issubdtype(numx.dtype,_dv_np.number):
                                    offs=(j-(len(traces)-1)/2)*(.78/len(traces))
                                    ax.bar(numx.astype(float)+offs,ys.astype(float),width=.78/len(traces),color=color(tr,j),alpha=.95,label=str(tr.name or ''),zorder=3)
                                else:ax.bar([str(x) for x in xs],ys.astype(float),width=.70,color=color(tr,j),alpha=.65,label=str(tr.name or ''),zorder=3)
                            else:ax.bar([str(x) for x in xs],ys.astype(float),width=.72,color=color(tr,j),alpha=.9,zorder=3)
                elif typ=='scatter':
                    mode=str(tr.mode or 'markers')
                    label=str(tr.name or '')
                    if 'lines' in mode:
                        
                        valsx=[float(x) if x is not None else _dv_np.nan for x in xs]
                        valsy=[float(y) if y is not None else _dv_np.nan for y in ys]
                        ax.plot(valsx,valsy,linewidth=float(getattr(getattr(tr,'line',None),'width',2) or 2),color=color(tr,j),alpha=.9,label=label,zorder=3)
                    if 'markers' in mode:
                        valsx=_dv_np.asarray(xs,dtype=float);valsy=_dv_np.asarray(ys,dtype=float)
                        m=getattr(tr,'marker',None); rawsize=getattr(m,'size',None) if m is not None else None
                        try:
                            if rawsize is None:size=30
                            elif isinstance(rawsize,(int,float)):size=max(10,min(float(rawsize)*3,180))
                            else:size=_dv_np.clip(_dv_np.asarray(rawsize,dtype=float)*2.4,12,200)
                        except Exception:size=30
                        ax.scatter(valsx,valsy,s=size,c=color(tr,j),alpha=.87,edgecolors='#0C1C33',linewidths=.3,label=label if 'lines' not in mode else None,zorder=4)
                        rawtext=tr.text
                        if rawtext is not None and len(valsx)<16:
                            for x,y,t in zip(valsx,valsy,rawtext):
                                ax.annotate(str(t)[:21],(x,y),xytext=(4,5),textcoords='offset points',color='#EAF6FF',fontsize=8)
        xax=getattr(layout,'xaxis',None);yax=getattr(layout,'yaxis',None)
        if xax is not None and getattr(xax,'type',None)=='log':ax.set_xscale('log')
        if yax is not None and getattr(yax,'type',None)=='log':ax.set_yscale('log')
        ax.set_axisbelow(True)
        handles,labels=ax.get_legend_handles_labels()
        pairs=[(h,l) for h,l in zip(handles,labels) if l and not l.startswith('_')]
        if pairs and len(pairs)<12:
            leg=ax.legend(*(zip(*pairs)),loc='best',framealpha=.12,fontsize=9)
            for t in leg.get_texts():t.set_color('#EFF7FF')
        fig2.tight_layout(pad=2.2)
        _dv_plt.show()
        _dv_plt.close(fig2)


class _DV_PlotlySurface:
    def __init__(self,source): self._fig=source
    def show(self,*args,**kwargs):return _dv_plotly_png(self._fig)

_DV_original_finish = finish
def finish(fig, height=450, legend=False):
    return _DV_PlotlySurface(_DV_original_finish(fig, height, legend))


# %% [markdown] (cell 8)
# <a id="eda-inventory"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">02 · Factory Inventory: What Files Are Available?</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">A normal Kaggle EDA begins with rows, columns, and missing values. Here the <em style="color:inherit!important;">units of analysis</em> are files, circuits, registers, and numerical arrays.</p>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Why file size matters:</strong> it indicates how difficult a baseline is to distribute or inspect. <strong style="color:inherit!important;">Why it is not the leaderboard cost:</strong> compressed bytes are not the number of executed gates, and different benchmarks price resources differently.</p>
# 
# 
# </div>

# %% [code] (cell 9)
all_files = sorted(p for p in root.rglob('*') if p.is_file())
files_df = pd.DataFrame([
    {'File': str(p.relative_to(root)),
     'Family': p.relative_to(root).parts[0],
     'Type': p.suffix.lower() or '(none)',
     'MiB': p.stat().st_size / 2**20}
    for p in all_files
])
print(f'📁 {len(files_df)} files | {files_df.MiB.sum():,.1f} MiB total')
display(files_df.groupby('Family', as_index=False)
        .agg(Files=('File', 'size'), Size_MiB=('MiB', 'sum'))
        .sort_values('Size_MiB', ascending=False).round(2))

top_files = files_df.nlargest(12, 'MiB').sort_values('MiB')
fig = px.bar(top_files, x='MiB', y='File', orientation='h',
             color='Family',
             color_discrete_sequence=[NAVY, TEAL, GOLD, PURPLE],
             title='The factory inventory · 12 largest supplied files',
             labels={'MiB':'File size (MiB)', 'File':''})
fig.update_traces(hovertemplate='%{y}<br>%{x:.2f} MiB<extra></extra>')
finish(fig, 530, True).show()

# %% [markdown] (cell 10)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">🔍 Observation A · A giant file is not automatically an expensive computation</strong>
# In the reference package inspected for this study, <strong style="color:inherit!important;"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">dqi.kmb</code> occupies roughly 845 MiB</strong>, while <strong style="color:inherit!important;"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">invsqrt.kmb</code> is only about 0.55 MiB</strong>. This makes DQI the dominant <em style="color:inherit!important;">disk-size</em> item — not necessarily the dominant cost in the official score.</p>
# 
# </div>

# %% [markdown] (cell 11)
# <a id="eda-xray"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">03 · Circuit X-Ray: Gates and Resources</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">The first job is to measure the <strong style="color:inherit!important;">reference</strong> <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">invsqrt</code> circuit and the <strong style="color:inherit!important;">ten</strong> chemistry <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">ANGLE_k</code> circuits. Each file is loaded one at a time, profiled, then released.</p>
# <p style="color:#244452!important;">Three categories matter:</p>
# <ul>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Qubits</strong> → the peak number of working qubits used by the circuit.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Instructions</strong> → raw number of serialized operations; <strong style="color:inherit!important;">not</strong> the cost metric.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Toffoli-like</strong> → an important class of expensive gates; still not the whole score.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Non-Clifford</strong> → gates outside the cheaper Clifford family.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">T-like / Z-power</strong> → phase-gate details, particularly relevant to <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">invsqrt</code>.</li>
# </ul>
# <p style="color:#244452!important;">The counts below are <strong style="color:inherit!important;">static circuit statistics</strong>. Executed per-shot counts and additional synthesis / heuristic terms may differ.</p>
# 
# 
# </div>

# %% [code] (cell 12)
source_dir = root / 'sample_submission'
angle_paths = sorted((source_dir / 'dfthcsos').glob('angle_k_*.kmb'),
    key=lambda p: int(p.stem.rsplit('_', 1)[-1]))
scan_paths = [source_dir / 'invsqrt.kmb'] + angle_paths


def stat_number(stats, name, default=np.nan):
    try:
        v = getattr(stats, name)
        if callable(v):
            v = v()
        return int(v)
    except (AttributeError, TypeError, ValueError):
        return default

circuit_records = []
for path in scan_paths:
    c = km.Circuit.from_file(str(path))
    s = c.operation_statistics()
    circuit_records.append({
        'Circuit': path.stem,
        'Family': 'Inverse square root' if path.stem == 'invsqrt' else 'ANGLE lookup',
        'Qubits': int(c.num_qubits),
        'Registers': int(c.num_registers),
        'Instructions': stat_number(s, 'num_instructions'),
        'Toffoli-like': stat_number(s, 'num_toffoli_like'),
        'Non-Clifford': stat_number(s, 'num_non_clifford'),
        'T-like': stat_number(s, 'num_t_like'),
        'File (MiB)': path.stat().st_size / 2**20,
    })
    del s, c

circuit_df = pd.DataFrame(circuit_records)
circuit_df['Toffoli / instruction'] = (
    circuit_df['Toffoli-like'] / circuit_df['Instructions']
)
print('📋 Reference circuit feature matrix (DQI binary intentionally excluded)')
display(circuit_df.round({'File (MiB)':3, 'Toffoli / instruction':4}))

# %% [code] (cell 13)
fig = px.scatter(
    circuit_df, x='Qubits', y='Toffoli-like',
    size='Instructions', color='Family', text='Circuit',
    size_max=43,
    color_discrete_map={'Inverse square root':CORAL, 'ANGLE lookup':TEAL},
    title='The machine room · Qubits vs expensive gates',
    labels={'Toffoli-like':'Static Toffoli-like operations', 'Qubits':'Logical qubits'},
    hover_data={'Instructions':':,', 'Registers':True,
                'File (MiB)':':.3f', 'Circuit':False}
)
fig.update_traces(textposition='top center', textfont_size=10)
finish(fig, 520, True).show()

# %% [markdown] (cell 14)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <blockquote style="border-left:4px solid #71DCCA;background:#FFFFFF;padding:12px 14px;margin:12px 0;color:#244452">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Factory insight.</strong> The ten ANGLE machines share a <strong style="color:inherit!important;">119-qubit / 3,974-Toffoli-like</strong> configuration, while the reference <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">invsqrt</code> machine uses <strong style="color:inherit!important;">260 qubits / 7,735 Toffoli-like</strong> operations. A smaller file can have a larger logical footprint and a larger expensive-gate count.</p>
# </blockquote>
# 
# </div>

# %% [markdown] (cell 15)
# <a id="eda-batches"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">04 · Ten ANGLE Lookup Batches</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">If every ANGLE circuit has the same qubit and Toffoli-like counts, are all the batches identical? <strong style="color:inherit!important;">No.</strong> Look at the total number of instructions.</p>
# 
# 
# </div>

# %% [code] (cell 16)
angles_df = circuit_df[circuit_df['Family']=='ANGLE lookup'].copy()
angles_df['Batch'] = angles_df['Circuit'].str.rsplit('_', n=1).str[-1].astype(int)
angles_df = angles_df.sort_values('Batch').reset_index(drop=True)
angles_df['Regime'] = np.where(angles_df['Batch'] < 4,
                               'Batches 0–3', 'Batches 4–9')

fig = px.bar(angles_df, x='Batch', y='Instructions', color='Regime',
             text='Instructions',
             color_discrete_map={'Batches 0–3':TEAL, 'Batches 4–9':GOLD},
             title='Ten production lines · Same Toffoli count, different instructions')
fig.update_traces(texttemplate='%{text:,.0f}', textposition='outside',
                  textfont_size=10)
fig.update_xaxes(tickmode='linear', dtick=1, title='ANGLE batch index')
fig.update_yaxes(range=[0, float(angles_df['Instructions'].max())*1.16],
                 title='Raw circuit instructions')
finish(fig, 470, True).show()

regime_df = (angles_df.groupby('Regime', as_index=False)
             .agg(Batches=('Batch','size'),
                  Mean_instructions=('Instructions','mean'),
                  Min_instructions=('Instructions','min'),
                  Max_instructions=('Instructions','max'),
                  Toffoli_like=('Toffoli-like','first'),
                  Qubits=('Qubits','first')))
display(regime_df.round(1))
print('Instruction range (max / min - 1):',
      f"{100*(angles_df.Instructions.max()/angles_df.Instructions.min()-1):.1f}%")

# %% [markdown] (cell 17)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Finding 02 · The same equipment, different workloads</strong>
# Across the ten reference ANGLE circuits, static Toffoli-like count and qubit footprint are <strong style="color:inherit!important;">constant</strong>, but the instruction count varies by about <strong style="color:inherit!important;">18% from smallest to largest</strong>.</p>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Hypothesis, not yet a causal finding:</strong> the different quantized angle distributions might influence the number of cheap / conditional operations. Let's inspect the underlying words before deciding <em style="color:inherit!important;">why</em> the circuits differ.</p>
# 
# </div>

# %% [markdown] (cell 18)
# <a id="eda-pantry"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">05 · Quantum Chemistry: Arrays and Factorization</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">The chemistry submission contains arrays rather than a training set. Think of these as <strong style="color:inherit!important;">ingredients and recipes</strong>, not rows with labels.</p>
# <div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:12px;padding:12px;margin:16px 0 10px;font-family:Arial,sans-serif;box-sizing:border-box"><div style="display:flex;gap:12px;flex-wrap:wrap;padding:4px 10px 10px;color:#17776F;font-size:11px;font-weight:800;letter-spacing:.5px"><div style="flex:1 1 190px;min-width:0;color:#17776F">Array</div><div style="flex:1 1 220px;min-width:0;color:#244452">Interpretation (high level)</div></div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">angle_words</code></div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Quantized angle lookup words loaded by ANGLE circuits</div>
# </div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">tree_edges</code></div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Connectivity for a rotation tree</div>
# </div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">U</code>, <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">W</code></div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Numerical factorization-related arrays</div>
# </div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">H2_I</code>, <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">H1_I</code>, <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px;background-color:#FFFFFF;color:#356071;padding:2px 5px;border-radius:4px">Hsym_lower</code></div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Additional supplied terms / auxiliary data</div>
# </div></div>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Important:</strong> a submitted numeric array is not automatically the source of truth for every metric. In particular, the chemistry verifier recovers angle words from the <strong style="color:inherit!important;">circuits</strong>; read its README to understand which submitted fields are used or ignored.</p>
# 
# 
# </div>

# %% [code] (cell 19)
npz_path = source_dir / 'dfthcsos' / 'submission.npz'
with np.load(npz_path, allow_pickle=False) as z:
    ingredients = {name: z[name].copy() for name in z.files}

array_info = []
for name, a in ingredients.items():
    array_info.append({
        'Ingredient': name,
        'Shape': str(a.shape),
        'Dtype': str(a.dtype),
        'Elements': a.size,
        'Min': float(np.min(a)),
        'Max': float(np.max(a)),
        'Zero share (%)': 100*float(np.mean(a==0))
    })
display(pd.DataFrame(array_info).round(3))

words = ingredients['angle_words'].astype(np.int64, copy=False)
edges = ingredients['tree_edges'].astype(np.int64, copy=False)
print(f'🍳 Angle words: {words.shape[0]:,} addresses × {words.shape[1]} rotations = {words.size:,} values')
print(f'🔢 Range: {words.min()}…{words.max()} | unique: {np.unique(words).size:,}')
print(f'🏙️ Tree: {edges.shape[0]} edges')

# %% [markdown] (cell 20)
# <a id="eda-bits"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">06 · Twelve Bits of Quantized Angles</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">An angle word is a quantized integer. I examine the activity of each bit position to discover regularities in the reference lookup tables.</p>
# <p style="color:#244452!important;">The analysis below covers all twelve bit positions and the 75 rotation columns distributed across ten ANGLE batches.</p>
# 
# 
# </div>

# %% [code] (cell 21)
BIT_WIDTH = 12  
bit_frequency = np.array([
    np.mean((words >> bit) & 1) * 100 for bit in range(BIT_WIDTH)
])
bit_df = pd.DataFrame({'Bit':np.arange(BIT_WIDTH), 'On (%)':bit_frequency})

fig = px.bar(bit_df, x='Bit', y='On (%)',
             color='On (%)', color_continuous_scale=[[0,TEAL],[1,GOLD]],
             title='The recipe bits · Fraction of words with bit = 1',
             text='On (%)')
fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
fig.add_hline(y=50, line_dash='dash', line_color='#9aa9b7',
              annotation_text='50% reference', annotation_position='top left')
fig.update_xaxes(tickmode='linear', dtick=1)
fig.update_yaxes(range=[0,65])
fig.update_layout(coloraxis_showscale=False)
finish(fig, 435).show()

# %% [markdown] (cell 22)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Observation C · Low bits are busy; the highest bits are less frequently set</strong>
# For the supplied baseline, bits 0–8 are set roughly half the time, while bits 10 and 11 are set <strong style="color:inherit!important;">only about 29%</strong> of the time.</p>
# <p style="color:#244452!important;">Does that mean two bits are redundant? <strong style="color:inherit!important;">No.</strong> Even rarely set bits can determine correctness. The verifier checks decoded angle words and numerical reconstruction; a simple change in precision can fail the official acceptance gates.</p>
# 
# </div>

# %% [markdown] (cell 23)
# <a id="eda-heatmap"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">07 · ANGLE Lookup Heatmap</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">The supplied sample uses <strong style="color:inherit!important;">8 rotation columns per batch</strong> (<code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">J = 8</code>), with the final batch containing three columns. This is the basis for the ten <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">angle_k_*.kmb</code> files.</p>
# <p style="color:#244452!important;">Let's look at the <strong style="color:inherit!important;">bit activity for each batch</strong>, rather than averaging all 298,200 numbers together.</p>
# 
# 
# </div>

# %% [code] (cell 24)
J = 8  
batches = [(k, words[:,k*J:min((k+1)*J,words.shape[1])])
           for k in range(math.ceil(words.shape[1]/J))]
if len(batches) != len(angle_paths):
    raise ValueError('The ANGLE batch count differs from baseline J=8; inspect scoring README.')

batch_rows, activity = [], []
for k, a in batches:
    high10 = 100 * np.mean((a >> 10) & 1)
    high11 = 100 * np.mean((a >> 11) & 1)
    activity.append([100*np.mean((a >> b)&1) for b in range(BIT_WIDTH)])
    batch_rows.append({
        'Batch':k, 'Columns':a.shape[1],
        'Mean word':float(a.mean()),
        'Median word':float(np.median(a)),
        'Unique words':int(np.unique(a).size),
        'Bit 10 (%)':high10,
        'Bit 11 (%)':high11,
        'Zero (%)':100*float(np.mean(a==0)),
    })
batch_df = pd.DataFrame(batch_rows)
display(batch_df.round(2))

fig = go.Figure(go.Heatmap(
    z=np.asarray(activity), x=[f'bit {i}' for i in range(BIT_WIDTH)],
    y=[f'ANGLE {i}' for i in range(len(activity))],
    colorscale=[[0, '#142741'],[0.35,'#236A81'],[0.68,TEAL],[1,GOLD]],
    zmin=0, zmax=60,
    colorbar=dict(title='% of ones'),
    hovertemplate='%{y} · %{x}<br>On: %{z:.2f}%<extra></extra>'
))
fig.update_yaxes(autorange='reversed')
fig.update_layout(title='The hidden recipe · Bit activity by ANGLE batch')
finish(fig, 490).show()

# %% [code] (cell 25)
joined = angles_df[['Batch','Instructions','Toffoli-like','Qubits']].merge(
    batch_df[['Batch','Mean word','Bit 11 (%)']], on='Batch', validate='one_to_one'
)
fig = px.scatter(
    joined, x='Mean word', y='Instructions',
    color='Bit 11 (%)', size='Bit 11 (%)', size_max=28,
    text='Batch',
    color_continuous_scale=[[0,TEAL],[1,GOLD]],
    title='Hypothesis map · Mean angle word vs circuit instructions',
    labels={'Mean word':'Mean encoded angle word',
            'Instructions':'Raw circuit instructions'}
)
fig.update_traces(textposition='top center')
finish(fig, 445).show()

# %% [markdown] (cell 26)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Finding 03 · Why the lookup words matter</strong>
# Early batches (0–2, and much of 3) occupy a narrow range of encoded words. Batches 4–9 span a broader range. <strong style="color:inherit!important;">Instruction count rises alongside that change</strong>, while static Toffoli-like counts remain constant.</p>
# <p style="color:#244452!important;">This raises a useful engineering question: which word-distribution patterns translate into <em style="color:inherit!important;">measured</em> savings when the lookup circuit is rebuilt? The generator and the official resource model provide the answer, rather than the bit histogram alone.</p>
# 
# </div>

# %% [markdown] (cell 27)
# <a id="eda-tree"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">08 · The Rotation Tree: 76 Connected Nodes</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">The <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">tree_edges</code> array connects the chemistry's <strong style="color:inherit!important;">76 nodes</strong> and organizes its rotation structure.</p>
# <p style="color:#244452!important;">I measure connectivity, degrees, depth and branching, then draw the supplied tree using node <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">0</code> as a convenient visual root.</p>
# 
# 
# </div>

# %% [code] (cell 28)
all_nodes = sorted(set(map(int, edges.reshape(-1))))
adj = {node:[] for node in all_nodes}
for left, right in edges:
    u, v = int(left), int(right)
    adj[u].append(v)
    adj[v].append(u)

root_node = 0 if 0 in adj else all_nodes[0]
parent = {root_node:None}
depth = {root_node:0}
queue = deque([root_node])
while queue:
    u = queue.popleft()
    for v in sorted(adj[u]):
        if v not in depth:
            parent[v] = u
            depth[v] = depth[u] + 1
            queue.append(v)

is_tree = (len(edges)==len(all_nodes)-1 and len(depth)==len(all_nodes))
assert is_tree, 'Expected a connected tree; inspect supplied tree_edges.'
children = {u:[] for u in all_nodes}
for v, p in parent.items():
    if p is not None:
        children[p].append(v)

leaf_count = sum(len(adj[u])==1 for u in all_nodes)
degrees = [len(adj[u]) for u in all_nodes]
print('🏙️ CITY STRUCTURE')
print('Nodes:', len(all_nodes), '| Edges:',len(edges),'| Connected tree:',is_tree)
print('Leaf nodes (undirected degree 1):',leaf_count)
print('Max degree:',max(degrees),'| Depth from chosen root:',max(depth.values()))
display(pd.DataFrame({'Depth':list(depth.values())})
        .groupby('Depth',as_index=False).size().rename(columns={'size':'Nodes'}))


xpos = {}
leaf_cursor = [0]
def place(u):
    if not children[u]:
        xpos[u] = leaf_cursor[0]
        leaf_cursor[0] += 1
    else:
        for v in children[u]:
            place(v)
        xpos[u] = float(np.mean([xpos[v] for v in children[u]]))
place(root_node)

edge_x, edge_y = [], []
for v, p in parent.items():
    if p is not None:
        edge_x.extend([xpos[p],xpos[v],None])
        edge_y.extend([-depth[p],-depth[v],None])

fig = go.Figure()
fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode='lines',
                         line=dict(color='#416987', width=1.3),
                         hoverinfo='skip', showlegend=False))
fig.add_trace(go.Scatter(
    x=[xpos[u] for u in all_nodes], y=[-depth[u] for u in all_nodes],
    mode='markers',
    marker=dict(size=9, color=[len(adj[u]) for u in all_nodes],
                colorscale=[[0,TEAL],[0.5,GOLD],[1,CORAL]],
                line=dict(width=1.2,color='white'),
                colorbar=dict(title='Degree')),
    text=[f'Node {u} · depth {depth[u]} · degree {len(adj[u])}'
          for u in all_nodes],
    hovertemplate='%{text}<extra></extra>', showlegend=False
))
fig.update_layout(title='Quantum City · The baseline 76-node rotation tree',
                  xaxis=dict(visible=False), yaxis=dict(visible=False))
finish(fig, 530).show()

# %% [markdown] (cell 29)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Observation D · A compact tree, but not a free circuit</strong>
# For this sample, the tree has <strong style="color:inherit!important;">76 nodes, 75 edges, 44 leaves</strong>, and maximum undirected degree <strong style="color:inherit!important;">7</strong>. Its depth from visual root <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">0</code> is <strong style="color:inherit!important;">6</strong>.</p>
# <p style="color:#244452!important;">The diagram shows <em style="color:inherit!important;">connectivity</em>, not hardware layout or actual live qubits. Understanding how a tree affects costs requires tracing the official angle lookup and reconstruction logic — another good target for follow-up research.</p>
# 
# </div>

# %% [markdown] (cell 30)
# <a id="eda-coefficients"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">09 · Quantum Chemistry Coefficients</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">The chemistry factorization combines the angle table with the real-valued arrays <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">U</code>, <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">W</code>, <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">H2_I</code> and <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">Hsym_lower</code>. Together they determine the numerical representation and its resource estimates.</p>
# <p style="color:#244452!important;">Let's inspect their ranges and coefficient distributions. These numbers describe a single physical system, with each array playing its own role in the Hamiltonian.</p>
# 
# 
# </div>

# %% [code] (cell 31)
coefficient_names = ['U','W','H2_I','Hsym_lower']
coefficient_rows = []
for name in coefficient_names:
    a = ingredients[name].astype(np.float64, copy=False).reshape(-1)
    coefficient_rows.append({
        'Array':name, 'Shape':str(ingredients[name].shape),
        'Mean':a.mean(), 'Std':a.std(), 'P01':np.percentile(a,1),
        'Median':np.median(a), 'P99':np.percentile(a,99),
        'Max abs':np.max(np.abs(a)),
    })
display(pd.DataFrame(coefficient_rows).round(5))


rng = np.random.default_rng(2026)
coeff_long = []
for name in ['U','W','H2_I']:
    a = ingredients[name].reshape(-1)
    if a.size > 30000:
        a = a[rng.choice(a.size, size=30000, replace=False)]
    coeff_long.append(pd.DataFrame({'Value':a,'Array':name}))
plot_coefficients = pd.concat(coeff_long, ignore_index=True)

fig = px.histogram(plot_coefficients, x='Value', color='Array',
                   facet_row='Array', nbins=90, opacity=.85,
                   color_discrete_map={'U':TEAL,'W':GOLD,'H2_I':CORAL},
                   title='Ingredients under the microscope · Coefficient distributions',
                   labels={'Value':'Coefficient value'})
fig.for_each_annotation(lambda a: a.update(text=a.text.split('=')[-1]))
fig.update_yaxes(matches=None, showticklabels=True)
fig.update_xaxes(matches=None, showticklabels=True)
finish(fig, 700).show()

# %% [markdown] (cell 32)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <blockquote style="border-left:4px solid #71DCCA;background:#FFFFFF;padding:12px 14px;margin:12px 0;color:#244452">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Chemistry insight.</strong> <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">U</code> has a much wider numeric range than <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">W</code> in the sample arrays. That does <strong style="color:inherit!important;">not</strong> mean smaller coefficients can simply be thresholded: every proposed approximation must survive the official reconstruction-error and normalization checks. Think of precision as part of the recipe, not decorative seasoning.</p>
# </blockquote>
# 
# </div>

# %% [markdown] (cell 33)
# <a id="act-two"></a>
# 
# # <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 24px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">PART II · How the Verifier Prices Quantum Computation</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-24px 0 18px;overflow-wrap:anywhere">
# <div style="font-weight:750;font-size:20px;color:#244452">Six levers behind the cost</div><div style="margin-top:8px;color:#244452;font-size:13px">Measure the price of width, uncertainty and physical accuracy. Then explore the six levers.</div>
# 
# </div>

# %% [markdown] (cell 34)
# <a id="resource-cost"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">10 · What the Verifier Actually Charges</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">This is the most important conceptual difference from a conventional prediction task: the <strong style="color:inherit!important;">score is a resource bill for a <em style="color:inherit!important;">valid</em> quantum implementation</strong>. A cheap but incorrect scheme is rejected.</p>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">⚡ Benchmark I: <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">invsqrt</code> — preserve the phase</strong>
# For every input <i style="color:#244452!important">x</i> in the benchmark domain, the circuit must implement</p>
# <div style="font-family:Georgia,Times New Roman,serif;font-size:19px;line-height:1.8;color:#244452!important;text-align:center;overflow-x:auto;overflow-y:hidden;white-space:nowrap;padding:9px 2px;margin:12px 0 15px;box-sizing:border-box"><i>|x⟩ |0⋯0⟩</i> &nbsp;⟶&nbsp; <i>e</i><sup>2πi/√x</sup> <i>|x⟩ |0⋯0⟩</i>.</div>
# <ul>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Input:</strong> 22-bit <i style="color:#244452!important">x</i>, covering 1 ≤ <i>x</i> ≤ 3,133,452.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Accuracy:</strong> phase tolerance 2<sup>−24</sup>/√<i>x</i> in turns.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Correctness:</strong> restore the input and all workspace; match the required phase.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Cost:</strong> <i>Q</i> × <i>C</i>, where <i>C</i> incorporates Toffoli-equivalent gates <strong style="color:inherit!important;">and</strong> synthesis of rotations (not raw instruction count).</li>
# </ul>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">🧩 Benchmark II: <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">dqi</code> — accuracy itself has a price</strong>
# The decoder operates over GF(2<sup>12</sup>) with default (m = 4095) positions and (n = 70) syndrome registers. The provided code draws 102,400 test shots from an official <strong style="color:inherit!important;">non-uniform error distribution</strong>. The code measures failures conservatively, using the one-sided Clopper–Pearson upper bound (ε<sub>+</sub>).</p>
# <div style="font-family:Georgia,Times New Roman,serif;font-size:19px;line-height:1.8;color:#244452!important;text-align:center;overflow-x:auto;overflow-y:hidden;white-space:nowrap;padding:9px 2px;margin:12px 0 15px;box-sizing:border-box">C<sub>DQI</sub> = R(ε<sub>+</sub>) · Q<sup>2</sup> · T</div><div style="font-family:Georgia,Times New Roman,serif;font-size:17px;line-height:1.8;color:#244452!important;text-align:center;overflow-x:auto;overflow-y:hidden;white-space:nowrap;padding:9px 2px;margin:12px 0 15px;box-sizing:border-box">R(ε) = <span style="display:inline-flex;flex-direction:column;vertical-align:middle;text-align:center;line-height:1.14;color:#244452!important;font-size:.87em;margin:0 2px;"><span style="padding:0 4px 3px;border-bottom:1.4px solid #E5F3FF;">ln 2</span><span style="padding:3px 4px 0;">−ln (<span style="display:inline-flex;flex-direction:column;vertical-align:middle;text-align:center;line-height:1.14;color:#244452!important;font-size:.87em;margin:0 2px;"><span style="padding:0 4px 3px;border-bottom:1.4px solid #E5F3FF;">1</span><span style="padding:3px 4px 0;">2</span></span> + 2√ε)</span></span>.</div>
# <ul>
# <li style="color:#244452!important;">Must have ε<sub>+</sub> &lt; 1/16.</li>
# <li style="color:#244452!important;"><strong style="color:inherit!important;">Q<sup>2</sup></strong>: qubit reductions carry quadratic weight in this benchmark.</li>
# <li style="color:#244452!important;"><i>T</i>: mean actually executed Toffoli-like gates, not merely static instructions.</li>
# <li style="color:#244452!important;">Input has 840 quantum syndrome bits (70 × 12); the 4095 × 12 MBUC outcome bits are <strong style="color:inherit!important;">classical</strong>, not additional logical qubits.</li>
# </ul>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">🧬 Benchmark III: <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">dfthcsos</code> — the complete recipe</strong>
# <div style="font-family:Georgia,Times New Roman,serif;font-size:19px;line-height:1.8;color:#244452!important;text-align:center;overflow-x:auto;overflow-y:hidden;white-space:nowrap;padding:9px 2px;margin:12px 0 15px;box-sizing:border-box">C<sub>chem</sub> = λ<sub>eff</sub> · T<sub>total</sub> · Q<sub>total</sub>.</div></p>
# <p style="color:#244452!important;"><code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">T_total</code> includes <strong style="color:inherit!important;">forward and reverse</strong> ANGLE lookups plus heuristic state-preparation and Givens-rotation costs. <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">Q_total</code> includes <strong style="color:inherit!important;">persistent</strong> qubits plus the <strong style="color:inherit!important;">maximum</strong> shared temporary workspace, not a naive sum of all circuit qubits.</p>
# <p style="color:#244452!important;">The supplied scoring README imposes strict acceptance gates: no ANGLE circuit may exceed <strong style="color:inherit!important;">128 qubits</strong>, reconstruction errors must be at most <strong style="color:inherit!important;">20 mHa</strong>, and both Λ &gt; 49.0 and E<sub>gap</sub> &gt; 3.914898 Ha must hold, alongside 0 &lt; E<sub>gap</sub> &lt; 2Λ.</p>
# <p style="color:#244452!important;">The chemistry reference uses <strong style="color:inherit!important;">119 of the 128 permitted ANGLE-circuit qubits</strong>: only <strong style="color:inherit!important;">9 spare qubits</strong> under this local cap.</p>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">Read these contracts in the bundled source:</strong> <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">verifiers/invsqrt/verify_submission_invsqrt.py</code>, <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">verifiers/dqi/verify_submission_dqi.py</code>, and <code style="background:#FFFFFF;color:#147C73;padding:1px 4px;border-radius:4px">verifiers/dfthcsos/SCORING_README.md</code>.</p>
# 
# 
# </div>

# %% [markdown] (cell 35)
# <a id="accuracy"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">11 · The Accuracy Envelope</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">This quick numerical illustration draws the <strong style="color:inherit!important;">exact target value and allowed absolute error</strong>, not actual errors from the baseline. Its sole purpose is to show the scale of the requested precision.</p>
# 
# 
# </div>

# %% [code] (cell 36)
max_x = 3*(2**10 - 2)**2
xs = np.unique(np.rint(np.geomspace(1,max_x,360)).astype(np.int64))
target = 1/np.sqrt(xs.astype(float))
allowed_abs_err = 2.0**-24 * target

fig = go.Figure()
fig.add_trace(go.Scatter(x=xs, y=target, mode='lines',
                         name='Exact 1/sqrt(x)', line=dict(color=TEAL,width=3)))
fig.add_trace(go.Scatter(x=xs, y=allowed_abs_err, mode='lines',
                         name='Allowed absolute phase error (turns)',
                         line=dict(color=CORAL,width=3,dash='dash')))
fig.update_layout(title='Precision is part of the recipe · Target vs permitted error',
                  xaxis_title='x (log scale)', yaxis_title='Value (log scale)')
fig.update_xaxes(type='log')
fig.update_yaxes(type='log')
finish(fig, 450, True).show()

# %% [markdown] (cell 37)
# <a id="dqi-cost"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">12 · DQI: The Price of Uncertainty</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">DQI is a particularly different factory: a small failure rate may be allowed, <strong style="color:inherit!important;">but it gets priced</strong>. The verifier uses a confidence upper bound ε<sub>+</sub>, not simply the observed failure fraction.</p>
# <p style="color:#244452!important;">With the default <strong style="color:inherit!important;">102,400</strong> shots and confidence failure probability 2<sup>−128</sup>, even <strong style="color:inherit!important;">zero observed failures</strong> do not imply an upper bound of zero. The curve below is a <strong style="color:inherit!important;">mathematical exploration of the published cost formula</strong>, not a measured DQI baseline.</p>
# 
# 
# </div>

# %% [code] (cell 38)
N_DQI = 400 * 256
DELTA = 2.0**-128

eps_if_zero_fail = -np.expm1(np.log(DELTA) / N_DQI)

def repetition_overhead(eps):
    e = np.asarray(eps, dtype=float)
    if np.any((e < 0) | (e >= 1/16)):
        raise ValueError('epsilon must satisfy 0 <= epsilon < 1/16')
    return np.log(2)/(-np.log(0.5 + 2*np.sqrt(e)))

eps_grid = np.linspace(0,0.06,250)
r_grid = repetition_overhead(eps_grid)
fig = go.Figure()
fig.add_trace(go.Scatter(x=eps_grid, y=r_grid, mode='lines',
                         line=dict(color=PURPLE,width=3), name='R(epsilon)'))
fig.add_vline(x=eps_if_zero_fail, line_dash='dash', line_color=GOLD,
              annotation_text='CP upper bound if 0 failures',
              annotation_position='top left')
fig.update_layout(title='DQI · A tiny error bound changes the resource bill',
                  xaxis_title='One-sided error upper bound ε₊',
                  yaxis_title='Repetition overhead R(ε₊)')
fig.update_yaxes(type='log', title='Repetition overhead R(ε₊) · log scale')
finish(fig,470).show()
print(f'At N = {N_DQI:,} shots, 0 failures give ε₊ ≈ {eps_if_zero_fail:.7f}')
print(f'The corresponding repetition overhead is R ≈ {float(repetition_overhead(eps_if_zero_fail)):.4f}×')
print('Illustration only — no DQI verifier was run.')

# %% [markdown] (cell 39)
# <a id="city-tradeoff"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">13 · When a Narrower Circuit Wins</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important;">All three benchmarks reward less expensive <em style="color:inherit!important;">valid</em> computations, but their resource formulas have different sensitivities.</p>
# <p style="color:#244452!important;">For intuition, suppose an experimental change reduces qubits by <strong style="color:inherit!important;">10%</strong> and increases the expensive-gate component by <strong style="color:inherit!important;">5%</strong>. What happens if other cost factors stay fixed?</p>
# <p style="color:#244452!important;"><strong style="color:inherit!important;">These are hypothetical normalized calculations — not verified new circuits.</strong></p>
# 
# 
# </div>

# %% [code] (cell 40)
scenarios = pd.DataFrame([
    {'Benchmark':'invsqrt · Q × C',
     'Relative cost':0.90*1.05},
    {'Benchmark':'DQI · Q² × T × R',
     'Relative cost':0.90**2*1.05},
    {'Benchmark':'Chemistry · λ × T × Q',
     'Relative cost':0.90*1.05},
])
scenarios['Change (%)'] = (scenarios['Relative cost'] - 1)*100
scenarios['Verdict'] = np.where(scenarios['Relative cost']<1,
                                 'Lower hypothetical cost','Higher hypothetical cost')
display(scenarios.round(3))

fig = px.bar(scenarios, x='Benchmark', y='Relative cost',
             color='Benchmark', text='Relative cost',
             color_discrete_sequence=[TEAL,PURPLE,GOLD],
             title='A hypothetical redesign · 10% fewer qubits, 5% more gates')
fig.add_hline(y=1, line_dash='dash', line_color=CORAL,
              annotation_text='No improvement')
fig.update_traces(texttemplate='%{text:.3f}×', textposition='outside')
fig.update_yaxes(range=[0,1.15], title='New cost / old cost')
fig.update_xaxes(title='')
finish(fig, 435).show()

# %% [markdown] (cell 41)
# <div style="background:#FFFFFF;border:1px solid #75E6D2;border-radius:13px;padding:16px 23px;color:#244452;font:14px/1.72 Arial,sans-serif;margin:8px 0 13px;">
# <p style="color:#244452!important;"><strong style="color:inherit!important;">🏆 And what about the <em style="color:inherit!important;">competition</em> leaderboard?</strong>
# The individual benchmark costs are <strong style="color:inherit!important;">lower-is-better</strong>. The combined Kaggle measure is the geometric mean of improvements relative to the three reference costs:</p>
# <div style="font-family:Georgia,Times New Roman,serif;font-size:17px;line-height:1.8;color:#244452!important;text-align:center;overflow-x:auto;overflow-y:hidden;white-space:nowrap;padding:9px 2px;margin:12px 0 15px;box-sizing:border-box">Leaderboard Score = (<span style="display:inline-flex;flex-direction:column;vertical-align:middle;text-align:center;line-height:1.14;color:#244452!important;font-size:.87em;margin:0 2px;"><span style="padding:0 4px 3px;border-bottom:1.4px solid #E5F3FF;">C<sub>ref,1</sub></span><span style="padding:3px 4px 0;">C<sub>1</sub></span></span> · <span style="display:inline-flex;flex-direction:column;vertical-align:middle;text-align:center;line-height:1.14;color:#244452!important;font-size:.87em;margin:0 2px;"><span style="padding:0 4px 3px;border-bottom:1.4px solid #E5F3FF;">C<sub>ref,2</sub></span><span style="padding:3px 4px 0;">C<sub>2</sub></span></span> · <span style="display:inline-flex;flex-direction:column;vertical-align:middle;text-align:center;line-height:1.14;color:#244452!important;font-size:.87em;margin:0 2px;"><span style="padding:0 4px 3px;border-bottom:1.4px solid #E5F3FF;">C<sub>ref,3</sub></span><span style="padding:3px 4px 0;">C<sub>3</sub></span></span>)<sup>1/3</sup>.</div>
# <p style="color:#244452!important;">So <strong style="color:inherit!important;">higher is better</strong> on the combined leaderboard. Improving just one benchmark can matter, even if the other two remain at reference performance. But a <strong style="color:inherit!important;">valid submission still needs the required artifacts for all three tasks</strong>.</p>
# 
# </div>

# %% [code] (cell 42)
example_gains = [
    ('All three at baseline', 1,1,1),
    ('One task 2× cheaper', 2,1,1),
    ('One task 4× cheaper', 4,1,1),
    ('All three 2× cheaper', 2,2,2),
]
leaderboard_illustration = pd.DataFrame([
    {'Illustration':name, 'Gain 1':g1, 'Gain 2':g2, 'Gain 3':g3,
     'Overall':(g1*g2*g3)**(1/3)}
    for name,g1,g2,g3 in example_gains
])
display(leaderboard_illustration.round(3))

# %% [markdown] (cell 43)
# <a id="four-clues"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">14 · Four Findings from Real Reference Circuits</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <div style="background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:12px;padding:12px;margin:16px 0 10px;font-family:Arial,sans-serif;box-sizing:border-box"><div style="display:flex;gap:12px;flex-wrap:wrap;padding:4px 10px 10px;color:#17776F;font-size:11px;font-weight:800;letter-spacing:.5px"><div style="flex:1 1 190px;min-width:0;color:#17776F">Observation</div><div style="flex:1 1 220px;min-width:0;color:#244452">Research question</div></div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere">Original ANGLE batches: 119 qubits and 3,974 static Toffoli-like operations</div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Could a different lookup architecture compress this resource cost?</div>
# </div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere">Uneven angle-bit activity</div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Which bits can be encoded cheaply without violating accuracy constraints?</div>
# </div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere">The geometry of qubit use</div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">Would a lower-qubit decoder beat a lower-Toffoli decoder?</div>
# </div><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;background-color:#FFFFFF;color:#244452;border:1px solid #BCD4DC;border-radius:9px;padding:12px 15px;margin:7px 2px;box-sizing:border-box">
# <div style="flex:1 1 190px;min-width:0;font-size:13px;font-weight:800;line-height:1.6;color:#356071;overflow-wrap:anywhere">FeMoCo weight structure</div>
# <div style="flex:1 1 220px;min-width:0;font-size:13px;line-height:1.6;color:#244452;overflow-wrap:anywhere">How can I change a factorization without changing the chemistry it represents?</div>
# </div></div>
# <p style="color:#244452!important;">Three directions now become visible: reducing the cost of quantum operations, reusing working qubits more effectively, and finding more economical mathematical representations.</p>
# 
# 
# </div>

# %% [markdown] (cell 44)
# <a id="act-three"></a>
# 
# # <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 24px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">PART III · Shorter Chemistry Loaders</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-24px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">More efficient ANGLE lookup circuits reduce the Chemistry resource bill while preserving the 405-qubit width. The optimized portfolio brings together the three benchmarks in <b>SOL | Quantum Circuit Atlas</b>.</p>
# </div>

# %% [markdown] (cell 45)
# <a id="frontier-portfolio"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">16 · The Current Circuit Frontier</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:13px 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">The current Chemistry factorization uses 45 coefficient channels instead of 46. It requires 405 qubits and 12,872 Toffoli operations, including 3,225 per ANGLE pass. Its effective normalization is 46.86186963473. The 36-qubit InVSQRT costs 60,127.68, with 1,670.21 Toffoli-equivalent operations and 1,640 reaction layers in my official one-shot-per-input test. The DQI selector by <a href="https://www.kaggle.com/konradbhopenottaken" style="color:#147C73">The Loose Goose</a> remains unchanged at 900 qubits and six anchors. I refine the <a href="https://drive.google.com/file/d/1VCZiL-PefwuJf0IK-EZA8HqrXOedlg6V/view" style="color:#147C73">supplied circuit portfolio</a> by orthogonal column rotations, preserving its physical constraints. The original builder is Syed Asad Ali. The circuit families and my optimizer are available in <a href="https://www.kaggle.com/datasets/evgendvorkin/proba-2" style="color:#147C73">SOL | Quantum Circuit Atlas</a>.</p>
# </div>

# %% [code] (cell 46)
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile
import hashlib, json, os, shutil, time

started = time.monotonic()
INPUT = Path('/kaggle/input')
DATASET_CANDIDATES = [INPUT / 'proba-2', INPUT / 'datasets/evgendvorkin/proba-2']
OUTPUT = Path('/kaggle/working/submission.zip')
HANDOFF = Path('/kaggle/working/ASTRA_HANDOFF.json')
EXPECTED_SHA = {'dfthcsos/angle_k_0.kmb': 'f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea',
 'dfthcsos/angle_k_1.kmb': '0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5',
 'dfthcsos/angle_k_10.kmb': '4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2',
 'dfthcsos/angle_k_11.kmb': '3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f',
 'dfthcsos/angle_k_12.kmb': '21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e',
 'dfthcsos/angle_k_13.kmb': '88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15',
 'dfthcsos/angle_k_14.kmb': '0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4',
 'dfthcsos/angle_k_2.kmb': 'e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107',
 'dfthcsos/angle_k_3.kmb': '6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1',
 'dfthcsos/angle_k_4.kmb': '15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2',
 'dfthcsos/angle_k_5.kmb': '7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373',
 'dfthcsos/angle_k_6.kmb': '29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a',
 'dfthcsos/angle_k_7.kmb': 'b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf',
 'dfthcsos/angle_k_8.kmb': '7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b',
 'dfthcsos/angle_k_9.kmb': '9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176',
 'dfthcsos/submission.npz': '085cd9cd9532ab7687501c30d50a8963b3fc21e6ace97e5dbc568363d056cce9',
 'dqi.kmb': '3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f',
 'invsqrt.kmb': '19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1'}
EXPECTED_SIZE = {'dfthcsos/angle_k_0.kmb': 408314,
 'dfthcsos/angle_k_1.kmb': 406293,
 'dfthcsos/angle_k_10.kmb': 327237,
 'dfthcsos/angle_k_11.kmb': 422904,
 'dfthcsos/angle_k_12.kmb': 341666,
 'dfthcsos/angle_k_13.kmb': 326757,
 'dfthcsos/angle_k_14.kmb': 326605,
 'dfthcsos/angle_k_2.kmb': 337876,
 'dfthcsos/angle_k_3.kmb': 330913,
 'dfthcsos/angle_k_4.kmb': 334041,
 'dfthcsos/angle_k_5.kmb': 414805,
 'dfthcsos/angle_k_6.kmb': 341278,
 'dfthcsos/angle_k_7.kmb': 416588,
 'dfthcsos/angle_k_8.kmb': 338912,
 'dfthcsos/angle_k_9.kmb': 330782,
 'dfthcsos/submission.npz': 1855700,
 'dqi.kmb': 1014609960,
 'invsqrt.kmb': 300783}
EXPECTED_ZIP_SHA = 'b5088d77a0b8f390617ae054b71117a268005cd0796f3b9a2722c576214b277e'
EXPECTED_ZIP_SIZE = 151402889


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_archive(path):
    with ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) != 18 or {m.filename for m in members} != set(EXPECTED_SHA):
            raise ValueError('Unexpected submission members')
        for member in members:
            if member.file_size != EXPECTED_SIZE[member.filename]:
                raise ValueError(f'Wrong size: {member.filename}')
            with archive.open(member) as stream:
                # Reading through EOF also checks the member CRC.
                if hashlib.file_digest(stream, 'sha256').hexdigest() != EXPECTED_SHA[member.filename]:
                    raise ValueError(f'Component SHA256 mismatch: {member.filename}')


def matching_directory(folder):
    # Check the small, version-specific NPZ before hashing the large DQI.
    order = ['dfthcsos/submission.npz', 'invsqrt.kmb']
    order += sorted(set(EXPECTED_SHA) - set(order) - {'dqi.kmb'}) + ['dqi.kmb']
    for key in order:
        path = folder / key
        if not path.is_file() or path.stat().st_size != EXPECTED_SIZE[key]:
            return False
        if sha256(path) != EXPECTED_SHA[key]:
            return False
    return True


def discover(root, max_depth=8):
    archives, folders = [], []
    for current, dirs, files in os.walk(root, followlinks=False):
        here = Path(current)
        dirs.sort()
        if len(here.relative_to(root).parts) >= max_depth:
            dirs[:] = []
        if 'invsqrt.kmb' in files and 'dqi.kmb' in files and 'dfthcsos' in dirs:
            folders.append(here)
            dirs[:] = []
        for name in sorted(files):
            if name.lower().endswith('.zip'):
                path = here / name
                if path.stat().st_size == EXPECTED_ZIP_SIZE:
                    archives.append(path)
    return sorted(archives), sorted(folders)


def select_portfolio():
    seen = set()
    diagnostics = []
    for root in DATASET_CANDIDATES + [INPUT]:
        if not root.is_dir():
            continue
        archives, folders = discover(root)
        for path, is_zip in [(p, True) for p in archives] + [(p, False) for p in folders]:
            identity = path.resolve()
            if identity in seen:
                continue
            seen.add(identity)
            try:
                if is_zip:
                    if sha256(path) == EXPECTED_ZIP_SHA:
                        return root, path, True
                elif matching_directory(path):
                    return root, path, False
                diagnostics.append(f'{path}: wrong release')
            except (OSError, ValueError, BadZipFile) as exc:
                diagnostics.append(f'{path}: {exc}')
    detail = '\n'.join(diagnostics[:8]) or 'No candidate files found.'
    raise FileNotFoundError('Expected SOL Quantum Circuit Atlas release not found. '
                            'Select the current proba-2 Dataset version in Inputs.\n' + detail)


OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.unlink(missing_ok=True)
HANDOFF.unlink(missing_ok=True)
pending = OUTPUT.with_suffix('.partial')
pending.unlink(missing_ok=True)
DATASET, SOURCE, SOURCE_IS_ZIP = select_portfolio()
print('SELECTED:', SOURCE)
try:
    if SOURCE_IS_ZIP:
        shutil.copyfile(SOURCE, pending)
        if sha256(pending) != EXPECTED_ZIP_SHA:
            raise ValueError('Copied archive SHA256 mismatch')
    else:
        with ZipFile(pending, 'w', compression=ZIP_DEFLATED, compresslevel=1) as archive:
            for key in sorted(EXPECTED_SHA):
                archive.write(SOURCE / key, arcname=key)
    verify_archive(pending)
    pending.replace(OUTPUT)
finally:
    pending.unlink(missing_ok=True)
print('18 / 18 component SHA256 and CRC: PASS')

evidence = {'release': 'V94',
 'own_change': {'method': 'Orthogonal column gauge minimization of squared column L1 norms',
                'scope': '26 pair rotations of W and H2_I; original source physical margins retained; all circuit '
                         'files fixed',
                'chemistry_seed': 42,
                'secondary_seed': 777},
 'baseline_chemistry': {'status': 'PASS',
                        'score': 244298424.4168454,
                        'lambda_eff': 46.861869656186535,
                        'toffoli_count': 12872.0,
                        'num_qubits': 405,
                        'brot': 7,
                        'batch_size': 5,
                        'num_circuits': 15,
                        'reaction_depth': 1434,
                        'num_ops': 587606,
                        'verified_shots': 78016,
                        'submission_sha256': '7bb08ed079463cb40098da5555983020f4104cadb295154862bcc5663dce7970',
                        'resources': {'brot': 7,
                                      'keep_bits': 10,
                                      'angles_toffoli_per_pass': 3225.0,
                                      'angles_toffoli': 6450.0,
                                      'angles_qubits': 128,
                                      'angles_selection_qubits': 11,
                                      'angles_persistent_qubits': 35,
                                      'angles_temporary_qubits': 82,
                                      'outer_state_prep_toffoli': 335,
                                      'inner_state_prep_toffoli': 4137,
                                      'givens_rotations_toffoli': 1950,
                                      'outer_state_prep_persistent_qubits': 40,
                                      'outer_state_prep_temporary_qubits': 90,
                                      'outer_state_prep_qubits': 130,
                                      'inner_state_prep_persistent_qubits': 43,
                                      'inner_state_prep_temporary_qubits': 287,
                                      'inner_state_prep_qubits': 330,
                                      'heuristic_persistent_qubits': 83,
                                      'heuristic_temporary_qubits': 287,
                                      'heuristic_toffoli': 6422,
                                      'heuristic_qubits': 370,
                                      'persistent_qubits': 118,
                                      'temporary_qubits': 287,
                                      'toffoli': 12872.0,
                                      'qubits': 405,
                                      'angles_within_cap': True},
                        'metrics': {'error_1': 0.01999999996336805,
                                    'error_2': 0.01999999996117068,
                                    'Lambda': 282.42897439603087,
                                    'E_SOS': -22144.188248000024,
                                    'E_gap': 3.91489800002455,
                                    'lambda_eff': 46.861869656186535,
                                    'gap_in_domain': True}},
 'candidate_chemistry': {'status': 'PASS',
                         'score': 244298424.30497563,
                         'lambda_eff': 46.86186963472743,
                         'toffoli_count': 12872.0,
                         'num_qubits': 405,
                         'brot': 7,
                         'batch_size': 5,
                         'num_circuits': 15,
                         'reaction_depth': 1434,
                         'num_ops': 587606,
                         'verified_shots': 78016,
                         'submission_sha256': '9d5d44868cc386451cb0aa5d1c61a3d5d3a7e3477e0b64c25bee20d817e71080',
                         'resources': {'brot': 7,
                                       'keep_bits': 10,
                                       'angles_toffoli_per_pass': 3225.0,
                                       'angles_toffoli': 6450.0,
                                       'angles_qubits': 128,
                                       'angles_selection_qubits': 11,
                                       'angles_persistent_qubits': 35,
                                       'angles_temporary_qubits': 82,
                                       'outer_state_prep_toffoli': 335,
                                       'inner_state_prep_toffoli': 4137,
                                       'givens_rotations_toffoli': 1950,
                                       'outer_state_prep_persistent_qubits': 40,
                                       'outer_state_prep_temporary_qubits': 90,
                                       'outer_state_prep_qubits': 130,
                                       'inner_state_prep_persistent_qubits': 43,
                                       'inner_state_prep_temporary_qubits': 287,
                                       'inner_state_prep_qubits': 330,
                                       'heuristic_persistent_qubits': 83,
                                       'heuristic_temporary_qubits': 287,
                                       'heuristic_toffoli': 6422,
                                       'heuristic_qubits': 370,
                                       'persistent_qubits': 118,
                                       'temporary_qubits': 287,
                                       'toffoli': 12872.0,
                                       'qubits': 405,
                                       'angles_within_cap': True},
                         'metrics': {'error_1': 0.019999999963368386,
                                     'error_2': 0.019999999961170686,
                                     'Lambda': 282.4289741391624,
                                     'E_SOS': -22144.188248000024,
                                     'E_gap': 3.91489800002455,
                                     'lambda_eff': 46.86186963472743,
                                     'gap_in_domain': True}},
 'cost_saved': 0.11186978220939636,
 'chemistry_arrays_diff': {'U': {'changed': 0, 'max_abs': 0.0},
                           'W': {'changed': 2921, 'max_abs': 6.2513410720652085e-06},
                           'H2_I': {'changed': 23, 'max_abs': 5.8808229401574597e-05},
                           'H1_I': {'changed': 0, 'max_abs': 0.0},
                           'Hsym_lower': {'changed': 0, 'max_abs': 0.0},
                           'tree_edges': {'changed': 0, 'max_abs': 0.0},
                           'angle_words': {'changed': 0, 'max_abs': 0.0}},
 'full_three_task_verification_rerun': False,
 'source': {'archive': 'https://drive.google.com/file/d/1VCZiL-PefwuJf0IK-EZA8HqrXOedlg6V/view',
            'archive_receipt': {'archive_drive_id': '1VCZiL-PefwuJf0IK-EZA8HqrXOedlg6V',
                                'inner_zip_sha256': '6b62934c1c8f72cfa68b09aaf0677d74ef3b1a7c6cf79ab1e678cc57727a4b8d',
                                'inner_zip_bytes': 151416044,
                                'note': 'Source archive includes NOTICE and virtual notebook code for an older '
                                        '33.31435 reproduction, not current 33.62335 proof. Exact current '
                                        'publication and later authors not independently established. Source '
                                        'score supplied by owner, not independently measured. All source 18 '
                                        'SHA/CRC checked, current Chemistry and InVSQRT independently verified.'}},
 'candidate_archive_sha256': 'b5088d77a0b8f390617ae054b71117a268005cd0796f3b9a2722c576214b277e',
 'candidate_archive_bytes': 151402889,
 'candidate_public_score': None,
 'upstream_public_score': 33.62335,
 'conditional_public_projection': 33.623350005132295,
 'invsqrt_phase_synthesis': {'own_method': 'Temporal mod-4 phase synthesis: replace four conditional T gates with '
                                           'three and Clifford corrections; exact paired resource reduction.',
                             'invsqrt_before': {'status': 'PASS',
                                                'score': 60773.961706171795,
                                                'toffoli_equivalent': 1642.5395055722106,
                                                'toffoli_count': 1405.3724773827714,
                                                'max_toffoli_count': 2035,
                                                't_count': 3.0016735536398835,
                                                'rotation_count': 33.0,
                                                'rotation_eps': 2.783547271556754e-13,
                                                'num_qubits': 37,
                                                'reaction_depth': 2030,
                                                'num_ops': 36684,
                                                'verified_shots': 3133452,
                                                'worst_error_over_tolerance': 0.9989875177643798,
                                                'worst_x': 426,
                                                'circuit_sha256': '75e43352b4cd54be129ed9da9ca8fe68feb7f54da0c2cead086e9b237148f228'},
                             'invsqrt_after': {'status': 'PASS',
                                               'score': 60769.332836079,
                                               'toffoli_equivalent': 1642.414400975108,
                                               'toffoli_count': 1405.3724773827714,
                                               'max_toffoli_count': 2035,
                                               't_count': 2.5012551652299124,
                                               'rotation_count': 33.0,
                                               'rotation_eps': 2.783547271556754e-13,
                                               'num_qubits': 37,
                                               'reaction_depth': 2030,
                                               'num_ops': 36785,
                                               'verified_shots': 3133452,
                                               'worst_error_over_tolerance': 0.9989875177643798,
                                               'worst_x': 426,
                                               'circuit_sha256': 'b08370f271ba8f17457f4704cd46d8f9a71310a094af8bb0ee16a62b01f0e48b'},
                             'invsqrt_saving': 4.628870092798024,
                             'full_domain_bitset_checks': [{'seed': 'zero',
                                                            'rows': 3133452,
                                                            'equal': True,
                                                            'before': {'x_restored': True,
                                                                       'scratch_clean': True,
                                                                       'dirty': 0,
                                                                       'phase_ok': True,
                                                                       'worst_ratio': 0.9989875177643798,
                                                                       'worst_x': 426,
                                                                       'min_margin': 53936452,
                                                                       'mean_toffoli': 1330.0},
                                                            'after': {'x_restored': True,
                                                                      'scratch_clean': True,
                                                                      'dirty': 0,
                                                                      'phase_ok': True,
                                                                      'worst_ratio': 0.9989875177643798,
                                                                      'worst_x': 426,
                                                                      'min_margin': 53936452,
                                                                      'mean_toffoli': 1330.0},
                                                            'active_b2190': 0},
                                                           {'seed': 7,
                                                            'rows': 3133452,
                                                            'equal': True,
                                                            'before': {'x_restored': True,
                                                                       'scratch_clean': True,
                                                                       'dirty': 0,
                                                                       'phase_ok': True,
                                                                       'worst_ratio': 0.9989875177643798,
                                                                       'worst_x': 426,
                                                                       'min_margin': 53936452,
                                                                       'mean_toffoli': 1405.3688028410838},
                                                            'after': {'x_restored': True,
                                                                      'scratch_clean': True,
                                                                      'dirty': 0,
                                                                      'phase_ok': True,
                                                                      'worst_ratio': 0.9989875177643798,
                                                                      'worst_x': 426,
                                                                      'min_margin': 53936452,
                                                                      'mean_toffoli': 1405.3688028410838},
                                                            'active_b2190': 1566409},
                                                           {'seed': 101,
                                                            'rows': 3133452,
                                                            'equal': True,
                                                            'before': {'x_restored': True,
                                                                       'scratch_clean': True,
                                                                       'dirty': 0,
                                                                       'phase_ok': True,
                                                                       'worst_ratio': 0.9989875177643798,
                                                                       'worst_x': 426,
                                                                       'min_margin': 53936452,
                                                                       'mean_toffoli': 1405.3725546138892},
                                                            'after': {'x_restored': True,
                                                                      'scratch_clean': True,
                                                                      'dirty': 0,
                                                                      'phase_ok': True,
                                                                      'worst_ratio': 0.9989875177643798,
                                                                      'worst_x': 426,
                                                                      'min_margin': 53936452,
                                                                      'mean_toffoli': 1405.3725546138892},
                                                            'active_b2190': 1565285},
                                                           {'seed': 12345,
                                                            'rows': 3133452,
                                                            'equal': True,
                                                            'before': {'x_restored': True,
                                                                       'scratch_clean': True,
                                                                       'dirty': 0,
                                                                       'phase_ok': True,
                                                                       'worst_ratio': 0.9989875177643798,
                                                                       'worst_x': 426,
                                                                       'min_margin': 53936452,
                                                                       'mean_toffoli': 1405.3732286309157},
                                                            'after': {'x_restored': True,
                                                                      'scratch_clean': True,
                                                                      'dirty': 0,
                                                                      'phase_ok': True,
                                                                      'worst_ratio': 0.9989875177643798,
                                                                      'worst_x': 426,
                                                                      'min_margin': 53936452,
                                                                      'mean_toffoli': 1405.3732286309157},
                                                            'active_b2190': 1566458}],
                             'native_paired_samples': [{'seed': 42,
                                                        'shots': 4096,
                                                        'phase_equal': True,
                                                        'T_like_before': 12060,
                                                        'T_like_after': 10069,
                                                        'Toffoli_before': 5756079,
                                                        'Toffoli_after': 5756079,
                                                        'arbitrary_rotations_before': 135168,
                                                        'arbitrary_rotations_after': 135168},
                                                       {'seed': 777,
                                                        'shots': 4096,
                                                        'phase_equal': True,
                                                        'T_like_before': 12312,
                                                        'T_like_after': 10258,
                                                        'Toffoli_before': 5755806,
                                                        'Toffoli_after': 5755806,
                                                        'arbitrary_rotations_before': 135168,
                                                        'arbitrary_rotations_after': 135168},
                                                       {'seed': 2026,
                                                        'shots': 4096,
                                                        'phase_equal': True,
                                                        'T_like_before': 12504,
                                                        'T_like_after': 10402,
                                                        'Toffoli_before': 5756053,
                                                        'Toffoli_after': 5756053,
                                                        'arbitrary_rotations_before': 135168,
                                                        'arbitrary_rotations_after': 135168}],
                             'limitations': ['Historical paired phase experiment used one shot per legal input; '
                                             'additional outcome checks apply to the original phase-optimized '
                                             'circuit only.',
                                             'Current InVSQRT is a different circuit from maoxin123, '
                                             'incorporating the earlier phase edit. Current local verifier '
                                             'receipt is recorded separately.'],
                             'activation_sample': {'verdict': 'EQUIVALENT_ON_ACTIVATING_SAMPLES',
                                                   'tier': 'local prescreen (sampled outcomes inside the '
                                                           'activating subspace; not a proof)',
                                                   'n_rows': 73548,
                                                   'aligned_ops': 36680,
                                                   'parent_only_ops': 4,
                                                   'child_only_ops': 105,
                                                   'unconditioned_changed_ops': 0,
                                                   'conditioned_targets': 1,
                                                   'provably_unreachable_targets': 0,
                                                   'targets_skipped': 0,
                                                   'uncovered_targets': [],
                                                   'nonaffine_targets': 0,
                                                   'runs': [{'phase_differs': 0,
                                                             'state_differs': 0,
                                                             'x_bad': [0, 0],
                                                             'scratch_dirty': [0, 0],
                                                             'first_row_phase_differs': None,
                                                             'mean_toffoli': [1330.0, 1330.0],
                                                             'label': 'zero',
                                                             'kind': 'zero',
                                                             'equivalent': True},
                                                            {'phase_differs': 0,
                                                             'state_differs': 0,
                                                             'x_bad': [0, 0],
                                                             'scratch_dirty': [0, 0],
                                                             'first_row_phase_differs': None,
                                                             'mean_toffoli': [1405.4917, 1405.4917],
                                                             'label': 'target0',
                                                             'kind': 'sol',
                                                             'equivalent': True,
                                                             'targets': {'ops_parent': [28357,
                                                                                        28358,
                                                                                        28359,
                                                                                        28362],
                                                                         'ops_child': [28294,
                                                                                       28295,
                                                                                       28296,
                                                                                       28297,
                                                                                       28298,
                                                                                       28299],
                                                                         'n_ops': 109,
                                                                         'nonaffine_factors': 0,
                                                                         'unknown_factors': 0,
                                                                         'min_activated_rows': 73548,
                                                                         'max_activated_rows': 73548,
                                                                         'max_effect_rows': 73548}}],
                                                   'seconds': 1.6}},
 'limitations': ['No actual Kaggle Public score yet.',
                 'Upstream provides the new gate/architecture savings; no new production gate reduction from our '
                 'gauge. DQI not rerun. Full portfolio verifier not repeated.',
                 'Physical margins preserved at roughly 3.66e-11 and 3.88e-11; still narrow and cross-platform '
                 'robustness not established.',
                 'No seed/salt manipulation.',
                 'Source exact current publication and later authors not supplied; source archive and original '
                 'NOTICE credited; older virtual code is not current provenance.'],
 'invsqrt_current': {'status': 'PASS',
                     'score': 60127.68220798671,
                     'toffoli_equivalent': 1670.2133946662975,
                     'toffoli_count': 1433.2477711482416,
                     'max_toffoli_count': 1762,
                     't_count': 4.499316408867919,
                     'rotation_count': 33.0,
                     'rotation_eps': 3.0347127157720326e-13,
                     'num_qubits': 36,
                     'reaction_depth': 1640,
                     'num_ops': 35426,
                     'verified_shots': 3133452,
                     'worst_error_over_tolerance': 0.9988234118645649,
                     'worst_x': 484,
                     'circuit_sha256': '19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1'},
 'invsqrt_previous': {'status': 'PASS',
                      'score': 60159.03280024088,
                      'toffoli_equivalent': 1671.0842444511354,
                      'toffoli_count': 1434.9934500352965,
                      'max_toffoli_count': 1764,
                      't_count': 1.0,
                      'rotation_count': 33.0,
                      'rotation_eps': 3.0347127157720326e-13,
                      'num_qubits': 36,
                      'reaction_depth': 1644,
                      'num_ops': 35471,
                      'verified_shots': 3133452,
                      'worst_error_over_tolerance': 0.9988234118645649,
                      'worst_x': 484,
                      'circuit_sha256': 'c04bf1d09ff7e51bede10680cdeef79e87781dfa5c179fa2bea34f28a4cafa87'},
 'invsqrt_evidence': 'New source inverse, independent seed42 one-shot/input PASS on all 3,133,452 legal inputs. '
                     'Not standard 64 shots/input. Historical V86 phase result separate.',
 'optimizer': {'column_gauge': {'pairs': 17820,
                                'moves': [[0, 3, 0, 21, 1.826102257851403e-05, 2.9032332093947844e-11],
                                          [0, 3, 1, 21, 8.750258347567375e-06, 2.693264100628312e-08],
                                          [0, 3, 2, 21, 3.798531691412421e-06, 1.585348812227494e-07],
                                          [0, 3, 3, 21, 9.6971637467691e-06, 1.496548307500234e-08],
                                          [0, 3, 4, 21, 6.354030037347691e-06, 4.376920559323594e-08],
                                          [0, 3, 4, 22, 9.364406499123845e-07, 2.047753344669445e-08],
                                          [0, 3, 6, 21, -4.047868926382314e-06, 4.683095422564065e-08],
                                          [0, 3, 6, 22, 9.69533964889635e-07, 9.488679619806817e-09],
                                          [0, 3, 6, 23, 3.7057783253136023e-07, 2.0154393709503893e-09],
                                          [0, 3, 8, 21, -3.928996128554907e-06, 6.949801223399277e-08],
                                          [0, 3, 8, 23, -2.003894519964078e-05, 3.1158009505816153e-10],
                                          [0, 3, 8, 24, 3.4965708106682314e-10, 4.668487818548783e-11],
                                          [0, 3, 9, 21, -1.023269644018221e-05, 1.1463239690812088e-07],
                                          [0, 3, 10, 21, -1.1868652599833496e-05, 2.525801789943216e-11],
                                          [0, 3, 11, 21, 8.011205513414055e-06, 5.8332629393476054e-08],
                                          [0, 3, 12, 21, 3.5177121887608465e-06, 1.524922410567342e-10],
                                          [0, 3, 13, 21, -7.400775853039221e-06, 6.24122975523278e-12],
                                          [0, 3, 14, 21, 1.7457046857294323e-05, 9.300640257947634e-08],
                                          [0, 3, 15, 21, -6.458203902992565e-06, 1.583235320623544e-08],
                                          [0, 3, 16, 21, -6.4721682980772854e-06, 1.4320414187807273e-07],
                                          [0, 3, 17, 21, -5.525408340867344e-06, 9.775391163202585e-09],
                                          [0, 3, 18, 21, 5.901549880338308e-06, 1.1784777598222718e-09],
                                          [0, 3, 19, 21, 3.999824947364949e-06, 1.0757890578361184e-08],
                                          [0, 3, 20, 21, 4.940731582192548e-06, 1.1379343911599449e-07],
                                          [0, 3, 21, 23, 2.071885225496395e-06, 5.6166046924488455e-08],
                                          [0, 3, 23, 24, 1.63484082826848e-05, 1.7710371391643775e-08]],
                                'initial_l1_squared': 1073.922647766969,
                                'final_l1_squared': 1073.9226467394951,
                                'max_gram_error': 1.1102230246251565e-16,
                                'self_tests': 100},
               'tight_refit': {'baseline': {'error_1': 0.01999999996336808,
                                            'error_2': 0.01999999996117068,
                                            'Lambda': 282.42897439603087,
                                            'E_SOS': -22144.188248000024,
                                            'E_gap': 3.91489800002455,
                                            'lambda_eff': 46.861869656186535,
                                            'gap_in_domain': True},
                               'best': {'error_1': 0.01999999999000261,
                                        'error_2': 0.019999999990000104,
                                        'Lambda': 282.4289743913183,
                                        'E_SOS': -22144.18824800001,
                                        'E_gap': 3.914898000009998,
                                        'lambda_eff': 46.86186965570636,
                                        'gap_in_domain': True},
                               'trials': [{'iteration': 0,
                                           'step': 3.0000000000000004e-08,
                                           'analytic': [0.019999999990763292,
                                                        0.019999999990032935,
                                                        3.914898000009998,
                                                        282.4289746410827,
                                                        46.86186967657197],
                                           'accepted': False},
                                          {'iteration': 0,
                                           'step': 1e-08,
                                           'analytic': [0.019999999989999406,
                                                        0.019999999990000003,
                                                        3.914898000009998,
                                                        282.42897445372523,
                                                        46.86186966091991],
                                           'accepted': False},
                                          {'iteration': 0,
                                           'step': 3.3333333333333334e-09,
                                           'analytic': [0.019999999990003674,
                                                        0.019999999990000072,
                                                        3.914898000009998,
                                                        282.4289743913184,
                                                        46.86186965570636],
                                           'accepted': True,
                                           'physical': {'error_1': 0.01999999999000261,
                                                        'error_2': 0.019999999990000104,
                                                        'Lambda': 282.4289743913183,
                                                        'E_SOS': -22144.18824800001,
                                                        'E_gap': 3.914898000009998,
                                                        'lambda_eff': 46.86186965570636,
                                                        'gap_in_domain': True}}]},
               'tight_refit_official': {'status': 'PASS',
                                        'score': 244298424.41434216,
                                        'lambda_eff': 46.86186965570636,
                                        'toffoli_count': 12872.0,
                                        'num_qubits': 405,
                                        'brot': 7,
                                        'batch_size': 5,
                                        'num_circuits': 15,
                                        'reaction_depth': 1434,
                                        'num_ops': 587606,
                                        'verified_shots': 78016,
                                        'submission_sha256': 'e0e37e1d13987fc386d698ff77518ffc09f3ec7bb609456cd8a324ce9530f270',
                                        'resources': {'brot': 7,
                                                      'keep_bits': 10,
                                                      'angles_toffoli_per_pass': 3225.0,
                                                      'angles_toffoli': 6450.0,
                                                      'angles_qubits': 128,
                                                      'angles_selection_qubits': 11,
                                                      'angles_persistent_qubits': 35,
                                                      'angles_temporary_qubits': 82,
                                                      'outer_state_prep_toffoli': 335,
                                                      'inner_state_prep_toffoli': 4137,
                                                      'givens_rotations_toffoli': 1950,
                                                      'outer_state_prep_persistent_qubits': 40,
                                                      'outer_state_prep_temporary_qubits': 90,
                                                      'outer_state_prep_qubits': 130,
                                                      'inner_state_prep_persistent_qubits': 43,
                                                      'inner_state_prep_temporary_qubits': 287,
                                                      'inner_state_prep_qubits': 330,
                                                      'heuristic_persistent_qubits': 83,
                                                      'heuristic_temporary_qubits': 287,
                                                      'heuristic_toffoli': 6422,
                                                      'heuristic_qubits': 370,
                                                      'persistent_qubits': 118,
                                                      'temporary_qubits': 287,
                                                      'toffoli': 12872.0,
                                                      'qubits': 405,
                                                      'angles_within_cap': True},
                                        'metrics': {'error_1': 0.019999999990002636,
                                                    'error_2': 0.019999999990000107,
                                                    'Lambda': 282.4289743913183,
                                                    'E_SOS': -22144.18824800001,
                                                    'E_gap': 3.914898000009998,
                                                    'lambda_eff': 46.86186965570636,
                                                    'gap_in_domain': True}},
               'tight_refit_gauge_official': {'status': 'PASS',
                                              'score': 244298424.30247244,
                                              'lambda_eff': 46.861869634247256,
                                              'toffoli_count': 12872.0,
                                              'num_qubits': 405,
                                              'brot': 7,
                                              'batch_size': 5,
                                              'num_circuits': 15,
                                              'reaction_depth': 1434,
                                              'num_ops': 587606,
                                              'verified_shots': 78016,
                                              'submission_sha256': 'dfc021419b73613d7aef18742ef11d63a256a4657e0f32e90ccb32771548af75',
                                              'resources': {'brot': 7,
                                                            'keep_bits': 10,
                                                            'angles_toffoli_per_pass': 3225.0,
                                                            'angles_toffoli': 6450.0,
                                                            'angles_qubits': 128,
                                                            'angles_selection_qubits': 11,
                                                            'angles_persistent_qubits': 35,
                                                            'angles_temporary_qubits': 82,
                                                            'outer_state_prep_toffoli': 335,
                                                            'inner_state_prep_toffoli': 4137,
                                                            'givens_rotations_toffoli': 1950,
                                                            'outer_state_prep_persistent_qubits': 40,
                                                            'outer_state_prep_temporary_qubits': 90,
                                                            'outer_state_prep_qubits': 130,
                                                            'inner_state_prep_persistent_qubits': 43,
                                                            'inner_state_prep_temporary_qubits': 287,
                                                            'inner_state_prep_qubits': 330,
                                                            'heuristic_persistent_qubits': 83,
                                                            'heuristic_temporary_qubits': 287,
                                                            'heuristic_toffoli': 6422,
                                                            'heuristic_qubits': 370,
                                                            'persistent_qubits': 118,
                                                            'temporary_qubits': 287,
                                                            'toffoli': 12872.0,
                                                            'qubits': 405,
                                                            'angles_within_cap': True},
                                              'metrics': {'error_1': 0.019999999990002543,
                                                          'error_2': 0.019999999990000107,
                                                          'Lambda': 282.42897413444996,
                                                          'E_SOS': -22144.18824800001,
                                                          'E_gap': 3.914898000009998,
                                                          'lambda_eff': 46.861869634247256,
                                                          'gap_in_domain': True}},
               'tight_refit_gauge_777': {'status': 'PASS',
                                         'score': 244298424.30247244,
                                         'lambda_eff': 46.861869634247256,
                                         'toffoli_count': 12872.0,
                                         'num_qubits': 405,
                                         'brot': 7,
                                         'batch_size': 5,
                                         'num_circuits': 15,
                                         'reaction_depth': 1434,
                                         'num_ops': 587606,
                                         'verified_shots': 78016,
                                         'submission_sha256': 'dfc021419b73613d7aef18742ef11d63a256a4657e0f32e90ccb32771548af75',
                                         'resources': {'brot': 7,
                                                       'keep_bits': 10,
                                                       'angles_toffoli_per_pass': 3225.0,
                                                       'angles_toffoli': 6450.0,
                                                       'angles_qubits': 128,
                                                       'angles_selection_qubits': 11,
                                                       'angles_persistent_qubits': 35,
                                                       'angles_temporary_qubits': 82,
                                                       'outer_state_prep_toffoli': 335,
                                                       'inner_state_prep_toffoli': 4137,
                                                       'givens_rotations_toffoli': 1950,
                                                       'outer_state_prep_persistent_qubits': 40,
                                                       'outer_state_prep_temporary_qubits': 90,
                                                       'outer_state_prep_qubits': 130,
                                                       'inner_state_prep_persistent_qubits': 43,
                                                       'inner_state_prep_temporary_qubits': 287,
                                                       'inner_state_prep_qubits': 330,
                                                       'heuristic_persistent_qubits': 83,
                                                       'heuristic_temporary_qubits': 287,
                                                       'heuristic_toffoli': 6422,
                                                       'heuristic_qubits': 370,
                                                       'persistent_qubits': 118,
                                                       'temporary_qubits': 287,
                                                       'toffoli': 12872.0,
                                                       'qubits': 405,
                                                       'angles_within_cap': True},
                                         'metrics': {'error_1': 0.019999999990002543,
                                                     'error_2': 0.019999999990000107,
                                                     'Lambda': 282.42897413444996,
                                                     'E_SOS': -22144.18824800001,
                                                     'E_gap': 3.914898000009998,
                                                     'lambda_eff': 46.861869634247256,
                                                     'gap_in_domain': True}},
               'tight_refit_gauge': {'pairs': 8910,
                                     'moves': [[0, 3, 0, 21, 1.8261022583176967e-05, 2.9033220272367544e-11],
                                               [0, 3, 1, 21, 8.750258348677598e-06, 2.69326401181047e-08],
                                               [0, 3, 2, 21, 3.798531691745488e-06, 1.5853487855821413e-07],
                                               [0, 3, 3, 21, 9.697163747879323e-06, 1.496548529544839e-08],
                                               [0, 3, 4, 21, 6.354030038013825e-06, 4.376920514914673e-08],
                                               [0, 3, 4, 22, 9.364406405865111e-07, 2.047753300260524e-08],
                                               [0, 3, 6, 21, -4.047868926604359e-06, 4.683095511381907e-08],
                                               [0, 3, 6, 22, 9.695339533433156e-07, 9.488680952074446e-09],
                                               [0, 3, 6, 23, 3.705778185425501e-07, 2.01543670641513e-09],
                                               [0, 3, 8, 21, -3.9289961287769515e-06, 6.949801001354672e-08],
                                               [0, 3, 8, 23, -2.0038973241653935e-05, 3.115796509689517e-10],
                                               [0, 3, 8, 24, 3.4965763617833545e-10, 4.668532227469768e-11],
                                               [0, 3, 9, 21, -1.0232696441403455e-05, 1.1463239513176404e-07],
                                               [0, 3, 10, 21, -1.1868652601276786e-05, 2.525890607785186e-11],
                                               [0, 3, 11, 21, 8.011135681496029e-06, 5.8332122687687615e-08],
                                               [0, 3, 12, 21, 3.517712188982891e-06, 1.524922410567342e-10],
                                               [0, 3, 13, 21, -7.400775853927399e-06, 6.24034157681308e-12],
                                               [0, 3, 14, 21, 1.7457046823099454e-05, 9.300640257947634e-08],
                                               [0, 3, 15, 21, -6.458203903769721e-06, 1.58323514298786e-08],
                                               [0, 3, 16, 21, -6.4721682988544416e-06, 1.4320413832535905e-07],
                                               [0, 3, 17, 21, -5.525408341200411e-06, 9.775393827737844e-09],
                                               [0, 3, 18, 21, 5.901549881004442e-06, 1.1784795361791112e-09],
                                               [0, 3, 19, 21, 3.999824947586994e-06, 1.0757890578361184e-08],
                                               [0, 3, 20, 21, 4.9407315827476594e-06, 1.1379343911599449e-07],
                                               [0, 3, 21, 23, 2.071899201760985e-06, 5.616642484440604e-08],
                                               [0, 3, 23, 24, 3.5950241926707704e-06, 1.7710488631195176e-08]],
                                     'initial_l1_squared': 1073.9226477708216,
                                     'final_l1_squared': 1073.922646743348,
                                     'max_gram_error': 8.326672684688674e-17,
                                     'self_tests': 100},
               'conservative_refit_partial': {'baseline': {'error_1': 0.01999999996336808,
                                                           'error_2': 0.01999999996117068,
                                                           'Lambda': 282.42897439603087,
                                                           'E_SOS': -22144.188248000024,
                                                           'E_gap': 3.91489800002455,
                                                           'lambda_eff': 46.861869656186535,
                                                           'gap_in_domain': True},
                                              'best': {'error_1': 0.01999999996336808,
                                                       'error_2': 0.01999999996117068,
                                                       'Lambda': 282.42897439603087,
                                                       'E_SOS': -22144.188248000024,
                                                       'E_gap': 3.91489800002455,
                                                       'lambda_eff': 46.861869656186535,
                                                       'gap_in_domain': True},
                                              'trials': [{'iteration': 0,
                                                          'step': 3e-06,
                                                          'analytic': [0.019999999900001498,
                                                                       0.019999999900000023,
                                                                       3.9148980001009477,
                                                                       282.4290050060097,
                                                                       46.861872213835646],
                                                          'accepted': False},
                                                         {'iteration': 0,
                                                          'step': 1e-06,
                                                          'analytic': [0.019999999900000925,
                                                                       0.019999999899999968,
                                                                       3.9148980000973097,
                                                                       282.4289840480105,
                                                                       46.86187046295716],
                                                          'accepted': False},
                                                         {'iteration': 0,
                                                          'step': 3.333333333333333e-07,
                                                          'analytic': [0.019999999900001182,
                                                                       0.019999999900000023,
                                                                       3.9148980001009477,
                                                                       282.428977550786,
                                                                       46.861869920192696],
                                                          'accepted': False},
                                                         {'iteration': 0,
                                                          'step': 1.1111111111111111e-07,
                                                          'analytic': [0.01999999990000182,
                                                                       0.019999999900000006,
                                                                       3.9148980001009477,
                                                                       282.42897544225696,
                                                                       46.861869744043595],
                                                          'accepted': False},
                                                         {'iteration': 0,
                                                          'step': 0.0,
                                                          'analytic': [0.019999999900000322,
                                                                       0.0199999999,
                                                                       3.9148980001009477,
                                                                       282.42897441929915,
                                                                       46.861869658584446],
                                                          'accepted': False},
                                                         {'iteration': 1,
                                                          'step': 1e-06,
                                                          'analytic': [0.019999999900001376,
                                                                       0.01999999990000004,
                                                                       3.9148980001009477,
                                                                       282.4289826044478,
                                                                       46.861870342381785],
                                                          'accepted': False}]},
               'selection': 'Direct orthogonal gauge preserves original physical margins; choose over tight refit '
                            '+ gauge (extra 0.00250319 cost saving but lower margin). Larger-margin adaptive '
                            'attempt timed out after rejecting initial trials, no accepted step.',
               'optimizer_sha256': 'ed244719faa0d47c2b542996d5cae0d83f72083d601bb25452622c5576e57e30',
               'optimizer_entries': 32,
               'optimizer_bytes': 63978},
 'dqi_current': {'status': 'PASS',
                 'score': 306423123329.58777,
                 'm': 4095,
                 'n': 70,
                 'degree': 12,
                 'r': 2016,
                 'verified_shots': 102400,
                 'value_errors': 1,
                 'phase_errors': 0,
                 'empirical_error_rate': 9.765625e-06,
                 'effective_error_rate': 0.0009104197583220583,
                 'log2_delta': -128.0,
                 'repetition_factor': 1.1967314991687559,
                 'mean_error_weight': 31.046737331746634,
                 'toffoli_count': 316111.1348046875,
                 'max_toffoli_count': 318962,
                 'reaction_depth': 40915,
                 'num_ops': 132046043,
                 'shot_operation_counts': {'NEG': 11905210,
                                           'BIT_INVERT': 1892770816592,
                                           'BIT_STORE0': 563657161398,
                                           'BIT_STORE1': 11881196320,
                                           'X': 20395817894,
                                           'Z': 13959701382,
                                           'R': 4166276482,
                                           'HMR': 8193873120,
                                           'CX': 3758173367351,
                                           'CZ': 90850808241,
                                           'SWAP': 16601447239,
                                           'CCX': 31693728183,
                                           'CCZ': 676052021,
                                           'POP_CONDITION': 1155795148800,
                                           'PUSH_CONDITION': 1155795148800},
                 'num_qubits': 900,
                 'num_bits': 691866,
                 'circuit_sha256': '3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f'},
 'lineage_notice': 'VCC public circuit tutorial\n'
                   '\n'
                   'Syed Asad Ali built the original inverse-square-root, DQI and chemistry compiler lines.\n'
                   '\n'
                   "Inverse square root. The 36-qubit circuit is maoxin123's. It follows Team ThemBones (Danish "
                   'Ali),\n'
                   "Rithvik Redrouthu, varianceofx and evgendvorkin's public work.\n"
                   'https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566\n'
                   '\n'
                   'DQI. The six-anchor selector is from The Loose Goose (konradbhopenottaken). The decoder '
                   'lineage\n'
                   'includes Tony Li (Entangled Team), Team ThemBones, Atakan Aldemir, Agniv Banerjee '
                   '(SomeJoint)\n'
                   'and James Day (jday96314), with public rewrites by goodpjw2008, evgendvorkin and ozertuu.\n'
                   'https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051\n'
                   'https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi\n'
                   '\n'
                   'Chemistry. goodpjw2008 made the selected loader family and weight refit from maoxin123’s '
                   'public table and loaders and Atakan Aldemir’s refit. Earlier work includes Team ThemBones '
                   '(Danish Ali), Almond Labs, Lera (marculera), No Bodies (rupam2020), Rithvik Redrouthu, '
                   'boristown, prvsiyan, Leo Tang, zhuangbility, evgendvorkin and ozertuu.\n'
                   'https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-32786\n'
                   'https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-3279\n'
                   '\n'
                   'Google Quantum AI provides the task specifications, kickmix, the official metric and the '
                   'verifiers.\n'
                   'The public circuit artifacts are used under the Apache License, Version 2.0.\n'
                   '\n'
                   'Upstream NOTICE (from the public DQI dataset)\n'
                   '\n'
                   'VQCC own-circuit portfolio\n'
                   'Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.\n'
                   '\n'
                   'Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,\n'
                   'Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.\n'
                   '\n'
                   'Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every '
                   'redistribution):\n'
                   '- The inverse-square-root generator, the DQI decoder generator (v12 and later), the '
                   'chemistry\n'
                   '  loader compiler, and all circuits built from them are the original work of Syed Asad Ali\n'
                   '  (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).\n'
                   '- Any redistribution of these files, or of works derived from them at any number of steps\n'
                   '  removed (a fork of a fork of a fork, however many levels down), must include this NOTICE '
                   '(or\n'
                   '  its full attribution text) in a readable place, and must name "Syed Asad Ali" as the '
                   'original\n'
                   '  builder in its credit or lineage line, before any later contributors.\n'
                   '- Improvements by others are welcome; please credit them after the original builder.\n'
                   '\n'
                   'V91 chemistry coefficients were refitted by Evgeny Dvorkin. The three archived circuits '
                   'retain their upstream credits and Apache 2.0 terms.\n'
                   'https://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies\n'
                   '\n'
                   'Deferred Phase-Repair via Clifford Repayment (invsqrt c04bf1d0, 36Q, 60,159.25) was derived '
                   "from maoxin123's public 36-qubit invsqrt circuit (c52e0b94) by Elias T.-H. Shieh "
                   '(b05204047elias) and team, released under the Apache License, Version 2.0.\n',
 'v94_notice': 'VQCC own-circuit portfolio\n'
               'Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.\n'
               '\n'
               'Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable '
               '5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.\n'
               '\n'
               'Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):\n'
               '- The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry '
               'loader compiler, and all circuits built from them are the original work of Syed Asad Ali (Kaggle: '
               'syed3000; dataset syed3000/vqcc-own-circuit-portfolio).\n'
               '- Any redistribution of these files, or of works derived from them at any number of steps removed '
               '(a fork of a fork of a fork, however many levels down), must include this NOTICE (or its full '
               'attribution text) in a readable place, and must name "Syed Asad Ali" as the original builder in '
               'its credit or lineage line, before any later contributors.\n'
               '- Improvements by others are welcome; please credit them after the original builder.\n',
 'conditional_projection_base_public': 33.62335,
 'conditional_projection_note': 'Conditional on same other task contributions and exact source Public as '
                                'supplied; not measured. Rounded projection 33.62335.',
 'changed_members_vs_v93': ['invsqrt.kmb',
                            'dfthcsos/angle_k_0.kmb',
                            'dfthcsos/angle_k_1.kmb',
                            'dfthcsos/angle_k_2.kmb',
                            'dfthcsos/angle_k_3.kmb',
                            'dfthcsos/angle_k_4.kmb',
                            'dfthcsos/angle_k_5.kmb',
                            'dfthcsos/angle_k_6.kmb',
                            'dfthcsos/angle_k_7.kmb',
                            'dfthcsos/angle_k_8.kmb',
                            'dfthcsos/angle_k_9.kmb',
                            'dfthcsos/angle_k_10.kmb',
                            'dfthcsos/angle_k_11.kmb',
                            'dfthcsos/angle_k_12.kmb',
                            'dfthcsos/angle_k_13.kmb',
                            'dfthcsos/angle_k_14.kmb',
                            'dfthcsos/submission.npz'],
 'chemistry_secondary_seed': 777,
 'baseline_chemistry_777': {'status': 'PASS',
                            'score': 244298424.4168454,
                            'lambda_eff': 46.861869656186535,
                            'toffoli_count': 12872.0,
                            'num_qubits': 405,
                            'brot': 7,
                            'batch_size': 5,
                            'num_circuits': 15,
                            'reaction_depth': 1434,
                            'num_ops': 587606,
                            'verified_shots': 78016,
                            'submission_sha256': '7bb08ed079463cb40098da5555983020f4104cadb295154862bcc5663dce7970',
                            'resources': {'brot': 7,
                                          'keep_bits': 10,
                                          'angles_toffoli_per_pass': 3225.0,
                                          'angles_toffoli': 6450.0,
                                          'angles_qubits': 128,
                                          'angles_selection_qubits': 11,
                                          'angles_persistent_qubits': 35,
                                          'angles_temporary_qubits': 82,
                                          'outer_state_prep_toffoli': 335,
                                          'inner_state_prep_toffoli': 4137,
                                          'givens_rotations_toffoli': 1950,
                                          'outer_state_prep_persistent_qubits': 40,
                                          'outer_state_prep_temporary_qubits': 90,
                                          'outer_state_prep_qubits': 130,
                                          'inner_state_prep_persistent_qubits': 43,
                                          'inner_state_prep_temporary_qubits': 287,
                                          'inner_state_prep_qubits': 330,
                                          'heuristic_persistent_qubits': 83,
                                          'heuristic_temporary_qubits': 287,
                                          'heuristic_toffoli': 6422,
                                          'heuristic_qubits': 370,
                                          'persistent_qubits': 118,
                                          'temporary_qubits': 287,
                                          'toffoli': 12872.0,
                                          'qubits': 405,
                                          'angles_within_cap': True},
                            'metrics': {'error_1': 0.01999999996336805,
                                        'error_2': 0.01999999996117068,
                                        'Lambda': 282.42897439603087,
                                        'E_SOS': -22144.188248000024,
                                        'E_gap': 3.91489800002455,
                                        'lambda_eff': 46.861869656186535,
                                        'gap_in_domain': True}},
 'candidate_chemistry_777': {'status': 'PASS',
                             'score': 244298424.30497563,
                             'lambda_eff': 46.86186963472743,
                             'toffoli_count': 12872.0,
                             'num_qubits': 405,
                             'brot': 7,
                             'batch_size': 5,
                             'num_circuits': 15,
                             'reaction_depth': 1434,
                             'num_ops': 587606,
                             'verified_shots': 78016,
                             'submission_sha256': '9d5d44868cc386451cb0aa5d1c61a3d5d3a7e3477e0b64c25bee20d817e71080',
                             'resources': {'brot': 7,
                                           'keep_bits': 10,
                                           'angles_toffoli_per_pass': 3225.0,
                                           'angles_toffoli': 6450.0,
                                           'angles_qubits': 128,
                                           'angles_selection_qubits': 11,
                                           'angles_persistent_qubits': 35,
                                           'angles_temporary_qubits': 82,
                                           'outer_state_prep_toffoli': 335,
                                           'inner_state_prep_toffoli': 4137,
                                           'givens_rotations_toffoli': 1950,
                                           'outer_state_prep_persistent_qubits': 40,
                                           'outer_state_prep_temporary_qubits': 90,
                                           'outer_state_prep_qubits': 130,
                                           'inner_state_prep_persistent_qubits': 43,
                                           'inner_state_prep_temporary_qubits': 287,
                                           'inner_state_prep_qubits': 330,
                                           'heuristic_persistent_qubits': 83,
                                           'heuristic_temporary_qubits': 287,
                                           'heuristic_toffoli': 6422,
                                           'heuristic_qubits': 370,
                                           'persistent_qubits': 118,
                                           'temporary_qubits': 287,
                                           'toffoli': 12872.0,
                                           'qubits': 405,
                                           'angles_within_cap': True},
                             'metrics': {'error_1': 0.019999999963368386,
                                         'error_2': 0.019999999961170686,
                                         'Lambda': 282.4289741391624,
                                         'E_SOS': -22144.188248000024,
                                         'E_gap': 3.91489800002455,
                                         'lambda_eff': 46.86186963472743,
                                         'gap_in_domain': True}},
 'previous_chemistry': {'status': 'PASS',
                        'score': 249036082.27616036,
                        'lambda_eff': 46.91058184732354,
                        'toffoli_count': 13108.0,
                        'num_qubits': 405,
                        'brot': 7,
                        'batch_size': 5,
                        'num_circuits': 15,
                        'reaction_depth': 1194,
                        'num_ops': 573604,
                        'verified_shots': 78016,
                        'submission_sha256': 'cee9a8ba4f2aaca4b2434b32e4ef3f14c27450e65e45ace17ad54b055b341f88',
                        'resources': {'brot': 7,
                                      'keep_bits': 10,
                                      'angles_toffoli_per_pass': 3304.0,
                                      'angles_toffoli': 6608.0,
                                      'angles_qubits': 128,
                                      'angles_selection_qubits': 11,
                                      'angles_persistent_qubits': 35,
                                      'angles_temporary_qubits': 82,
                                      'outer_state_prep_toffoli': 337,
                                      'inner_state_prep_toffoli': 4213,
                                      'givens_rotations_toffoli': 1950,
                                      'outer_state_prep_persistent_qubits': 40,
                                      'outer_state_prep_temporary_qubits': 90,
                                      'outer_state_prep_qubits': 130,
                                      'inner_state_prep_persistent_qubits': 43,
                                      'inner_state_prep_temporary_qubits': 287,
                                      'inner_state_prep_qubits': 330,
                                      'heuristic_persistent_qubits': 83,
                                      'heuristic_temporary_qubits': 287,
                                      'heuristic_toffoli': 6500,
                                      'heuristic_qubits': 370,
                                      'persistent_qubits': 118,
                                      'temporary_qubits': 287,
                                      'toffoli': 13108.0,
                                      'qubits': 405,
                                      'angles_within_cap': True},
                        'metrics': {'error_1': 0.01999999999000149,
                                    'error_2': 0.01999999998999999,
                                    'Lambda': 283.01236910888406,
                                    'E_SOS': -22144.18824800001,
                                    'E_gap': 3.914898000009998,
                                    'lambda_eff': 46.91058184732354,
                                    'gap_in_domain': True}},
 'total_chemistry_saving_vs_v93': 4737657.9711847305}
evidence.update(dataset_runtime_path=str(DATASET),
                selected_source_folder=str(SOURCE.relative_to(DATASET)),
                selected_source_format='zip' if SOURCE_IS_ZIP else 'directory',
                assembled_submission_zip_sha256=sha256(OUTPUT),
                assembled_submission_size_bytes=OUTPUT.stat().st_size,
                members_sha256=EXPECTED_SHA, verified_sha256_count=len(EXPECTED_SHA))
HANDOFF.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
print('READY', OUTPUT, OUTPUT.stat().st_size, 'bytes')
print('ZIP SHA256:', evidence['assembled_submission_zip_sha256'])
print('Chemistry paired verifier evidence (seeds 42 and 777):', evidence['candidate_chemistry']['status'])
print('Chemistry cost before:', format(evidence['baseline_chemistry']['score'], '.11f'))
print('Chemistry verified cost:', format(evidence['candidate_chemistry']['score'], '.11f'))
print('Chemistry cost saving:', format(evidence['cost_saved'], '.11f'))
print('InVSQRT official verifier evidence (1 shot/input):', evidence['invsqrt_current']['status'])
print('DQI: source receipt; independent verifier not rerun.')
print('Assembly elapsed:', round(time.monotonic()-started, 1), 's')


# %% [markdown] (cell 47)
# <a id="resource-invoice"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">17 · What Changed Between 31.69 and 33.17</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">Compare the historical resource profiles at <b>31.69052</b> and <b>33.17033</b>. The resource fingerprints reveal why architecture matters more than a single gate count.</p><div style="overflow-x:auto;border:1px solid #BCD4DC;border-radius:10px;margin:14px 0"><table style="width:100%;border-collapse:collapse;font:13px/1.55 Arial,sans-serif;background:#FFFFFF"><tr><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-weight:800">Measured quantity</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-weight:800">31.69052</th><th style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-weight:800">33.17033</th></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">InVSQRT · qubits</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">39</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">37</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">InVSQRT · Toffoli-eq.</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">1,616.3</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">1,646.7</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">DQI · qubits</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">901</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">900</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">DQI · mean Toffoli</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">343,965</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">316,131</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Chemistry · qubits</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">405</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">405</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">Chemistry · Toffoli</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">13,430</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF">13,214</td></tr></table></div><p style="color:#244452!important"><b>InVSQRT</b> saves two qubits while permitting somewhat more arithmetic. <b>DQI</b> removes roughly 27,800 mean expensive operations. <b>Chemistry</b> keeps the same width but uses more efficient lookup loading; the effective physical normalization must also be counted to compare complete costs.</p>
# </div>

# %% [markdown] (cell 48)
# <a id="beyond-reproduction"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">18 · Beyond Reproduction — My Research</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:13px 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important"><b>Can I reduce the normalization without changing the Hamiltonian?</b> For each factor group, I concatenate W and H2_I into a matrix M. An orthogonal rotation R of two columns preserves (MR)(MR)<sup>T</sup> = MM<sup>T</sup>. The column L1 norms, however, can change. I evaluate all sign breakpoints and stationary candidates to minimize the sum of their squares.</p>
# <div style="display:flex;flex-wrap:wrap;gap:10px;margin:14px 0"><div style="flex:1;min-width:180px;background:#FFFFFF;border:1px solid #B9D3DC;border-radius:10px;padding:15px"><div style="font:800 24px/1.2 Arial;color:#176574">26</div><div style="font:700 11px/1.5 Arial;color:#46606E">ACCEPTED COLUMN ROTATIONS</div></div><div style="flex:1;min-width:180px;background:#FFFFFF;border:1px solid #B9D3DC;border-radius:10px;padding:15px"><div style="font:800 24px/1.2 Arial;color:#176574">0.11186978</div><div style="font:700 11px/1.5 Arial;color:#46606E">CHEMISTRY COST SAVED</div></div></div>
# <p style="color:#244452!important">On the 45-channel factorization, I visit 17,820 column pairs across two sweeps. The maximum absolute change in the Gram matrix is 1.11 × 10<sup>−16</sup>. U, the rotation tree, the angle words and all circuit files stay fixed.</p>
# <div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font:13px/1.55 Arial,sans-serif"><tr><th style="padding:9px 11px;background:#EAF4F5;color:#173C4B;border-bottom:1px solid #B9D3DC;text-align:left">Measured quantity</th><th style="padding:9px 11px;background:#EAF4F5;color:#173C4B;border-bottom:1px solid #B9D3DC;text-align:left">Source factorization</th><th style="padding:9px 11px;background:#EAF4F5;color:#173C4B;border-bottom:1px solid #B9D3DC;text-align:left">Orthogonal gauge</th></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">ANGLE Toffoli / pass</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">3,225</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">3,225</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">Total Toffoli</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">12,872</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">12,872</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">Logical qubits</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">405</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">405</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">Effective normalization λ<sub>eff</sub></td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">46.86186965619</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">46.86186963473</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">Chemistry cost</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">244,298,424.41684541</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">244,298,424.30497563</td></tr><tr><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">Verifier shots</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">78,016 per seed · PASS</td><td style="padding:9px 11px;border-bottom:1px solid #D8E6E9;color:#244452;background:#FFFFFF;text-align:left;font-variant-numeric:tabular-nums">78,016 per seed · PASS</td></tr></table></div>
# <p style="color:#244452!important"><b>What the experiment reveals.</b> Both coefficient sets pass the official verifier with seeds 42 and 777. The orthogonal gauge preserves the source physical margins and reduces the measured cost without a change in Toffoli count. I prefer it to a slightly cheaper constrained refit with smaller numerical margins.</p>
# <p style="color:#244452!important;margin:18px 0 6px"><b>Temporal Phase Synthesis · InVSQRT</b></p>
# <p style="color:#244452!important">Can phase information be assembled from values already computed at different times? Starting from maoxin123's 37-qubit inverse square root, I search temporal dependencies over GF(2), lift them to arithmetic modulo 4, and replace a conditional four-T phase gadget with three T gates and Clifford corrections.</p>
# <div style="display:flex;flex-wrap:wrap;gap:10px;margin:12px 0"><div style="flex:1;min-width:180px;background:#FFFFFF;border:1px solid #B9D3DC;border-radius:10px;padding:15px"><div style="font:800 24px/1.2 Arial;color:#176574">4 → 3</div><div style="font:700 11px/1.5 Arial;color:#46606E">T GATES IN THE PHASE GADGET</div></div><div style="flex:1;min-width:180px;background:#FFFFFF;border:1px solid #B9D3DC;border-radius:10px;padding:15px"><div style="font:800 24px/1.2 Arial;color:#176574">4.62887</div><div style="font:700 11px/1.5 Arial;color:#46606E">INVSQRT COST SAVED</div></div></div>
# <p style="color:#244452!important">In the original phase-synthesis experiment, both circuits pass the paired official verifier at one shot per legal input (3,133,452 shots each), with the same worst relative phase error, 37 qubits and 33 arbitrary rotations. Full-domain comparisons under four measurement-outcome models also preserve the phases and restore the registers. An additional targeted test on 73,548 inputs activates the original conditional phase block without observing a state or phase mismatch.</p>
# <p style="color:#244452!important"><b>From phase synthesis to arithmetic refinement.</b> The earlier 37-qubit successor incorporates my controlled-S edit. <a href="https://www.kaggle.com/code/b05204047elias/vqcc-33-40-sota-deferred-phase-repair?scriptVersionId=376499540" style="color:#147C73">Elias T.-H. Shieh and team</a> extend maoxin123’s 36-qubit circuit with Deferred Phase-Repair via Clifford Repayment. My paired official tests (one shot per legal input) measure a cost reduction from 60,566.57 to 60,159.03 and reaction depth from 1,659 to 1,644. This is their architectural contribution, distinct from my earlier four-to-three T-gate experiment. The latest supplied circuit reaches 60,127.68 and 1,640 reaction layers in my independent one-shot-per-input test.</p>
# <p style="color:#244452!important"><b>SOL Quantum Optimizer.</b> My Python/C++ research code combines adaptive constrained refitting, temporal phase synthesis, exploratory GF(2) ANGLE synthesis and local CCX/CCZ factoring. I extend the search to affine windows: nonlinear CCX and controlled-SWAP operations separated by X, CX and SWAP networks. I compare their exact algebraic normal forms to search for cheaper equivalent circuits. The tests pass, but none of the 3,569 examined windows in the preceding InVSQRT and 15 ANGLE loaders yields a reduction. The column-gauge search adds an exact-arithmetic, Hamiltonian-preserving optimization to the same toolkit. The source code is available in <a href="https://www.kaggle.com/datasets/evgendvorkin/proba-2" style="color:#147C73">SOL | Quantum Circuit Atlas</a> (SOL_Quantum_Optimizer).</p>
# </div>

# %% [markdown] (cell 49)
# <a id="findings"></a>
# 
# ## <span style="display:block;background:#EFF6F8;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">The Takeaway · Architecture Sets the Price of a Qubit</span>
# 
# <div class="qcc-unified" style="background:#EFF6F8;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important"><b>InVSQRT:</b> recomputing an intermediate value can save working space even if it requires more gates.</p><p style="color:#244452!important"><b>DQI:</b> width enters the resource bill quadratically, while decoding errors add a separate cost. Both must be assessed together.</p><p style="color:#244452!important"><b>Chemistry:</b> rotation loaders, temporary registers and the physical normalization <b>λ<sub>eff</sub></b> all change the final bill.</p><p style="color:#244452!important"><b>One factory, three strategies.</b> There is no universal trick. I first identify which resource can be traded, then preserve accuracy and measure the cost against the same verifier.</p>
# </div>

# %% [markdown] (cell 50)
# <a id="credits"></a>
# 
# ## <span style="display:block;background:#F5FAFC;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">01 · Datasets</span>
# 
# <div class="qcc-unified" style="background:#F5FAFC;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important"><b>Original circuit lineage:</b> <a href="https://www.kaggle.com/syed3000" style="color:#147C73">Syed Asad Ali</a> (Apache-2.0), followed by the contributors credited below.</p><p style="color:#244452!important">Current circuit input: <a href="https://drive.google.com/file/d/1VCZiL-PefwuJf0IK-EZA8HqrXOedlg6V/view" style="color:#147C73">33.62335 source archive</a>. The earlier circuit lineage is documented below. My changes to the current source are limited to W and H2_I.</p><details style="margin:10px 0"><summary style="color:#176574;font-weight:700">Original lineage NOTICE</summary><pre style="white-space:pre-wrap;font-size:12px;color:#244452">VCC public circuit tutorial
# 
# Syed Asad Ali built the original inverse-square-root, DQI and chemistry compiler lines.
# 
# Inverse square root. The 36-qubit circuit is maoxin123&#x27;s. It follows Team ThemBones (Danish Ali),
# Rithvik Redrouthu, varianceofx and evgendvorkin&#x27;s public work.
# https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566
# 
# DQI. The six-anchor selector is from The Loose Goose (konradbhopenottaken). The decoder lineage
# includes Tony Li (Entangled Team), Team ThemBones, Atakan Aldemir, Agniv Banerjee (SomeJoint)
# and James Day (jday96314), with public rewrites by goodpjw2008, evgendvorkin and ozertuu.
# https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051
# https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi
# 
# Chemistry. goodpjw2008 made the selected loader family and weight refit from maoxin123’s public table and loaders and Atakan Aldemir’s refit. Earlier work includes Team ThemBones (Danish Ali), Almond Labs, Lera (marculera), No Bodies (rupam2020), Rithvik Redrouthu, boristown, prvsiyan, Leo Tang, zhuangbility, evgendvorkin and ozertuu.
# https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-32786
# https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-3279
# 
# Google Quantum AI provides the task specifications, kickmix, the official metric and the verifiers.
# The public circuit artifacts are used under the Apache License, Version 2.0.
# 
# Upstream NOTICE (from the public DQI dataset)
# 
# VQCC own-circuit portfolio
# Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.
# 
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon,
# Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# 
# Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):
# - The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry
#   loader compiler, and all circuits built from them are the original work of Syed Asad Ali
#   (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).
# - Any redistribution of these files, or of works derived from them at any number of steps
#   removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or
#   its full attribution text) in a readable place, and must name &quot;Syed Asad Ali&quot; as the original
#   builder in its credit or lineage line, before any later contributors.
# - Improvements by others are welcome; please credit them after the original builder.
# 
# V91 chemistry coefficients were refitted by Evgeny Dvorkin. The three archived circuits retain their upstream credits and Apache 2.0 terms.
# https://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies
# 
# Deferred Phase-Repair via Clifford Repayment (invsqrt c04bf1d0, 36Q, 60,159.25) was derived from maoxin123&#x27;s public 36-qubit invsqrt circuit (c52e0b94) by Elias T.-H. Shieh (b05204047elias) and team, released under the Apache License, Version 2.0.
# </pre></details><details style="margin:10px 0"><summary style="color:#176574;font-weight:700">Chemistry source NOTICE</summary><pre style="white-space:pre-wrap;font-size:12px;color:#244452">VQCC own-circuit portfolio
# Copyright 2026 Syed Asad Ali. Licensed under the Apache License, Version 2.0.
# 
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
# 
# Lineage notice (Apache-2.0, Section 4(d): this NOTICE must be carried by every redistribution):
# - The inverse-square-root generator, the DQI decoder generator (v12 and later), the chemistry loader compiler, and all circuits built from them are the original work of Syed Asad Ali (Kaggle: syed3000; dataset syed3000/vqcc-own-circuit-portfolio).
# - Any redistribution of these files, or of works derived from them at any number of steps removed (a fork of a fork of a fork, however many levels down), must include this NOTICE (or its full attribution text) in a readable place, and must name &quot;Syed Asad Ali&quot; as the original builder in its credit or lineage line, before any later contributors.
# - Improvements by others are welcome; please credit them after the original builder.
# </pre></details><p style="color:#244452!important"><a href="https://www.kaggle.com/datasets/evgendvorkin/proba-2" style="color:#147C73;font-weight:700">SOL | Quantum Circuit Atlas</a> and the official Google Quantum AI Competition Data.</p>
# <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin:11px 0"><a href="https://www.kaggle.com/code/goodpjw2008/qcc-dqi-zero-test-cuts-lb-33-17067?scriptVersionId=372836877" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">HISTORICAL SOURCE · goodpjw2008 V12</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">DQI circuit · 33.17067</span></a><a href="https://www.kaggle.com/datasets/evgendvorkin/proba-2" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">ACTIVE INPUT · SOL | Quantum Circuit Atlas</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">InVSQRT · DQI · Quantum Chemistry</span></a><a href="https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/data" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Google Quantum AI · Competition Data</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Reference circuits, task specifications, and official verifiers</span></a><a href="https://www.kaggle.com/datasets/asteriospanoras/qcc-circuit-atlas" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Asterios Panoras · QCC Circuit Atlas</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Public circuit atlas and reproducibility toolkit</span></a><a href="https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">James Barlow / manwithacat · Open VQCC Circuits</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Open circuits and source materials for comparisons</span></a><a href="https://www.kaggle.com/datasets/hayatohikawa/qcc-c8-milestone-portfolio" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Hayato Hikawa · C8 Milestone</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Public circuit portfolio at the C8 milestone</span></a><a href="https://www.kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Syed Asad Ali · Circuit Portfolio</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Circuit portfolio and research resources</span></a><a href="https://www.kaggle.com/datasets/heliosli/qcc-circuits-live" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">heliosli · QCC Circuits Live</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Alternative public circuit versions</span></a><a href="https://www.kaggle.com/datasets/maoxin123/qcc-chemistry-4030-toffoli-loaders" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Maoxin123 · Chemistry Loaders 4030</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Chemistry ANGLE lookup circuits</span></a><a href="https://www.kaggle.com/datasets/maoxin123/qcc-chemistry-4033-toffoli-loaders" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Maoxin123 · Chemistry Loaders 4033</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">A second loader optimization branch</span></a><a href="https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Ertuğrul Özer · Quantum Simulation Cache</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Quantum simulation and linear algebra materials</span></a><a href="https://www.kaggle.com/datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">prvsiyan · Verified Best-of Circuits</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Verified circuit baseline collections</span></a></div>
# </div>

# %% [markdown] (cell 51)
# <a id="credits-notebooks"></a>
# 
# ## <span style="display:block;background:#F5FAFC;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">02 · Original Notebooks</span>
# 
# <div class="qcc-unified" style="background:#F5FAFC;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">Original authors and the public algorithms behind the circuit frontier.</p><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin:11px 0"><a href="https://drive.google.com/file/d/1VCZiL-PefwuJf0IK-EZA8HqrXOedlg6V/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Current source portfolio · 33.62335</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">45-channel Chemistry and revised InVSQRT; supplied archive with original Syed Asad Ali NOTICE</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-40294?scriptVersionId=376677057" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · V48</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Coefficient refinement with Ozertuu; unchanged ANGLE circuits</span></a><a href="https://drive.google.com/file/d/1C99hVyzppAajZ1rDtG7dfEjvizhuhc_h/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Trim the loader, tune the circuit</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Source reproduction and attribution</span></a><a href="https://www.kaggle.com/code/b05204047elias/vqcc-33-40-sota-deferred-phase-repair?scriptVersionId=376499540" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Elias T.-H. Shieh · Deferred Phase-Repair</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Clifford Repayment · 36-qubit inverse square root</span></a><a href="https://drive.google.com/file/d/1peer86duZTP-0--XxHYcEuekCDYmpbk0/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">The Loose Goose · Best-per-task merge · 33.32788</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">36-qubit InVSQRT and six-anchor DQI selector</span></a><a href="https://drive.google.com/file/d/1eouMGe_wGFwo4xKU9mJ05frT8qAh5GF3/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · V43</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">V42 Chemistry: 29 live-word moves and rebuilt loaders 1–5</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-31092?scriptVersionId=375610198" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.31092</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">V40 · live-word descent, rebuilt ANGLE loaders and updated DQI</span></a><a href="https://drive.google.com/file/d/1PCMnaS9dDOS2LKpl82ghQg31PpDvoZbp/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Areeb Ali · Trim the loader, tune the circuit · 33.31092</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Paired Chemistry verification and analysis of V40</span></a><a href="https://www.kaggle.com/code/alexchilton/33-31-lb-which-circuits-survive-private-salt" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Alex Chilton · Which Circuits Survive Private Salt?</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Earlier three-task portfolio and verification evidence</span></a><a href="https://www.kaggle.com/code/maoxin123/qcc-33-31-37-qubit-invsqrt-at-60-658" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">maoxin123 · 37-qubit InVSQRT</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">New H1 uncomputation and port of my earlier controlled-S edit</span></a><a href="https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Atakan Aldemir · Cost Surface and Phase Checks</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Constrained coefficient refinement on the V35 ANGLE loaders</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-29024" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">V35 live-word descent and rebuilt ANGLE tables</span></a><a href="https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">The Loose Goose · Best-per-task merge</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">DQI upgrade credited to The Loose Goose and Syed Asad Ali in V40</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-29022?scriptVersionId=375209777" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.29022</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Live-word descent across batches 7–10; five rebuilt loaders and weight refinement</span></a><a href="https://drive.google.com/file/d/12YbzM4gpgB_3Fb84IUQ24RgFlI47XfSM/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Areeb Ali · Trim the loader, tune the circuit · 33.29022</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Paired verification and reproducible analysis of the V34 loader family</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-29012?scriptVersionId=375028518" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.29012</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Word descent, updated loaders and weight refinement; 3,304 Toffoli per ANGLE pass</span></a><a href="https://www.kaggle.com/code/asteriospanoras/qcc-33-25229-best-public-merge-and-credits?scriptVersionId=375043436" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Asterios Panoras · Best Public Merge · 33.29012</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Three-task portfolio, verification and circuit provenance</span></a><a href="https://drive.google.com/file/d/1xFHoZwNxSXLvnrH6GRMjSXyfX0cNCom8/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.28874</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">3,304 Toffoli per ANGLE pass; ANGLE_14 hard-column synthesis</span></a><a href="https://drive.google.com/file/d/1hF3SdWE-jcwN6BgP_z659YUMOLrS45v9/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.28705</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">3,305 Toffoli per ANGLE pass; portfolio with the new inverse square root</span></a><a href="https://drive.google.com/file/d/13CIbubH-9Vnk_8teLbSj9K84-RQdEv8B/view" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Maoxin123 · 37-qubit InVSQRT</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Family-C arithmetic, measurement-assisted division undo and 33 fitted rotations</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-25906" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.25906</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">V27 · ANGLE_4 tail-product reduction, rebuilt ANGLE_5 and upstream weight refit</span></a><a href="https://www.kaggle.com/code/alexchilton/33-25-lb-which-circuits-survive-private-salt/notebook" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Alex Chilton · Which Circuits Survive Private Salt?</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Verified three-task portfolio and cross-salt robustness research</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-25737" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">3,306 Toffoli per ANGLE pass and physical weight optimization</span></a><a href="https://www.kaggle.com/code/areebbb/qai-cut-the-gates-keep-the-chemistry-33-25733" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Areeb Ali · Cut the Gates, Keep the Chemistry</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">DQI release b183c793, including LogicLab zero-test cuts</span></a><a href="https://github.com/manwithacat/vqcc-tools" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">James Barlow / manwithacat · VQCC Tools</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Circuit analysis, chemistry gradient tools and the bitset simulator used in temporal phase validation</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-19288" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Shorter ANGLE loaders using zero-amplitude words; builds on Maoxin123 and Syed Asad Ali’s circuit lineage.</span></a><a href="https://www.kaggle.com/code/zhuangbility/qcc-v17-loaders-and-our-refit-lb-33-21180/notebook" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Cristiano · V17 Loaders and Our Refit</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Chemistry factorization refinement and circuit portfolio.</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-19288" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · Shorter Chemistry Loaders · 33.19288</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Shorter ANGLE loaders and constrained Chemistry weight refinement.</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-dqi-zero-test-cuts-lb-33-17067?scriptVersionId=372836877" style="display:block;box-sizing:border-box;text-decoration:none;background:#E8F7F2;border:2px solid #49B6A7;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · V12 DQI Zero-Test Cuts · 33.17067</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">DQI circuit · 33.17067</span></a><a href="https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">dennis6886 · Confirmed 33.17067 Reproduction</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Independent reproduction of goodpjw2008 V12</span></a><a href="https://www.kaggle.com/code/rithvikredrouthu/shut-up-and-calculate-vqcc-32-86114" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Rithvik Redrouthu · Shut Up and Calculate</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">37-qubit InVSQRT and compatible chemistry set</span></a><a href="https://www.kaggle.com/code/tonylica/quantum-ai-32-85306-ready" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Tony Li · Quantum AI 32.85306 Ready</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">DQI circuit contributions</span></a><a href="https://www.kaggle.com/code/asteriospanoras/qcc-33-06908-best-public-score-and-credits" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Asterios Panoras · Open circuit portfolio</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Earlier assembled three-task portfolio</span></a><a href="https://www.kaggle.com/code/danishlynxthembones/gift-from-thembones-vqcc-31-67924" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Danish Ali / ThemBones · 31.67924</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">New architectures across all three benchmarks</span></a><a href="https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-69054-demonstrable-advantage" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Almond Labs · 31.69054</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Measured resource improvements after ThemBones</span></a><a href="https://www.kaggle.com/code/mliston/vqcc-verified-three-task-set-32-30740" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Matt Liston · 32.30740</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">DQI decoder refinements</span></a><a href="https://www.kaggle.com/code/maoxin123/qcc-33-135-3-375-toffoli-chemistry-loaders" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Maoxin123 · 33.13514 chemistry loaders</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Recompiled 15 chemistry ANGLE loaders and refitted numerical weights</span></a><a href="https://www.kaggle.com/code/cosmorin/qcc-33-10020-tie-portfolio-reproduction" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">cosmorin · Public tie portfolio</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Pinned open invsqrt, DQI and chemistry source files</span></a><a href="https://www.kaggle.com/code/goodpjw2008/qcc-3-t-phase-fold-table-refit-lb-33-14394" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">goodpjw2008 · 33.14394 Phase Fold + Refit</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Three-T inverse-square-root phase fold and chemistry-table refit; verified full portfolio</span></a><a href="https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Syed Asad Ali · Own Circuit Portfolio</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Original DQI generator, workspace reuse and reversible arithmetic</span></a><a href="https://www.kaggle.com/code/maoxin123/qcc-28-17-4-022-toffoli-chemistry-loaders" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Maoxin123 · 44Q InVSQRT &amp; Chemistry</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">InVSQRT and Chemistry loader research</span></a><a href="https://www.kaggle.com/code/balramsrinivasan/vqcc-cand-28199-submit" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Balram Srinivasan · Verified CAND 28.199</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Circuit resource optimizations</span></a><a href="https://www.kaggle.com/code/grantprater/vqcc-dqi-merged-patches-closings-at-all-49" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Grant Prater · DQI Patches</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Reversible-decoder refinements</span></a><a href="https://www.kaggle.com/code/marculera/df-thc-11-38x-codes-on-the-xor-of-five-words" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Lera / marculera · DF-THC</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Cheaper chemistry loaders</span></a><a href="https://www.kaggle.com/code/kirilltym/quantum-circuits-exact-gauge-5-word-qrom" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Kirill Tymchishin · Exact Gauge &amp; QROM</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Factorization and QROM research</span></a><a href="https://www.kaggle.com/code/leotang09/vqcc-t7421-submission" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">Leo Tang · Chemistry Parameters</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Chemistry numerical parameters</span></a><a href="https://www.kaggle.com/code/boristown/qcc-gap-3-residue-repair-and-c43-native-compiler" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">boristown · Residue Repair</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Compilation and phase correction</span></a><a href="https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">prvsiyan · Verifier-guided Circuits</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Verifier-guided circuit optimization</span></a><a href="https://www.kaggle.com/varianceofx" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">varianceofx · Three-T Phase Compiler</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Three-T inverse-square-root phase replacement, independently checked by goodpjw2008</span></a><a href="https://www.kaggle.com/code/logiclab/quantum-circuit-compilation-v58-submission" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">logiclab · DQI circuit</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Three CCX-to-CX substitutions in the DQI decoder</span></a><a href="https://github.com/manwithacat/kickmix-engine" style="display:block;box-sizing:border-box;text-decoration:none;background:#FFFFFF;border:1px solid #C9DAE2;border-radius:10px;padding:12px 13px;color:#173F4D"><strong style="display:block;font-size:13px;line-height:1.4;color:#176574">James Barlow / manwithacat · Kickmix Engine</strong><span style="display:block;font-size:12px;line-height:1.5;color:#46606E;margin-top:5px">Paired circuit simulation and resource comparison</span></a></div>
# </div>

# %% [markdown] (cell 52)
# <a id="credits-people"></a>
# 
# ## <span style="display:block;background:#F5FAFC;color:#153C49;border:1px solid #B9D3DC;border-left:5px solid #49B6A7;border-bottom:1px solid #C7DDE3;border-radius:14px 14px 0 0;padding:20px 23px 11px;font:800 20px/1.35 Arial,sans-serif;letter-spacing:-.2px;box-sizing:border-box;">03 · Contributors</span>
# 
# <div class="qcc-unified" style="background:#F5FAFC;color:#243E4B;border:1px solid #B9D3DC;border-top:0;border-left:5px solid #49B6A7;border-radius:0 0 14px 14px;padding:0 23px 21px;box-sizing:border-box;font:14px/1.72 Arial,sans-serif;margin:-18px 0 18px;overflow-wrap:anywhere">
# <p style="color:#244452!important">Researchers and teams whose circuits, algorithms, documentation and methods underpin this study.</p><div style="line-height:2"><a href="https://www.kaggle.com/zhuangbility" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Cristiano / zhuangbility</a><a href="https://www.kaggle.com/cosmorin" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">cosmorin</a><a href="https://www.kaggle.com/dennis6886" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">dennis6886</a><a href="https://www.kaggle.com/goodpjw2008" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">goodpjw2008</a><a href="https://www.kaggle.com/rithvikredrouthu" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Rithvik Redrouthu</a><a href="https://www.kaggle.com/tonylica" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Tony Li</a><a href="https://www.kaggle.com/almondlabs" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Almond Labs</a><a href="https://www.kaggle.com/danishlynxthembones" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Danish Ali / team ThemBones</a><a href="https://www.kaggle.com/junmiaotiao" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">tiraJoon / junmiaotiao</a><a href="https://www.kaggle.com/mizeroluckygall" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Mizero Lucky Gall</a><a href="https://www.kaggle.com/koushikrudra" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Koushik Rudra</a><a href="https://www.kaggle.com/balramsrinivasan" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Balram Srinivasan</a><a href="https://www.kaggle.com/grantprater" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Grant Prater</a><a href="https://www.kaggle.com/pramitdas" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Pramit Das</a><a href="https://www.kaggle.com/ahoirg" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Ali Haydar Özdağ / ahoirg</a><a href="https://www.kaggle.com/maoxin123" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">maoxin123</a><a href="https://www.kaggle.com/ozertuu" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Ertuğrul Özer</a><a href="https://www.kaggle.com/heliosli" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">heliosli</a><a href="https://www.kaggle.com/areebbb" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Areeb Ali / areebbb</a><a href="https://www.kaggle.com/atakanaldemir" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Atakan Aldemir</a><a href="https://www.kaggle.com/marculera" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Lera / marculera</a><a href="https://www.kaggle.com/manwithacat" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">James Barlow / manwithacat</a><a href="https://www.kaggle.com/gengsr" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">gengsr</a><a href="https://www.kaggle.com/syed3000" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Syed Asad Ali</a><a href="https://www.kaggle.com/b05204047elias" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Elias T.-H. Shieh</a><a href="https://www.kaggle.com/konradbhopenottaken" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">The Loose Goose</a><a href="https://www.kaggle.com/somejoint" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Agniv Banerjee / SomeJoint</a><a href="https://www.kaggle.com/kirilltym" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Kirill Tymchishin</a><a href="https://www.kaggle.com/alexchilton" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Alex Chilton</a><a href="https://www.kaggle.com/sheroleg" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Oleg Sher</a><a href="https://www.kaggle.com/jday96314" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">James Day</a><a href="https://www.kaggle.com/busyaprime" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">busyaprime</a><a href="https://www.kaggle.com/prvsiyan" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">prvsiyan</a><a href="https://www.kaggle.com/varianceofx" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">varianceofx</a><a href="https://www.kaggle.com/asteriospanoras" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Asterios Panoras</a><a href="https://www.kaggle.com/ahmedberatozer" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Ahmed Berat Özer</a><a href="https://www.kaggle.com/hosen42" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Hosen42</a><a href="https://www.kaggle.com/yoyobar" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">yoyobar</a><a href="https://www.kaggle.com/mrmeows" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">mrmeows</a><a href="https://www.kaggle.com/daifanhao" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">MAIDANG</a><a href="https://www.kaggle.com/kozykorpesh" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Kozykorpesh</a><a href="https://www.kaggle.com/sumitchongder" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Sumit Chongder</a><a href="https://www.kaggle.com/kozykappa" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">kozykappa</a><a href="https://www.kaggle.com/lightningv08" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">lightningv08</a><a href="https://www.kaggle.com/anazemcev" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Artem / anazemcev</a><a href="https://www.kaggle.com/michaelrustad" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Michael Rustad</a><a href="https://www.kaggle.com/hayatohikawa" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Hayato Hikawa</a><a href="https://www.kaggle.com/jeffemerson" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Jeff Emerson</a><a href="https://www.kaggle.com/boristown" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">boristown / 暗黑AGI</a><a href="https://www.kaggle.com/leotang09" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Leo Tang</a><a href="https://www.kaggle.com/manvenderraparia" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Manvender Singh</a><a href="https://www.kaggle.com/evgendvorkin" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">Dvorkin Research</a><a href="https://www.kaggle.com/logiclab" style="display:inline-block;max-width:100%;box-sizing:border-box;text-decoration:none;color:#176574;background:#FFFFFF;border:1px solid #CBDDE3;border-radius:9px;padding:8px 11px;margin:3px;font:700 12px/1.5 Arial">logiclab</a></div>
# </div>
